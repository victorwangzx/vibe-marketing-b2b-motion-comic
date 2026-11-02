"""Entry point with mandatory P0 and segmented-v2 plan gates."""
import argparse,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--plan',required=True);p.add_argument('--root',required=True);a=p.parse_args()
base=Path(__file__).resolve().parent
plan=json.loads(Path(a.plan).read_text())
if not plan.get('pronunciationReviewRequired') or not plan.get('pronunciationReview'):
    raise SystemExit('P0 review is required; set pronunciationReviewRequired and pronunciationReview')
subprocess.run(['node',str(base.parent/'scripts/validate-dialogue-breath.mjs'),'--profile','segmented-v2','--plan',a.plan],check=True)
subprocess.run([sys.executable,str(base/'video-generation/kokoro_breath_master.py'),'--plan',a.plan,'--root',a.root],check=True)
