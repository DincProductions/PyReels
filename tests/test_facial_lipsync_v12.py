"""Phase C tests: Facial Animation Engine (21 channels, layering, posture, paint_v2) and Automatic Lip Sync (13 visemes, WAV/MP3, cache, manual edit)."""
from __future__ import annotations

import math
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from pyreels.facial import (
    EMOTION_PRESETS,
    FacialState,
    compose_facial_state,
    emotion_body_modifiers,
    paint_face_v2,
    sample_facial_track,
    to_legacy_face,
)
from pyreels.lipsync import VISEMES, LipSyncTrack, generate_lipsync

ROOT = Path(__file__).resolve().parents[1]
VOICE_MP3 = ROOT / "projects" / "town" / "elevenlabs_vo.mp3"


def _make_test_wav(path: Path, dur: float = 1.0, sr: int = 16000) -> Path:
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    # 0.0-0.2s silence, 0.2-0.5s low vowel (350Hz), 0.5-0.8s high fricative+vowel (2400Hz), 0.8-1.0s silence
    sig = np.zeros_like(t)
    m1 = (t >= 0.2) & (t < 0.5)
    m2 = (t >= 0.5) & (t < 0.8)
    sig[m1] = 0.6 * np.sin(2 * math.pi * 350 * t[m1]) + 0.3 * np.sin(2 * math.pi * 700 * t[m1])
    sig[m2] = 0.5 * np.sin(2 * math.pi * 2400 * t[m2]) + 0.25 * np.sin(2 * math.pi * 4800 * t[m2])
    pcm = (np.clip(sig, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


class TestFacialAnimationV12(unittest.TestCase):
    def test_simultaneous_fear_speaking_blinking_and_gaze(self):
        state = compose_facial_state(
            {"fear": 0.85},
            blink=0.9,
            gaze=(0.45, -0.15),
            lip_channels={"jaw_open": 0.72, "lip_round": 0.4},
        )
        self.assertGreater(state.fear, 0.7)
        self.assertGreater(state.blink, 0.85)
        self.assertAlmostEqual(state.gaze_x, 0.45, places=3)
        self.assertGreater(state.jaw_open, 0.65)
        morphs = state.to_morph_targets()
        self.assertGreater(morphs["eyeBlinkLeft"], 0.85)
        self.assertGreater(morphs["jawOpen"], 0.65)

    def test_smooth_transitions_posture_coupling_and_paint_v2(self):
        f0 = compose_facial_state({"neutral": 1.0})
        f1 = compose_facial_state({"crying": 0.9}, wink_left=1.0)
        mid = sample_facial_track([(0.0, f0), (1.0, f1)], 0.5)
        self.assertAlmostEqual(mid.crying, f1.crying * 0.5, places=2)

        mods = emotion_body_modifiers(f1)
        self.assertGreater(mods["spine_pitch"], 0.1)
        self.assertGreater(mods["breath_rate"], 1.2)

        legacy = to_legacy_face(f1)
        self.assertLess(legacy.smile, 0.0)

        img = paint_face_v2(f1, anatomy={"brow_shape": "thick", "eye_size": 1.1, "nose_size": 1.0})
        self.assertEqual(img.size, (768, 768))


class TestLipSyncV12(unittest.TestCase):
    def test_spectral_text_aligned_fallback_cache_and_manual_edits(self):
        self.assertEqual(len(VISEMES), 13)
        with tempfile.TemporaryDirectory() as tmp:
            wav = _make_test_wav(Path(tmp) / "speech.wav")

            # 1. Spectral formant mode
            tr = generate_lipsync(wav, fps=30.0)
            self.assertEqual(tr.mode, "spectral_formant")
            self.assertEqual(tr.sample(0.05)["viseme"], "SIL")
            self.assertNotEqual(tr.sample(0.35)["viseme"], "SIL")
            self.assertGreater(tr.sample(0.35)["channels"]["jaw_open"], 0.05)

            # 2. Transcript-aligned mode
            tr_txt = generate_lipsync(wav, fps=30.0, transcript="Wait, who is there?")
            self.assertEqual(tr_txt.mode, "text_aligned")
            self.assertEqual(tr_txt.accuracy, "high_text_aligned")

            # 3. Explicit low-accuracy amplitude fallback mode
            tr_fb = generate_lipsync(wav, fps=30.0, fallback_amplitude_only=True)
            self.assertEqual(tr_fb.mode, "amplitude_fallback")
            self.assertEqual(tr_fb.accuracy, "low_amplitude_fallback")

            # 4. Cache save/load + manual viseme edits
            cache_p = tr.save_cache(Path(tmp) / "lipsync.json")
            reloaded = LipSyncTrack.load_cache(cache_p)
            self.assertEqual(len(reloaded.frames), len(tr.frames))
            reloaded.apply_manual_edits([{"start": 0.3, "end": 0.45, "viseme": "MBP", "intensity": 0.9}])
            self.assertEqual(reloaded.sample(0.37)["viseme"], "MBP")

    def test_elevenlabs_mp3_direct_lipsync(self):
        if not VOICE_MP3.is_file():
            self.skipTest("elevenlabs_vo.mp3 not present")
        tr = generate_lipsync(VOICE_MP3, fps=30.0)
        summary = tr.summary()
        self.assertGreater(summary["duration_s"], 1.0)
        self.assertGreater(len(summary["viseme_distribution"]), 3)


if __name__ == "__main__":
    unittest.main()
