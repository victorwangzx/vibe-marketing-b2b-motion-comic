"""Single source of current render/checker assets and explicit existing Python runtimes."""
from pathlib import Path
import json,hashlib,subprocess,re

def require_inputs(file):
 f=Path(file).resolve();d=json.loads(f.read_text());base=f.parent;assets={}
 for name,b in d.get('assets',{}).items():
  p=(base/b['file']).resolve()
  if hashlib.sha256(p.read_bytes()).hexdigest()!=b['sha256']:raise ValueError('Current production asset changed: '+name)
  assets[name]=p
 required={'filmPayload','renderEntry'}|({'captionManifest','captionTimeline'} if d.get('hasCaptions',True) else set())
 if not required<=assets.keys():raise ValueError('Current render/check inputs required')
 entry=assets['renderEntry'];imports=re.findall(r"from\s+['\"]([^'\"]+\.json)['\"]",entry.read_text());resolved=[(entry.parent/i).resolve() for i in imports];
 if assets['filmPayload'] not in resolved:raise ValueError('Actual renderer does not import current film payload')
 payload=json.loads(assets['filmPayload'].read_text());root=(base/d['projectRoot']).resolve()
 if not d.get('hasCaptions',True) and payload.get('captions'):raise ValueError('Declared no captions but payload still consumes captions')
 manifest=json.loads(assets['captionManifest'].read_text()) if d.get('hasCaptions',True) else {'cues':[]}
 timeline=json.loads(assets['captionTimeline'].read_text()) if d.get('hasCaptions',True) else {'captions':[]}
 from caption_manuscript_guard import require_manuscript
 if d.get('hasCaptions',True):require_manuscript(timeline)
 if len(manifest['cues'])!=len(timeline['captions']) or len(payload['captions'])!=len(manifest['cues']):raise ValueError('Current cue count differs')
 for i,(cue,t) in enumerate(zip(manifest['cues'],timeline['captions'])):
  for key in ['text','turnId','startFrame','endFrame']:
   if cue[key]!=t[key]:raise ValueError('Current display timeline and raster manifest differ')
  for key,out in [('inkFile','ink'),('panelFile','panel')]:
   producer=(assets['captionManifest'].parent/cue[key]).resolve();consumer=(root/payload['captions'][str(i)][out]).resolve()
   if producer!=consumer or not producer.is_file():raise ValueError('Render/checker use different caption roots: '+str(i))
 for name,r in d.get('runtimes',{}).items():
  exe=Path(r['python'])
  if not exe.is_absolute() or not exe.is_file():raise ValueError('Explicit existing Python path required: '+name)
  modules=r.get('modules',[])
  if any(not isinstance(m,str) or not m.replace('_','').isalnum() for m in modules):raise ValueError('Invalid import probe')
  result=subprocess.run([str(exe),'-c',';'.join('import '+m for m in modules) or 'pass'],capture_output=True,text=True)
  if result.returncode:raise ValueError('Existing runtime lacks required module: '+name+' '+result.stderr[-300:])
 if not d.get('runtimes'):raise ValueError('Declare actual image/audio checker runtimes, not guessed defaults')
 return {'passed':True,'assets':{k:str(v) for k,v in assets.items()},'scope':'Asset path/hash/runtime readiness only; no editorial, audio listening or naturalness verdict'}
