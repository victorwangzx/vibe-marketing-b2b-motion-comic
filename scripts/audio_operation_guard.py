"""Separate silence edits from speech generation before any model is loaded."""
import hashlib
from pathlib import Path

MODES={'generate-complete-turn','reread-complete-turn','reread-scoped-segment','silence-only'}
def require_synthesis_operation(plan):
    from speaker_recording_plan import require_speaker_recordings
    require_speaker_recordings(plan)
    from breath_notation import require_notation
    require_notation(plan)
    require_repair_route(plan)
    op=plan.get('audioOperation')
    if op is None:
        return  # Historical callers remain readable; new/revised repair plans declare the route.
    mode=op.get('mode')
    if mode not in MODES:
        raise ValueError('Unknown audioOperation mode; diagnostic split trials are not production synthesis')
    if mode=='silence-only':
        raise ValueError('SILENCE-ONLY: model inference is forbidden. Use existing WAVs through --normalize-only with original path/SHA locks or the reviewed-boundary editor, then verify_pcm_pause_edit.py.')
    if mode=='reread-scoped-segment':
        import unicodedata
        if op.get('repairStage')!='post-mouth-animation' or not op.get('userScopeEvidence'):
            raise ValueError('Scoped reread requires explicit late-stage user authorization')
        scopes={r['id']:r for r in op.get('scopes',[])}
        for turn in plan['turns']:
            row=scopes.get(turn['id'],{});text=row.get('originalVoiceoverText','');span=row.get('sourceTextRange',[])
            if len(span)!=2 or not 0<=span[0]<span[1]<=len(text) or span==[0,len(text)]:raise ValueError('Scoped reread must identify a strict original-turn subset')
            normalize=lambda v: ''.join(c for c in v if not unicodedata.category(c).startswith('P') and not c.isspace())
            if normalize(text[span[0]:span[1]])!=normalize(turn['voiceoverText']):raise ValueError('Scoped repair changed selected spoken words')
            if row.get('boundaryEvidence',{}).get('status')!='verified-nonspeech' or not row.get('boundaryEvidence',{}).get('sourceReport'):raise ValueError('Scoped splice boundaries need actual confirmed nonspeech evidence')
    if mode in {'reread-complete-turn','reread-scoped-segment'}:
        baselines=op.get('baselines',[])
        if not baselines:
            raise ValueError('Whole-turn reread needs the prior waveform and actual voice-reference provenance')
        for b in baselines:
            file=Path(b['file'])
            if hashlib.sha256(file.read_bytes()).hexdigest()!=b.get('sha256'):
                raise ValueError('Reread baseline hash changed')
            if not b.get('voiceReferenceSha256') or plan.get('voiceReferenceIndices',{}).get(b.get('voice'))!=b.get('voiceReferenceIndex'):
                raise ValueError('Reread must bind the prior actual reference, not only a voice name')

def require_normalization_operation(plan,root):
    """A pure pause edit can consume existing raw WAVs but never synthesize replacements."""
    require_repair_route(plan)
    op=plan.get('audioOperation') or {}
    if op.get('mode')!='silence-only':return
    baselines={b['id']:b for b in op.get('baselines',[])}
    for turn in plan['turns']:
        b=baselines.get(turn['id'])
        if not b:raise ValueError('Silence edit needs every original turn baseline')
        expected=Path(root)/f"assets/audio/raw_v{plan.get('audioRevision','1.1')}/{turn['id']}_{turn['role']}.wav"
        if Path(b['file']).resolve()!=expected.resolve() or hashlib.sha256(expected.read_bytes()).hexdigest()!=b.get('sha256'):
            raise ValueError('Silence-edit original WAV path/SHA changed')


def require_repair_route(record):
    """Declared audible speech defects cannot be repaired by changing silence."""
    repair=record.get('repairDiagnosis', {})
    defect=repair.get('defectClass')
    if defect in {'voiced-tail-artifact','mispronunciation','speech-restart','voiced-distortion'}:
        mode=(record.get('audioOperation') or {}).get('mode',record.get('mode'))
        if mode=='silence-only':
            raise ValueError('VOICED-DEFECT: silence editing cannot repair a voiced tail; reread the complete turn with the locked reference and inspect the tail before adding PCM silence.')
        if repair.get('acousticPadding') or repair.get('tokenStretching'):
            raise ValueError('VOICED-DEFECT: do not repeat rejected acoustic padding/token stretching on the affected reread.')
