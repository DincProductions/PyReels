"""Automatic Lip Sync — WAV/MP3/OGG, 13 canonical visemes, local spectral formant classifier, transcript alignment, amplitude fallback, coarticulation & JSON cache."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np

# 13 Canonical Viseme Groups
VISEMES = (
    "SIL",  # Silence
    "AA",   # A (father, car)
    "EE",   # E (bed, see)
    "IH",   # I (sit, bit)
    "OH",   # O (go, boat)
    "OU",   # U (boot, food)
    "MBP",  # M / B / P (bilabial closure)
    "FV",   # F / V (labiodental)
    "L",    # L (alveolar lateral)
    "SZ",   # S / Z (sibilant fricative)
    "TD",   # T / D (alveolar stop)
    "KG",   # K / G (velar stop)
    "WQ",   # W / Q (labial-velar rounding)
)

# Viseme -> mouth facial channels (jaw_open, lip_round, lip_pucker, lip_funnel, smile)
VISEME_SHAPES: dict[str, dict[str, float]] = {
    "SIL": {"jaw_open": 0.00, "lip_round": 0.00, "lip_pucker": 0.00, "lip_funnel": 0.00, "smile": 0.00},
    "AA":  {"jaw_open": 0.85, "lip_round": 0.15, "lip_pucker": 0.00, "lip_funnel": 0.10, "smile": 0.10},
    "EE":  {"jaw_open": 0.38, "lip_round": 0.00, "lip_pucker": 0.00, "lip_funnel": 0.00, "smile": 0.72},
    "IH":  {"jaw_open": 0.28, "lip_round": 0.00, "lip_pucker": 0.00, "lip_funnel": 0.00, "smile": 0.45},
    "OH":  {"jaw_open": 0.62, "lip_round": 0.82, "lip_pucker": 0.35, "lip_funnel": 0.65, "smile": 0.00},
    "OU":  {"jaw_open": 0.32, "lip_round": 0.92, "lip_pucker": 0.85, "lip_funnel": 0.70, "smile": 0.00},
    "MBP": {"jaw_open": 0.02, "lip_round": 0.05, "lip_pucker": 0.18, "lip_funnel": 0.00, "smile": 0.00},
    "FV":  {"jaw_open": 0.14, "lip_round": 0.00, "lip_pucker": 0.12, "lip_funnel": 0.15, "smile": 0.12},
    "L":   {"jaw_open": 0.34, "lip_round": 0.05, "lip_pucker": 0.00, "lip_funnel": 0.05, "smile": 0.22},
    "SZ":  {"jaw_open": 0.16, "lip_round": 0.00, "lip_pucker": 0.00, "lip_funnel": 0.00, "smile": 0.48},
    "TD":  {"jaw_open": 0.24, "lip_round": 0.00, "lip_pucker": 0.00, "lip_funnel": 0.00, "smile": 0.18},
    "KG":  {"jaw_open": 0.42, "lip_round": 0.10, "lip_pucker": 0.00, "lip_funnel": 0.08, "smile": 0.05},
    "WQ":  {"jaw_open": 0.22, "lip_round": 0.95, "lip_pucker": 0.92, "lip_funnel": 0.78, "smile": 0.00},
}

_CHAR_TO_VISEME = {
    "a": "AA", "e": "EE", "i": "IH", "y": "IH", "o": "OH", "u": "OU",
    "m": "MBP", "b": "MBP", "p": "MBP",
    "f": "FV", "v": "FV",
    "l": "L", "r": "L",
    "s": "SZ", "z": "SZ", "c": "SZ", "x": "SZ",
    "t": "TD", "d": "TD", "n": "TD",
    "k": "KG", "g": "KG", "h": "KG", "j": "TD",
    "w": "WQ", "q": "WQ",
}


def decode_audio_pcm(audio_path: Path | str, sample_rate: int = 16000) -> np.ndarray:
    """Decode WAV, MP3, or OGG into mono float32 PCM using bundled ffmpeg (no network/API)."""
    p = Path(audio_path).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Audio file not found: {p}")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    pcm = subprocess.check_output(
        [ff, "-v", "error", "-nostdin", "-i", str(p), "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"]
    )
    return np.frombuffer(pcm, dtype="<f4").copy()


def text_to_visemes(text: str) -> list[str]:
    """Rule-based grapheme-to-viseme sequence for transcript-assisted alignment."""
    out: list[str] = []
    cleaned = "".join(ch if ch.isalpha() or ch.isspace() else " " for ch in str(text).lower())
    for word in cleaned.split():
        prev = None
        for ch in word:
            v = _CHAR_TO_VISEME.get(ch)
            if v and v != prev:
                out.append(v)
                prev = v
        out.append("SIL")
    return out or ["SIL"]


@dataclass
class LipSyncTrack:
    fps: float
    duration_s: float
    mode: str  # "spectral_formant" | "text_aligned" | "amplitude_fallback"
    accuracy: str  # "standard_local_spectral" | "high_text_aligned" | "low_amplitude_fallback"
    source: str
    frames: list[dict[str, Any]]  # [{"t": float, "viseme": str, "intensity": float, "weights": {v: w}}]

    def sample(self, t: float, *, speech_intensity: float = 1.0, emotion_scale: float = 1.0) -> dict[str, Any]:
        """Interpolate viseme weights and mouth channels at arbitrary time t (with coarticulation)."""
        if not self.frames or t<0 or t>=self.duration_s:
            return {"viseme": "SIL", "intensity": 0.0, "channels": dict(VISEME_SHAPES["SIL"]), "weights": {"SIL": 1.0}}
        idx = max(0.0, min(float(t) * self.fps, float(len(self.frames) - 1)))
        i0 = int(idx)
        i1 = min(len(self.frames) - 1, i0 + 1)
        u = idx - i0
        f0, f1 = self.frames[i0], self.frames[i1]

        weights: dict[str, float] = {}
        keys = sorted(set(f0["weights"]) | set(f1["weights"]))
        for k in keys:
            w = f0["weights"].get(k, 0.0) * (1.0 - u) + f1["weights"].get(k, 0.0) * u
            if w > 1e-4:
                weights[k] = round(w, 4)

        gain = max(0.0, min(1.5, float(speech_intensity) * float(emotion_scale)))
        channels = {c: 0.0 for c in ("jaw_open", "lip_round", "lip_pucker", "lip_funnel", "smile")}
        for vname, w in weights.items():
            shape = VISEME_SHAPES.get(vname, VISEME_SHAPES["SIL"])
            for c, val in shape.items():
                channels[c] += val * w * gain
        channels = {c: round(min(1.0, max(0.0, v)), 4) for c, v in channels.items()}
        dom = max(weights.items(), key=lambda kv: kv[1])[0] if weights else "SIL"
        intensity = round((f0["intensity"] * (1.0 - u) + f1["intensity"] * u) * gain, 4)
        return {"viseme": dom, "intensity": min(1.0, intensity), "channels": channels, "weights": weights}

    def apply_manual_edits(self, edits: list[dict[str, Any]]) -> None:
        """Override visemes over explicit [start, end] time ranges (manual viseme editing)."""
        for ed in edits:
            t0 = float(ed["start"])
            t1 = float(ed["end"])
            v = str(ed["viseme"]).upper()
            if v not in VISEME_SHAPES:
                raise ValueError(f"Unknown viseme '{v}'. Valid: {VISEMES}")
            inten = float(ed.get("intensity", 0.85))
            for fr in self.frames:
                if t0 <= fr["t"] <= t1:
                    fr["viseme"] = v
                    fr["intensity"] = inten
                    fr["weights"] = {v: 1.0}

    def summary(self) -> dict[str, Any]:
        counts: dict[str, int] = {}
        silent = 0
        for fr in self.frames:
            v = fr["viseme"]
            counts[v] = counts.get(v, 0) + 1
            if v == "SIL":
                silent += 1
        return {
            "source": self.source,
            "mode": self.mode,
            "accuracy": self.accuracy,
            "fps": self.fps,
            "duration_s": round(self.duration_s, 3),
            "frame_count": len(self.frames),
            "silence_ratio": round(silent / max(1, len(self.frames)), 3),
            "viseme_distribution": counts,
        }

    def save_cache(self, path: Path | str) -> Path:
        out = Path(path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "1.2",
            "source": self.source,
            "mode": self.mode,
            "accuracy": self.accuracy,
            "fps": self.fps,
            "duration_s": self.duration_s,
            "frames": self.frames,
        }
        out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return out

    @classmethod
    def load_cache(cls, path: Path | str) -> "LipSyncTrack":
        d = json.loads(Path(path).resolve().read_text(encoding="utf-8-sig"))
        return cls(
            fps=float(d["fps"]),
            duration_s=float(d["duration_s"]),
            mode=str(d["mode"]),
            accuracy=str(d["accuracy"]),
            source=str(d.get("source", "")),
            frames=list(d["frames"]),
        )


def generate_lipsync(
    audio_path: Path | str,
    *,
    fps: float = 30.0,
    transcript: str | None = None,
    fallback_amplitude_only: bool = False,
    coarticulation_window: int = 3,
    silence_threshold: float = 0.06,
) -> LipSyncTrack:
    """Generate a 13-viseme lip sync track from WAV/MP3/OGG audio (100% local, zero API)."""
    if not np.isfinite(fps) or not 0 < fps <= 240:raise ValueError("Invalid analysis fps")
    sr = 16000
    pcm = decode_audio_pcm(audio_path, sample_rate=sr)
    if not len(pcm):raise ValueError("Audio stream is empty")
    duration_s = len(pcm) / float(sr)
    num_frames = max(1, int(round(duration_s * fps)))
    win = 640  # 40ms analysis window

    padded = np.pad(pcm, (win // 2, win // 2))
    hann = np.hanning(win).astype("f4")
    freqs = np.fft.rfftfreq(win, 1.0 / sr)

    rms_arr = np.zeros(num_frames, dtype="f4")
    zcr_arr = np.zeros(num_frames, dtype="f4")
    spectra = np.zeros((num_frames, len(freqs)), dtype="f4")

    for i in range(num_frames):
        start = min(len(padded) - win, round(i * sr / fps))
        seg = padded[start : start + win]
        rms_arr[i] = float(np.sqrt(np.mean(seg * seg)))
        zcr_arr[i] = float(np.mean(seg[:-1] * seg[1:] < 0))
        spectra[i] = np.abs(np.fft.rfft(seg * hann))

    peak = float(np.percentile(rms_arr, 96)) if len(rms_arr) else 1.0
    norm_rms = np.clip(rms_arr / max(peak, 1e-6), 0.0, 1.0)
    flux = np.concatenate([[0.0], np.maximum(0.0, np.diff(norm_rms))])

    raw_weights: list[dict[str, float]] = []

    if fallback_amplitude_only:
        mode = "amplitude_fallback"
        accuracy = "low_amplitude_fallback"
        for i in range(num_frames):
            lvl = float(norm_rms[i])
            if lvl < silence_threshold:
                raw_weights.append({"SIL": 1.0})
            elif lvl < 0.35:
                raw_weights.append({"IH": lvl, "SIL": 1.0 - lvl})
            elif lvl < 0.68:
                raw_weights.append({"OH": 0.4, "AA": 0.6})
            else:
                raw_weights.append({"AA": 1.0})
    elif transcript and transcript.strip():
        mode = "text_aligned"
        accuracy = "high_text_aligned"
        seq = [v for v in text_to_visemes(transcript) if v != "SIL"] or ["AA"]
        active_indices = [i for i in range(num_frames) if float(norm_rms[i]) >= silence_threshold]
        vis_map: dict[int, str] = {}
        if active_indices:
            for k, fi in enumerate(active_indices):
                si = min(len(seq) - 1, int(k * len(seq) / max(1, len(active_indices))))
                vis_map[fi] = seq[si]
        for i in range(num_frames):
            if i not in vis_map:
                raw_weights.append({"SIL": 1.0})
            else:
                raw_weights.append({vis_map[i]: 1.0})
    else:
        mode = "spectral_formant"
        accuracy = "standard_local_spectral"
        def band(lo: float, hi: float) -> np.ndarray:
            return spectra[:, (freqs >= lo) & (freqs < hi)].mean(axis=1) + 1e-8

        b_low = band(120, 420)     # OU / OH / WQ / MBP fundamental
        b_f1 = band(420, 950)      # AA / OH first formant
        b_f2_mid = band(950, 1900) # L / AA / KG
        b_f2_hi = band(1900, 3200) # EE / IH
        b_fric = band(3200, 7500)  # SZ / FV / TD fricatives

        for i in range(num_frames):
            lvl = float(norm_rms[i])
            if lvl < silence_threshold:
                raw_weights.append({"SIL": 1.0})
                continue
            tot = float(b_low[i] + b_f1[i] + b_f2_mid[i] + b_f2_hi[i] + b_fric[i])
            r_low, r_f1, r_mid, r_hi, r_fr = b_low[i] / tot, b_f1[i] / tot, b_f2_mid[i] / tot, b_f2_hi[i] / tot, b_fric[i] / tot
            zcr = float(zcr_arr[i])
            flx = float(flux[i])

            # Classify into 13 viseme probabilities using acoustic cues
            scores: dict[str, float] = {
                "AA": float(r_f1 * 1.4 + r_mid * 0.6) * lvl,
                "EE": float(r_hi * 1.5 + r_mid * 0.4) * (1.0 - r_low),
                "IH": float(r_hi * 1.1 + r_f1 * 0.4) * (0.8 - 0.3 * lvl),
                "OH": float(r_low * 1.1 + r_f1 * 0.9) * lvl,
                "OU": float(r_low * 1.6) * (1.0 - r_hi),
                "MBP": float(max(0.0, flx * 2.2) * (1.0 - r_fr)) if lvl < 0.35 else 0.02,
                "FV": float(r_fr * 1.2) * (0.45 if zcr < 0.28 else 0.15),
                "L": float(r_mid * 1.2) * (1.0 - r_fr),
                "SZ": float(r_fr * 1.9 + zcr * 1.1) if zcr > 0.22 else float(r_fr * 0.5),
                "TD": float(flx * 1.8 + r_fr * 0.8) if flx > 0.12 else 0.02,
                "KG": float(flx * 1.5 + r_mid * 0.7) if flx > 0.10 else 0.02,
                "WQ": float(r_low * 1.3 * (1.0 - r_f1)) if lvl < 0.55 else 0.02,
            }
            s_sum = sum(max(0.0, v) for v in scores.values()) or 1.0
            # Keep top-3 co-active visemes normalized
            top3 = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:3]
            t_sum = sum(max(0.0, v) for _, v in top3) or 1.0
            raw_weights.append({k: round(max(0.0, v) / t_sum, 4) for k, v in top3 if v > 0})

    # Coarticulation smoothing across neighboring frames
    half = max(0, coarticulation_window // 2)
    frames: list[dict[str, Any]] = []
    for i in range(num_frames):
        merged: dict[str, float] = {}
        w_tot = 0.0
        for j in range(max(0, i - half), min(num_frames, i + half + 1)):
            kern = 1.0 / (1.0 + abs(j - i))
            w_tot += kern
            for vk, vw in raw_weights[j].items():
                merged[vk] = merged.get(vk, 0.0) + vw * kern
        normed = {vk: round(float(vw) / max(1e-6, float(w_tot)), 4) for vk, vw in merged.items() if float(vw) / max(1e-6, float(w_tot)) > 0.02}
        dom = max(normed.items(), key=lambda kv: kv[1])[0] if normed else "SIL"
        frames.append(
            {
                "t": round(i / float(fps), 4),
                "viseme": dom,
                "intensity": round(float(norm_rms[i]), 4),
                "weights": normed or {"SIL": 1.0},
            }
        )

    return LipSyncTrack(
        fps=float(fps),
        duration_s=float(duration_s),
        mode=mode,
        accuracy=accuracy,
        source=str(Path(audio_path).name),
        frames=frames,
    )
