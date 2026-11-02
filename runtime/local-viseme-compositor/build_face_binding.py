"""Compile a measured 2D face/mouth binding from existing RGBA substitution cels.

No drawing, generation, mesh deformation, recoloring or editing source assets.
Collision tests are geometric evidence, not identity/performance approval.
"""
import argparse,hashlib,json,math,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def layer_for(cel,anchor,scale,rotation,scene_anchor,size):
    pad=Image.new('RGBA',(cel.width*2,cel.height*2))
    pad.alpha_composite(cel,(round(cel.width-anchor[0]),round(cel.height-anchor[1])))
    pad=pad.resize((round(pad.width*scale),round(pad.height*scale)),Image.Resampling.LANCZOS)
    pad=pad.rotate(rotation,Image.Resampling.BICUBIC,expand=True)
    result=Image.new('RGBA',size)
    result.alpha_composite(pad,(round(scene_anchor[0]-pad.width/2),round(scene_anchor[1]-pad.height/2)))
    return result

def layer_from_matrix(cel, matrix3x3, size):
    """Consume one source-to-scene matrix without anchor rounding/recentering.

    This is transparent-cel compositing only. Source art, baked offsets and all
    mouth/hair pixels share one transform; the caller owns anatomical QA.
    """
    matrix=np.asarray(matrix3x3,dtype=float)
    if matrix.shape!=(3,3) or abs(np.linalg.det(matrix))<1e-12:
        raise ValueError('Invalid facial-feature affine matrix')
    inverse=np.linalg.inv(matrix)
    return cel.transform(tuple(size),Image.Transform.AFFINE,tuple(inverse[:2].reshape(-1)),resample=Image.Resampling.BICUBIC)

def main():
    p=argparse.ArgumentParser();p.add_argument('--rig',type=Path,required=True);p.add_argument('--project',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rig=read(a.rig);lib_rig=read(rig['libraryRig']);root=a.project.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    assert sha(lib_rig['master'])==lib_rig['masterSha256']
    film=read(root/'source/remotion/src/integrated-film-manifest.json');manifest={'status':'victor-only-binding-candidate','views':{},'measurements':[]}
    for id,landmarks in rig['views'].items():
        old=read(root/f'qa/integrated-shots/{id}/mouth-registration.json');angle=film['views'][id]['angle'];source_anatomy=read(old['anatomyFile'])
        original=Image.open(old['scene']).convert('RGBA');bare=Image.open(old['bare']).convert('RGBA');dest=out/id;dest.mkdir(exist_ok=True)
        mask=Image.new('L',original.size);ImageDraw.Draw(mask).polygon([tuple(v) for v in landmarks['nosePolygon']],fill=255)
        # Repair only original fixed nose pixels accidentally erased by a clean
        # plate. Replacement mouths must independently pass zero-overlap: this
        # is not a foreground occluder hiding a badly registered mouth.
        protected=Image.composite(original,bare,mask);protected.save(dest/'nose-protected-bare.png')
        nose=np.array(mask)>0;protected_nose=np.array(mask.filter(ImageFilter.MaxFilter(rig['noseProtectionMarginPx']*2+1)))>0
        old_bare_diff=int(np.count_nonzero(np.any(np.array(original)[:,:,:3]!=np.array(bare)[:,:,:3],axis=2)&nose))
        left,right=np.array(landmarks['mouthCorners'],float);target=right-left;width=float(np.linalg.norm(target));scene_angle=math.atan2(target[1],target[0]);center=(left+right)/2
        sr=source_anatomy['states']['REST'];sl,ss=np.array(sr['left'],float),np.array(sr['right'],float);native_angle=math.atan2(*(ss-sl)[::-1]);base_scale=width/np.linalg.norm(ss-sl)
        attachments=lib_rig['angles'][angle]['attachment'];delta=scene_angle-native_angle;rot=np.array([[math.cos(delta),-math.sin(delta)],[math.sin(delta),math.cos(delta)]])
        scene_attachment=center+rot@((np.array(attachments['REST'])-np.array(sr['anchor']))*base_scale)
        cfg=dict(old);cfg.update({'bare':str(dest/'nose-protected-bare.png'),'output':str(dest),'sceneAnchor':scene_attachment.tolist(),'scale':float(base_scale),'stateScales':{},'stateRotationDegrees':{},'stateSceneOffsets':{}})
        anatomy={'coordinateSystem':'Drawing-local upper-lip attachment pivots under a measured scene mouth peg. Source cels unchanged.','states':{}}
        old_collisions={};scales={};cel_hashes={};state_degrees={};cels={}
        for state in ['REST','MBP','AH','EE','O','U']:
            info=source_anatomy['states'][state];v=np.array(info['right'])-np.array(info['left']);degrees=math.degrees(math.atan2(v[1],v[0])-scene_angle)
            cel_path=Path(old['library'])/'mouth'/(state+'.png');cel=Image.open(cel_path).convert('RGBA');cel_hashes[state]=sha(cel_path)
            old_layer=Image.open(root/f'qa/registration-correction-v1.0/{id}/{state}-layer.png')
            old_collisions[state]=int(np.count_nonzero((np.array(old_layer.getchannel('A'))>=rig['alphaCollisionThreshold'])&nose))
            cels[state]=cel;state_degrees[state]=degrees
            cfg['stateScales'][state]=float(base_scale);cfg['stateRotationDegrees'][state]=degrees;cfg['stateSceneOffsets'][state]=[0,0]
            anatomy['states'][state]={'anchor':attachments[state],'lipCorners':{'left':info['left'],'right':info['right']}}
            scales[state]=1.0
        # One scene mouth peg, one scale for ALL drawings. Never shrink a REST
        # merely to make a collision test green, or inflate O/U to a prescribed
        # mouth width. Fit the minimal common downward offset, in head space.
        ev=np.array(landmarks['eyes'][1],float)-np.array(landmarks['eyes'][0],float)
        ha=math.atan2(ev[1],ev[0]);down=np.array([-math.sin(ha),math.cos(ha)])
        peg_offset=None;initial_attachment=scene_attachment.copy()
        max_offset=float(rig['maximumCommonPegOffsetPx'])
        for distance in np.arange(0,max_offset+.001,.25):
            trial=initial_attachment+down*distance
            if all(not np.any((np.array(layer_for(cels[s],attachments[s],float(base_scale),state_degrees[s],trial,original.size).getchannel('A'))>=rig['alphaCollisionThreshold'])&protected_nose) for s in cels):
                peg_offset=float(distance);scene_attachment=trial;break
        if peg_offset is None:raise ValueError(f'{id}: common-scale mouth peg cannot clear nose within {max_offset} native pixels; inspect landmarks rather than changing cels')
        cfg['sceneAnchor']=scene_attachment.tolist()
        write(dest/'anatomy.json',anatomy);cfg['anatomyFile']=str(dest/'anatomy.json');write(dest/'config.json',cfg)
        subprocess.run([sys.executable,str(Path(__file__).with_name('proof_registered_mouth.py')),str(dest/'config.json')],check=True)
        current={}
        for s in cel_hashes:
            assert sha(Path(old['library'])/'mouth'/(s+'.png'))==cel_hashes[s]
            layer=Image.open(dest/(s+'-layer.png'));current[s]=int(np.count_nonzero((np.array(layer.getchannel('A'))>=rig['alphaCollisionThreshold'])&protected_nose));assert current[s]==0
        eye_left,eye_right=np.array(landmarks['eyes'],float);eye_vector=eye_right-eye_left;eye_span=float(np.linalg.norm(eye_vector));head_angle=math.atan2(eye_vector[1],eye_vector[0]);head_r=np.array([[math.cos(head_angle),math.sin(head_angle)],[-math.sin(head_angle),math.cos(head_angle)]])
        normalized=(head_r@(center-np.array(landmarks['noseBase'])))/eye_span
        record={'id':id,'landmarks':landmarks,'eyeSpanPixels':eye_span,'headAngleDegrees':math.degrees(head_angle),'mouthWidthPixels':width,'mouthWidthToEyeSpan':width/eye_span,'noseChinPixels':float(np.linalg.norm(np.array(landmarks['chin'])-np.array(landmarks['noseBase']))),'mouthCenterInHeadCoordinates':normalized.tolist(),'mouthAngleDegrees':math.degrees(scene_angle),'mouthPeg':scene_attachment.tolist(),'commonPegDownwardOffsetPixels':peg_offset,'baseScale':float(base_scale),'boundedStateScaleRatios':scales,'oldV39NoseOverlapPixels':old_collisions,'oldCleanPlateChangedNosePixels':old_bare_diff,'newNoseOverlapPixels':current,'sourceCelSha256':cel_hashes}
        manifest['measurements'].append(record);manifest['views'][id]={'root':str(dest.relative_to(root)),'bare':str((dest/'nose-protected-bare.png').relative_to(root)),'config':str((dest/'config.json').relative_to(root)),'nosePolygon':landmarks['nosePolygon']}
        overlay=original.copy();d=ImageDraw.Draw(overlay);d.polygon([tuple(v) for v in landmarks['nosePolygon']],outline='#f05252',width=1)
        for name,point in [('N',landmarks['noseBase']),('C',landmarks['chin']),('ML',landmarks['mouthCorners'][0]),('MR',landmarks['mouthCorners'][1]),('EL',landmarks['eyes'][0]),('ER',landmarks['eyes'][1])]:
            x,y=point;d.ellipse((x-2,y-2,x+2,y+2),fill='#00aa99');d.text((x+3,y-10),name,fill='#005544')
        b=old['faceCrop'];box=[b[0]-30,b[1]-100,b[2]+30,b[3]+30];crop=overlay.crop(box);crop.resize((crop.width*3,crop.height*3)).save(dest/'binding-overlay.png')
    write(out/'manifest.json',manifest)
    print(json.dumps({'views':len(manifest['views']),'oldNoseOverlapCases':sum(sum(v>0 for v in r['oldV39NoseOverlapPixels'].values()) for r in manifest['measurements']),'oldDamagedNosePlates':sum(r['oldCleanPlateChangedNosePixels']>0 for r in manifest['measurements']),'newOverlapCases':0,'sourceCelsUnchanged':True},ensure_ascii=False))

if __name__=='__main__':main()
