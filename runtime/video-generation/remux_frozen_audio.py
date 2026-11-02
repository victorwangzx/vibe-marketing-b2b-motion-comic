"""Replace a render's audio from an unchanged frozen WAV; preserve video bytes.
Does not approve listening or infer synchronization. Measure the result separately.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path

FFMPEG=__import__('os').environ.get('FFMPEG','ffmpeg')
def video_hash(file):
    data=subprocess.check_output([FFMPEG,'-v','error','-i',str(file),'-map','0:v:0','-c:v','copy','-bsf:v','h264_mp4toannexb','-f','h264','-'])
    return hashlib.sha256(data).hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('--video',required=True);p.add_argument('--master',required=True);p.add_argument('--output',required=True);p.add_argument('--duration',required=True,type=float);p.add_argument('--report',required=True);a=p.parse_args()
    video,master,output=map(lambda f:Path(f).resolve(),[a.video,a.master,a.output])
    if output in [video,master] or a.duration<=0:raise ValueError('Use distinct output and positive duration')
    master_hash=hashlib.sha256(master.read_bytes()).hexdigest();before=video_hash(video);output.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([FFMPEG,'-v','error','-i',str(video),'-i',str(master),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(a.duration),'-movflags','+faststart','-y',str(output)],check=True)
    after=video_hash(output)
    if before!=after or master_hash!=hashlib.sha256(master.read_bytes()).hexdigest():raise ValueError('Video or master changed')
    report={'videoStreamUnchanged':True,'videoElementarySha256':after,'masterSha256':master_hash,'outputSha256':hashlib.sha256(output.read_bytes()).hexdigest(),'durationRequested':a.duration,'method':'FFmpeg AAC encoding from unchanged frozen master; original video elementary stream copied','synchronizationStatus':'must be measured on actual output'}
    target=Path(a.report);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(str(output))

if __name__=='__main__':main()
