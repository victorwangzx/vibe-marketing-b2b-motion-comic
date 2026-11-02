"""Reconstruct recorded Kokoro silence edits and map native phonemes exactly.
Only maps existing samples; never synthesizes, approves or changes audio.
"""
from pathlib import Path
import argparse,json,hashlib,math,sys,os
import numpy as np
import soundfile as sf
sys.path.insert(0,str(Path(__file__).parent))
from viseme_hysteresis import VisemeHysteresis
sys.path.insert(0,str(Path(__file__).parents[1]/'video-generation'))
from kokoro_native_clock import validate_clock

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def shape(p,last):
 if p in '。,.!?;:，？；：':return 'REST'
 if p in ' ↘↗↓→ʰˈˌː':return last
 if p in 'pbm':return 'MBP'
 if p in 'uoʊɔ':return 'U' if p in 'uʊ' else 'O'
 if p in 'ɥyw':return 'U'
 if p in 'ijɪɕʑʂʃsʦʨꭧfv':return 'EE'
 if p in 'ŋnɲlɹr':return last if last not in ('REST','MBP') else 'AH'
 return 'AH'
def mapping(turn,review):
 raw,sr=sf.read(turn['rawFile'],dtype='float32');start,tail=turn['edgeTrimSamples'];end=len(raw)-tail
 edits=sorted((e for e in review['silenceEdits'] if e['turnId']==turn['id']),key=lambda e:e['rawStartSample']);chunks=[];parts=[];src=start;dst=0
 for e in edits:
  a,z=e['rawStartSample'],e['rawEndSample'];assert src<=a<=z<=end
  parts.append(raw[src:a]);chunks.append({'rawStart':src,'rawEnd':a,'outputStart':dst,'outputEnd':dst+a-src,'silence':False});dst+=a-src
  count=round(z-a+(e['afterMs']-e['beforeMs'])*sr/1000);assert count>=0
  parts.append(np.zeros(count,dtype='float32'));chunks.append({'rawStart':a,'rawEnd':z,'outputStart':dst,'outputEnd':dst+count,'silence':True});dst+=count;src=z
 parts.append(raw[src:end]);chunks.append({'rawStart':src,'rawEnd':end,'outputStart':dst,'outputEnd':dst+end-src,'silence':False})
 rebuilt=np.concatenate(parts);actual,rate=sf.read(turn['file'],dtype='float32');assert rate==sr and np.array_equal(rebuilt,actual),(turn['id'],len(rebuilt),len(actual))
 return chunks,actual,sr

def map_sample(raw_sample,chunks):
 for c in chunks:
  if c['rawStart']<=raw_sample<=c['rawEnd']:
   return c['outputStart'] if c['silence'] else c['outputStart']+raw_sample-c['rawStart']
 return chunks[0]['outputStart'] if raw_sample<chunks[0]['rawStart'] else chunks[-1]['outputEnd']

def build(review_path,out,fps=30):
 r=json.loads(Path(review_path).read_text());master=Path(r.get('masterFile',r['candidateMaster']));audio,sr=sf.read(master,dtype='float32');assert sha(master)==r['masterSha256'];events=[];turns=[]
 for t in r['turns']:
  chunks,actual,rate=mapping(t,r);assert rate==sr;origin=round(t['startSec']*sr);assert np.array_equal(audio[origin:origin+len(actual)],actual)
  meta=json.loads(Path(t['rawFile']).with_suffix('.json').read_text())
  vocab=json.loads((Path(os.environ.get('KOKORO_LOCAL_MODEL_DIR',str(Path(__file__).parents[1]/'video-generation/models/kokoro-82m-current')))/'config.json').read_text())['vocab']
  phones=[p for p in meta['phonemes'] if p in vocab]
  assert len(phones)==len(meta['durations'])-2
  source_samples=sf.info(t['rawFile']).frames
  validate_clock(meta,source_samples,rate)
  cursor=meta['durations'][0]/40;last='REST'
  for phone,duration in zip(phones,meta['durations'][1:-1]):
   state=shape(phone,last);last=state;a=round(cursor*sr);z=round((cursor+duration/40)*sr)
   for c in chunks:
    if c['silence']:continue
    lo,hi=max(a,c['rawStart']),min(z,c['rawEnd'])
    if hi>lo:events.append({'turn':t['id'],'phoneme':phone,'shape':state,'startSample':origin+c['outputStart']+lo-c['rawStart'],'endSample':origin+c['outputStart']+hi-c['rawStart']})
   cursor+=duration/40
  for c in chunks:
   if c['silence']:events.append({'turn':t['id'],'phoneme':'pause','shape':'REST','startSample':origin+c['outputStart'],'endSample':origin+c['outputEnd']})
  turns.append({'id':t['id'],'role':t['role'],'globalStartSample':origin,'globalEndSample':origin+len(actual),'chunks':chunks,'sampleMappingMaxError':0})
 events.sort(key=lambda x:(x['startSample'],x['endSample']));count=math.ceil(len(audio)/sr*fps)
 # Native states at sample resolution, then deterministic Gaussian vote.
 dense=np.zeros(len(audio),dtype=np.uint8);names=['REST','MBP','AH','EE','O','U']
 for e in events:dense[e['startSample']:e['endSample']]=names.index(e['shape'])
 frames=[];hold=VisemeHysteresis(min_open_frames=3)
 for f in range(count):
  center=min(len(audio)-1,round((f+.5)*sr/fps));core=int(dense[center])
  if core<2:state=names[core]
  else:
   weights=np.zeros(6)
   for off in np.linspace(-.065,.065,21):
    at=round(center+off*sr);which=int(dense[at]) if 0<=at<len(dense) else 0;weights[which]+=math.exp(-.5*(off/.031)**2)
   state=names[int(weights.argmax())]
  frames.append(hold.select(state))
 data={'schemaVersion':1,'status':'native-audio-derived;scene-C1-required','master':str(master),'masterSha256':sha(master),'sampleRate':sr,'samples':len(audio),'fps':fps,'durationSec':len(audio)/sr,'frameCount':count,'frames':frames,'phonemeEvents':events,'turns':turns,'mappingEvidence':'sample-for-sample equality of each recorded edit reconstruction and frozen master segment','coarticulation':{'halfWindowMs':65,'sigmaMs':31},'minOpenFrames':3}
 Path(out).parent.mkdir(parents=True,exist_ok=True);Path(out).write_text(json.dumps(data,ensure_ascii=False,indent=2));print(json.dumps({'frames':count,'events':len(events),'durationSec':data['durationSec'],'sampleMappingMaxError':0}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--review',required=True);p.add_argument('--output',required=True);p.add_argument('--fps',type=int,default=30);a=p.parse_args();build(a.review,a.output,a.fps)
