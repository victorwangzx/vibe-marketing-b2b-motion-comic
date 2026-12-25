"""Validate recorded visual QA evidence, never infer naturalness from source-state matching.
Consumes only the original and the already-persisted one encoded frame per shot.
"""
import json,hashlib,argparse,subprocess
from pathlib import Path
from PIL import Image,ImageChops

def require_review(file):
 f=Path(file).resolve();d=json.loads(f.read_text());base=f.parent
 def bound(b):
  if not isinstance(b,dict) or not b.get('file') or not b.get('sha256'):raise ValueError('Visual QA needs actual file/SHA')
  p=(base/b['file']).resolve()
  if hashlib.sha256(p.read_bytes()).hexdigest()!=b['sha256']:raise ValueError('Visual QA evidence changed: '+str(p))
  return p
 video=bound(d.get('video'));plan=json.loads(bound(d.get('samplePlan')).read_text());expected={r['shotId']:r['frame'] for r in plan['samples']};rows=d.get('rows',[])
 if len(expected)!=len(plan['samples']):raise ValueError('Duplicate persisted physical shot IDs')
 if len(rows)!=len(expected) or {r.get('shotId') for r in rows}!=set(expected):raise ValueError('Exactly the persisted sample set is required')
 if d.get('technicalOnly') is not False:raise ValueError('Source-state/pixel classification is not visual geometry acceptance')
 registries=[a/'notes/rejected-artifacts.json' for a in video.parents if (a/'notes/rejected-artifacts.json').is_file()]
 if d.get('rejectedArtifacts'):registries.append(bound(d['rejectedArtifacts']))
 for registry in registries:
  rejected=json.loads(registry.read_text()).get('artifacts',[])
  if d['video']['sha256'] in {r['sha256'] for r in rejected}:raise ValueError('Rejected movie cannot regain acceptance from technical QA')
 # Decode ONLY the already-persisted sample frames, once, and verify actual provenance.
 ordered=sorted(rows,key=lambda r:r['frame']);decoded={}
 if ordered:
  ff=Path(d.get('ffmpeg',''))
  if not ff.is_absolute() or not ff.is_file():raise ValueError('Explicit existing background ffmpeg path required')
  size=Image.open(bound(ordered[0]['encodedImage'])).size;stride=size[0]*size[1]*3
  vf='select='+'+'.join(f"eq(n\\,{r['frame']})" for r in ordered)
  raw=subprocess.check_output([str(ff),'-v','error','-xerror','-i',str(video),'-vf',vf,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
  if len(raw)!=stride*len(ordered):raise ValueError('Actual encoded sample dimensions/count differ')
  decoded={r['shotId']:raw[i*stride:(i+1)*stride] for i,r in enumerate(ordered)}
 for r in rows:
  if r.get('frame')!=expected[r['shotId']]:raise ValueError('Do not resample a failed shot')
  if Image.open(bound(r['encodedImage'])).convert('RGB').tobytes()!=decoded[r['shotId']]:raise ValueError('Persisted frame is not from the bound encoded movie')
  for prefix in ['original','encoded']:
   im=Image.open(bound(r.get(prefix+'Image')));crop=Image.open(bound(r.get(prefix+'FaceCrop')));box=r.get(prefix+'FaceBox')
   if not isinstance(box,list) or len(box)!=4 or not 0<=box[0]<box[2]<=im.width or not 0<=box[1]<box[3]<=im.height:raise ValueError('Invalid actual face crop')
   actual=im.crop(box).convert('RGBA')
   if actual.size!=crop.size or any(hi for lo,hi in ImageChops.difference(actual,crop.convert('RGBA')).getextrema()):raise ValueError('Face detail is not an exact crop of the bound original/persisted frame')
  if r.get('reviewType')!='original-and-encoded-face' or not r.get('reviewer'):raise ValueError('Actual face-detail review required')
  for key in ['scale','angle','offset']:
   a=r.get('observations',{}).get(key,{})
   if a.get('status')!='passed' or not a.get('findings'):raise ValueError('Missing actual visual finding: '+key)
 return {'passed':True,'reviewedShots':len(rows),'scope':'Evidence and claim boundary only; reviewer remains responsible for actual scale/angle/offset judgement. No added frames or eighteen-state QA.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',required=True);a=p.parse_args();print(json.dumps(require_review(a.input)))
