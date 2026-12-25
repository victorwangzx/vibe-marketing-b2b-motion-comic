"""Check the actual legacy Chinese G2P stream against manually reviewed P0.
No inference, sound-quality or listening claim. Does not change segmentation.
"""
import hashlib,re

def require_effective_readings(plan, pipeline):
    if not plan.get('effectiveReadingReviewRequired'):
        return []
    from misaki.zh import ZHG2P
    clean=lambda value: re.sub(r'[\s,.;:!?]', '',value.replace(chr(815),''))
    rows=[]
    for turn in plan['turns']:
        binding=turn.get('reviewedSurfaceReading',{})
        text=turn['voiceoverText'];expected=binding.get('surfacePinyin',[])
        if binding.get('textSha256')!=hashlib.sha256(text.encode()).hexdigest() or len(expected)!=len(re.findall('[\u3400-\u9fff]',text)):
            raise ValueError('Effective G2P reading lacks exact reviewed P0 binding: '+turn['id'])
        target=clean(''.join(ZHG2P.py2ipa(py) for py in expected))
        actual,_=pipeline.g2p(text)
        if clean(actual)!=target:
            raise ValueError('Actual Chinese G2P differs from reviewed P0; stop before decoder: '+turn['id'])
        rows.append({'id':turn['id'],'actualPhonemesSha256':hashlib.sha256(actual.encode()).hexdigest(),'reviewedSurfacePinyin':expected,'status':'effective-reading-match;not-audible-approval'})
    return rows
