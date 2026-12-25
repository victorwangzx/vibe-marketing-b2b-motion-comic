"""Check target lip anchors against separately observed immutable source pixels.
This is an input evidence gate, never naturalness or performance approval.
"""
from pathlib import Path
import hashlib,json,math
import numpy as np
from PIL import Image,ImageOps

REGION_SCHEMA='native-regions-with-coordinate-agreement-v1'
def explicit_observation(e,scene):
    """Keep physical enclosure separate from locked-coordinate agreement."""
    if e.get('schemaVersion')!=2 or e.get('observationSchema')!=REGION_SCHEMA:
        raise ValueError('Explicit native-region observation schema required')
    tolerance=e.get('agreementTolerancePixels')
    if not isinstance(tolerance,(int,float)) or not math.isfinite(tolerance) or not 0<=tolerance<=3:
        raise ValueError('Coordinate agreement tolerance must remain between 0 and 3 pixels')
    if e.get('observedCornersCoordinateFrame')!='originalImage-pixel-centers':raise ValueError('Observed corner coordinate frame missing')
    def artifact(row):
        p=Path(row['file'])
        if not p.is_file() or sha(p)!=row.get('sha256'):raise ValueError('Physical observation evidence changed/missing')
        return p
    native=artifact(e['nativeAncestor']);raw=Image.open(native).convert('RGB');actual=Image.open(scene).convert('RGB')
    if list(raw.size)!=e['nativeAncestor'].get('size') or list(actual.size)!=e['originalImage'].get('size'):raise ValueError('Physical observation canvas differs')
    evidence=json.loads(artifact(e['observationEvidence']).read_text());paths=e.get('observationEvidencePaths',{})
    if set(paths)!={'nativeImage','nativeCanvas','nativeCorners','nativeRegions'}:raise ValueError('Independent observation coordinate derivation paths missing')
    def lookup(keys):
        v=evidence
        if not isinstance(keys,list) or not keys:raise ValueError('Invalid independent observation path')
        for key in keys:v=v[key]
        return v
    image=lookup(paths['nativeImage'])
    if Path(image['file']).resolve()!=native.resolve() or image.get('sha256')!=sha(native) or lookup(paths['nativeCanvas'])!=list(raw.size):raise ValueError('Independent evidence native frame differs')
    points=e.get('nativeObservedCorners');regions=e.get('nativeObservedCornerRegions')
    if not isinstance(points,list) or len(points)!=2 or not isinstance(regions,list) or len(regions)!=2:raise ValueError('Both native observed endpoints/regions required')
    if len(paths['nativeCorners'])!=2 or len(paths['nativeRegions'])!=2 or [lookup(k) for k in paths['nativeCorners']]!=points or [lookup(k) for k in paths['nativeRegions']]!=regions:raise ValueError('Native observed points/regions differ from independent evidence')
    n=e.get('normalization',{});method=n.get('method');w,h=raw.size;W,H=actual.size
    if method=='Pillow ImageOps.fit LANCZOS':
        ratio=W/H
        if w/h>ratio:crop=[(w-h*ratio)/2,0,(w+h*ratio)/2,h]
        else:crop=[0,(h-w/ratio)/2,w,(h+w/ratio)/2]
        scale=W/(crop[2]-crop[0]);expected=ImageOps.fit(raw,(W,H),method=Image.Resampling.LANCZOS,centering=(.5,.5))
    elif method=='identity-native-pixels' and native.resolve()==Path(scene).resolve():crop=[0,0,w,h];scale=1.;expected=raw
    else:raise ValueError('Unsupported/missing explicit observation coordinate conversion')
    if n.get('pointConvention')!='native/output integer coordinates denote pixel centers' or n.get('coordinateConversionOnly') is not True or not np.allclose(n.get('sourceCropEdges',[]),crop,atol=1e-8,rtol=0) or not math.isclose(float(n.get('scale',0)),scale,abs_tol=1e-10):raise ValueError('Physical observation coordinate mapping differs')
    if not np.array_equal(np.asarray(expected),np.asarray(actual)):raise ValueError('Declared normalized source is not the actual unchanged scene pixels')
    def mapped(p):return [(p[0]+.5-crop[0])*scale-.5,(p[1]+.5-crop[1])*scale-.5]
    radii=[];mapped_regions=[]
    for point,region in zip(points,regions):
        if len(point)!=2 or len(region)!=4 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in point+region):raise ValueError('Invalid physical endpoint region')
        x0,y0,x1,y1=region
        if not 0<=x0<=point[0]<=x1<w or not 0<=y0<=point[1]<=y1<h:raise ValueError('Observed point outside its native evidence region')
        radii.append(max(math.dist(point,[x,y]) for x in [x0,x1] for y in [y0,y1])*scale)
        mapped_regions.append([mapped([x0,y0]),mapped([x1,y1])])
    if len(e.get('observedCorners',[]))!=2 or not np.allclose(e['observedCorners'],[mapped(p) for p in points],atol=1e-8,rtol=0):raise ValueError('Observed consumer coordinates are not independently derived native observations')
    if not np.allclose(e.get('consumerObservedCornerRegions',[]),mapped_regions,atol=1e-8,rtol=0) or not np.allclose(e.get('perCornerRadialEnclosurePixels',[]),radii,atol=1e-8,rtol=0) or not math.isclose(float(e.get('uncertaintyPixels',-1)),max(radii),abs_tol=1e-8):raise ValueError('Physical uncertainty must preserve actual native observation enclosure')
    box=e.get('inspectionCropBoundsConsumer')
    if not isinstance(box,list) or len(box)!=4 or not all(isinstance(v,int) for v in box):raise ValueError('Native unaltered inspection crop bounds required')
    if any(not box[0]<=p[0]<box[2] or not box[1]<=p[1]<box[3] for p in e['observedCorners']):raise ValueError('Inspection crop does not cover observed endpoints')
    crop_image=Image.open(artifact(e['inspectionCrop'])).convert('RGB')
    if not np.array_equal(np.asarray(actual.crop(box)),np.asarray(crop_image)):raise ValueError('Inspection crop is not declared original pixel region')
    return float(tolerance),radii

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(config, mandatory=False):
    binding=config.get('targetCornerEvidence')
    if not binding:
        if mandatory or config.get('targetCornerEvidenceRequired'):
            raise ValueError('Independent original lip-corner evidence missing')
        return None
    f=Path(binding['file'])
    if sha(f)!=binding['sha256']:raise ValueError('Original corner evidence changed')
    e=json.loads(f.read_text());scene=Path(config['scene'])
    if e.get('basis')!='separate-original-pixel-observation' or e.get('derivedFromRegistration') is not False:
        raise ValueError('Corner observations must be independent of registration output')
    if sha(scene)!=e['originalImage']['sha256'] or scene.resolve()!=Path(e['originalImage']['file']).resolve():
        raise ValueError('Corner evidence belongs to another original image')
    crop=Path(e['inspectionCrop']['file'])
    if sha(crop)!=e['inspectionCrop']['sha256']:raise ValueError('Original inspection crop changed')
    if not e.get('findings'):raise ValueError('Missing original endpoint inspection findings')
    a=np.asarray(Image.open(scene).convert('RGB')).mean(2);rows=[]
    physical=None
    if e.get('schemaVersion')==2 or e.get('observationSchema') is not None:tolerance,physical=explicit_observation(e,scene)
    else:
        tolerance=float(e['uncertaintyPixels'])
        if not 0<tolerance<=3:raise ValueError('Uncertainty cannot be enlarged beyond 3 native pixels')
    # Existing original-guide translation is a project placement correction,
    # not a reannotation of the frozen source or observed original corners.
    delta=np.zeros(2)
    if config.get('originalReferenceGuideRequired'):
        gb=config['originalReferenceGuide'];gf=Path(gb['file'])
        if sha(gf)!=gb['sha256']:raise ValueError('Original placement guide changed')
        guide=json.loads(gf.read_text());adjust=guide['components']['mouth'].get('approvedMouthTranslation')
        if adjust:
            proof=adjust.get('evidence')
            if not isinstance(proof,dict) or sha(Path(proof['file']))!=proof['sha256']:raise ValueError('Placement correction evidence missing/changed')
            record=json.loads(Path(proof['file']).read_text())
            if not record.get('userQuote') or record.get('approvalBasis')!='user-delegated-QA-placement-repair':raise ValueError('Explicit user placement repair evidence required')
            delta=np.asarray(adjust['scenePixels'],float)
            if delta.shape!=(2,) or not np.isfinite(delta).all():raise ValueError('Invalid shared placement correction')
    for label,observed,target in zip(['L','R'],e['observedCorners'],config['targetMouthCorners']):
        x,y=map(lambda v:int(round(v)),observed)
        # A necessary ink-support check; it never locates a corner or substitutes
        # darkness extrema/bounding boxes for the separately observed endpoint.
        core=a[y-3:y+4,x-3:x+4];surround=a[y-12:y+13,x-12:x+13]
        contrast=float(np.median(surround)-np.percentile(core,10))
        distance=float(np.linalg.norm(np.asarray(target)-delta-observed))
        passed=contrast>=25 and distance<=tolerance
        rows.append(dict(label=label,observed=observed,target=target,errorPixels=distance,agreementTolerancePixels=tolerance,physicalRadialEnclosurePixels=physical[len(rows)] if physical is not None else None,localInkContrast=contrast,passed=passed))
    result=dict(passed=all(r['passed'] for r in rows),evidenceSha256=sha(f),corners=rows,scope='Independent original input evidence and ink support only; all-state native visual and actual audio/video QA still required')
    if not result['passed']:raise ValueError('Original lip-corner evidence mismatch: '+json.dumps(result))
    return result
