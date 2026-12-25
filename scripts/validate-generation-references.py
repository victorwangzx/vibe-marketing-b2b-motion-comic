"""Resolve the installed authoritative two-master reference checker."""
from pathlib import Path
import argparse,json,sys
p=argparse.ArgumentParser();p.add_argument('--request',required=True,type=Path);a=p.parse_args();skill=Path(__file__).resolve().parents[1]
candidates=[skill/'runtime/scene-layout']
for parent in a.request.resolve().parents:candidates.append(parent/'tools/scene-layout')
folder=next((p for p in candidates if (p/'hero_environment_references.py').is_file()),None)
if folder is None:raise SystemExit('Hero/environment reference checker missing')
sys.path.insert(0,str(folder));from hero_environment_references import inspect
try:result=inspect(json.loads(a.request.read_text()),a.request)
except (ValueError,KeyError,TypeError,OSError) as e:result={'passed':False,'errors':[str(e)]}
print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if result['passed'] else 1)
