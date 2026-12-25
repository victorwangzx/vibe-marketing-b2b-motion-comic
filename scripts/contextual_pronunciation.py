"""Context-specific risk coverage before synthesis; never certifies audible reading."""
import json,re
from pathlib import Path

def require_contextual_risks(plan, registry=None):
 if plan.get('executionPolicyVersion',1)<2:return
 if not all(plan.get(k) is True for k in ['pronunciationReviewRequired','lexicalContractRequired','protectedContinuityRequired']):raise ValueError('New synthesis requires P0, lexical and protected-continuity checks')
 registry=Path(registry or Path(__file__).with_name('speech-wording-optimizations.json'));terms={x['term'] for x in json.loads(registry.read_text())['entries']}
 checked=0
 for turn in plan['turns']:
  text=turn['voiceoverText'];rows=turn.get('contextualRiskReview',[])
  for word in sorted(terms):
   for match in re.finditer(re.escape(word),text):
    found=[r for r in rows if r.get('word')==word and r.get('startChar')==match.start() and r.get('contextText')==text]
    if len(found)!=1:raise ValueError(turn['id']+': context-specific risk review missing: '+word)
    r=found[0]
    if r.get('decision')!='retain-with-contextual-reading' or not r.get('reason') or not r.get('lexicalPinyin') or not r.get('surfacePinyin'):raise ValueError('Resolve actual wording/reading before synthesis: '+word)
    # Normative suffix and tone-sandhi distinction, not a blanket AA first-syllable-neutral rule.
    if word=='影子' and (r['lexicalPinyin']!=['ying3','zi5'] or r['surfacePinyin']!=['ying3','zi5']):raise ValueError('影子 is ying3 zi5; noun suffix neutral, not two third tones')
    if word=='找找' and r.get('readingBasis')=='all-reduplicated-verbs-first-neutral':raise ValueError('No universal first-neutral rule for verb reduplication')
    target=next((x for x in turn.get('pronunciationTargets',[]) if x.get('word')==word),None)
    if not target or target.get('surfacePinyin')!=r['surfacePinyin']:raise ValueError('Risk review was not consumed by actual pronunciation target: '+word)
    checked+=1
  for word in turn.get('mustLinkTerms',[]):
   for match in re.finditer(re.escape(word),text):
    if any(match.start()<b.get('afterChar',0)<match.end() for b in turn.get('boundaries',[])):raise ValueError('Breath splits intact term: '+word)
 return {'checkedRiskOccurrences':checked,'scope':'P0 context/actual target coverage; no listening verdict'}
