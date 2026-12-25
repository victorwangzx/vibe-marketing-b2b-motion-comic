"""Same-speaker recording units; independent from dialogue/editing turns.

Pure standard-library planning and preflight. Does not generate or splice audio.
"""
from copy import deepcopy
import argparse
import json
from pathlib import Path

MODE = 'speaker-continuous-v1'


def build_recordings(dialogue):
    groups = {}
    ids = set()
    for turn in dialogue:
        identity = turn.get('role', turn.get('speaker'))
        text = turn.get('voiceoverText', turn.get('voiceover_text'))
        if not identity or not text or not turn.get('id') or turn['id'] in ids:
            raise ValueError('Unique dialogue ID, role and spoken text required')
        ids.add(turn['id'])
        groups.setdefault(identity, []).append(turn)
    recordings = []
    for index, (role, turns) in enumerate(groups.items(), 1):
        text = ''; segments = []; boundaries = []
        for turn in turns:
            if text:
                text += '\n'
            value = turn.get('voiceoverText', turn.get('voiceover_text'))
            start = len(text); text += value
            segments.append({'turnId': turn['id'], 'startChar': start,
                             'endChar': len(text), 'text': value})
            for boundary in turn.get('boundaries', []):
                mapped = deepcopy(boundary)
                mapped['afterChar'] += start
                boundaries.append(mapped)
        recordings.append({'id': f'R{index:02}', 'role': role,
                           'voiceoverText': text, 'sourceSegments': segments,
                           'boundaries': boundaries})
    return {'recordingMode': MODE, 'dialogueTurns': deepcopy(dialogue),
            'recordings': recordings,
            'status': 'recording-text-only;prepare-P0-and-breath-plan-before-synthesis'}


def require_speaker_recordings(plan):
    """Called by real synthesis guard before any model or voice loading.

    New generation uses recordingPolicyVersion=1. Existing accepted/repair plans
    remain scoped; new policy cannot expand a user-authorized local repair.
    """
    mode = (plan.get('audioOperation') or {}).get('mode')
    if mode in {'silence-only', 'reread-scoped-segment', 'reread-complete-turn'}:
        return
    if plan.get('recordingPolicyVersion') != 1:
        if plan.get('recordingMode') == MODE or (plan.get('executionPolicyVersion', 0) >= 2 and mode == 'generate-complete-turn'):
            raise ValueError('Speaker recording policy version is missing')
        return  # Explicit historical compatibility, not permission for new plans.
    if plan.get('recordingMode') != MODE or not plan.get('dialogueTurns'):
        raise ValueError('New speech requires same-speaker recordings and original dialogueTurns')
    expected = build_recordings(plan['dialogueTurns'])['recordings']
    by_role = {}
    for request in plan.get('turns', []):
        by_role.setdefault(request.get('role'), []).append(request)
    if set(by_role) != {r['role'] for r in expected}:
        raise ValueError('Recording role coverage differs from dialogue')
    for role_recording in expected:
        role = role_recording['role']; requests = by_role[role]
        wanted = role_recording['sourceSegments']
        seen = []
        original = {t['id']: t for t in plan['dialogueTurns']}
        for request in requests:
            segments = request.get('sourceSegments', [])
            if not segments:
                raise ValueError('Recording lacks source-turn mapping')
            text = request.get('voiceoverText', '')
            if text != '\n'.join(s['text'] for s in segments):
                raise ValueError('Actual recording text differs from mapped complete turns')
            cursor = 0
            for segment in segments:
                if segment.get('startChar') != cursor or segment.get('endChar') != cursor + len(segment['text']):
                    raise ValueError('Stale recording character mapping')
                cursor = segment['endChar'] + 1
                seen.append((segment['turnId'], segment['text']))
                source = original.get(segment['turnId'], {})
                for boundary in source.get('boundaries', []):
                    position = segment['startChar'] + boundary['afterChar']
                    matches = [b for b in request.get('boundaries', []) if b['afterChar'] == position]
                    if len(matches) != 1 or any(matches[0].get(k) != boundary.get(k) for k in
                            ('type', 'punctuation', 'targetMs', 'minMs', 'maxMs')):
                        raise ValueError('Recording lost or changed a source-turn breath boundary')
        if seen != [(s['turnId'], s['text']) for s in wanted]:
            raise ValueError('Recording omits, duplicates, reorders or rewrites dialogue turns')
        if len(requests) > 1:
            proof = plan.get('recordingSplits', {}).get(role, {})
            if (proof.get('reason') != 'native-context-limit' or
                    not proof.get('measurementSource') or
                    proof.get('joinedNativeUnits', 0) <= proof.get('nativeLimit', 0) or
                    proof.get('nativeLimit', 0) <= 0):
                raise ValueError('Per-turn fragmentation requires actual native context-limit evidence')


def verify_native_capacity(plan, measure, limit=510):
    """Verify split justification against actual engine G2P, before inference."""
    if plan.get('recordingMode') != MODE:
        return
    for recording in build_recordings(plan['dialogueTurns'])['recordings']:
        requests = [t for t in plan['turns'] if t['role'] == recording['role']]
        if len(requests) > 1:
            count = measure(recording['voiceoverText'])
            proof = plan['recordingSplits'][recording['role']]
            if count <= limit or proof['joinedNativeUnits'] != count or proof['nativeLimit'] != limit:
                raise ValueError('Split justification differs from actual native context measurement')
            segments = recording['sourceSegments']
            best = [len(segments) + 1] * (len(segments) + 1)
            best[-1] = 0
            for start in range(len(segments) - 1, -1, -1):
                for end in range(start + 1, len(segments) + 1):
                    text = '\n'.join(s['text'] for s in segments[start:end])
                    if measure(text) <= limit:
                        best[start] = min(best[start], 1 + best[end])
            if len(requests) != best[0]:
                raise ValueError('Context split is not the minimum number of complete-turn batches')
        if any(measure(t['voiceoverText']) > limit for t in requests):
            raise ValueError('Recording batch exceeds native context; never truncate')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dialogue', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Refusing to overwrite an existing recording plan')
    source = json.loads(args.dialogue.read_text())
    args.out.write_text(json.dumps(build_recordings(source['turns']), ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
