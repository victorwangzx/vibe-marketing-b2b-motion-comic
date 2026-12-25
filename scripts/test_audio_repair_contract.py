"""Numerical fixtures only; no actual speech/naturalness claims."""
from pathlib import Path
import json,hashlib,copy,tempfile,sys
import numpy as np,soundfile as sf
from verify_pcm_pause_edit import verify
from audio_operation_guard import require_synthesis_operation
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=root,prefix='numeric-fixture-') as temp:
 d=Path(temp);sr=24000;prefix=np.sin(np.arange(2400)*.1).astype('float32')*.1;suffix=np.sin(np.arange(2400)*.2).astype('float32')*.1
 x=np.r_[prefix,np.zeros(1200,dtype='float32'),suffix];y=np.r_[prefix,np.zeros(3840,dtype='float32'),suffix];src=d/'source.wav';out=d/'output.wav';sf.write(src,x,sr,subtype='FLOAT');sf.write(out,y,sr,subtype='FLOAT')
 c={'mode':'silence-only','synthesisRequestCount':0,'source':str(src),'output':str(out),'sourceSha256':sha(src),'outputSha256':sha(out),'edits':[{'type':'connect','targetMs':160,'minMs':140,'maxMs':180,'sourceStartSample':2400,'sourceEndSample':3600,'outputStartSample':2400,'outputEndSample':6240,'verifiedOutputPauseSamples':[2400,6240],'boundaryEvidence':{'status':'verified-nonspeech','reviewer':'synthetic-fixture','method':'constructed signal with independently known zero interval; no real speech','sourceSha256':sha(src)}}]}
 result=verify(c);assert result['boundaries'][0]['actualMs']==160;checks=['160ms numeric edit accepted with all speech samples exact']
 def reject(label,contract):
  try:verify(contract)
  except ValueError:checks.append(label);return
  raise AssertionError(label+' was not blocked')
 bad=copy.deepcopy(c);bad['synthesisRequestCount']=1;reject('regeneration in silence-only mode blocked',bad)
 bad=copy.deepcopy(c);bad['edits'][0]['boundaryEvidence']['method']='native-token-only';reject('token-only boundary blocked',bad)
 bad=copy.deepcopy(c);bad['edits'][0]['boundaryEvidence']={};reject('missing boundary review blocked',bad)
 bad=copy.deepcopy(c);bad['edits'][0]['verifiedOutputPauseSamples']=[2400,4800];bad['edits'][0]['outputEndSample']=4800;reject('100ms comma pause blocked',bad)
 altered=y.copy();altered[100]+=.001;sf.write(out,altered,sr,subtype='FLOAT');bad=copy.deepcopy(c);bad['outputSha256']=sha(out);reject('changed earlier speech sample blocked',bad)
 try:require_synthesis_operation({'audioOperation':{'mode':'silence-only'}})
 except ValueError:checks.append('synthesis entry rejects silence-only operation')
 else:raise AssertionError('silence-only generation allowed')
 try:require_synthesis_operation({'audioOperation':{'mode':'reread-complete-turn','baselines':[]}})
 except ValueError:checks.append('whole-turn reread without original reference provenance blocked')
 else:raise AssertionError('unbound reread allowed')
 print(json.dumps({'scope':'numeric fixtures and routing only; not a speech listening test','passed':True,'checks':checks},ensure_ascii=False,indent=2))
