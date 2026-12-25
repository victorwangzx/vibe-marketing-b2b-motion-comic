"""Check shot anatomy-review provenance; never infer correct anatomy from hashes.
No third-party dependencies. New/revised speaking render entrypoints call this
before the numeric facial-library check. Historical films are not re-rendered.
"""
import argparse,hashlib,json,math,struct
from pathlib import Path
from original_reference_guide_gate import check as check_original_reference_guide
from feature_source_lineage import require as require_feature_source_lineage
from mother_view_baseline import resolve as resolve_mother_view_baseline

def validate(contract_file):
 path=Path(contract_file).resolve();base=path.parent;data=json.loads(path.read_text());errors=[];checked=[]
 def require(ok,msg):
  if not ok:errors.append(msg)
 def artifact(rec,label):
  if not isinstance(rec,dict) or not rec.get('file') or not rec.get('sha256'):errors.append(label+': missing file/hash');return None
  f=Path(rec['file']);f=f if f.is_absolute() else base/f
  try:require(hashlib.sha256(f.read_bytes()).hexdigest()==rec['sha256'],label+': stale file/hash');return f
  except OSError:errors.append(label+': missing file');return None
 def point(p):return isinstance(p,list) and len(p)==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in p)
 def equal(a,b):return point(a) and point(b) and math.dist(a,b)<1e-6
 policy=Path(__file__).resolve().parents[1]/'rules/feature-qa-policy.json'
 require_state_images=not policy.exists() or json.loads(policy.read_text())['preproduction']['requirePerShot18StateImages']
 for shot in data.get('shots',[]):
  review_baseline=None
  if 'mouth' not in shot.get('scope',[]):
   if 'eyes' not in shot.get('scope',[]):continue
   label=shot.get('id','unknown');rfile=artifact(shot.get('registration'),label+'/registration');review=shot.get('eyeSourceObservationReview',{})
   require(review.get('status')=='reviewed' and bool(review.get('findings')),label+': original eye observation/cleanup review missing')
   if not rfile:continue
   reg=json.loads(rfile.read_text());require(reg.get('role')==shot.get('role') and reg.get('view')==shot.get('view'),label+': eye registration role/view differs')
   require(reg.get('originalReferenceGuideRequired') is True,label+': eyes-only input needs independent original guide')
   try:
    lineage=require_feature_source_lineage(reg,shot)
    lineage_file=artifact(shot.get('featureSourceLineage'),label+'/featureSourceLineage')
    if lineage_file:
     recorded=json.loads(lineage_file.read_text())
     for field in ['role','view','rawLibrary','resolvedLibrary','selectedProfile','approvedMother','approvedMotherSha256','authorityManifest','authorityManifestSha256','sources']:
      require(recorded.get(field)==lineage.get(field),label+'/featureSourceLineage: stale/different '+field)
    guide_check=check_original_reference_guide(reg,shot)
    for error in guide_check['errors']:errors.append(label+'/original-guide: '+error)
    require(shot['eyes']['matrix3x3']==reg['consumerContract']['eyes']['matrix3x3'],label+': consumed eye matrix differs')
    if reg.get('fixedOriginalMask'):
     artifact(reg['fixedOriginalMask'],label+'/fixedOriginalMask');fixed_file=artifact(review.get('fixedAnatomyReport'),label+'/fixedAnatomyReport')
     if fixed_file:
      fixed=json.loads(fixed_file.read_text());require(fixed.get('passed') is True and fixed.get('registration')==shot['registration'] and fixed.get('mask')==reg['fixedOriginalMask'] and fixed.get('original',{}).get('sha256')==reg['sourceSceneSha256'],label+': full original-pixel protection evidence differs')
     bare=artifact(review.get('bareFace'),label+'/bareFace');require(review.get('bareFace',{}).get('sha256')==reg.get('bareSha256'),label+': reviewed eye plate differs')
   except (OSError,KeyError,ValueError,TypeError) as ex:errors.append(label+'/eye-input: '+str(ex))
   checked.append({'shot':label,'basis':'original-scene-eye-landmarks','scope':['eyes']});continue
  label=shot.get('id','unknown');rfile=artifact(shot.get('registration'),label+'/registration');review=shot.get('anatomyReview',{})
  require(review.get('status')=='reviewed',label+': anatomy review missing/not reviewed')
  if review.get('status')!='reviewed' or not rfile:continue
  reg=json.loads(rfile.read_text());require(reg.get('role')==shot.get('role') and reg.get('view')==shot.get('view'),label+': registration role/view differs')
  if reg.get('originalReferenceGuideRequired') or shot.get('featureSourceLineageRequired'):
   try:
    lineage=require_feature_source_lineage(reg,shot)
    if shot.get('featureSourceLineageRequired'):
     lineage_file=artifact(shot.get('featureSourceLineage'),label+'/featureSourceLineage')
     if lineage_file:
      recorded=json.loads(lineage_file.read_text())
      for field in ['role','view','rawLibrary','resolvedLibrary','selectedProfile','approvedMother','approvedMotherSha256','authorityManifest','authorityManifestSha256','sources']:
       require(recorded.get(field)==lineage.get(field),label+'/featureSourceLineage: stale or different '+field)
     registered=reg.get('consumerContract',{}).get('featureSourceLineage')
     if registered is not None:require(registered==shot.get('featureSourceLineage'),label+'/featureSourceLineage: differs from registered receipt')
   except (OSError,KeyError,ValueError,TypeError) as ex:errors.append(label+'/source-lineage: '+str(ex))
  if reg.get('originalReferenceGuideRequired'):
   try:
    guide_check=check_original_reference_guide(reg,shot)
    for error in guide_check['errors']:errors.append(label+'/original-guide: '+error)
   except (OSError,KeyError,ValueError,TypeError) as ex:errors.append(label+'/original-guide: '+str(ex))
  for i,key in enumerate(['left','right']):require(equal(reg.get('targetMouthCorners',[None,None])[i],shot['mouth']['targetCorners'].get(key)),label+': consumed target differs from reviewed registration')
  if review.get('basis')=='user-accepted-exact-shot':
   require(bool(review.get('userEvidence')),label+': exact-shot approval evidence missing');artifact(review.get('acceptedProof'),label+'/acceptedProof')
   require(review.get('acceptedRegistrationSha256')==shot['registration']['sha256'],label+': prior approval is not for this exact registration')
   checked.append({'shot':label,'basis':review.get('basis'),'limits':'Prior user acceptance of this exact shot only; no other role/view promoted'});continue
  require(review.get('basis')=='original-scene-landmarks',label+': original scene landmarks required; guessed center/eye-axis substitution is not a mouth registration')
  src=artifact(review.get('originalScene'),label+'/originalScene');require(bool(src) and str(src.resolve())==str(Path(reg.get('scene','')).resolve()),label+': annotated source is not unchanged scene')
  require(review.get('originalScene',{}).get('sha256')==reg.get('sourceSceneSha256'),label+': scene hash differs from registration')
  marks=review.get('landmarks',{});required=['mouthLeft','mouthRight','noseBase','chinTip','faceWidthLeft','faceWidthRight']
  for key in required:require(point(marks.get(key)),label+': missing independent landmark '+key)
  require(review.get('mouthAnchorBasis')=='visible-original-lip-corners',label+': mouth anchors must be observed lip corners, not an eye line or guessed center')
  adjustment=reg.get('approvedMouthTranslation');delta=[0,0]
  if adjustment is not None or review.get('userAdjustment') is not None:
   require(isinstance(adjustment,dict) and adjustment==review.get('userAdjustment'),label+': user translation evidence missing/differs from registration')
   if isinstance(adjustment,dict):
    require(bool(adjustment.get('evidence')),label+': user translation needs actual user evidence')
    candidate=adjustment.get('scenePixels');require(point(candidate),label+': user translation must be one finite scene-pixel pair')
    if point(candidate):delta=candidate
    require(isinstance(reg.get('observedOriginalMouthCorners'),list) and all(equal(marks.get(key),reg.get('observedOriginalMouthCorners',[None,None])[i]) for i,key in enumerate(['mouthLeft','mouthRight'])),label+': original observed lip corners must be preserved separately')
    scale=adjustment.get('outputScale');out=adjustment.get('outputPixels');require(isinstance(scale,(int,float)) and scale>0 and point(out),label+': output translation scale/units missing')
    if isinstance(scale,(int,float)) and scale>0 and point(out):require(equal([delta[0]*scale,delta[1]*scale],out),label+': output translation differs from scene delta')
  for i,key in enumerate(['mouthLeft','mouthRight']):
   original=marks.get(key);expected=[original[0]+delta[0],original[1]+delta[1]] if point(original) else None
   require(equal(expected,reg.get('targetMouthCorners',[None,None])[i]),label+': mouth target differs from original lip corner plus documented user translation')
  if src and src.suffix.lower()=='.png':
   raw=src.read_bytes();w,h=struct.unpack('>II',raw[16:24])
   for key in required:
    pt=marks.get(key)
    if point(pt):require(0<=pt[0]<w and 0<=pt[1]<h,label+': landmark outside original scene '+key)
   if all(point(marks.get(k)) for k in required):
    require(math.dist(marks['noseBase'],marks['chinTip'])>0 and math.dist(marks['faceWidthLeft'],marks['faceWidthRight'])>0,label+': degenerate independent landmarks')
  require(isinstance(review.get('uncertaintyPixels'),(int,float)) and review['uncertaintyPixels']>0,label+': annotation uncertainty missing')
  artifact(review.get('annotatedOriginal'),label+'/annotatedOriginal');artifact(review.get('nativeMotherSceneComparison'),label+'/nativeMotherSceneComparison')
  for key in ['mouthToFaceWidth','noseToMouthOverFaceWidth','mouthToChinOverFaceWidth','mouthToChinOverNoseToChin','mouthAngleVsHead']:
   rec=review.get('independentComparison',{}).get(key,{})
   require(all(isinstance(rec.get(k),(int,float)) and math.isfinite(rec[k]) for k in ['scene','mother']),label+': missing measured comparison '+key)
   require(bool(rec.get('assessment')) and rec.get('status')=='reviewed',label+': independent comparison not reviewed '+key)
  artifact(review.get('bareFace'),label+'/bareFace');require(review.get('bareFace',{}).get('sha256')==reg.get('bareSha256'),label+': reviewed bare face is not registered bare face');require(review.get('bareFace',{}).get('originalLipShadowRemoved') is True,label+': original mouth/lower-lip-shadow cleanup not reviewed')
  if require_state_images:
   for state in ['REST','MBP','AH','EE','O','U']:
    rec=review.get('stateReviews',{}).get(state,{});artifact(rec,label+'/'+state);require(rec.get('status')=='reviewed' and bool(rec.get('findings')),label+': missing full-state fit review '+state)

  fixed_file=artifact(review.get('fixedAnatomyReport'),label+'/fixedAnatomyReport')
  if fixed_file:
   fixed=json.loads(fixed_file.read_text());require(fixed.get('passed') is True,label+': fixed-anatomy pixels changed')
   required_outputs=[review.get('bareFace',{})]+(list(review.get('stateReviews',{}).values()) if require_state_images else [])
   for output in required_outputs:
    if not output.get('file'):continue
    output_file=Path(output['file']);output_file=output_file if output_file.is_absolute() else base/output_file
    for region in ['nose','chinTip','faceWidthLeft','faceWidthRight']:
     matches=[x for x in fixed.get('cases',[]) if Path(x.get('result','')).resolve()==output_file.resolve() and x.get('region')==region]
     require(bool(matches),label+': fixed-region result missing '+region)
     for row in matches:
      require(row.get('pixelsUnchanged') is True and row.get('sourceSha256')==review.get('originalScene',{}).get('sha256') and row.get('resultSha256')==output.get('sha256'),label+': fixed-region binding mismatch '+region)
  # Recompute the declared measurements; metadata cannot merely repeat a passing label.
  try:
   eyes=marks.get('headAxisEyeCenters');require(isinstance(eyes,list) and len(eyes)==2 and all(point(x) for x in eyes),label+': original eye-center head-axis points missing')
   if isinstance(eyes,list) and len(eyes)==2 and all(point(x) for x in eyes) and all(point(marks.get(k)) for k in required):
    hx,hy=eyes[1][0]-eyes[0][0],eyes[1][1]-eyes[0][1];length=math.hypot(hx,hy);require(length>0,label+': degenerate head axis');hx,hy=hx/length,hy/length;dx,dy=-hy,hx
    ml,mr=reg['targetMouthCorners'];mid=[(ml[0]+mr[0])/2,(ml[1]+mr[1])/2];n,ch=marks['noseBase'],marks['chinTip'];fw=math.dist(marks['faceWidthLeft'],marks['faceWidthRight']);nm=(mid[0]-n[0])*dx+(mid[1]-n[1])*dy;mc=(ch[0]-mid[0])*dx+(ch[1]-mid[1])*dy
    require(fw>0 and nm>0 and mc>0,label+': invalid independent face distances')
    computed={'mouthToFaceWidth':math.dist(ml,mr)/fw,'noseToMouthOverFaceWidth':nm/fw,'mouthToChinOverFaceWidth':mc/fw,'mouthToChinOverNoseToChin':mc/(nm+mc),'mouthAngleVsHead':math.degrees(math.atan2(mr[1]-ml[1],mr[0]-ml[0])-math.atan2(hy,hx))}
    for k,v in computed.items():
     recorded=review.get('independentComparison',{}).get(k,{}).get('scene');require(isinstance(recorded,(int,float)) and abs(recorded-v)<1e-5,label+': scene measurement does not match marked points '+k)
   mother_file=artifact(review.get('motherProportions'),label+'/motherProportions')
   if mother_file:
    gpath=Path(shot['mouth']['geometry']);gpath=gpath if gpath.is_absolute() else base/gpath;gm=json.loads(gpath.read_text());mp=Path(gm.get('sourceFaceProportions',gm.get('masterProportions','')));mp=mp if mp.is_absolute() else gpath.parent/mp;require(mp.resolve()==mother_file.resolve(),label+': mother proportions not bound to source rig')
    mv,baseline=resolve_mother_view_baseline(shot,review,gpath,mother_file);expected={**mv['ratios'],'mouthAngleVsHead':mv['mouthAngleDegrees']-mv['headRollDegrees']}
    review_baseline=baseline
    for k in ['mouthToFaceWidth','noseToMouthOverFaceWidth','mouthToChinOverFaceWidth','mouthToChinOverNoseToChin','mouthAngleVsHead']:
     recorded=review.get('independentComparison',{}).get(k,{}).get('mother');require(isinstance(recorded,(int,float)) and abs(recorded-expected[k])<1e-5,label+': mother measurement not from bound mother '+k)
  except (OSError,KeyError,ValueError,ZeroDivisionError) as ex:errors.append(label+': measurement recomputation '+str(ex))
  require(bool(review.get('reviewer')) and bool(review.get('method')),label+': review method/actor missing')
  checked.append({'shot':label,'basis':review.get('basis'),**({'motherBaseline':review_baseline} if review_baseline is not None else {})})
 require(bool(checked) or bool(errors),'no speaking shots reviewed')
 return {'passed':not errors,'contract':str(path),'errors':errors,'checked':checked,'limits':'Checks review provenance, target/scene binding and required evidence only. Does not judge image anatomy, naturalness, source-landmark accuracy or normal-speed C1.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--contract',required=True);p.add_argument('--report',required=True);a=p.parse_args();r=validate(a.contract);out=Path(a.report);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':r['passed'],'errors':r['errors'],'checked':r['checked']},ensure_ascii=False));raise SystemExit(0 if r['passed'] else 1)
