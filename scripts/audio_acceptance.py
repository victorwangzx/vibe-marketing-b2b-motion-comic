"""Frozen-master identity and local technical acceptance; hearing is opt-in."""
from pathlib import Path
import json,hashlib,argparse

def bound(rec):
 p=Path(rec['file']);assert hashlib.sha256(p.read_bytes()).hexdigest()==rec['sha256'],'Stale technical evidence';return p

def require(review, master=None):
 assert review.get('status')=='frozen' and review.get('productionUseAllowed',True) is True,'Contradictory/non-production frozen review'
 paths=[review[k] for k in ['masterFile','frozenFile'] if review.get(k)]
 if not paths and master is not None and review.get('contract')!='frozen-audio-v2':paths=[str(master)]
 assert paths and len({str(Path(p).resolve()) for p in paths})==1,'Canonical frozen master path missing/conflicting'
 p=Path(master or paths[0]);assert p.resolve()==Path(paths[0]).resolve(),'Different frozen master'
 digest=hashlib.sha256(p.read_bytes()).hexdigest();assert review['masterSha256']==digest,'Frozen master hash mismatch'
 # Immutable old approvals cannot override a later project rejection.
 for project in p.resolve().parents:
  registry=project/'notes/rejected-artifacts.json'
  if registry.is_file():
   rejected={r['sha256']:r for r in json.loads(registry.read_text()).get('artifacts',[])}
   assert digest not in rejected,'User-rejected audio cannot regain acceptance from old freeze/technical evidence'
   break
 if review.get('contract')=='frozen-audio-v2':
  tech=json.loads(bound(review['localTechnicalReview']).read_text());assert tech.get('passed') is True and tech.get('masterSha256')==digest,'Missing matching local technical result'
  assert not review.get('knownUnresolvedDefects'),'Known audio defects must be repaired'
 if review.get('contract')=='user-reviewed-audio-v3':
  user=json.loads(bound(review['userReview']).read_text())
  assert user.get('reviewer')=='user' and user.get('evidence'),'Only actual user review freezes new voice recordings'
  assert user.get('status') in {'accepted','user-accepted','user-accepted-role-recording','user-accepted-with-reservations'},'User has not accepted this recording'
  source=user.get('audio',user)
  assert Path(source.get('file','')).resolve()==p.resolve() and source.get('sha256')==digest,'User accepted a different exact audio file'
  assert review.get('automatedAudioQA') is False,'New role-program route has no audio QA'
 if review.get('contract')=='user-source-assembly-v3':
  import numpy as np
  import soundfile as sf
  mapping=json.loads(bound(review['assemblyMap']).read_text());audio,sr=sf.read(p,dtype='float32');cursor=0
  for chunk in mapping['chunks']:
   approval=json.loads(bound(review['sourceApprovals'][chunk['role']]).read_text());require(approval,chunk['acceptedSourceFile'])
   source,rate=sf.read(chunk['acceptedSourceFile'],dtype='float32');a,b=chunk['acceptedSourceSamples'];u,v=chunk['outputSamples']
   assert rate==sr and u==cursor and v-u==b-a and np.array_equal(audio[u:v],source[a:b]),'Assembly changed approved voice samples/order'
   cursor=v
  assert cursor==len(audio) and review.get('automatedAudioQA') is False,'Incomplete approved-source assembly'
 if review.get('listeningRequired') is True:
  assert review.get('normalSpeedListeningPassed') is True and review.get('listeningEvidence'),'Explicitly requested listening still incomplete'
 return {'passed':True,'masterFile':str(p.resolve()),'masterSha256':digest,'listeningRequired':review.get('listeningRequired',False),'listeningPerformed':review.get('normalSpeedListeningPassed',False),'scope':'Identity/local acceptance only, never proves hearing or pronunciation.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--master',required=True);p.add_argument('--user-review',required=True);p.add_argument('--output',required=True);a=p.parse_args();m=Path(a.master).resolve();u=Path(a.user_review).resolve();digest=hashlib.sha256(m.read_bytes()).hexdigest();r={'schemaVersion':3,'contract':'user-reviewed-audio-v3','status':'frozen','productionUseAllowed':True,'masterFile':str(m),'masterSha256':digest,'userReview':{'file':str(u),'sha256':hashlib.sha256(u.read_bytes()).hexdigest()},'audioReviewer':'user','automatedAudioQA':False,'listeningRequired':False,'normalSpeedListeningPassed':False,'knownUnresolvedDefects':[]};require(r);Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
