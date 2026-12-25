"""Native point/crop preview before registration; never fit or auto-pick anchors."""
from pathlib import Path
import argparse,json,hashlib
from PIL import Image,ImageDraw

def prepare(config,out):
 c=json.loads(Path(config).read_text());assert c.get('protectedOriginalControls'),'Mark independent original nose/rim/jaw protection controls first';g=json.loads(Path(c['originalReferenceGuide']['file']).read_text());im=Image.open(c['scene']).convert('RGB');out=Path(out);out.mkdir(parents=True,exist_ok=True);points=[('mouth-L',c['targetMouthCorners'][0]),('mouth-R',c['targetMouthCorners'][1])]+[(x['name'],x['point']) for x in c.get('eyeClearancePoints',[])];records=[]
 for label,p in points:
  x,y=p;assert 0<=x<im.width and 0<=y<im.height,'Use native coordinates';box=[max(0,int(x)-18),max(0,int(y)-18),min(im.width,int(x)+19),min(im.height,int(y)+19)];crop=im.crop(box).resize(((box[2]-box[0])*6,(box[3]-box[1])*6),Image.Resampling.NEAREST);d=ImageDraw.Draw(crop);cx=(x-box[0]+.5)*6;cy=(y-box[1]+.5)*6;d.ellipse((cx-5,cy-5,cx+5,cy+5),outline='cyan',width=1);f=out/(label+'.png');crop.save(f);records.append({'label':label,'nativePoint':p,'nativeCrop':box,'file':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
 c.update(nativeObservationV2=True,matchingStrategyRequired=True);(out/'prepared-registration-input.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n');report={'source':c['scene'],'sourceSha256':hashlib.sha256(Path(c['scene']).read_bytes()).hexdigest(),'coordinateFrame':'original-native-pixel-centers','previews':records,'semanticReview':'pending-actual-original-inspection','limits':'Markers/crops only; dark pixels, generated markers or config agreement do not establish anatomical correctness.'};(out/'observation-preview.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--output',required=True);a=p.parse_args();prepare(a.config,a.output)
