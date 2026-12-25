#!/usr/bin/env python3
"""Place on-camera seats and fixed cameras from a room observation.

Every assigned person must back onto a solid wall. A cutaway or open side
cannot be that background. The same rule is enforced again by
set-camera-seating.mjs, so a hand-edited staging file cannot put someone
there either.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_GAP = 4.0
CAMERA_HEIGHT = 1.55
SKILL_SCRIPTS = Path(__file__).resolve().parent
FONT = Path("/Users/admin/Documents/Codex/tools/remotion/public/fonts/AlibabaPuHuiTi-3-55-Regular.otf")


class PlanError(Exception):
    pass


def load_json(path):
    return json.loads(Path(path).read_text())


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unit(vector):
    length = math.hypot(vector[0], vector[1])
    if length < 1e-6:
        raise PlanError("方向长度为零")
    return [vector[0] / length, vector[1] / length]


def rotate(vector, degrees):
    radians = math.radians(degrees)
    cosine, sine = math.cos(radians), math.sin(radians)
    return [vector[0] * cosine - vector[1] * sine, vector[0] * sine + vector[1] * cosine]


def ray_segment(origin, direction, start, end):
    edge = [end[0] - start[0], end[1] - start[1]]
    offset = [start[0] - origin[0], start[1] - origin[1]]
    den = direction[0] * edge[1] - direction[1] * edge[0]
    if abs(den) < 1e-9:
        return None
    distance = (offset[0] * edge[1] - offset[1] * edge[0]) / den
    along = (offset[0] * direction[1] - offset[1] * direction[0]) / den
    if distance > 1e-4 and 0 <= along <= 1:
        return distance
    return None


def wall_behind(position, body, walls, max_gap=MAX_GAP):
    direction = unit([-body[0], -body[1]])
    best = None
    for name, wall in walls.items():
        distance = ray_segment(position, direction, wall["start"], wall["end"])
        if distance is not None and distance <= max_gap and (best is None or distance < best[0]):
            best = (distance, name)
    return None if best is None else {"wall": best[1], "distance": round(best[0], 3)}


def inside(position, item):
    if "position" not in item or "size" not in item:
        return False
    return abs(position[0] - item["position"][0]) < item["size"][0] / 2 and abs(position[1] - item["position"][1]) < item["size"][1] / 2


def furniture_mount(position, furniture):
    """Return 'free', 'above-table-virtual-camera', or None when blocked."""
    mount = None
    for item in furniture.values():
        if not inside(position, item):
            continue
        height = item.get("height")
        if height is not None and CAMERA_HEIGHT > height + 0.1:
            mount = "above-table-virtual-camera"
        else:
            return None
    return mount or "free"


def look_at_wall(camera, person, walls):
    offset = [person[0] - camera[0], person[1] - camera[1]]
    person_distance = math.hypot(*offset)
    if person_distance < 1e-6:
        return None
    direction = unit(offset)
    hits = []
    for name, wall in walls.items():
        distance = ray_segment(camera, direction, wall["start"], wall["end"])
        if distance is not None:
            hits.append((distance, name))
    if not hits:
        return None
    hits.sort()
    if any(distance < person_distance - 0.05 for distance, _name in hits):
        return None
    behind = [item for item in hits if item[0] > person_distance + 0.05]
    return behind[0][1] if behind else None


def angle_from_body(camera, seat):
    vector = [camera[0] - seat["position"][0], camera[1] - seat["position"][1]]
    body = seat["bodyDirection"]
    cosine = (vector[0] * body[0] + vector[1] * body[1]) / (math.hypot(*vector) * math.hypot(*body))
    return math.degrees(math.acos(max(-1, min(1, cosine))))


def cone_sees(camera, aim, walls, fov, required):
    delta = [aim[0] - camera[0], aim[1] - camera[1]]
    if math.hypot(*delta) < 1e-6 or not (0 < fov < 150):
        return False
    center = math.atan2(delta[1], delta[0])
    half = math.radians(fov) / 2
    visible = set()
    for step in range(121):
        angle = center - half + 2 * half * step / 120
        ray = [math.cos(angle), math.sin(angle)]
        nearest, hit = math.inf, None
        for name, wall in walls.items():
            distance = ray_segment(camera, ray, wall["start"], wall["end"])
            if distance is not None and distance < nearest:
                nearest, hit = distance, name
        if hit:
            visible.add(hit)
    return required in visible


def people_fit(camera, aim, others, fov):
    center = math.atan2(aim[1] - camera[1], aim[0] - camera[0])
    half = math.radians(fov) / 2
    for person in others:
        angle = math.atan2(person[1] - camera[1], person[0] - camera[0])
        difference = abs(math.atan2(math.sin(angle - center), math.cos(angle - center)))
        if difference > half:
            return False
    return True


def needed_fov(camera, aim, others):
    center = math.atan2(aim[1] - camera[1], aim[0] - camera[0])
    widest = 0
    for person in others:
        angle = math.atan2(person[1] - camera[1], person[0] - camera[0])
        difference = abs(math.atan2(math.sin(angle - center), math.cos(angle - center)))
        widest = max(widest, difference)
    fov = math.degrees(widest) * 2 + 12
    if fov >= 150:
        return None
    return max(36, round(fov, 1))


def snap_front(seat, position):
    body = unit(seat["bodyDirection"])
    snapped = [round(position[0], 3), round(position[1], 3)]
    if abs(body[0]) < 1e-9:
        snapped[0] = seat["position"][0]
    if abs(body[1]) < 1e-9:
        snapped[1] = seat["position"][1]
    return snapped


def classify_seats(seats, walls):
    classified = {}
    for seat_id, seat in seats.items():
        behind = wall_behind(seat["position"], seat["bodyDirection"], walls)
        classified[seat_id] = {**seat, "backWall": None if behind is None else behind["wall"], "backDistance": None if behind is None else behind["distance"]}
    return classified


def candidate_positions(seat, direction):
    for step in range(12, 46):
        distance = step / 10
        yield [seat["position"][0] + direction[0] * distance, seat["position"][1] + direction[1] * distance]


def place_front(seat, wall_name, walls, furniture, others, establishing):
    body = unit(seat["bodyDirection"])
    found = []
    for position in candidate_positions(seat, body):
        mount = furniture_mount(position, furniture)
        if mount is None or look_at_wall(position, seat["position"], walls) != wall_name:
            continue
        if establishing:
            fov = needed_fov(position, seat["position"], others)
            if fov is None or not people_fit(position, seat["position"], others, fov):
                continue
            if not cone_sees(position, seat["position"], walls, fov, wall_name):
                continue
        else:
            fov = 48
            if not cone_sees(position, seat["position"], walls, fov, wall_name):
                continue
        found.append((mount != "free", fov, position, mount if mount != "free" else None))
    if not found:
        raise PlanError(f"{seat.get('label', seat['position'])} 的正脸机位无法同时打到背后的{wall_name}并避开家具")
    outside = [item for item in found if not item[0]]
    pool = outside or found
    if establishing:
        pool.sort(key=lambda item: (item[1] > 100, item[1], math.hypot(item[2][0] - seat["position"][0], item[2][1] - seat["position"][1])))
    else:
        pool.sort(key=lambda item: math.hypot(item[2][0] - seat["position"][0], item[2][1] - seat["position"][1]))
    _inside, fov, position, mount = pool[0]
    position = snap_front(seat, position)
    if angle_from_body(position, seat) > 5:
        raise PlanError("正脸机位偏角超过 5 度")
    return position, fov, mount


def side_toward(seat, others):
    if not others:
        return 1
    center = [sum(person[0] for person in others) / len(others), sum(person[1] for person in others) / len(others)]
    body = unit(seat["bodyDirection"])
    toward = [center[0] - seat["position"][0], center[1] - seat["position"][1]]
    cross = body[0] * toward[1] - body[1] * toward[0]
    return 1 if cross >= 0 else -1


def screen_facing(seat, camera):
    body = unit(seat["bodyDirection"])
    dx = seat["position"][0] - camera[0]
    dy = seat["position"][1] - camera[1]
    screen = body[0] * dy - body[1] * dx
    if screen > 1e-6:
        return "image-right"
    if screen < -1e-6:
        return "image-left"
    return "front"


def place_quarter(seat, wall_name, walls, furniture, others, required_facing=None):
    body = unit(seat["bodyDirection"])
    signs = [side_toward(seat, others), -side_toward(seat, others)]
    for sign in signs:
        for degrees in (45, 40, 50, 35, 55, 30, 25, 20):
            direction = unit(rotate(body, sign * degrees))
            for position in candidate_positions(seat, direction):
                mount = furniture_mount(position, furniture)
                if mount is None or look_at_wall(position, seat["position"], walls) != wall_name:
                    continue
                angle = angle_from_body(position, seat)
                if not 15 <= angle <= 60:
                    continue
                if not cone_sees(position, seat["position"], walls, 48, wall_name):
                    continue
                if required_facing and screen_facing(seat, position) != required_facing:
                    continue
                if mount == "free":
                    return [round(position[0], 3), round(position[1], 3)], 48, None
    for sign in signs:
        for degrees in (45, 40, 50, 35, 30):
            direction = unit(rotate(body, sign * degrees))
            for position in candidate_positions(seat, direction):
                mount = furniture_mount(position, furniture)
                if mount != "above-table-virtual-camera":
                    continue
                if look_at_wall(position, seat["position"], walls) != wall_name:
                    continue
                angle = angle_from_body(position, seat)
                if required_facing and screen_facing(seat, position) != required_facing:
                    continue
                if 15 <= angle <= 60 and cone_sees(position, seat["position"], walls, 48, wall_name):
                    return [round(position[0], 3), round(position[1], 3)], 48, mount
    facing = f"，并匹配现有元件库朝向 {required_facing}" if required_facing else ""
    raise PlanError(f"{seat.get('label', seat['position'])} 的 3/4 机位无法打到背后的{wall_name}{facing}")


def build(request, observation, observation_path):
    walls = observation["walls"]
    seats = classify_seats(request["seats"], walls)
    cast = request["cast"]
    assignments = cast["assignments"]
    problems = []
    for seat_id, role in assignments.items():
        if seat_id not in seats:
            problems.append(f"{role} 的座位 {seat_id} 不在房间椅子清单里")
            continue
        if not seats[seat_id]["backWall"]:
            problems.append(f"不能把 {role} 放在 {seat_id}：身体背后 {MAX_GAP:g} 米内没有实墙，射线打到剖切或开放侧")
    if problems:
        usable = [f"{seat_id}（{seat['backWall']}）" for seat_id, seat in seats.items() if seat["backWall"]]
        raise PlanError("\n".join(problems + ["可用座位：" + ("、".join(usable) if usable else "无")]))
    owner_seat = cast["ownerSeat"]
    if assignments.get(owner_seat) != cast["ownerRole"]:
        raise PlanError("主人必须坐在指定主人位")
    if seats[owner_seat].get("purpose") != observation["activityOwnerPurposes"][cast["situation"]]:
        raise PlanError("主人位用途和这间房间的活动不一致")

    furniture = request["furniture"]
    others_of = {}
    for seat_id, role in assignments.items():
        others_of[role] = [seats[other]["position"] for other, _who in assignments.items() if other != seat_id]
    cameras = {}
    groups = {}
    for seat_id, role in assignments.items():
        seat = seats[seat_id]
        wall_name = seat["backWall"]
        establishing = seat_id == owner_seat
        front, front_fov, front_mount = place_front(seat, wall_name, walls, furniture, others_of[role], establishing)
        quarter, quarter_fov, quarter_mount = place_quarter(seat, wall_name, walls, furniture, others_of[role], (request.get("featureFacing") or {}).get(role))
        front_id, quarter_id = f"{role}-front", f"{role}-quarter"
        cameras[front_id] = camera_record(seat_id, "front", front, front_fov, front_mount, None, wall_name, seat["position"])
        cameras[quarter_id] = camera_record(seat_id, "three-quarter", quarter, quarter_fov, quarter_mount, front_id, wall_name, seat["position"])
        groups[f"{role}-pair"] = {"main": front_id, "quarter": quarter_id, "backgroundWall": wall_name}
    fixed = dict(furniture)
    for opening_id, opening in (observation.get("fixedOpenings") or {}).items():
        if opening_id in fixed:
            raise PlanError(f"家具编号 {opening_id} 和门窗编号重复")
        fixed[opening_id] = opening
    staging_seats = {}
    for seat_id, seat in seats.items():
        staging_seats[seat_id] = {"fixed": True, "purpose": seat["purpose"], "position": seat["position"], "bodyDirection": seat["bodyDirection"], "label": seat.get("label", seat_id)}
    guest_seats = [seat_id for seat_id in assignments if seat_id != owner_seat]
    staging = {
        "schemaVersion": 1,
        "version": "0.1",
        "id": request.get("id", "set-camera-plan"),
        "cameraPolicy": "set-fixed-camera-v1",
        "useStatus": "candidate-until-shot-verified",
        "sourceImage": observation["sourceImage"],
        "sourceObservationBinding": {"file": str(observation_path), "sha256": sha256(observation_path)},
        "purpose": request.get("purpose", ""),
        "allowedSituations": [cast["situation"]],
        "situations": {cast["situation"]: {"ownerSeat": owner_seat, "guestSeats": guest_seats}},
        "coordinateConvention": observation.get("orientation", ""),
        "measurementScope": observation.get("coordinateMeasurement", "示意坐标，不是测绘"),
        "ownerSeat": owner_seat,
        "walls": walls,
        "openSides": observation["openSides"],
        "fixedOpeningLocks": observation.get("fixedOpenings") or {},
        "fixedElements": fixed,
        "seats": staging_seats,
        "cameras": cameras,
        "cameraGroups": groups,
        "establishingCameraId": f"{cast['ownerRole']}-front",
        "establishingRequiredBackgroundWalls": [seats[owner_seat]["backWall"]],
    }
    world = {
        "schemaVersion": 1,
        "useStatus": "candidate-until-shot-verified",
        "spatialPlanningPolicyVersion": 3,
        "backgroundWalls": {name: {"start": wall["start"], "end": wall["end"]} for name, wall in walls.items()},
        "fixedElements": fixed,
        "actors": {role: {"role": role, "position": seats[seat_id]["position"], "bodyDirection": seats[seat_id]["bodyDirection"], "headDirection": seats[seat_id]["bodyDirection"], "seat": seat_id} for seat_id, role in assignments.items()},
        "cameras": {camera_id: {**camera, "targetRole": assignments[camera["targetSeat"]]} for camera_id, camera in cameras.items()},
    }
    report = {
        "assigned": {role: {"seat": seat_id, "backWall": seats[seat_id]["backWall"], "backDistance": seats[seat_id]["backDistance"]} for seat_id, role in assignments.items()},
        "unusedPhotographable": [seat_id for seat_id, seat in seats.items() if seat["backWall"] and seat_id not in assignments],
        "rejectedOpenSeats": [seat_id for seat_id, seat in seats.items() if not seat["backWall"]],
        "establishingCameraId": staging["establishingCameraId"],
        "featureFacing": {role: screen_facing(seats[seat_id], cameras[f"{role}-quarter"]["position"]) for seat_id, role in assignments.items()},
        "note": "机位组数等于实际出镜座位。同一面墙可以坐两个人。剖切侧的椅子不安排出镜人物。请求里的 featureFacing 只采用现有元件库已声明的画面左右，用来把 3/4 机位放到对应一侧。",
    }
    return staging, world, report, seats


def camera_record(seat_id, view_type, position, fov, mount, parent, wall_name, aim):
    record = {
        "viewType": view_type,
        "targetSeat": seat_id,
        "position": position,
        "height": CAMERA_HEIGHT,
        "requiredBackgroundWalls": [wall_name],
        "viewCone": {"aimPoint": aim, "horizontalFovDegrees": fov, "requiredBackgroundWalls": [wall_name]},
    }
    if mount:
        record["mount"] = mount
    if parent:
        record["parentCamera"] = parent
    return record


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def draw_top_view(path, observation, seats, staging, report, labels):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as error:
        raise PlanError("画俯视图需要 PIL。使用已带 PIL 的 runtime Python，不另装包。") from error
    walls = observation["walls"]
    points = []
    for wall in walls.values():
        points.extend((wall["start"], wall["end"]))
    for item in staging["fixedElements"].values():
        if "position" in item and "size" in item:
            points.append(item["position"])
    for seat in seats.values():
        points.append(seat["position"])
    for camera in staging["cameras"].values():
        points.append(camera["position"])
    min_x = min(point[0] for point in points) - 1.2
    max_x = max(point[0] for point in points) + 1.2
    min_y = min(point[1] for point in points) - 1.2
    max_y = max(point[1] for point in points) + 1.4
    scale = 90
    width, height = int((max_x - min_x) * scale) + 40, int((max_y - min_y) * scale) + 70
    image = Image.new("RGB", (width, height), "#f4efe6")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT), 18) if FONT.exists() else ImageFont.load_default()

    def project(point):
        return (20 + (point[0] - min_x) * scale, height - 40 - (point[1] - min_y) * scale)

    for name, wall in walls.items():
        draw.line([project(wall["start"]), project(wall["end"])], fill="#243056", width=8)
        midpoint = [(wall["start"][0] + wall["end"][0]) / 2, (wall["start"][1] + wall["end"][1]) / 2]
        draw.text(project(midpoint), labels.get(name, name), fill="#243056", font=font)
    for item in staging["fixedElements"].values():
        if "position" not in item or "size" not in item:
            continue
        left = project([item["position"][0] - item["size"][0] / 2, item["position"][1] + item["size"][1] / 2])
        right = project([item["position"][0] + item["size"][0] / 2, item["position"][1] - item["size"][1] / 2])
        draw.rectangle([left, right], outline="#a36b32", width=3)
    assigned = {item["seat"]: role for role, item in report["assigned"].items()}
    palette = {"guo-teacher": "#9a3b2f", "li-principal": "#2f4f8a", "victor": "#6a4a2a"}
    for seat_id, seat in seats.items():
        center = project(seat["position"])
        role = assigned.get(seat_id)
        if role:
            color = palette.get(role, "#333333")
            draw.ellipse((center[0] - 12, center[1] - 12, center[0] + 12, center[1] + 12), fill=color)
            tip = project([seat["position"][0] + unit(seat["bodyDirection"])[0] * 0.55, seat["position"][1] + unit(seat["bodyDirection"])[1] * 0.55])
            draw.line((center, tip), fill=color, width=4)
            draw.text((center[0] + 14, center[1] - 10), labels.get(role, role), fill=color, font=font)
        else:
            draw.ellipse((center[0] - 8, center[1] - 8, center[0] + 8, center[1] + 8), outline="#8a8175", width=2)
            draw.text((center[0] + 10, center[1] - 8), "不坐" if not seat["backWall"] else "空椅", fill="#8a8175", font=font)
    for camera_id, camera in staging["cameras"].items():
        origin = project(camera["position"])
        aim = camera["viewCone"]["aimPoint"]
        center_angle = math.atan2(aim[1] - camera["position"][1], aim[0] - camera["position"][0])
        half = math.radians(camera["viewCone"]["horizontalFovDegrees"]) / 2
        wedge = [origin]
        for step in range(9):
            angle = center_angle - half + 2 * half * step / 8
            wedge.append(project([camera["position"][0] + math.cos(angle) * 1.15, camera["position"][1] + math.sin(angle) * 1.15]))
        draw.polygon(wedge, outline="#111111")
        draw.rectangle((origin[0] - 4, origin[1] - 4, origin[0] + 4, origin[1] + 4), fill="#111111")
    draw.text((16, 12), "实墙在人身后；剖切侧的椅子不安排出镜人物", fill="#243056", font=font)
    image.save(path)


def verify_with_node(staging_path, world_path, staging, world, observation_path):
    directory = Path(tempfile.mkdtemp(prefix="set-camera-plan-"))
    try:
        source = staging["sourceImage"]["file"]
        catalog = {"schemaVersion": 1, "scenes": [{"id": "planned", "name": "planned", "image": source, "sha256": sha256(source), "staging": {"file": str(staging_path), "sha256": sha256(staging_path)}, "spatialObservation": {"file": str(observation_path), "sha256": sha256(observation_path)}}]}
        catalog_path = directory / "catalog.json"
        write_json(catalog_path, catalog)
        resources = {"set": {"id": "planned", "catalog": {"file": str(catalog_path), "sha256": sha256(catalog_path)}}, "props": []}
        resources_path = directory / "resources.json"
        write_json(resources_path, resources)
        owner = world["actors"]
        establishing = staging["establishingCameraId"]
        shots = []
        for index, (camera_id, camera) in enumerate(staging["cameras"].items(), start=1):
            role = world["cameras"][camera_id]["targetRole"]
            shots.append({"id": f"S01T{index:02d}", "visualKind": "scene", "speaker": role, "faceView": "front" if camera["viewType"] == "front" else "three-quarter", "cameraId": camera_id, "cameraFraming": {"horizontalFovDegrees": camera["viewCone"]["horizontalFovDegrees"], "aimPoint": camera["viewCone"]["aimPoint"], "requiredBackgroundWalls": camera["requiredBackgroundWalls"]}})
        hero = next(shot for shot in shots if shot["cameraId"] == establishing)
        for wall in staging["establishingRequiredBackgroundWalls"]:
            if wall not in hero["cameraFraming"]["requiredBackgroundWalls"]:
                hero["cameraFraming"]["requiredBackgroundWalls"].append(wall)
        plan = {"cameraPolicy": "set-fixed-camera-v1", "setStagingRequired": True, "spatialPlanningPolicyVersion": 3, "setStaging": {"file": str(staging_path), "sha256": sha256(staging_path)}, "resourceSelection": {"file": str(resources_path), "sha256": sha256(resources_path)}, "spatialIntent": {"situation": staging["allowedSituations"][0], "ownerRole": next(role for role, actor in owner.items() if actor["seat"] == staging["ownerSeat"])}, "seatAssignments": {actor["seat"]: role for role, actor in owner.items()}, "heroShotId": hero["id"], "shots": shots}
        plan_path = directory / "plan.json"
        write_json(plan_path, plan)
        script = f"""
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {{inspectSetCameraSeating}} from {json.dumps(str(SKILL_SCRIPTS / 'set-camera-seating.mjs'))};
import {{inspectCameraBackgroundVisibility}} from {json.dumps(str(SKILL_SCRIPTS / 'camera-background-visibility.mjs'))};
const plan=JSON.parse(fs.readFileSync(process.argv[1],'utf8'));
const world=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const digest=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const bound=(binding,root)=>{{const file=path.resolve(root,binding.file);if(digest(file)!==binding.sha256)throw Error('sha '+file);return file;}};
const seat=inspectSetCameraSeating(plan,world,bound,path.dirname(process.argv[1]));
const visibility=inspectCameraBackgroundVisibility(plan,world);
if(!visibility.cameras) throw Error(visibility.scope||'visibility did not run');
console.log(JSON.stringify({{groups:seat.cameraGroups,shots:visibility.cameras.map(item=>item.shotId)}}));
"""
        completed = subprocess.run(["node", "--input-type=module", "-e", script, str(plan_path), str(world_path)], capture_output=True, text=True)
        if completed.returncode != 0:
            raise PlanError("机位检查未通过：\n" + (completed.stderr or completed.stdout))
        return json.loads(completed.stdout)
    finally:
        shutil.rmtree(directory, ignore_errors=True)


def plan_files(request_path, staging_path, world_path, top_view_path, report_path):
    request = load_json(request_path)
    observation_path = Path(request["observation"]).resolve()
    observation = load_json(observation_path)
    staging, world, report, seats = build(request, observation, observation_path)
    staging_path, world_path = Path(staging_path), Path(world_path)
    staging_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(staging_path, staging)
    write_json(world_path, world)
    try:
        checked = verify_with_node(staging_path, world_path, staging, world, observation_path)
    except Exception:
        staging_path.unlink(missing_ok=True)
        world_path.unlink(missing_ok=True)
        raise
    report["consumerCheck"] = checked
    write_json(report_path, report)
    draw_top_view(top_view_path, observation, seats, staging, report, request.get("labels") or {})
    return report


def self_test():
    directory = Path(tempfile.mkdtemp(prefix="plan-set-cameras-"))
    try:
        png = directory / "room.png"
        png.write_bytes(bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c4944415408d763f8cf0000000300015c5ce54a0000000049454e44ae426082"))
        observation = {"productionUseAllowed": True, "sourceImage": {"file": str(png), "sha256": sha256(png)}, "orientation": "north y=5, west x=0; south and east are open", "coordinateMeasurement": "self-test schematic", "walls": {"north": {"start": [0, 5], "end": [5, 5], "label": "north"}, "west": {"start": [0, 0], "end": [0, 5], "label": "west"}}, "openSides": ["south is open", "east is open"], "fixedOpenings": {"window": {"wall": "west", "extent": [1, 4], "note": "test"}}, "activityOwnerPurposes": {"talk": "host"}}
        observation_path = directory / "observation.json"
        write_json(observation_path, observation)
        seats = {"host": {"position": [2.5, 4.2], "bodyDirection": [0, -1], "purpose": "host", "label": "host"}, "window-guest": {"position": [0.9, 2.5], "bodyDirection": [1, 0], "purpose": "guest", "label": "window"}, "open-guest": {"position": [4.2, 2.5], "bodyDirection": [-1, 0], "purpose": "guest", "label": "open"}}
        furniture = {"table": {"position": [2.5, 2.6], "size": [1.4, 1.1], "height": 0.75, "label": "table"}}
        bad = {"observation": str(observation_path), "furniture": furniture, "seats": seats, "cast": {"situation": "talk", "ownerRole": "role-a", "ownerSeat": "host", "assignments": {"host": "role-a", "open-guest": "role-b"}}}
        try:
            build(bad, observation, observation_path)
        except PlanError as error:
            if "没有实墙" not in str(error):
                raise PlanError("剖切侧座位没有被拒绝：" + str(error)) from error
        else:
            raise PlanError("剖切侧座位被接受了")
        good = {"observation": str(observation_path), "furniture": furniture, "seats": seats, "labels": {"role-a": "甲", "role-b": "乙", "north": "北墙", "west": "西墙"}, "cast": {"situation": "talk", "ownerRole": "role-a", "ownerSeat": "host", "assignments": {"host": "role-a", "window-guest": "role-b"}}}
        good_path = directory / "request.json"
        write_json(good_path, good)
        report = plan_files(good_path, directory / "staging.json", directory / "world.json", directory / "top.png", directory / "report.json")
        if report["rejectedOpenSeats"] != ["open-guest"]:
            raise PlanError("未被使用的剖切座位没有记入拒绝清单")
        if set(report["assigned"]) != {"role-a", "role-b"}:
            raise PlanError("出镜人物不完整")
        world = json.loads((directory / "world.json").read_text())
        for camera_id, camera in world["cameras"].items():
            if camera["viewType"] != "three-quarter":
                continue
            actor = world["actors"][camera["targetRole"]]
            angle = angle_from_body(camera["position"], {"position": actor["position"], "bodyDirection": actor["bodyDirection"]})
            if abs(angle - 45) > 8:
                raise PlanError(f"{camera_id} 侧脸偏角 {angle:.1f} 度，应优先放在约 45 度")
        current = report["featureFacing"]["role-a"]
        opposite = "image-left" if current == "image-right" else "image-right"
        flipped = {**good, "featureFacing": {"role-a": opposite}}
        write_json(good_path, flipped)
        flipped_report = plan_files(good_path, directory / "staging.json", directory / "world.json", directory / "top.png", directory / "report.json")
        if flipped_report["featureFacing"]["role-a"] != opposite:
            raise PlanError("3/4 机位没有改到现有元件库声明的另一侧")
        print(json.dumps({"selfTest": "passed", "rejected": report["rejectedOpenSeats"], "libraryFacing": flipped_report["featureFacing"]["role-a"], "shots": flipped_report["consumerCheck"]["shots"]}, ensure_ascii=False))
    finally:
        shutil.rmtree(directory, ignore_errors=True)


def main():
    if "--self-test" in sys.argv:
        self_test()
        return
    args = sys.argv[1:]

    def get(flag):
        return args[args.index(flag) + 1]

    report = plan_files(get("--request"), get("--staging"), get("--world"), get("--top-view"), get("--report"))
    print(json.dumps({"wrote": True, "assigned": report["assigned"], "rejectedOpenSeats": report["rejectedOpenSeats"]}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except PlanError as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
