"""Read-only original-guide check for the actual registered/rendered matrices.

Standard-library only. Does not judge whether annotations are visually correct.
"""
from pathlib import Path
import hashlib,json,math,struct

def check(registration,consumer=None):
    reg=registration;errors=[];rows=[]
    if not reg.get('originalReferenceGuideRequired'):return {'passed':True,'scope':'legacy unchanged registration; no new guide claimed','checked':[],'errors':[]}
    def require(ok,msg):
        if not ok:errors.append(msg)
    def artifact(record,base=Path('.')):
        path=Path(record['file']);path=path if path.is_absolute() else base/path
        require(hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256'],'Reference file changed: '+str(path));return path
    evidence=reg.get('targetCornerEvidence')
    if reg.get('targetCornerEvidenceRequired'):
        require(bool(evidence),'Independent original lip-corner evidence missing')
    if evidence:
        e=json.loads(artifact(evidence).read_text())
        require(e.get('basis')=='separate-original-pixel-observation' and e.get('derivedFromRegistration') is False,'Lip-corner evidence is not independently observed')
        require(artifact(e['originalImage']).resolve()==Path(reg['scene']).resolve(),'Corner evidence belongs to another scene')
        artifact(e['inspectionCrop'])
        require(bool(e.get('findings')),'Original lip-stroke inspection findings missing')
        if e.get('schemaVersion')==2 or e.get('observationSchema') is not None:
            from target_corner_evidence import require as require_corner_evidence
            try:require_corner_evidence(reg,mandatory=True)
            except (OSError,KeyError,TypeError,ValueError) as ex:errors.append('Explicit corner observation: '+str(ex))
        else:
            uncertainty=float(e['uncertaintyPixels'])
            require(0<uncertainty<=3,'Corner evidence uncertainty was enlarged')
            for observed,target in zip(e['observedCorners'],reg['targetMouthCorners']):
                require(math.dist(observed,target)<=uncertainty,'Target mouth anchor differs from independent original endpoint')
    guide=reg['originalReferenceGuide'];file=artifact(guide);g=json.loads(file.read_text())
    original=artifact(g['originalImage'],file.parent)
    require(g['basis']=='original-unmodified-image','Guide is not based on original image')
    require(original.resolve()==Path(reg['scene']).resolve(),'Guide belongs to another original scene')
    require(g['originalImage']['sha256']==reg['sourceSceneSha256'],'Original scene identity differs')
    raw=original.read_bytes();require(list(struct.unpack('>II',raw[16:24]))==g['originalImage']['size'],'Original canvas differs')
    actual=consumer if consumer is not None else reg['consumerContract']
    if reg.get('matchingStrategyRequired'):
        require(actual.get('matchingStrategyRequired') is True,'Consumer dropped required matching strategy')
        from matching_strategy import require as require_matching_strategy
        try:require_matching_strategy(reg,g)
        except (OSError,KeyError,TypeError,ValueError) as ex:errors.append(str(ex))
    if reg.get('eyeCoordinateConvention') is not None:
        from eye_coordinate_convention import require as require_coordinate_convention
        try:require_coordinate_convention(reg,actual_matrix=actual.get('eyes',{}).get('matrix3x3'),consumed=actual)
        except (OSError,KeyError,TypeError,ValueError) as ex:errors.append('Eye coordinate convention: '+str(ex))
    elif actual.get('eyes',{}).get('coordinateConvention') is not None:errors.append('Consumer coordinate convention lacks registration opt-in')
    if reg.get('targetCornerEvidenceRequired'):
        require(actual.get('targetCornerEvidenceRequired') is True,'Consumer dropped required original endpoint evidence')
        actual_evidence=actual.get('targetCornerEvidence',{})
        require(all(actual_evidence.get(k)==reg['targetCornerEvidence'][k] for k in ('file','sha256')),'Consumer endpoint evidence binding differs')
    for key,c in g['components'].items():
        source_file=Path(c['sourceGuide']);source_file=source_file if source_file.is_absolute() else file.parent/source_file
        require(hashlib.sha256(source_file.read_bytes()).hexdigest()==c['sourceGuideSha256'],'Source guide changed: '+key)
        source=json.loads(source_file.read_text());artifact(source['referenceImage'],source_file.parent)
        adjustment=c.get('approvedMouthTranslation') if key=='mouth' else None
        delta=adjustment['scenePixels'] if adjustment else [0,0]
        if adjustment:
            require(reg.get('approvedMouthTranslation')==adjustment,'Approved translation differs from original guide')
            require(bool(adjustment.get('evidence')) and all(abs(adjustment['outputPixels'][i]-delta[i]*adjustment['outputScale'])<1e-9 for i in (0,1)),'Mouth translation evidence/units invalid')
        M=actual[key]['matrix3x3'];scale=math.hypot(M[0][0],M[1][0])
        require(math.isfinite(scale) and scale>0,'Invalid scale: '+key)
        orientation=actual[key].get('orientation') if key=='mouth' else None
        if key=='mouth' and reg.get('consumerContract',{}).get('mouth',{}).get('orientation'):
            require(orientation==reg['consumerContract']['mouth']['orientation'],'Consumer dropped or changed registered mouth orientation decision')
        if orientation:
            from mouth_orientation import verify as verify_orientation
            try:verify_orientation(orientation,reg,actual[key]['geometry'])
            except (OSError,KeyError,ValueError,TypeError) as ex:require(False,'Mouth orientation binding: '+str(ex))
        mirrored=bool(orientation and orientation.get('horizontalMirror'))
        require((abs(M[0][0]+M[1][1])<1e-9 and abs(M[0][1]-M[1][0])<1e-9) if mirrored else (abs(M[0][0]-M[1][1])<1e-9 and abs(M[0][1]+M[1][0])<1e-9),'Nonuniform scale/shear or unbound mirror: '+key)
        tolerance=c['targetUncertaintyPixels']+source['uncertaintyPixels']*scale
        outer_policy=c.get('placementPolicy')=='user-two-outer-corners'
        mouth_policy=key=='mouth' and c.get('placementPolicy')=='user-rest-mouth-corners'
        if mouth_policy:require(c['fitLabels']==['L','R'] and bool(c.get('userInstruction')),'Original user REST mouth-corner policy missing: '+key)
        if c.get('approvedSharedCompactness') is not None:
            require(actual[key].get('sharedCompactness')==c['approvedSharedCompactness'] and reg.get('eyeSharedCompactness')==c['approvedSharedCompactness'],'Approved pair compactness missing/changed')
        if outer_policy:
            require(c['fitLabels']==['leftOuter','rightOuter'] and bool(c.get('userInstruction')),'Original user outer-corner policy missing: '+key)
            if key!='eyes' or reg.get('eyeCoordinateConvention') is None:
                require(reg['targetEyeReferences']==[c['originalLandmarks'][k] for k in ['leftOuter','rightOuter']],'Consumer outer eye corners differ from original guide')
                require(reg['sourceEyeReferences']==[source['landmarks'][k] for k in ['leftOuter','rightOuter']],'Consumer source outer eye corners differ from source guide')
        elif not mouth_policy:require(bool(c['checkLabels']),'Independent control points missing: '+key)
        require(not (set(c['fitLabels'])&set(c['checkLabels'])),'Fit and independent points overlap: '+key)
        for label in c['fitLabels']+c['checkLabels']:
            from eye_coordinate_convention import point_enclosure
            point_tolerance=point_enclosure(c,label,'targetUncertaintyPixels')+point_enclosure(source,label,'uncertaintyPixels')*scale
            source_label=({'L':'R','R':'L'}.get(label,label) if mirrored else label)
            x,y=source['landmarks'][source_label];target=[c['originalLandmarks'][label][i]+delta[i] for i in (0,1)]
            predicted=[M[0][0]*x+M[0][1]*y+M[0][2],M[1][0]*x+M[1][1]*y+M[1][2]]
            error=math.dist(predicted,target);passed=error<=point_tolerance
            require(passed,key+'/'+label+': exceeds original-reference uncertainty')
            rows.append({'component':key,'label':label,'errorPixels':error,'allowedErrorPixels':point_tolerance,'passed':passed})
    required=g['protectedOriginalPolygons']
    require(all(poly in reg.get('fixedOriginalPolygons',[]) for poly in required),'Complete original foreground boundary missing')
    if 'mouth' in g['components']:
        expected=[g['components']['mouth']['originalLandmarks'][k] for k in ['L','R']]
        adjustment=g['components']['mouth'].get('approvedMouthTranslation')
        if adjustment:
            require(reg.get('observedOriginalMouthCorners')==expected,'Raw original mouth observations missing/changed')
            expected=[[p[i]+adjustment['scenePixels'][i] for i in (0,1)] for p in expected]
        else:require(not reg.get('approvedMouthTranslation'),'Translation lacks original-guide binding')
        require(reg['targetMouthCorners']==expected,'Mouth target differs from original guide plus approved common translation')
    return {'passed':not errors,'checked':rows,'errors':errors,'guideSha256':guide['sha256'],
      'scope':'Actual consumer matrix versus original/source guides only; not visual/occlusion/audio/C1 acceptance.'}
