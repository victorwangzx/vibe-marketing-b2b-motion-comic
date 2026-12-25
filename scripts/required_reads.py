"""Return only unread/changed current-phase or explicitly triggered rules."""
from pathlib import Path
import hashlib,json,argparse

def required(state,root,triggered=()):
 root=Path(root);known={r['path']:r for r in state.get('detailedRules',[])};paths=['rules/phase-router.md','rules/capsules/'+state['activePhase']+'.md',*triggered];rows=[]
 for rel in dict.fromkeys(paths):
  p=(root/rel).resolve();assert p.is_relative_to(root.resolve()),'Rule outside skill';sha=hashlib.sha256(p.read_bytes()).hexdigest()
  if known.get(rel,{}).get('sha256')!=sha or not known.get(rel,{}).get('readAt'):rows.append({'path':rel,'sha256':sha,'reason':'unread-or-changed'})
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--state',required=True);p.add_argument('--trigger',action='append',default=[]);a=p.parse_args();print(json.dumps(required(json.load(open(a.state)),Path(__file__).resolve().parents[1],a.trigger),ensure_ascii=False,indent=2))
