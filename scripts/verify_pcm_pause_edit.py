"""Read-only QA for reviewed silence edits. Does not discover speech boundaries or listen."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import soundfile as sf

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify(c):
    from audio_operation_guard import require_repair_route
    require_repair_route(c)
    if c.get('mode')!='silence-only' or c.get('synthesisRequestCount')!=0:
        raise ValueError('Silence-only repair cannot include speech regeneration')
    source,output=Path(c['source']),Path(c['output'])
    if sha(source)!=c['sourceSha256'] or sha(output)!=c['outputSha256']:raise ValueError('Source/output SHA mismatch')
    x,sr=sf.read(source,dtype='float32',always_2d=True);y,yr=sf.read(output,dtype='float32',always_2d=True)
    if sr!=yr or x.shape[1]!=y.shape[1]:raise ValueError('Sample rate/channel change')
    src_cursor=out_cursor=0;rows=[]
    for e in c.get('edits',[]):
        a,b=e['sourceStartSample'],e['sourceEndSample'];u,v=e['outputStartSample'],e['outputEndSample']
        if not (src_cursor<=a<=b<=len(x) and out_cursor<=u<=v<=len(y)):raise ValueError('Invalid/overlapping edit intervals')
        evidence=e.get('boundaryEvidence',{})
        if evidence.get('status')!='verified-nonspeech' or not evidence.get('reviewer') or not evidence.get('method') or evidence.get('sourceSha256')!=c['sourceSha256']:
            raise ValueError('Missing actual nonspeech boundary review')
        if evidence['method'] in ['amplitude-only','native-token-only','asr-only','unreviewed']:raise ValueError('Timing/energy alone is not a speech boundary review')
        if not np.array_equal(x[src_cursor:a],y[out_cursor:u]):raise ValueError('Speech/retained samples changed outside the reviewed edit')
        if np.count_nonzero(y[u:v]):raise ValueError('Replacement is not digital silence')
        pa,pb=e['verifiedOutputPauseSamples']
        if not 0<=pa<=u<=v<=pb<=len(y):raise ValueError('Reviewed pause does not cover the inserted interval')
        if c.get('requireFullPauseDigitalSilence') and np.count_nonzero(y[pa:pb]):
            raise ValueError('Entire reviewed pause must be PCM zero; retained model edge samples are forbidden for this repair')
        actual=(pb-pa)*1000/sr
        if e.get('type')=='connect':target,lo,hi=160,140,180
        else:target,lo,hi=e['targetMs'],e['minMs'],e['maxMs']
        if e['targetMs']!=target or e['minMs']!=lo or e['maxMs']!=hi:raise ValueError('Comma tier was changed')
        if not lo<=actual<=hi:raise ValueError('Actual reviewed pause is outside its required range')
        rows.append({'turnId':e.get('turnId'),'afterChar':e.get('afterChar'),'actualMs':actual,'outputStartSample':pa,'outputEndSample':pb,'retainedPrefixSamplesIdentical':True,'replacementZeroSamples':v-u})
        src_cursor,out_cursor=b,v
    if not rows:raise ValueError('No reviewed edits')
    if not np.array_equal(x[src_cursor:],y[out_cursor:]):raise ValueError('Trailing speech/retained samples changed')
    return {'status':'technical_checks_passed','sourceSha256':c['sourceSha256'],'outputSha256':c['outputSha256'],'sampleRate':sr,'synthesisRequestCount':0,'retainedSamplesUnchanged':True,'boundaries':rows,'normalSpeedListeningPassed':False,'limits':'Checks declared reviewed boundaries, hashes, timing and sample preservation; does not authenticate the review, find phonetic boundaries, or certify naturalness.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--contract',required=True);p.add_argument('--report',required=True);a=p.parse_args()
    try:result=verify(json.loads(Path(a.contract).read_text()))
    except Exception as exc:
        Path(a.report).write_text(json.dumps({'status':'failed','error':str(exc)},ensure_ascii=False,indent=2)+'\n');raise SystemExit(str(exc))
    Path(a.report).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
