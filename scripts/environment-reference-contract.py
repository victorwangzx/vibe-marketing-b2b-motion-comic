"""Motion-comic isometric-first and body/device footprint gate; no image QA."""
from pathlib import Path
import hashlib,json,math

def require_environment_sequence(req,request_file):
    base=Path(request_file).resolve().parent
    def bound(row):
        if not isinstance(row,dict) or not row.get('file') or not row.get('sha256'):raise ValueError('Missing isometric sequence file/SHA binding')
        p=(base/row['file']).resolve()
        if hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']:raise ValueError('Stale isometric sequence binding')
        return p
    manifest_file=bound(req.get('spatialMasters'));m=json.loads(manifest_file.read_text());mb=manifest_file.parent
    mode=m.get('environmentReferenceMode')
    if mode=='top-down-hero-v1':
        authfile=(mb/m.get('layoutSelectionAuthority',{}).get('file','')).resolve()
        binding=m.get('layoutSelectionAuthority',{})
        if not authfile.is_file() or hashlib.sha256(authfile.read_bytes()).hexdigest()!=binding.get('sha256'):raise ValueError('Explicit user-selected top-down authority file/SHA required')
        auth=json.loads(authfile.read_text())
        if auth.get('selectedLayout')!='top-down' or not auth.get('userInstruction') or not auth.get('scope'):raise ValueError('Top-down route needs actual user instruction and scope')
        if m.get('layoutMaster',{}).get('kind')!='top-down':raise ValueError('User-selected top-down mode must use top-down master')
    elif mode=='isometric-room-hero-v1':
        if m.get('layoutMaster',{}).get('kind')!='isometric-cutaway':raise ValueError('Default isometric mode needs isometric-cutaway master')
    else:raise ValueError('Declare supported environment reference mode; top-down requires explicit user authority')
    core=m.get('coreMaster',{})
    if core.get('kind')!='normal-perspective' or not core.get('shotId'):raise ValueError('Normal-perspective hero must bind its actual first shot ID')
    # Bind clearance file relative to manifest while retaining exact source.
    def mbound(row):
        return bound({**row,'file':str((mb/row['file']).resolve())})
    cf=mbound(m.get('clearancePlan',{}));plan=json.loads(cf.read_text())
    wf=mbound(m.get('world',{}));world=json.loads(wf.read_text());roles=set(world['actors'])
    if not plan.get('basis') or not plan.get('states'):raise ValueError('Declare body/device footprint states and design basis')
    def rect(obj):
        r=obj.get('bounds')
        if not isinstance(r,list) or len(r)!=4 or any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in r) or r[2]<=r[0] or r[3]<=r[1]:raise ValueError('Invalid footprint rectangle: '+str(obj.get('id')))
        return r
    for state in plan['states']:
        if {a.get('id') for a in state.get('actors',[])}!=roles:raise ValueError('Footprint state omits an actual actor')
        if 'equipment' not in state:raise ValueError('Explicit equipment footprint list required')
        for a in state['actors']:
            x=rect(a)
            for e in state['equipment']:
                y=rect(e)
                if min(x[2],y[2])>max(x[0],y[0]) and min(x[3],y[3])>max(x[1],y[1]):raise ValueError('Body/device intersection: '+a['id']+'/'+e['id']+' at '+str(state.get('id')))
    if req.get('spatialStage')=='shot':
        cr=json.loads(mbound(core.get('review',{})).read_text())
        separation=cr.get('bodyDeviceSeparation',{})
        if separation.get('status')!='passed' or not separation.get('findings'):raise ValueError('Hero actual-image body/device separation review missing')
    return {'mode':m['environmentReferenceMode'],'heroShotId':core['shotId'],'clearanceStates':len(plan['states']),'scope':'Footprint data and evidence bindings only; actual image and motion QA required'}
