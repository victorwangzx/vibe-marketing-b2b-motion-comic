"""Register shared transparent mouth/eye cels with one rigid similarity per rig.
Reads explicit source/target anatomical points; leaves original scene immutable.
No generation, per-state recentering, per-eye warping, or approval inference.
"""
from pathlib import Path
import argparse,json,hashlib,sys
import numpy as np
from PIL import Image,ImageDraw
from fit_mouth_from_rest import fit
from mouth_orientation import resolve as resolve_mouth_orientation
from skin_surface_inpaint import erase_feature
from flat_skin_fill import require_registration_policy,from_registration
from fixed_source_mask import load as load_fixed_source_mask, erase_lens
from verify_source_corner_ink import require as require_source_corner_ink
from feature_source_lineage import require as require_feature_source_lineage
from original_reference_guides import require_config as require_original_reference_guides
from target_corner_evidence import require as require_target_corner_evidence
from eye_clearance_points import require as require_eye_clearance_points
from original_mouth_hair_clearance import require as require_mouth_hair_clearance
from frontal_gaze_policy import require as require_frontal_gaze
from feature_shape_gate import require as require_shape_compatibility
from eye_coordinate_convention import require as require_eye_coordinate_convention
from resolve_verified_library import resolve as resolve_verified_library, require_directory
sys.path.insert(0,str(Path(__file__).parents[1]/'scene-layout'))
from layout_contract import require_for_registered_scene
from first_frame_bank_gate import require_for_scene as require_first_frame_bank
from original_protection import require as require_original_protection

from two_anchor_similarity import similarity_from_anchors

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def similarity(source,target):
 # Base two anchors: length + tilt. Element two anchors match that length and tilt.
 m,_=similarity_from_anchors(source,target);return m
def eye_fit_report(source,target):
 m,report=similarity_from_anchors(source,target);return m,report

def _layer_legacy_for_regression(file,matrix,size):
 art=(file.copy() if isinstance(file,Image.Image) else Image.open(file)).convert('RGBA'); corners=np.array([[0,0,1],[art.width,0,1],[art.width,art.height,1],[0,art.height,1]])@matrix.T
 left,top=np.floor(corners[:,:2].min(axis=0)-3).astype(int);right,bottom=np.ceil(corners[:,:2].max(axis=0)+3).astype(int);w,h=right-left,bottom-top
 inv=np.linalg.inv(matrix);ss=4;origin=inv@np.array([left,top,1]);coeff=(inv[0,0]/ss,inv[0,1]/ss,origin[0],inv[1,0]/ss,inv[1,1]/ss,origin[1])
 tile=art.convert('RGBa').transform((w*ss,h*ss),Image.Transform.AFFINE,coeff,Image.Resampling.BICUBIC).resize((w,h),Image.Resampling.LANCZOS).convert('RGBA');out=Image.new('RGBA',size);out.alpha_composite(tile,(int(left),int(top)));return out

def layer(file,matrix,size):
 from rgba_sampling import layer_float
 return layer_float(file,matrix,size)

def main(config):
 requested=json.loads(Path(config).read_text())
 from semantic_anchor_guard import require as require_semantic_anchors
 semantic_anchor_report=require_semantic_anchors(requested)
 from direction_match import require as require_direction_match
 require_direction_match(requested)
 flat_skin_required=require_registration_policy(requested)
 if flat_skin_required and requested.get('featureSelection'):
  from apply_selection_anchors import require as require_selection_anchors
  require_selection_anchors(requested)
 from rejected_artifacts import require_allowed
 project=requested.get('sceneLayoutRoot')
 if project:
  inputs=[config,requested['scene']]
  # Original annotation is a production dependency too: a rejected guide cannot
  # regain acceptance because the scene raster/config itself is unchanged.
  if requested.get('originalReferenceGuide'):inputs.append(requested['originalReferenceGuide']['file'])
  require_allowed(inputs,project)
 require_frontal_gaze(requested)
 first_frame_bank_report=require_first_frame_bank(requested)
 if requested.get('productionUseAllowed') is False or str(requested.get('status','')).startswith('rejected'):
  raise ValueError('Rejected/retired registration input cannot create scene assets')
 lib,profile_binding=resolve_verified_library(requested['library'])
 source_lineage_report=require_feature_source_lineage(requested)
 if Path(source_lineage_report['resolvedLibrary'])!=lib.resolve():raise ValueError('Lineage and renderer selected different speech libraries')
 require_for_registered_scene(json.loads(Path(config).read_text()))
 require_original_protection(requested)
 require_eye_clearance_points(requested)
 require_mouth_hair_clearance(requested)
 target_corner_report=require_target_corner_evidence(requested,mandatory=bool(requested.get("originalReferenceGuideRequired")))
 guide_report=require_original_reference_guides(requested)
 shape_report=require_shape_compatibility(requested)
 c=json.loads(Path(config).read_text());scene=Path(c['scene']);source_hash=sha(scene);original=Image.open(scene).convert('RGBA');pixels=np.array(original.convert('RGB')).copy();c['resolvedLibrary']=str(lib.resolve());dest=Path(c['output']);dest.mkdir(parents=True,exist_ok=True);scope=['mouth'];matrices={};contract={'id':c['id'],'role':c['role'],'view':c['view'],'scope':scope,'anatomyReviewRequired':True}
 if first_frame_bank_report is not None:contract['firstFrameBank']=first_frame_bank_report
 if semantic_anchor_report is not None:
  contract['semanticAnchorObservationRequired']=True
  contract['independentSemanticAnchorObservation']=requested['independentSemanticAnchorObservation']
  contract['semanticAnchorInputCheck']=semantic_anchor_report
 if requested.get('matchingStrategyRequired'):contract['matchingStrategyRequired']=True
 contract['featureSourceLineageRequired']=True
 (dest/'feature-source-lineage.json').write_text(json.dumps(source_lineage_report,ensure_ascii=False,indent=2)+'\n')
 contract['featureSourceLineage']={'file':str((dest/'feature-source-lineage.json').resolve()),'sha256':sha(dest/'feature-source-lineage.json')}
 if profile_binding:contract['verifiedSpeechProfile']=profile_binding
 if target_corner_report is not None:
  contract['targetCornerEvidenceRequired']=True
  contract['targetCornerEvidence']={**requested['targetCornerEvidence'],'scope':target_corner_report['scope']}
 source_ink_audit=require_source_corner_ink(lib/'mouth/geometry.json')
 if c.get('sourceEyeReferences'):
  require_directory(Path(c.get('eyeLibrary',str(Path(c['library'])/'eyes'))),['OPEN','HALF','CLOSED'])
  if c.get('eyeSharedCompactness'):
   from paired_eye_compactness import require_settings as require_eye_compactness
   require_eye_compactness(c['eyeSharedCompactness'],c['sourceEyeReferences'],[Path(c.get('eyeLibrary',str(Path(c['library'])/'eyes')))/f'{state}.png' for state in ['OPEN','HALF','CLOSED']])
  eye_size=Image.open(Path(c.get('eyeLibrary',str(Path(c['library'])/'eyes')))/'OPEN.png').size
  for point in c['sourceEyeReferences']:
   if not (0<=point[0]<eye_size[0] and 0<=point[1]<eye_size[1]):raise ValueError(f'Source eye reference outside actual OPEN canvas {eye_size}: {point}')
  for point in c['targetEyeReferences']:
   if not (0<=point[0]<original.width and 0<=point[1]<original.height):raise ValueError(f'Target eye reference outside scene: {point}')
 if requested.get('shapeCompatibilityRequired'):
  (dest/'shape-compatibility-audit.json').write_text(json.dumps(shape_report,ensure_ascii=False,indent=2)+'\n')
  contract['shapeCompatibilityAudit']={'file':str((dest/'shape-compatibility-audit.json').resolve()),'sha256':sha(dest/'shape-compatibility-audit.json')}
 (dest/'source-corner-ink-audit.json').write_text(json.dumps(source_ink_audit,ensure_ascii=False,indent=2)+'\n')
 if guide_report is not None:
  (dest/'original-reference-guide-gate.json').write_text(json.dumps(guide_report,ensure_ascii=False,indent=2)+'\n')
  contract['originalReferenceGuideRequired']=True
  contract['originalReferenceGuide']={**requested['originalReferenceGuide'],'report':str((dest/'original-reference-guide-gate.json').resolve()),'reportSha256':sha(dest/'original-reference-guide-gate.json')}
 contract['sourceCornerInkAuditRequired']=True
 contract['sourceCornerInkAudit']={'file':str((dest/'source-corner-ink-audit.json').resolve()),'sha256':sha(dest/'source-corner-ink-audit.json')}
 if flat_skin_required:
  flat_plate,flat_audit=from_registration(original,c,load_fixed_source_mask(c,original.size))
  pixels=np.array(flat_plate.convert('RGB'))
  flat_audit['sourceScene']={'file':str(scene.resolve()),'sha256':source_hash}
  (dest/'flat-skin-fill-audit.json').write_text(json.dumps(flat_audit,ensure_ascii=False,indent=2)+'\n')
  contract['flatSkinFillAudit']={'file':str((dest/'flat-skin-fill-audit.json').resolve()),'sha256':sha(dest/'flat-skin-fill-audit.json')}
 else:
  if c.get('mouthBareMethod')=='solid-skin':
   fill=c['mouthSkinFill'];assert fill['sourceSha256']==source_hash,'Skin sample source changed'
   sx,sy=fill['point'];assert list(original.convert('RGB').getpixel((sx,sy)))==fill['rgb'],'Skin fill is not the declared original sample'
  for i,poly in enumerate(c['mouthClearPolygons']):erase_feature(pixels,poly,sample_pad=c.get('mouthSamplePads',[c.get('mouthSamplePad',12)]*len(c['mouthClearPolygons']))[i],method=c.get('mouthBareMethod','harmonic'),feather_mode=c.get('mouthFeatherMode','hard-core'),fill_rgb=c.get('mouthSkinFill',{}).get('rgb'))
  eye_cleanup=[]
  for i,poly in enumerate(c.get('eyeClearPolygons',[])):
   if c.get('eyeBareMethod')=='source-skin-plane':eye_cleanup.append(erase_lens(pixels,poly,c['eyeSkinSamplePoints'][i]))
   else:erase_feature(pixels,poly,sample_pad=16,method=c.get('eyeBareMethod','surface'),feather_mode=c.get('eyeFeatherMode','hard-core'),feather_pixels=c.get('eyeFeatherWidths',[3]*len(c.get('eyeClearPolygons',[])))[i])
  if eye_cleanup:contract['eyeCleanup']=eye_cleanup
 # Non-replaced anatomical features are copied from the unchanged source.
 # The same fixed source mask is composited after mouth/eye cels as occlusion.
 protected=load_fixed_source_mask(c,original.size)
 if c.get('fixedOriginalMask'):contract['fixedOriginalMask']=c['fixedOriginalMask']
 keep=np.asarray(protected)>0
 pixels[keep]=np.asarray(original.convert('RGB'))[keep]
 if c.get('mouthBareMethod')=='solid-skin':
  selection=Image.new('L',original.size);sd=ImageDraw.Draw(selection)
  for poly in c['mouthClearPolygons']:sd.polygon([tuple(v) for v in poly],fill=255)
  selected=(np.asarray(selection)>0)&(~keep)
  assert selected.any() and np.all(pixels[selected]==np.asarray(c['mouthSkinFill']['rgb'])),'Solid-skin output is not the one exact source-sampled RGB'
  xs,ys=zip(*[v for poly in c['mouthClearPolygons'] for v in poly]);x0,x1=max(0,min(xs)-5),min(original.width,max(xs)+6);y0,y1=max(0,min(ys)-5),min(original.height,max(ys)+6)
  outside=np.asarray(selection)[y0:y1,x0:x1]==0
  assert np.array_equal(pixels[y0:y1,x0:x1][outside],np.asarray(original.convert('RGB'))[y0:y1,x0:x1][outside]),'Solid-skin fill changed pixels outside exact lasso selection'
  audit={'passed':True,'method':'solid-skin','selectedPixels':int(selected.sum()),'distinctFillRGBCount':1,'sourceSkinSample':c['mouthSkinFill'],'outsideSelectionPixelsUnchanged':True,'feather':False,'dilation':False,'diffusion':False,'gradient':False}
  (dest/'solid-skin-fill-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');contract['mouthSkinFillAudit']={'file':str(dest/'solid-skin-fill-audit.json'),'sha256':sha(dest/'solid-skin-fill-audit.json')}
 bare=Image.fromarray(pixels).convert('RGBA');bare.save(dest/'bare-face.png')
 # Whole mouth+hair / whole eye-pair share opposite-yaw policy: one horizontal
 # flip each at consumption, never edit frozen library PNGs or split left/right.
 eye_mirror=bool(c.get('eyePairHorizontalMirror'))
 mouth_mirror=bool(c.get('mouthPairHorizontalMirror')) if 'mouthPairHorizontalMirror' in c else eye_mirror
 if eye_mirror != mouth_mirror:
  raise ValueError('eyePairHorizontalMirror and mouthPairHorizontalMirror must match; mouth and eyes share opposite-yaw whole-pair flip')
 orientation=resolve_mouth_orientation(c,lib/'mouth/geometry.json')
 if mouth_mirror:
  if orientation is None:
   orientation={'horizontalMirror':True,'basis':'mouthPairHorizontalMirror','coordinateConvention':'audience-image-left-right','scope':'One shared horizontal flip of entire mouth+hair cel before similarity; library PNGs unchanged'}
  else:
   orientation={**orientation,'horizontalMirror':True}
 fitted=fit(lib/'mouth/geometry.json',*c['targetMouthCorners'],orientation=orientation);matrix=np.array(fitted['matrix3x3']);matrices['mouth']=matrix
 contract['mouth']={'geometry':str((lib/'mouth/geometry.json').resolve()),'geometrySha256':sha(lib/'mouth/geometry.json'),'targetCorners':{'left':c['targetMouthCorners'][0],'right':c['targetMouthCorners'][1]},'matrix3x3':matrix.tolist(),'bakedOffsetsAppliedAgain':False,'pairHorizontalMirror':mouth_mirror,'states':{}}
 if orientation:contract['mouth']['orientation']=orientation
 for state in ['REST','MBP','AH','EE','O','U']+(['EE_NARROW'] if (lib/'mouth/EE_NARROW.png').exists() else []):
  file=lib/'mouth'/f'{state}.png';layer(file,matrix,original.size).save(dest/f'mouth-{state}.png');contract['mouth']['states'][state]={'file':str(file.resolve()),'sha256':sha(file),'transformRef':'mouth.matrix3x3','pairHorizontalMirror':mouth_mirror}
 eye_fit=None
 if c.get('sourceEyeReferences'):
  if c.get('eyeSharedCompactness') and eye_mirror:
   raise ValueError('Shared eye compactness stays on the unmirrored pair; do not combine it with a horizontal flip')
  # Whole eye-pair only. Opposite yaw may flip the entire pair once at runtime;
  # never split left/right into separate transforms. Frozen library PNGs stay put.
  eye_dir=Path(c.get('eyeLibrary',str(Path(c['library'])/'eyes')))
  eye_src=list(c['sourceEyeReferences'])
  open_w=Image.open(eye_dir/'OPEN.png').size[0]
  if eye_mirror:
   # Reflect whole pair on source canvas, then keep audience L/R target order.
   eye_src=[[open_w-1-eye_src[1][0], eye_src[1][1]],[open_w-1-eye_src[0][0], eye_src[0][1]]]
  scope.append('eyes');em,eye_fit=eye_fit_report(eye_src,c['targetEyeReferences']);require_eye_coordinate_convention({**c,'sourceEyeReferences':eye_src},actual_matrix=em.tolist());matrices['eyes']=em;contract['eyes']={'sourceReferences':{'left':eye_src[0],'right':eye_src[1]},'targetReferences':{'left':c['targetEyeReferences'][0],'right':c['targetEyeReferences'][1]},'matrix3x3':em.tolist(),'pairHorizontalMirror':eye_mirror,'fit':{'scale':eye_fit['scale'],'rotationDeg':eye_fit['rotationDeg'],'sourceLength':eye_fit['source']['length'],'targetLength':eye_fit['target']['length'],'sourceAngleDeg':eye_fit['source']['angleDeg'],'targetAngleDeg':eye_fit['target']['angleDeg'],'rule':eye_fit['rule']},'states':{}}
  if c.get('eyeCoordinateConvention') is not None:
   contract['eyes']['coordinateConvention']=c['eyeCoordinateConvention'];contract['eyes']['transformChain']=(['eyes.pairHorizontalMirror'] if eye_mirror else [])+['eyes.matrix3x3']
  if c.get('eyeSharedCompactness'):
   contract['eyes']['sharedCompactness']=c['eyeSharedCompactness']
  for state in ['OPEN','HALF','CLOSED']:
   file=eye_dir/f'{state}.png'
   if c.get('eyeSharedCompactness'):
    from paired_eye_compactness import render as render_compact_pair
    render_compact_pair(file,em,original.size,eye_src,c['eyeSharedCompactness']['factor'],layer).save(dest/f'eyes-{state}.png')
   else:
    art=Image.open(file).convert('RGBA')
    if eye_mirror: art=art.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    layer(art,em,original.size).save(dest/f'eyes-{state}.png')
   contract['eyes']['states'][state]={'file':str(file.resolve()),'sha256':sha(file),'transformRef':'eyes.matrix3x3','pairHorizontalMirror':eye_mirror}
 foreground=None
 if c.get('foregroundPolygons') or c.get('fixedOriginalPolygons') or c.get('fixedOriginalMask'):
  mask=Image.new('L',original.size);fd=ImageDraw.Draw(mask)
  for poly in c.get('foregroundPolygons',[]):fd.polygon([tuple(p) for p in poly],fill=255)
  if c.get('foregroundDarkMax') is not None:
   # An explicitly annotated dark fixed object (e.g. eyeglass rims) must
   # not restore surrounding skin over the replacement eye drawing.
   limit=int(c['foregroundDarkMax']);assert 0<=limit<=255
   keep=np.asarray(original.convert('RGB')).max(axis=2)<limit
   mask=Image.fromarray(np.where(keep,np.asarray(mask),0).astype('uint8'))
  mask=Image.fromarray(np.maximum(np.asarray(mask),np.asarray(protected)))
  foreground=original.copy();foreground.putalpha(mask);foreground.save(dest/'foreground.png')
 crop=c['faceCrop'];w,h=crop[2]-crop[0],crop[3]-crop[1];sheet=Image.new('RGB',(w*4,(h+24)*2),'#eee5d8');draw=ImageDraw.Draw(sheet)
 cases=[('ORIGINAL','OPEN'),('REST','OPEN'),('AH','OPEN'),('EE','OPEN'),('O','OPEN'),('U','OPEN'),('REST','HALF'),('REST','CLOSED')]
 if c.get('writeStaticContact') is False:cases=[('REST','OPEN')]
 for i,(mouth,eye) in enumerate(cases):
  frame=original.copy() if mouth=='ORIGINAL' else bare.copy()
  if mouth!='ORIGINAL':
   if 'eyes' in scope:frame.alpha_composite(Image.open(dest/f'eyes-{eye}.png').convert('RGBA'))
   frame.alpha_composite(Image.open(dest/f'mouth-{mouth}.png').convert('RGBA'))
   if foreground is not None:frame.alpha_composite(foreground)
  x,y=(i%4)*w,(i//4)*(h+24);sheet.paste(frame.crop(crop).convert('RGB'),(x,y));draw.text((x+2,y+h+3),mouth+'/'+eye,fill='#222')
  if mouth=='REST' and eye=='OPEN':frame.convert('RGB').save(dest/'composited-rest-open.png')
 if c.get('writeStaticContact') is not False:sheet.save(dest/'face-contact.png')
 assert sha(scene)==source_hash
 record={**c,'sourceSceneSha256':source_hash,'bareSha256':sha(dest/'bare-face.png'),'mouthFit':fitted,'consumerContract':contract,'status':'candidate-static-review-required','method':f"Single similarity matrix for full mouth+hair cels and single similarity for entire eye pair (element length+tilt match base two anchors); mouth {c.get('mouthBareMethod','harmonic')} erasure on copied scene only"}
 if eye_fit is not None:record['eyeFit']=eye_fit
 (dest/'registration.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
 if c.get('eyeForegroundClearanceRequired'):
  from eye_foreground_clearance import inspect as inspect_eye_clearance
  clearance=inspect_eye_clearance(dest/'registration.json');(dest/'eye-foreground-clearance.json').write_text(json.dumps(clearance,ensure_ascii=False,indent=2)+'\n');assert clearance['passed'],'Unintentional original foreground covers eye artwork'
 if c.get('nativeObservationV2') and c.get('fixedOriginalMask'):
  from mouth_foreground_clearance import inspect as inspect_mouth_clearance
  mouth_clearance=inspect_mouth_clearance(dest/'registration.json');(dest/'mouth-foreground-clearance.json').write_text(json.dumps(mouth_clearance,ensure_ascii=False,indent=2)+'\n');assert mouth_clearance['passed'],'Unintentional original foreground clips mouth artwork'
 summary={'id':c['id'],'output':str(dest),'mouthScale':fitted['scale'],'scope':scope}
 if eye_fit is not None:
  summary['eyeScale']=eye_fit['scale'];summary['eyeRotationDeg']=eye_fit['rotationDeg']
  summary['eyeSourceLength']=eye_fit['source']['length'];summary['eyeTargetLength']=eye_fit['target']['length']
  summary['eyeSourceAngleDeg']=eye_fit['source']['angleDeg'];summary['eyeTargetAngleDeg']=eye_fit['target']['angleDeg']
 print(json.dumps(summary))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('config');a=p.parse_args();main(a.config)
