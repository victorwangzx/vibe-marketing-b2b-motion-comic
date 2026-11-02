"""Composite an ImageGen mouth library using one anatomical anchor/scale."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps


def main():
    p=argparse.ArgumentParser()
    p.add_argument("config",type=Path)
    cfg=json.loads(p.parse_args().config.read_text())
    original=Image.open(cfg["scene"]).convert("RGBA")
    bare=Image.open(cfg["bare"]).convert("RGBA")
    mask=Image.new("L",original.size)
    ImageDraw.Draw(mask).polygon([tuple(v) for v in cfg["clearPolygon"]],fill=255)
    base=Image.composite(bare,original,mask)
    root=Path(cfg["output"])
    root.mkdir(parents=True,exist_ok=True)
    panels=[("ORIGINAL",original)]
    cx,cy=cfg["sceneAnchor"]
    anatomy = json.loads(Path(cfg["anatomyFile"]).read_text()) if cfg.get("anatomyFile") else {}
    records=[]
    for state in ["REST","MBP","AH","EE","O","U"]:
        # A common canvas does not establish a common anatomical lip position.
        # These are inspected lip-corner anchors, not content bounding-box centers.
        ax,ay=anatomy.get("states",{}).get(state,{}).get("anchor",cfg["featureAnchor"])
        cel=Image.open(Path(cfg["library"])/"mouth"/(state+".png")).convert("RGBA")
        source_anchor=[ax,ay]
        if cfg.get("mirrorX",False):
            cel=ImageOps.mirror(cel)
            ax=cel.width-ax
        # Padding puts the anatomical anchor at rotation center. Identical
        # geometry applies to every state; no content-bbox recentering.
        pad=Image.new("RGBA",(cel.width*2,cel.height*2))
        pad.alpha_composite(cel,(round(cel.width-ax),round(cel.height-ay)))
        scale=cfg.get("stateScales",{}).get(state,cfg["scale"])
        pad=pad.resize((round(pad.width*scale),round(pad.height*scale)),Image.Resampling.LANCZOS)
        degrees=cfg.get("stateRotationDegrees",{}).get(state,cfg["rotationDegrees"])
        pad=pad.rotate(degrees,Image.Resampling.BICUBIC,expand=True)
        dx,dy=cfg.get("stateSceneOffsets",{}).get(state,[0,0])
        layer=Image.new("RGBA",original.size)
        layer.alpha_composite(pad,(round(cx+dx-pad.width/2),round(cy+dy-pad.height/2)))
        frame=base.copy()
        frame.alpha_composite(layer)
        frame.convert("RGB").save(root/(state+"-scene.png"))
        layer.save(root/(state+"-layer.png"))
        cel_path=Path(cfg["library"])/"mouth"/(state+".png")
        records.append({"state":state,"cel":str(cel_path),"celSha256":hashlib.sha256(cel_path.read_bytes()).hexdigest(),"sourceAnchor":source_anchor,"mirrorX":cfg.get("mirrorX",False),"anchorUsed":[ax,ay],"sceneOffsetUsed":[dx,dy],"scaleUsed":scale,"rotationDegreesUsed":degrees,"layerSha256":hashlib.sha256((root/(state+"-layer.png")).read_bytes()).hexdigest()})
        panels.append((state,frame))
    box=cfg["faceCrop"]
    w,h=box[2]-box[0],box[3]-box[1]
    contact=Image.new("RGB",(w*4,(h+24)*2),"#eee3d3")
    d=ImageDraw.Draw(contact)
    for i,(label,frame) in enumerate(panels):
        x,y=(i%4)*w,(i//4)*(h+24)
        contact.paste(frame.crop(box).convert("RGB"),(x,y))
        d.text((x+5,y+h+4),label,fill="#222222")
    contact.save(root/"comparison.png")
    (root/"registration.json").write_text(json.dumps({**cfg,"status":"candidate-visual-review-required","anatomySha256":hashlib.sha256(Path(cfg["anatomyFile"]).read_bytes()).hexdigest() if cfg.get("anatomyFile") else None,"sceneSha256":hashlib.sha256(Path(cfg["scene"]).read_bytes()).hexdigest(),"bareSha256":hashlib.sha256(Path(cfg["bare"]).read_bytes()).hexdigest(),"states":records},ensure_ascii=False,indent=2)+"\n")
    print(root/"comparison.png")


if __name__=="__main__":
    main()
