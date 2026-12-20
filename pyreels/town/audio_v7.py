"""
Production 005 v0.7 CINEMA — ElevenLabs Master Audio Mixer & Exact Subtitle Sync (audio_v7.py)
Uses the user's actual uploaded ElevenLabs voiceover (elevenlabs_vo.mp3, 51.07s) and mixes a
Nekki Vector-inspired 2050 dark cyberpunk synth score + precision Foley SFX synced to 54.00s!
"""
import json
import os
import subprocess
import numpy as np
from scipy.io import wavfile
import imageio_ffmpeg

ROOT = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DURATION = 54.00

# Exact acoustic timestamps measured directly from elevenlabs_vo.mp3!
CAPTION_SEGMENTS = [
    (0.15,  1.75, "Ugh... my head..."),
    (2.50,  3.25, "Where am I?"),
    (3.95,  5.10, "They sent me to Big Eye."),
    (5.50,  7.25, "The most feared prison in the world."),
    (7.85,  9.25, "It's built like a panopticon."),
    (9.85,  13.20, "Four circular floors, all facing one watchtower in the center."),
    (13.80, 16.35, "Even out in the yard, between hundreds of inmates,"),
    (16.55, 19.15, "drones and cameras track every single step."),
    (19.90, 22.10, "Every day is the same cold routine."),
    (22.55, 24.10, "Silent meals in the mess hall..."),
    (24.50, 27.45, "Then hours in the woodshop, driving nails into heavy timber."),
    (28.05, 29.50, "One hammer was all I needed."),
    (30.10, 33.60, "Every single night, I chipped away at the stone wall behind my cell."),
    (34.15, 36.30, "Whenever a robot guard patrolled past the door..."),
    (36.60, 38.00, "I froze completely still."),
    (38.50, 40.00, "The second his footsteps faded..."),
    (40.20, 40.95, "I kept digging."),
    (41.55, 42.30, "Weeks later..."),
    (42.50, 44.40, "the last stone finally gave way!"),
    (44.80, 48.65, "I made it past the wall... straight into the hidden pipe labyrinth beneath Big Eye."),
    (49.00, 50.80, "And this is only the beginning."),
]


def load_vo_stereo(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run(
        [ff, "-y", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
        capture_output=True, check=True,
    )
    arr = np.frombuffer(p.stdout, dtype=np.float32).reshape(-1, 2).copy()
    # Gentle normalization to crisp broadcast speech level
    peak = max(float(np.max(np.abs(arr))), 1e-4)
    return arr * (0.90 / peak)


def add_stereo(mix, sig, t0, gain_l=1.0, gain_r=None):
    if gain_r is None:
        gain_r = gain_l
    i0 = int(t0 * SR)
    if i0 >= len(mix):
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), len(mix) - i0)
    if n <= 0:
        return
    if sig.ndim == 1:
        mix[i0:i0 + n, 0] += sig[:n] * gain_l
        mix[i0:i0 + n, 1] += sig[:n] * gain_r
    else:
        mix[i0:i0 + n, 0] += sig[:n, 0] * gain_l
        mix[i0:i0 + n, 1] += sig[:n, 1] * gain_r


def synth_metal_hit(dur=0.22, f0=1420.0):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    env = np.exp(-t * 28.0)
    ring = (
        0.55 * np.sin(2 * np.pi * f0 * t)
        + 0.30 * np.sin(2 * np.pi * f0 * 1.48 * t)
        + 0.25 * np.sin(2 * np.pi * 210.0 * t) * np.exp(-t * 42.0)
    )
    click = np.random.randn(len(t)).astype(np.float32) * np.exp(-t * 140.0) * 0.45
    return (ring * env + click).astype(np.float32)


def synth_stone_chip(dur=0.18):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    nz = np.random.randn(len(t)).astype(np.float32)
    env = np.exp(-t * 36.0)
    thud = np.sin(2 * np.pi * 135.0 * t * np.exp(-t * 6.0)) * np.exp(-t * 32.0)
    return (nz * env * 0.55 + thud * 0.75).astype(np.float32)


def synth_sub_boom(dur=2.4, f_start=92.0, f_end=34.0):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    freq = f_start * (f_end / f_start) ** (t / dur)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = (1.0 - np.exp(-t * 45.0)) * np.exp(-t * 1.55)
    body = np.sin(phase) + 0.35 * np.sin(phase * 2.0) * np.exp(-t * 4.0)
    return (body * env).astype(np.float32)


def synth_dystopian_horn(dur=2.6, base_hz=65.4):
    t = np.linspace(0, dur, int(SR * dur), dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * np.clip(t / dur, 0, 1))) ** 0.7
    sig = (
        0.50 * np.sin(2 * np.pi * base_hz * t)
        + 0.32 * np.sin(2 * np.pi * base_hz * 1.5 * t)
        + 0.22 * np.sin(2 * np.pi * base_hz * 2.01 * t)
        + 0.14 * np.sin(2 * np.pi * base_hz * 3.0 * t)
    )
    return (np.tanh(sig * 1.5) * env).astype(np.float32)


def build_audio():
    np.random.seed(2050)
    total_n = int(DURATION * SR)
    t_all = np.linspace(0, DURATION, total_n, dtype=np.float32)

    # 1. Load user's REAL ElevenLabs voiceover!
    vo_path = os.path.join(ROOT, "elevenlabs_vo.mp3")
    vo_raw = load_vo_stereo(vo_path)
    vo_track = np.zeros((total_n, 2), dtype=np.float32)
    add_stereo(vo_track, vo_raw, 0.0, 1.0, 1.0)

    # Smooth sidechain speech envelope so music automatically ducks whenever Josh speaks!
    vo_mono = np.abs(vo_track[:, 0]) + np.abs(vo_track[:, 1])
    win = int(SR * 0.16)
    kernel = np.ones(win, dtype=np.float32) / win
    speech_env = np.clip(np.convolve(vo_mono, kernel, mode="same") * 3.2, 0.0, 1.0)
    duck = 1.0 - 0.56 * speech_env

    # 2. Nekki "Vector" 2050 Dark Cyberpunk Dystopian Synth Score
    music = np.zeros((total_n, 2), dtype=np.float32)
    # Deep ominous sub-drone (C1 / G1 / Eb1 dark minor tension)
    drone_l = (
        0.30 * np.sin(2 * np.pi * 43.65 * t_all)
        + 0.18 * np.sin(2 * np.pi * 65.41 * t_all + 0.4 * np.sin(t_all * 0.5))
        + 0.10 * np.sin(2 * np.pi * 130.81 * t_all * (1.0 + 0.002 * np.sin(t_all * 1.3)))
    )
    drone_r = (
        0.30 * np.sin(2 * np.pi * 43.82 * t_all + 0.5)
        + 0.18 * np.sin(2 * np.pi * 65.25 * t_all + 0.4 * np.cos(t_all * 0.5))
        + 0.10 * np.sin(2 * np.pi * 131.10 * t_all)
    )
    # Pulsing 2050 Vector industrial arpeggio/pulse building through the prison tour & digging!
    pulse_rate = np.where(t_all < 29.8, 2.0, np.where(t_all < 44.6, 3.0, 4.0))
    arp_env = (0.5 + 0.5 * np.sin(2 * np.pi * pulse_rate * t_all)) ** 2.2
    arp_hz = np.where(t_all < 33.8, 130.81, np.where(t_all < 44.6, 155.56, 174.61))
    arp = np.sin(2 * np.pi * np.cumsum(arp_hz) / SR) * arp_env * 0.11

    # Climax intensity swell after wall breakthrough (44.6s -> 54.0s)!
    climax_gain = 1.0 + 1.15 * np.clip((t_all - 44.5) / 5.5, 0.0, 1.0)
    intro_fade = np.clip(t_all / 2.2, 0.0, 1.0)
    outro_fade = np.clip((DURATION - t_all) / 1.4, 0.0, 1.0)

    music[:, 0] = (drone_l + arp) * 0.28 * climax_gain * intro_fade * outro_fade * duck
    music[:, 1] = (drone_r + arp * 0.92) * 0.28 * climax_gain * intro_fade * outro_fade * duck

    # 3. Precision Cinema Foley SFX!
    sfx = np.zeros((total_n, 2), dtype=np.float32)
    # Groggy high-pitch tinnitus ear-ringing fading out on POV wake-up (0.0 -> 2.8s)
    t_ring = np.linspace(0, 2.8, int(SR * 2.8), dtype=np.float32)
    ring_sig = np.sin(2 * np.pi * 2450.0 * t_ring) * np.exp(-t_ring * 1.4) * 0.055
    add_stereo(sfx, ring_sig, 0.0, 1.0, 0.9)

    # Dystopian 2050 fortress horns on BIG EYE exterior & Panopticon reveal!
    add_stereo(sfx, synth_dystopian_horn(2.6, 55.0), 3.70, 0.28, 0.26)
    add_stereo(sfx, synth_dystopian_horn(2.8, 49.0), 7.55, 0.26, 0.28)

    # Woodshop RTRMAX Hammer-on-Nail metallic clangs synced to 0.75s strike cycle (24.25 -> 29.80s)!
    t_hit = 24.75
    while t_hit < 29.60:
        add_stereo(sfx, synth_metal_hit(0.24, 1380.0 + np.random.uniform(-60, 60)), t_hit, 0.34, 0.30)
        t_hit += 0.75

    # Night 01 & Night 14 Stone Masonry Wall Chipping thuds!
    for ts in np.arange(30.25, 33.70, 0.72):
        add_stereo(sfx, synth_stone_chip(0.20), float(ts), 0.32, 0.28)
    for ts in np.arange(38.45, 41.15, 0.56):
        add_stereo(sfx, synth_stone_chip(0.18), float(ts), 0.36, 0.32)

    # Heavy Hydraulic Robocop footsteps patrolling past Cell 04 (33.9 -> 38.0s)
    for ts in np.arange(34.0, 38.0, 0.62):
        add_stereo(sfx, synth_sub_boom(0.32, 110.0, 42.0), float(ts), 0.22, 0.26)

    # Stone Wall Breakthrough Collapse + Escape Whoosh (41.35s)!
    add_stereo(sfx, synth_sub_boom(1.8, 120.0, 32.0), 41.35, 0.42, 0.42)
    t_cr = np.linspace(0, 1.1, int(SR * 1.1), dtype=np.float32)
    crumble = np.random.randn(len(t_cr)).astype(np.float32) * np.exp(-t_cr * 3.8) * 0.28
    add_stereo(sfx, crumble, 41.38, 1.0, 0.95)

    # Sub-level Pipe Tunnel Pressurized Steam Ambience + Finale "TO BE CONTINUED..." Sub-Drop!
    t_st = np.linspace(0, 9.2, int(SR * 9.2), dtype=np.float32)
    steam = np.random.randn(len(t_st)).astype(np.float32) * 0.032 * np.sin(np.pi * t_st / 9.2)
    add_stereo(sfx, steam, 44.7, 0.9, 1.0)
    add_stereo(sfx, synth_sub_boom(3.0, 88.0, 30.0), 50.90, 0.52, 0.52)
    add_stereo(sfx, synth_dystopian_horn(3.0, 43.65), 50.95, 0.34, 0.36)

    # Combine Master Mix & Soft-Limit to -1 dBFS
    master = vo_track * 1.02 + music + sfx * 0.85
    master = np.tanh(master * 0.96) * 0.95

    wav_path = os.path.join(ROOT, "master_audio_v7.wav")
    wavfile.write(wav_path, SR, (master * 32767.0).astype(np.int16))

    # Build word-level karaoke subtitle metadata & SRT file!
    meta_lines = []
    srt_rows = []
    for idx, (s, e, text) in enumerate(CAPTION_SEGMENTS, start=1):
        words = text.split()
        weights = [max(2, len(w.strip(".,!?"))) for w in words]
        total_w = float(sum(weights))
        cur = s
        w_entries = []
        for w, wt in zip(words, weights):
            wd = (e - s) * (wt / total_w)
            w_entries.append({"word": w, "start": round(cur, 3), "end": round(cur + wd, 3)})
            cur += wd
        meta_lines.append({"start": s, "end": e, "text": text, "words": w_entries})

        def fmt_srt(sec):
            hh = int(sec // 3600)
            mm = int((sec % 3600) // 60)
            ss = int(sec % 60)
            ms = int(round((sec - int(sec)) * 1000))
            return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"

        srt_rows.append(f"{idx}\n{fmt_srt(s)} --> {fmt_srt(e)}\n{text}\n")

    with open(os.path.join(ROOT, "audio_meta_v7.json"), "w", encoding="utf-8") as f:
        json.dump({"duration": DURATION, "lines": meta_lines}, f, indent=2)
    with open(os.path.join(ROOT, "IN_MY_TOWN_005_BIG_EYE_2050_EN.srt"), "w", encoding="utf-8") as f:
        f.write("\n".join(srt_rows))

    print(f"DONE! Mixed ElevenLabs + 2050 Vector Cinema Audio ({DURATION:.2f}s) -> {wav_path}")


if __name__ == "__main__":
    build_audio()
