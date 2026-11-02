"""Place existing eye pixels in a shot for static QA, without drawing eyes.

Only source pixels are cropped/scaled/registered. Original brows, hair and all
non-eye shot pixels are retained; clean-plate pixels replace the old eye area.
"""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps


def main():
    p = argparse.ArgumentParser()
    p.add_argument("config", type=Path)
    args = p.parse_args()
    cfg = json.loads(args.config.read_text())
    original = Image.open(cfg["scene"]).convert("RGBA")
    bare = Image.open(cfg["bare"]).convert("RGBA")
    mask = Image.new("L", original.size)
    draw = ImageDraw.Draw(mask)
    for polygon in cfg["clearPolygons"]:
        draw.polygon([tuple(v) for v in polygon], fill=255)
    base = Image.composite(bare, original, mask)
    out = Path(cfg["output"])
    out.mkdir(parents=True, exist_ok=True)
    panels = []
    records = []
    for state in ("OPEN", "HALF", "CLOSED"):
        pair = Image.open(Path(cfg["library"]) / "eyes" / (state + ".png")).convert("RGBA")
        scene = base.copy()
        layer = Image.new("RGBA", original.size)
        for feature in cfg["eyes"]:
            art = pair.crop(feature["crop"])
            if feature.get('mirrorX',False):
                art=ImageOps.mirror(art)
            art = art.resize(tuple(feature["displaySize"]), Image.Resampling.LANCZOS)
            art = art.rotate(feature.get("rotationDegrees",cfg["rotationDegrees"]), Image.Resampling.BICUBIC, expand=True)
            cx, cy = feature["sceneCenter"]
            layer.alpha_composite(art, (round(cx-art.width/2), round(cy-art.height/2)))
        if cfg.get("pairRotationDegrees",0):
            layer=layer.rotate(cfg['pairRotationDegrees'],Image.Resampling.BICUBIC,center=tuple(cfg['pairRotationCenter']),expand=False)
        scene.alpha_composite(layer)
        path = out / (state + "-scene.png")
        scene.convert("RGB").save(path)
        layer.save(out / (state + "-layer.png"))
        panels.append(scene.crop(cfg["faceCrop"]).convert("RGB"))
        records.append({"state":state,"path":str(path),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    panels.insert(0, original.crop(cfg["faceCrop"]).convert("RGB"))
    w,h=panels[0].size
    contact=Image.new("RGB",(w*4,h+26),"#eee3d3")
    draw=ImageDraw.Draw(contact)
    for i,art in enumerate(panels):
        contact.paste(art,(i*w,0))
        draw.text((i*w+6,h+5),["ORIGINAL","OPEN","HALF","CLOSED"][i],fill="#222222")
    contact.save(out/"comparison.png")
    (out/"registration.json").write_text(json.dumps({**cfg,"status":"candidate-visual-review-required","outputs":records},ensure_ascii=False,indent=2)+"\n")
    print(out/"comparison.png")


if __name__ == "__main__":
    main()
