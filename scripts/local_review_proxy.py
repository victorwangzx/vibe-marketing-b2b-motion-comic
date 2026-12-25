"""Create a local, silent, same-clock visual proxy. Never uploads or listens."""
from pathlib import Path
import argparse,json,subprocess,hashlib

def create(source,output,ffmpeg,ffprobe):
 source=Path(source).resolve();output=Path(output).resolve();assert source!=output,'Do not overwrite master';assert not output.exists(),'Do not overwrite an existing proxy';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();before=sha(source)
 def probe(p):return json.loads(subprocess.check_output([ffprobe,'-v','error','-count_frames','-show_streams','-of','json',str(p)]))
 original=probe(source);v=next(s for s in original['streams'] if s['codec_type']=='video');width=min(540,int(v['width']));width-=width%2;cmd=[ffmpeg,'-v','error','-n','-i',str(source),'-vf',f'scale={width}:-2','-an','-c:v','libx264','-crf','28','-preset','veryfast',str(output)];subprocess.run(cmd,check=True);actual=probe(output);z=next(s for s in actual['streams'] if s['codec_type']=='video');assert v['r_frame_rate']==z['r_frame_rate'] and v['nb_read_frames']==z['nb_read_frames'];assert not any(s['codec_type']=='audio' for s in actual['streams']);assert sha(source)==before
 record={'source':{'file':str(source),'sha256':before},'proxy':{'file':str(output),'sha256':sha(output)},'frames':int(z['nb_read_frames']),'fps':z['r_frame_rate'],'audioRemoved':True,'networkUsed':False,'command':cmd,'limits':'Local low-resolution visual assistance only; no hearing or original-resolution feature/text acceptance.'};output.with_suffix('.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');return record
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True);p.add_argument('--ffmpeg',required=True);p.add_argument('--ffprobe',required=True);a=p.parse_args();create(a.source,a.output,a.ffmpeg,a.ffprobe)
