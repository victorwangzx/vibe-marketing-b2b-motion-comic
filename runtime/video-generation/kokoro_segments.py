#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from kokoro import KPipeline
from pypinyin import load_phrases_dict
import jieba


DEFAULT_REPO = "hexgrad/Kokoro-82M"
DEFAULT_SR = 24000
DEFAULT_LOCAL_MODEL_DIR = Path(__file__).resolve().parent / "models" / "kokoro-82m-current"
DEFAULT_PRONUNCIATION_LEXICON = Path(__file__).resolve().parent / "chinese-pronunciation-overrides.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate segmented Kokoro voiceover and timing metadata.")
    parser.add_argument("--request", required=True, help="JSON file with segments, voice, speed, gap_seconds, fps.")
    parser.add_argument("--out-wav", required=True, help="Combined output wav path.")
    parser.add_argument("--out-meta", required=True, help="Timing metadata JSON path.")
    parser.add_argument("--segments-dir", help="Optional directory for per-segment wav files.")
    parser.add_argument("--online", action="store_true", help="Allow Hugging Face network checks/downloads. Default is offline-first.")
    return parser.parse_args()


def configure_offline_first(allow_online: bool) -> dict[str, Any]:
    """Prefer the fixed local Kokoro cache and avoid slow HF network probes."""
    model_dir = Path(os.environ.get("KOKORO_LOCAL_MODEL_DIR", DEFAULT_LOCAL_MODEL_DIR)).expanduser()
    required = [
        model_dir / "config.json",
        model_dir / "kokoro-v1_0.pth",
        model_dir / "voices" / "zm_yunyang.pt",
    ]
    missing = [str(path) for path in required if not path.exists()]

    if not allow_online:
        if missing:
            raise RuntimeError(
                "Kokoro offline-first cache is incomplete. Missing:\n"
                + "\n".join(f"- {path}" for path in missing)
                + "\nRun with --online once to populate the cache, or update "
                + f"KOKORO_LOCAL_MODEL_DIR / {DEFAULT_LOCAL_MODEL_DIR}."
            )
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

    return {
        "offlineFirst": not allow_online,
        "localModelDir": str(model_dir),
        "hfHubOffline": os.environ.get("HF_HUB_OFFLINE", ""),
    }


def audio_from_result(result: Any) -> np.ndarray:
    audio = getattr(result, "audio", None)
    if audio is None and isinstance(result, tuple):
        audio = result[-1]
    if audio is None:
        raise RuntimeError(f"No audio returned from Kokoro: {result!r}")
    if hasattr(audio, "detach"):
        audio = audio.detach().cpu().numpy()
    return np.asarray(audio, dtype=np.float32)


def synthesize_segment(pipeline: KPipeline, text: str, voice: str, speed: float) -> np.ndarray:
    chunks = []
    for result in pipeline(text, voice=voice, speed=speed, split_pattern=None):
        chunks.append(audio_from_result(result))
    if not chunks:
        raise RuntimeError(f"No audio generated for segment: {text}")
    return np.concatenate(chunks)


def main() -> None:
    args = parse_args()
    cache_info = configure_offline_first(args.online)
    request_path = Path(args.request)
    request = json.loads(request_path.read_text(encoding="utf-8"))
    segments = request.get("segments") or request.get("lines") or []
    if not segments:
        raise SystemExit("request must include non-empty segments or lines")

    voice = request.get("voice", "zm_yunyang")
    speed = float(request.get("speed", 1.0))
    gap_seconds = float(request.get("gap_seconds", 0.08))
    fps = int(request.get("fps", 30))
    repo_id = request.get("repo_id", DEFAULT_REPO)
    lang_code = request.get("lang_code", "z")
    pronunciation_overrides: dict[str, list[str]] = {}
    if DEFAULT_PRONUNCIATION_LEXICON.exists():
        shared_overrides = json.loads(DEFAULT_PRONUNCIATION_LEXICON.read_text(encoding="utf-8"))
        if not isinstance(shared_overrides, dict):
            raise RuntimeError("shared pronunciation lexicon must be a JSON object")
        pronunciation_overrides.update(shared_overrides)
    request_overrides = request.get("pronunciation_overrides", {})
    if not isinstance(request_overrides, dict):
        raise RuntimeError("pronunciation_overrides must map phrases to pinyin syllable lists")
    pronunciation_overrides.update(request_overrides)

    if pronunciation_overrides:
        phrase_dict = {}
        for phrase, readings in pronunciation_overrides.items():
            if not isinstance(readings, list) or len(phrase) != len(readings):
                raise RuntimeError(f"Invalid pronunciation override for {phrase!r}")
            phrase_dict[str(phrase)] = [[str(reading)] for reading in readings]
            jieba.add_word(str(phrase))
        load_phrases_dict(phrase_dict)

    out_wav = Path(args.out_wav)
    out_meta = Path(args.out_meta)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    out_meta.parent.mkdir(parents=True, exist_ok=True)

    segments_dir = Path(args.segments_dir) if args.segments_dir else None
    if segments_dir:
        segments_dir.mkdir(parents=True, exist_ok=True)

    pipeline = KPipeline(lang_code=lang_code, repo_id=repo_id)
    gap = np.zeros(int(DEFAULT_SR * gap_seconds), dtype=np.float32)
    parts: list[np.ndarray] = []
    timings = []
    cursor_seconds = 0.0
    cursor_frame = 0

    for index, raw in enumerate(segments):
        seg_id = str(raw.get("id", f"s{index + 1}"))
        text = str(raw.get("text", "")).strip()
        if not text:
            raise RuntimeError(f"Empty text for segment {seg_id}")

        audio = synthesize_segment(pipeline, text, voice=voice, speed=speed)
        audio_seconds = len(audio) / DEFAULT_SR
        include_gap = index < len(segments) - 1
        scene_seconds_raw = audio_seconds + (gap_seconds if include_gap else float(request.get("tail_seconds", 0.12)))
        frames = max(int(request.get("min_frames", 1)), math.ceil(scene_seconds_raw * fps))
        scene_seconds = frames / fps

        if segments_dir:
            sf.write(segments_dir / f"{index + 1:02d}_{seg_id}.wav", audio, DEFAULT_SR)

        timings.append(
            {
                "index": index,
                "id": seg_id,
                "text": text,
                "voice": voice,
                "speed": speed,
                "audioSeconds": round(audio_seconds, 3),
                "sceneSeconds": round(scene_seconds, 3),
                "frames": frames,
                "startSeconds": round(cursor_seconds, 3),
                "endSeconds": round(cursor_seconds + scene_seconds, 3),
                "startFrame": cursor_frame,
                "endFrame": cursor_frame + frames,
            }
        )
        cursor_seconds += scene_seconds
        cursor_frame += frames
        parts.append(audio)
        if include_gap:
            parts.append(gap)

    combined = np.concatenate(parts)
    sf.write(out_wav, combined, DEFAULT_SR)
    payload = {
        "engine": "kokoro",
        "repo_id": repo_id,
        "cache": cache_info,
        "voice": voice,
        "speed": speed,
        "sampleRate": DEFAULT_SR,
        "fps": fps,
        "gapSeconds": gap_seconds,
        "sharedPronunciationLexicon": str(DEFAULT_PRONUNCIATION_LEXICON),
        "pronunciationOverrides": pronunciation_overrides,
        "durationSeconds": round(len(combined) / DEFAULT_SR, 3),
        "totalFrames": cursor_frame,
        "segments": timings,
    }
    out_meta.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "audio": str(out_wav), "meta": str(out_meta), "durationSeconds": payload["durationSeconds"], "totalFrames": cursor_frame, "cache": cache_info}, ensure_ascii=False))


if __name__ == "__main__":
    main()
