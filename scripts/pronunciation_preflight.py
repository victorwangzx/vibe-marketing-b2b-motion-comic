#!/usr/bin/env python3
"""Fail before synthesis when the exact spoken text lacks a complete P0 review.
This verifies coverage/provenance, not pronunciation truth or audible quality.
"""
import hashlib,json,re
from pathlib import Path

def validate(plan, review):
    from contextual_pronunciation import require_contextual_risks
    try:require_contextual_risks(plan)
    except ValueError as e:return [str(e)]
    errors=[]; expected={t['id']:t for t in plan['turns']}; rows={t['id']:t for t in review.get('turns',[])}
    if set(expected)!=set(rows):errors.append('continuous-turn review coverage differs from synthesis plan')
    for ident,t in expected.items():
        r=rows.get(ident,{}); text=t['voiceoverText']
        if r.get('textSha256')!=hashlib.sha256(text.encode()).hexdigest():errors.append(ident+': stale or missing text review')
        if r.get('status')!='reviewed' or not r.get('reviewer') or not r.get('method'):errors.append(ident+': P0 not actually reviewed')
        covered=set()
        for span in r.get('spans',[]):
            a,b=span.get('start'),span.get('end')
            if not isinstance(a,int) or not isinstance(b,int) or not 0<=a<b<=len(text):errors.append(ident+': invalid review span');continue
            if text[a:b]!=span.get('text'):errors.append(ident+': span does not match actual input')
            target=span.get('targetPinyin',[]); count=len(re.findall(r'[\u3400-\u9fff]',text[a:b]))
            if len(target)!=count or any(not re.fullmatch(r'[a-züv]+[1-5]',x) for x in target):errors.append(ident+': target reading missing for '+text[a:b])
            if span.get('status')!='reviewed' or not span.get('contextReason'):errors.append(ident+': unresolved reading '+text[a:b])
            if covered.intersection(range(a,b)):errors.append(ident+': overlapping spans')
            covered.update(range(a,b))
        if any(i not in covered for i,c in enumerate(text) if re.match(r'[\u3400-\u9fff]',c)):errors.append(ident+': unreviewed Chinese characters')
        if plan.get('effectiveReadingReviewRequired'):
            effective=t.get('reviewedSurfaceReading',{})
            wanted=[py for span in sorted(r.get('spans',[]),key=lambda x:x['start']) for py in span.get('targetPinyin',[])]
            if effective.get('textSha256')!=r.get('textSha256') or effective.get('surfacePinyin')!=wanted:
                errors.append(ident+': effective G2P target differs from the reviewed P0 spans')
        if re.search('[A-Za-z]',text):errors.append(ident+': English in Kokoro speech input')
    if plan.get('lexicalContractRequired'):
        for ident,t in expected.items():
            requirements=t.get('pronunciationTargets',[])
            if not requirements:errors.append(ident+': explicit contextual pronunciation targets required')
            for item in requirements:
                word=item.get('word','');target=item.get('surfacePinyin',[])
                if not word or word not in t['voiceoverText'] or not item.get('reason') or not item.get('lexicalPinyin'):
                    errors.append(ident+': invalid lexical/surface reading contract');continue
                if plan.get('pronunciationOverrides',{}).get(word)!=target:
                    errors.append(ident+': actual word override differs/missing: '+word)
                a=t['voiceoverText'].index(word);b=a+len(word)
                covered=[]
                for span in rows.get(ident,{}).get('spans',[]):
                    # P0 spans can contain punctuation; count Chinese positions explicitly.
                    positions=[i for i in range(span['start'],span['end']) if re.match(r'[\u3400-\u9fff]',t['voiceoverText'][i])]
                    covered.extend(py for i,py in zip(positions,span.get('targetPinyin',[])) if a<=i<b)
                if covered!=target:errors.append(ident+': P0 surface reading differs: '+word)
            for word in t.get('mustLinkTerms',[]):
                if word not in t.get('protectedTerms',[]):errors.append(ident+': continuous phrase not consumed by word registration: '+word)
                start=0
                while (start:=t['voiceoverText'].find(word,start))>=0:
                    if any(start<b.get('afterChar',0)<start+len(word) for b in t.get('boundaries',[])):
                        errors.append(ident+': planned breath splits continuous phrase: '+word)
                    start+=len(word)
    for item in review.get('findings',[]):
        if item.get('status')!='resolved':errors.append('unresolved finding: '+item.get('description','unknown'))
    return errors

def require_plan_review(plan, plan_path):
    if not plan.get('pronunciationReviewRequired'):return
    name=plan.get('pronunciationReview')
    if not name:raise ValueError('P0 review path required before synthesis')
    path=Path(plan_path).parent/name
    errors=validate(plan,json.loads(path.read_text()))
    if errors:raise ValueError('PRONUNCIATION PREFLIGHT BLOCKED:\n'+'\n'.join(errors))
