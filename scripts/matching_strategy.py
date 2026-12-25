"""Check new matching-strategy input evidence, never certify visual placement."""
from pathlib import Path
import hashlib,json,math,struct

SCOPE='homologous-native-two-point-v1'
def require(config, guide):
    if not config.get('matchingStrategyRequired'):
        return None  # Preserve previously approved contracts without rewriting them.
    strategy=guide.get('matchingStrategy',{})
    def check(ok,msg):
        if not ok:raise ValueError('Matching strategy: '+msg)
    def bound(record):
        p=Path(record['file'])
        check(hashlib.sha256(p.read_bytes()).hexdigest()==record['sha256'],'stale evidence')
        return p
    def point(p,size):
        return isinstance(p,list) and len(p)==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in p) and 0<=p[0]<size[0] and 0<=p[1]<size[1]
    check(strategy.get('schema')==SCOPE,'missing declared homologous-point method')
    check(strategy.get('coordinateFrame')=='original-native-pixel-centers','crop/output coordinates cannot silently replace native coordinates')
    check(strategy.get('sizeBasis')=='homologous-anchor-distance','size must not come from canvas/alpha/bbox')
    check(strategy.get('angleBasis')=='homologous-anchor-vector','angle must use the same anatomical pair')
    check(strategy.get('mouthPair')==['L','R'] and strategy.get('eyePair')==['leftOuter','rightOuter'],'incorrect fitting anchors')
    source=bound(guide['originalImage']);size=list(struct.unpack('>II',source.read_bytes()[16:24]))
    check(size==guide['originalImage']['size'],'native canvas differs')
    obs=json.loads(bound(guide['targetObservation']).read_text())
    check(obs.get('basis')=='separate-original-pixel-observation' and obs.get('derivedFromRegistration') is False,'independent original observation missing')
    check(obs['originalImage']['sha256']==guide['originalImage']['sha256'],'observation source differs')
    check(point(obs.get('mouthSeamOrApertureCentre'),size) and bool(obs.get('mouthExpression')),'independent seam/aperture observation and expression required')
    for key in ['noseBase','chinTip','faceWidthLeft','faceWidthRight']:
        check(point(obs.get('independentAnatomy',{}).get(key),size),'independent anatomy missing '+key)
    check(obs.get('inspectedEvidence'),'actual native inspection evidence missing')
    for record in obs['inspectedEvidence']:bound(record)
    for key in ['leftOuter','leftInner','leftUpper','leftLower','rightInner','rightOuter','rightUpper','rightLower']:
        check(point(obs.get('eyes',{}).get(key),size),'original eye observation missing '+key)
    results={}
    for component,labels in [('mouth',['L','R']),('eyes',['leftOuter','rightOuter'])]:
        c=guide['components'][component]
        check(c['fitLabels']==labels,'extra points cannot replace the chosen fitting pair')
        src=json.loads(Path(c['sourceGuide']).read_text())
        check(hashlib.sha256(Path(c['sourceGuide']).read_bytes()).hexdigest()==c['sourceGuideSha256'],'source guide changed')
        png=bound(src['referenceImage']);source_size=list(struct.unpack('>II',png.read_bytes()[16:24]))
        check(source_size==src['referenceImage']['size'],'source native canvas differs')
        a,z=[src['landmarks'][x] for x in labels];ta,tz=[c['originalLandmarks'][x] for x in labels]
        check(all(point(x,source_size) for x in [a,z]) and all(point(x,size) for x in [ta,tz]),'anchors outside declared native canvas')
        observed=obs['mouthCorners'] if component=='mouth' else [obs['eyes'][x] for x in labels]
        check(observed==[ta,tz],'guide points differ from independent source observations')
        source_width=math.dist(a,z);target_width=math.dist(ta,tz)
        check(source_width>0 and target_width>0,'degenerate reference pair')
        results[component]={'sourceAnchorDistance':source_width,'targetAnchorDistance':target_width,'uniformScale':target_width/source_width,'referencePairAngleDifferenceRadians':math.atan2(tz[1]-ta[1],tz[0]-ta[0])-math.atan2(z[1]-a[1],z[0]-a[0]),'fitLabels':labels}
    return {'passed':True,'schema':SCOPE,'components':results,'limits':'Independent evidence, native units and declared fitting method only; not anatomical-point semantics, naturalness or visual acceptance. State-internal shapes remain native.'}
