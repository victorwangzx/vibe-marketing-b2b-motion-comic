"""Run authoritative blink planner against a frozen FLOAT WAV without conversion.
Only adapts read-only WAV metadata access. Audio bytes/hash remain untouched.
"""
import argparse,importlib.util,json
from pathlib import Path
import soundfile as sf
from entry_blink_override import apply_entry_blinks
class ReadWaveInfo:
 def __init__(self,path,*args,**kwargs):self.info=sf.info(path)
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def getnframes(self):return self.info.frames
 def getframerate(self):return self.info.samplerate
p=argparse.ArgumentParser();p.add_argument('--planner',required=True);p.add_argument('--policy',required=True);p.add_argument('--config',required=True);p.add_argument('--output',required=True);a=p.parse_args()
spec=importlib.util.spec_from_file_location('authoritative_blink_planner',a.planner);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.wave.open=ReadWaveInfo
config=json.loads(Path(a.config).read_text());result=m.plan(config,Path(a.policy));result=apply_entry_blinks(result,config,json.loads(Path(a.policy).read_text()));Path(a.output).parent.mkdir(parents=True,exist_ok=True);Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:result[k] for k in ['role','targetVisibleCount','plannedVisibleCount','status']}))
