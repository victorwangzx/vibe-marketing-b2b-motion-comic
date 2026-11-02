#!/usr/bin/env python3
"""Synthesize continuous role turns and edit only aligned punctuation silence."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
from pathlib import Path

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')

import jieba
import numpy as np
import soundfile as sf
from kokoro import KPipeline
from pypinyin import load_phrases_dict
from kokoro_segments import configure_offline_first, DEFAULT_PRONUNCIATION_LEXICON
from breath_boundary_preflight import require_boundary_lock
from kokoro_native_clock import validate_clock, token_interval_samples, require_unmodified_pause_controls

RATE = 24000
BLOCK = 120
THRESHOLD = 0.0006


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def acoustic_controls_match(metadata, plan, turn=None):
    """A duration/token experiment is not the ordinary voice/text cache entry."""
    return (metadata.get('nativePauseControl') == plan.get('nativePauseControl')
            and metadata.get('prosodyBoundaries', []) == (turn or {}).get('prosodyBoundaries', []))



def spans(mask):
    padded = np.r_[False, mask, False].astype(np.int8)
    edges = np.flatnonzero(np.diff(padded))
    return list(zip(edges[::2], edges[1::2]))


def quiet_spans(audio):
    rms = np.array([np.sqrt(np.mean(audio[i:i + BLOCK] ** 2)) for i in range(0, len(audio), BLOCK)])
    return [(int(a * BLOCK), min(len(audio), int(b * BLOCK))) for a, b in spans(rms < THRESHOLD)]


def edge_bounds(audio):
    active = np.flatnonzero(np.abs(audio) >= 0.002)
    if not len(active):
        raise ValueError('silent role turn')
    # Keep 20ms of low-level edge material; it is never treated as removable silence.
    return max(0, int(active[0]) - 480), min(len(audio), int(active[-1]) + 481)


def synthesize(plan, root):
    require_unmodified_pause_controls(plan)
    require_boundary_lock(plan)
    configure_offline_first(False)
    overrides = json.loads(DEFAULT_PRONUNCIATION_LEXICON.read_text())
    overrides.update(plan.get('pronunciationOverrides', {}))
    protected = sorted({word for turn in plan['turns'] for word in turn.get('protectedTerms', [])}, key=len, reverse=True)
    for word in [*overrides, *protected]:
        jieba.add_word(word, freq=1000000000)
    load_phrases_dict({word: [[p] for p in values] for word, values in overrides.items()})
    pipeline = KPipeline(lang_code='z', repo_id='hexgrad/Kokoro-82M')
    native_g2p = pipeline.g2p
    english = plan.get('englishPhonemes', {})
    def mapped_g2p(text):
        phonemes, tokens = native_g2p(text)
        for word, reading in english.items():
            phonemes = re.sub(r'(?<![A-Za-z])' + re.escape(word) + r'(?![A-Za-z])', lambda _: reading, phonemes)
        return phonemes, tokens
    pipeline.g2p = mapped_g2p
    raw_dir = root / f"assets/audio/raw_v{plan.get('audioRevision', '1.1')}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    for turn in plan['turns']:
        expected_phonemes, _ = pipeline.g2p(turn['voiceoverText'])
        if turn.get('expectedPhonemes') is not None and expected_phonemes != turn['expectedPhonemes']:
            raise ValueError(f"actual G2P differs from reviewed target for {turn['id']}; refusing model inference")
        if len(expected_phonemes) > 510:
            raise ValueError(f"Kokoro continuous turn exceeds native phoneme context: {turn['id']} ({len(expected_phonemes)} > 510). Refusing silent truncation; resolve the passage strategy before synthesis.")
        path = raw_dir / f"{turn['id']}_{turn['role']}.wav"
        meta_path = path.with_suffix('.json')
        pronunciation_profile = {word:reading for word,reading in english.items() if word in turn['voiceoverText']}
        chinese_profile = {word: reading for word, reading in overrides.items() if word in turn['voiceoverText']}
        protected_profile = sorted(word for word in protected if word in turn['voiceoverText'])
        if path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text())
            if acoustic_controls_match(meta, plan, turn) and meta['text'] == turn['voiceoverText'] and meta.get('phonemes') == expected_phonemes and meta['voice'] == turn['voice'] and meta['speed'] == turn['speed'] and meta.get('englishPhonemes', {}) == pronunciation_profile and meta.get('pronunciationOverrides', {}) == chinese_profile and meta.get('protectedTerms', []) == protected_profile and meta['sha256'] == digest(path):
                print(f"reuse {turn['id']}", flush=True)
                continue
            raise ValueError(f'immutable raw asset conflict: {path}')
        matching = []
        for old_meta in (root / 'assets/audio').glob(f"raw_v*/{turn['id']}_{turn['role']}.json"):
            previous = json.loads(old_meta.read_text())
            old_wav = old_meta.with_suffix('.wav')
            if acoustic_controls_match(previous, plan, turn) and previous['text'] == turn['voiceoverText'] and previous.get('phonemes') == expected_phonemes and previous['voice'] == turn['voice'] and previous['speed'] == turn['speed'] and previous.get('englishPhonemes', {}) == pronunciation_profile and previous.get('pronunciationOverrides', {}) == chinese_profile and previous.get('protectedTerms', []) == protected_profile and previous['sha256'] == digest(old_wav):
                matching.append((old_wav, previous))
        if matching:
            old_wav, previous = matching[-1]
            shutil.copy2(old_wav, path)
            previous.update(rawFile=str(path), reusedFrom=str(old_wav))
            meta_path.write_text(json.dumps(previous, ensure_ascii=False, indent=2)+'\n')
            print(f"reuse matched turn {turn['id']}", flush=True)
            continue
        results = list(pipeline(turn['voiceoverText'], voice=turn['voice'], speed=turn['speed'], split_pattern=None))
        if len(results) != 1 or results[0].graphemes != turn['voiceoverText']:
            raise ValueError(f"TTS turn was chunked/truncated: {turn['id']}")
        result = results[0]
        if result.phonemes != expected_phonemes:
            raise ValueError(f"Kokoro phoneme output differs from full input: {turn['id']}; refusing truncated audio")
        audio = result.audio.detach().cpu().numpy().reshape(-1)
        durations = result.pred_dur.tolist()
        filtered = [symbol for symbol in result.phonemes if symbol in pipeline.model.vocab]
        if len(durations) != len(filtered) + 2:
            raise ValueError('native timing shape mismatch')
        timing = []
        for boundary in turn['boundaries']:
            # Prefix conversion must be proven against the actual full-turn phonemes.
            prefix = turn['voiceoverText'][:boundary['afterChar']]
            prefix_ps, _ = pipeline.g2p(prefix)
            if not result.phonemes.startswith(prefix_ps):
                timing.append(dict(boundary, nativeAnchorSec=None, alignmentError='G2P prefix differs; needs alignment review'))
                continue
            count = sum(symbol in pipeline.model.vocab for symbol in prefix_ps)
            anchor = sum(durations[:count + 1]) / 40
            symbols = [symbol for symbol in result.phonemes if symbol in pipeline.model.vocab]
            pause_index = count if count and symbols[count-1] in ',.;:!?' else (count+1 if count<len(symbols) and symbols[count]==' ' else None)
            pause_range = list(token_interval_samples(durations, pause_index)) if pause_index is not None else None
            timing.append(dict(boundary, nativeAnchorSec=anchor, nativeAnchorTokenIndex=count, nativePauseTokenRangeSamples=pause_range))
        sf.write(path, audio, RATE, subtype='FLOAT')
        meta = dict(id=turn['id'], text=turn['voiceoverText'], voice=turn['voice'], speed=turn['speed'], englishPhonemes=pronunciation_profile, pronunciationOverrides=chinese_profile, protectedTerms=protected_profile, sampleRate=RATE, durationSec=len(audio)/RATE, rawFile=str(path), sha256=digest(path), phonemes=result.phonemes, durations=durations, boundaries=timing)
        meta['timingBasis'] = validate_clock(meta, len(audio), RATE)
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(dict(turn=turn['id'], durationSec=meta['durationSec'], file=str(path)), ensure_ascii=False), flush=True)


def normalize(plan_path, plan, root, review_name='breath-review.json'):
    require_unmodified_pause_controls(plan)
    require_boundary_lock(plan, plan_path)
    pieces, turns_out, all_boundaries, all_edits, warnings = [], [], [], [], []
    cursor = 0
    for turn in plan['turns']:
        path = root / f"assets/audio/raw_v{plan.get('audioRevision', '1.1')}/{turn['id']}_{turn['role']}.wav"
        meta = json.loads(path.with_suffix('.json').read_text())
        native_by_position = {b['afterChar']: b for b in meta['boundaries']}
        meta['boundaries'] = [dict(b, **{k:v for k,v in native_by_position[b['afterChar']].items() if k in ('nativeAnchorSec', 'alignmentError', 'nativeAnchorTokenIndex', 'nativePauseTokenRangeSamples')}) for b in turn['boundaries']]
        raw, rate = sf.read(path, dtype='float32')
        if rate != RATE or raw.ndim != 1 or digest(path) != meta['sha256']:
            raise ValueError('raw sample/checksum drift')
        expected_clock = validate_clock(meta, len(raw), rate)
        if meta.get('timingBasis') != expected_clock:
            raise ValueError('Legacy/unvalidated subtitle-offset clock cannot drive new audio edits; annotate the raw decoder clock first')
        start, end = edge_bounds(raw)
        quiet = quiet_spans(raw)
        if meta.get('verifiedPauseWindows'):
            raise ValueError('Retired manual low-energy pause annotations are not production-safe')
        used, edits = set(), []
        for bi, b in enumerate(meta['boundaries'][:-1]):
            anchor = b.get('nativeAnchorSec')
            if anchor is None:
                warnings.append(dict(turnId=turn['id'], afterChar=b['afterChar'], reason=b['alignmentError']))
                continue
            anchor_sample = int(anchor * RATE)
            pause_domain = b.get('nativePauseTokenRangeSamples')
            if pause_domain is None:
                warnings.append(dict(turnId=turn['id'], afterChar=b['afterChar'], reason='no native pause search domain; no waveform-only insertion permitted'))
                continue
            previous_anchor = meta['boundaries'][bi-1].get('nativeAnchorSec') if bi else None
            next_anchor = meta['boundaries'][bi+1].get('nativeAnchorSec')
            lower_bound = int((previous_anchor + anchor) / 2 * RATE) if previous_anchor is not None else start
            upper_bound = int((next_anchor + anchor) / 2 * RATE) if next_anchor is not None else end
            available = lambda a,z: a >= max(lower_bound,pause_domain[0]) and z <= min(upper_bound,pause_domain[1]) and not any(a <= ez and z >= ea for ea,ez,*_ in edits)
            # The standard repair retains a 10ms guard at both ends, so a
            # shorter span is not a usable replacement candidate.  Excluding
            # it here lets a nearby, longer verified quiet span be selected
            # instead of falsely reporting an "uncertain" pause.
            candidates = [(i, a, z) for i, (a, z) in enumerate(quiet) if i not in used and a >= start and z <= end and available(a,z) and z-a >= 600 and abs((a+z)/2-anchor_sample) <= RATE * .5]
            if not candidates:
                # A low-energy consonant/tone tail is not an editable pause.
                # Do not manufacture silence from short amplitude-only probes.
                context = b.get('context', turn['voiceoverText'][max(0, b['afterChar'] - 6):b['afterChar']])
                warnings.append(dict(turnId=turn['id'], afterChar=b['afterChar'], context=context, reason='no verified punctuation silence near native anchor; retained unchanged'))
                continue
            i, a, z = min(candidates, key=lambda item: abs((item[1]+item[2])/2-anchor_sample))
            used.add(i)
            # Retain both 10ms boundaries of the quiet interval, preserving transitions.
            a += 240
            z -= 240
            if z <= a or np.max(np.abs(raw[a:z])) > .006:
                warnings.append(dict(turnId=turn['id'], afterChar=b['afterChar'], reason='uncertain quiet speech/breath; retained unchanged'))
                continue
            before = (z-a)/RATE * 1000
            replacement = max(0, int(b['targetMs']/1000 * RATE) - 480)
            edits.append((a, z, replacement, b, before,240,240))
        edits.sort(key=lambda item:item[0])
        retained = []
        source_cursor, out_cursor = start, 0
        measured = []
        for a, z, replacement, b, before,guard_before,guard_after in edits:
            if a < source_cursor:
                raise ValueError(f'overlapping punctuation edits: {turn["id"]} afterChar {b["afterChar"]}, raw={a}:{z}, cursor={source_cursor}')
            part = raw[source_cursor:a]
            retained.append(part)
            out_cursor += len(part)
            out_start = cursor + out_cursor - guard_before
            retained.append(np.zeros(replacement, np.float32))
            context = b.get('context', turn['voiceoverText'][max(0, b['afterChar'] - 6):b['afterChar']])
            # An insertion-only repair has no removable source slice.  Its
            # provenance is the already-verified low-energy probe around the
            # native phoneme boundary, not an empty array.
            evidence = raw[a:z] if z > a else raw[max(0, a - 96):min(len(raw), a + 96)]
            edit = dict(turnId=turn['id'], afterChar=b['afterChar'], punctuation=b['punctuation'], context=context, type=b['type'], rawStartSample=a, rawEndSample=z, beforeMs=before+(guard_before+guard_after)/RATE*1000, afterMs=(replacement+guard_before+guard_after)/RATE*1000, outputStartSample=out_start, outputEndSample=out_start+replacement+guard_before+guard_after, h3FrameRange=[math.floor(out_start/RATE*24), math.ceil((out_start+replacement+guard_before+guard_after)/RATE*24)], rawFile=str(path), rawSha256=meta['sha256'], silenceRms=float(np.sqrt(np.mean(evidence ** 2))), silencePeak=float(np.max(np.abs(evidence))), insertionOnly=(a==z))
            all_edits.append(edit)
            measured.append(dict(turnId=turn['id'], afterChar=b['afterChar'], actualMs=edit['afterMs'], outputStartSample=edit['outputStartSample'], outputEndSample=edit['outputEndSample'], normalSpeedPass=False, method='native phoneme prefix plus verified quiet interval'))
            out_cursor += replacement
            source_cursor = z
        retained.append(raw[source_cursor:end])
        processed = np.concatenate(retained)
        # Terminal tail + next head carry 20ms guards each; the whole handoff is 400ms.
        terminal = turn['boundaries'][-1]
        inserted_tail = int((terminal['targetMs'] - (40 if turn['handoff']['nextRole'] != 'end' else 20))/1000 * RATE)
        turn_start = cursor
        speech_end = cursor + len(processed) - 480
        pieces.extend([processed, np.zeros(inserted_tail, np.float32)])
        measured.append(dict(turnId=turn['id'], afterChar=terminal['afterChar'], actualMs=terminal['targetMs'], outputStartSample=speech_end, outputEndSample=speech_end+int(terminal['targetMs']/1000*RATE), normalSpeedPass=False, method='edge-preserving terminal/handoff silence, shared interval'))
        for i, (a, z) in enumerate(quiet):
            if i not in used and a > start and z < end and (z-a)/RATE > .25:
                warnings.append(dict(turnId=turn['id'], rawStartSec=a/RATE, rawEndSec=z/RATE, durationMs=(z-a)/RATE*1000, reason='unmatched internal quiet interval; needs listening'))
        all_boundaries.extend(measured)
        out_path = root / f"assets/audio/{turn['id']}_{turn['role']}_气口整理_v{plan.get('audioRevision', '1.1')}.wav"
        sf.write(out_path, processed, RATE, subtype='FLOAT')
        turns_out.append(dict(id=turn['id'], role=turn['role'], voice=turn['voice'], text=turn['displayText'], startSec=turn_start/RATE, spokenEndSec=speech_end/RATE, endSec=(cursor+len(processed)+inserted_tail)/RATE, file=str(out_path), rawFile=str(path), edgeTrimSamples=[start,len(raw)-end], nativeTimingUnreviewed=True))
        cursor += len(processed) + inserted_tail
    # A repair must not silently publish a new audition which drops an already
    # required user boundary merely because synthesis or silence search failed.
    for turn in plan['turns']:
        for pos in turn.get('userRequiredBoundaries', []):
            found = next((b for b in all_boundaries if b['turnId'] == turn['id'] and b['afterChar'] == pos), None)
            target = next(b for b in turn['boundaries'] if b['afterChar'] == pos)
            if found is None or not target['minMs'] <= found['actualMs'] <= target['maxMs']:
                raise ValueError(f"Unmet required user breath boundary: {turn['id']} afterChar={pos}; refusing audition export")
    combined = np.concatenate(pieces)
    master_stem = plan.get('masterFileStem') or f"{root.name}_完整对白_气口试听"
    if Path(master_stem).name != master_stem or master_stem in ('', '.', '..'):
        raise ValueError('masterFileStem must be a non-empty filename stem, not a path')
    output = root / f"renders/review/{master_stem}_v{plan.get('audioRevision', '1.1')}.wav"
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output, combined, RATE, subtype='FLOAT')
    report = dict(schemaVersion=1, status='audition_pending_review', planSha256=digest(plan_path), masterSha256=digest(output), candidateMaster=str(output), normalSpeedListeningPassed=False, reviewer=None, mouthSlicesDerived=False, sampleRate=RATE, durationSec=len(combined)/RATE, silenceOnlyEdits=None, voicedSamplesUnchanged=None, retainedSampleProvenance='Recorded retained ranges only; does not establish that removed ranges were non-speech', unresolvedUnexpectedPauses=warnings, turns=turns_out, boundaries=all_boundaries, silenceEdits=all_edits)
    qa = root / 'qa/audio'
    qa.mkdir(parents=True, exist_ok=True)
    if Path(review_name).name != review_name:
        raise ValueError('review_name must be a filename, not a path')
    (qa/review_name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(audio=str(output), durationSec=report['durationSec'], edits=len(all_edits), reviewItems=len(warnings), frozen=False),ensure_ascii=False),flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', required=True)
    parser.add_argument('--root', required=True)
    parser.add_argument('--normalize-only', action='store_true')
    parser.add_argument('--review-name', default='breath-review.json')
    args = parser.parse_args()
    root = Path(args.root)
    plan_path = Path(args.plan)
    plan = json.loads(plan_path.read_text())
    if not args.normalize_only:
        from pronunciation_preflight import require_plan_review
        require_plan_review(plan, plan_path)
        synthesize(plan, root)
    normalize(plan_path, plan, root, args.review_name)


if __name__ == '__main__':
    main()
