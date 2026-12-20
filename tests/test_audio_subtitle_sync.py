"""Tests for multi-shot demo audio bundling, 3D asset/material render wiring, and audio-subtitle sync drift (ms)."""
from __future__ import annotations

import json
import unittest
import wave
from pathlib import Path

import numpy as np

from pyreels.schema import validate_project
from pyreels.subtitles import composite_subtitles_2d

ROOT = Path(__file__).resolve().parents[1]
DEMO_DIR = ROOT / "demos" / "flat_cel_hybrid_v15"
DEMO_JSON = DEMO_DIR / "project.json"
ASSETS_PROOF_JSON = ROOT / "demos" / "assets3d_proof_v151" / "project.json"


def _detect_audio_onset_ms(pcm: np.ndarray, sr: int, search_start_s: float, search_end_s: float, win_ms: float = 10.0) -> float:
    """Detect the first active speech frame (RMS > 0.02) within [search_start_s, search_end_s] in ms."""
    win_n = max(1, int(sr * (win_ms / 1000.0)))
    i0 = max(0, int(search_start_s * sr))
    i1 = min(len(pcm), int(search_end_s * sr))
    seg = pcm[i0:i1]
    for offset in range(0, max(1, len(seg) - win_n), win_n):
        rms = float(np.sqrt(np.mean(seg[offset : offset + win_n] ** 2)))
        if rms > 0.02:
            return (i0 + offset) / float(sr) * 1000.0
    return search_start_s * 1000.0


def _detect_subtitle_onset_ms(raw: dict, search_start_s: float, search_end_s: float, step_ms: float = 10.0) -> float:
    """Detect the exact millisecond when subtitle pixels become active in [search_start_s, search_end_s]."""
    blank = np.zeros((320, 180, 3), dtype=np.uint8)
    t_ms = search_start_s * 1000.0
    end_ms = search_end_s * 1000.0
    while t_ms <= end_ms:
        out = composite_subtitles_2d(blank, raw, t_ms / 1000.0)
        if int(out.max()) > 20:
            return t_ms
        t_ms += step_ms
    return end_ms


class TestAudioSubtitleSyncAndAssetsWiring(unittest.TestCase):
    def test_multishot_demo_audio_bundled_and_sync_drift_in_ms(self):
        self.assertTrue(DEMO_JSON.is_file(), f"Missing demo project: {DEMO_JSON}")
        raw = json.loads(DEMO_JSON.read_text(encoding="utf-8-sig"))
        rep = validate_project(raw, project_dir=DEMO_DIR, check_files=True)
        self.assertTrue(rep["valid"], rep["errors"])

        audio_rel = raw.get("audio")
        self.assertIsNotNone(audio_rel, "Multi-shot demo must declare a bundled relative 'audio' path")
        audio_path = (DEMO_DIR / audio_rel).resolve()
        self.assertTrue(audio_path.is_file(), f"Bundled audio file missing: {audio_path}")

        with wave.open(str(audio_path), "rb") as wf:
            sr = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
        pcm = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
        audio_dur_s = len(pcm) / float(sr)
        timeline_dur_s = sum(float(s["duration"]) for s in raw["shots"])
        self.assertAlmostEqual(audio_dur_s, timeline_dur_s, delta=0.05)

        # Measure per-shot audio onset vs subtitle pixel onset drift in milliseconds
        drifts_ms: list[float] = []
        acc_s = 0.0
        for s in raw["shots"]:
            d = float(s["duration"])
            t_audio_ms = _detect_audio_onset_ms(pcm, sr, acc_s, acc_s + min(0.5, d))
            t_sub_ms = _detect_subtitle_onset_ms(raw, acc_s, acc_s + min(0.5, d))
            drifts_ms.append(abs(t_audio_ms - t_sub_ms))
            acc_s += d

        max_drift_ms = max(drifts_ms)
        mean_drift_ms = sum(drifts_ms) / len(drifts_ms)
        # Strict sync threshold: <= 35 ms (sub-frame at 30 FPS is 33.3 ms)
        self.assertLessEqual(
            max_drift_ms,
            35.0,
            f"Audio-subtitle sync drift exceeded 35 ms: per_shot={drifts_ms} ms, mean={mean_drift_ms:.2f} ms",
        )

    def test_procedural_assets3d_and_pbr_materials_validate(self):
        self.assertTrue(ASSETS_PROOF_JSON.is_file())
        raw = json.loads(ASSETS_PROOF_JSON.read_text(encoding="utf-8-sig"))
        rep = validate_project(raw, project_dir=ASSETS_PROOF_JSON.parent, check_files=True)
        self.assertTrue(rep["valid"], rep["errors"])


if __name__ == "__main__":
    unittest.main()
