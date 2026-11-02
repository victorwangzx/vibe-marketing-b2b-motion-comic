"""Actual decoded-frame global flash diagnostic, not local mouth/identity QA."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--ffmpeg',required=True)
    parser.add_argument('--video',required=True,type=Path)
    parser.add_argument('--frames',required=True,type=int)
    parser.add_argument('--cuts',default='')
    parser.add_argument('--threshold',type=float,required=True)
    parser.add_argument('--return-threshold',type=float,required=True)
    parser.add_argument('--report',required=True,type=Path)
    a=parser.parse_args()
    cuts={int(n) for n in a.cuts.split(',') if n}
    result=subprocess.run([a.ffmpeg,'-v','error','-xerror','-i',str(a.video),'-vf','scale=240:426','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],capture_output=True,check=True)
    pixels=np.frombuffer(result.stdout,dtype=np.uint8)
    if pixels.size%(240*426*3):raise ValueError('Incomplete raw frame')
    frames=pixels.reshape((-1,426,240,3))
    if len(frames)!=a.frames:raise ValueError('Unexpected decoded frame count')
    diffs=[float(np.abs(frames[i].astype(np.int16)-frames[i-1].astype(np.int16)).mean()) for i in range(1,len(frames))]
    events=[]
    for i in range(1,len(frames)-1):
        if i in cuts or i+1 in cuts:continue
        if min(diffs[i-1],diffs[i])>=a.threshold:
            returned=float(np.abs(frames[i-1].astype(np.int16)-frames[i+1].astype(np.int16)).mean())
            if returned<=a.return_threshold:events.append({'frame':i,'before':diffs[i-1],'after':diffs[i],'neighborDifference':returned})
    report={'passed':not events,'video':str(a.video),'sha256':hashlib.sha256(a.video.read_bytes()).hexdigest(),'decodedFrames':len(frames),'analysisSize':[240,426],'allowedSceneCuts':sorted(cuts),'globalMeanRgbThreshold':a.threshold,'neighborReturnThreshold':a.return_threshold,'events':events,'maximumNonCutDifference':max(d for i,d in enumerate(diffs,1) if i not in cuts),'scope':'Project-configured diagnostic for isolated whole-frame flashes only. Does not certify local viseme continuity, natural camera cuts, occlusion, speech or normal-speed review.'}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))
    if events:raise SystemExit(1)
if __name__=='__main__':main()
