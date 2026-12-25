"""Locate the authoritative local tool or its self-contained release snapshot."""
from pathlib import Path
import argparse,json,sys,runpy

p=argparse.ArgumentParser(add_help=False);p.add_argument('--request',required=True);args,rest=p.parse_known_args()
skill=Path(__file__).resolve().parents[1]
try:
    from environment_reference_contract import require_environment_sequence
except ImportError:
    import importlib.util
    spec=importlib.util.spec_from_file_location('environment_reference_contract',skill/'scripts/environment-reference-contract.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);require_environment_sequence=mod.require_environment_sequence
try:require_environment_sequence(json.loads(Path(args.request).read_text()),args.request)
except (ValueError,KeyError,TypeError,OSError) as exc:
    print(json.dumps({'passed':False,'errors':[str(exc)]}));raise SystemExit(1)
candidates=[skill/'runtime/scene-layout/spatial_master_contract.py']
for parent in Path(args.request).resolve().parents:
    candidates.append(parent/'tools/scene-layout/spatial_master_contract.py')
tool=next((x for x in candidates if x.is_file()),None)
if tool is None:
    raise SystemExit('Spatial-master runtime missing; configure existing workspace tools or use the complete release package. No installation performed.')
sys.argv=[str(tool),'--request',args.request,*rest];runpy.run_path(str(tool),run_name='__main__')
