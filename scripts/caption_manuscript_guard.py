"""Bind displayed cue text to actual Markdown manuscript; never fall back to speech.
Requires ## Dxx and **正文** blocks. Checks text identity, not editorial accuracy.
"""
import hashlib,re
from pathlib import Path

def require_manuscript(timeline):
 binding=timeline.get('displayManuscript')
 if not binding:raise ValueError('Explicit displayManuscript binding required')
 f=Path(binding['file'])
 if hashlib.sha256(f.read_bytes()).hexdigest()!=binding['sha256']:raise ValueError('Display manuscript SHA changed')
 raw=f.read_text(encoding='utf-8');expected={}
 for m in re.finditer(r'^## (D\d+)\b[^\n]*\n(.*?)(?=^## |\Z)',raw,re.M|re.S):
  b=re.search(r'\*\*正文\*\*\s*\n\s*([^\n]+)',m.group(2))
  if not b:raise ValueError('Missing manuscript body '+m.group(1))
  if m.group(1) in expected:raise ValueError('Duplicate manuscript turn')
  expected[m.group(1)]=b.group(1).strip()
 actual={}
 for c in timeline['captions']:actual[c['turnId']]=actual.get(c['turnId'],'')+c['text']
 if not expected or actual!=expected:raise ValueError('Rendered captions differ from actual display manuscript')
 return {'passed':True,'file':str(f.resolve()),'sha256':binding['sha256'],'turnCount':len(expected),'cueCount':len(timeline['captions']),'scope':'literal display manuscript equality; no speech fallback or editorial acceptance'}
