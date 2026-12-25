"""Check actual encoded caption glyphs from the SAME bound inputs as production.
Scope: dark single-line caption ink on the established translucent panel; not listening/OCR/editorial QA.
"""
import argparse,json,hashlib,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from production_inputs import require_inputs

def verify(inputs,video,ffmpeg):
 assets=require_inputs(inputs)['assets'];mf=Path(assets['captionManifest']);m=json.loads(mf.read_text());cs=m['cues'];panels=[Image.open(mf.parent/c['panelFile']).convert('RGBA') for c in cs];size=panels[0].size
 boxes=[p.getbbox() for p in panels];box=[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)];x,y,x1,y1=box;w,h=x1-x,y1-y;frames=[(c['startFrame']+c['endFrame'])//2 for c in cs]
 if len(set(frames))!=len(frames):raise ValueError('Caption windows overlap or duplicate midpoint')
 vf='select='+'+'.join(f'eq(n\\,{f})' for f in frames)+f',crop={w}:{h}:{x}:{y}:exact=1'
 raw=subprocess.check_output([str(ffmpeg),'-v','error','-xerror','-i',str(video),'-vf',vf,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']);actual=np.frombuffer(raw,np.uint8).reshape(-1,h,w,3)
 if len(actual)!=len(cs):raise ValueError('Encoded cue sample count differs')
 L=np.array([.2126,.7152,.0722]);rows=[];inks=[np.asarray(Image.open(mf.parent/c['inkFile']).convert('RGBA').crop(box)) for c in cs]
 def dilate(a):return np.asarray(Image.fromarray(a.astype('uint8')*255).filter(ImageFilter.MaxFilter(3)))>0
 for i,(c,frame) in enumerate(zip(cs,actual)):
  a=inks[i];core=a[:,:,3]>=250;envelope=a[:,:,3]>=100
  if not core.any():raise ValueError('No native solid glyph pixels')
  colour=np.median(a[:,:,:3][core],axis=0);cut=float(colour@L)+12;panel=np.asarray(panels[i].getchannel('A').crop(box))>0;dark=(frame@L<cut)&panel
  def score(core,envelope):return (float((core&dilate(dark)).sum()/max(1,core.sum())),float((dark&dilate(envelope)).sum()/max(1,dark.sum())))
  recall,precision=score(core,envelope);wrong=next((j for j in range(len(cs)) if cs[j]['text']!=c['text']),None);negative=None
  if wrong is not None:
   nr,np_=score(inks[wrong][:,:,3]>=250,inks[wrong][:,:,3]>=100);negative=not(nr>=.98 and np_>=.98)
  rows.append({'id':c['id'],'text':c['text'],'frame':frames[i],'recall':recall,'precision':precision,'wrongCaptionRejected':negative,'passed':recall>=.98 and precision>=.98 and negative is not False})
 return {'passed':all(r['passed'] for r in rows),'video':str(Path(video).resolve()),'videoSha256':hashlib.sha256(Path(video).read_bytes()).hexdigest(),'inputManifest':str(Path(inputs).resolve()),'captionManifest':str(mf),'rows':rows,'scope':'Current bound native glyph identity within actual panel; does not certify editorial correctness or facial naturalness'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--video',required=True);p.add_argument('--ffmpeg',required=True);p.add_argument('--report',required=True);a=p.parse_args();r=verify(a.inputs,a.video,a.ffmpeg);Path(a.report).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':r['passed'],'cues':len(r['rows'])}));raise SystemExit(0 if r['passed'] else 1)
