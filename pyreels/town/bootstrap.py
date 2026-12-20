"""
Production 005 v0.7 CINEMA — Master Director & FFmpeg Encoder (director_v7.py)
Renders 1620 frames (54.00s @ 30fps, 1080x1920) synced to the user's real ElevenLabs voiceover!
"""
import argparse
import json
import os
import subprocess
import time
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

from . import geometry
from . import models3d as m
from . import assets003 as a
from . import fonts as eng
from .adapter import TownRenderer
from . import scenes_v7 as sc

ROOT = os.path.dirname(os.path.abspath(__file__))
DURATION = 54.00
FPS = 30


def load_subtitles():
    p = os.path.join(ROOT, "audio_meta_v7.json")
    if not os.path.exists(p):
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f).get("lines", [])


def get_active_caption(lines, t):
    for ln in lines:
        if ln["start"] - 0.06 <= t <= ln["end"] + 0.14:
            words = ln["words"]
            active_i = -1
            for i, w in enumerate(words):
                if w["start"] - 0.05 <= t <= w["end"] + 0.08:
                    active_i = i
                    break
            if active_i == -1 and words:
                active_i = 0 if t < words[0]["start"] else len(words) - 1
            # Chunk into 3-4 word dynamic punchy Shorts captions!
            chunk_sz = 4
            ci = (active_i // chunk_sz) * chunk_sz
            sub_words = words[ci:ci + chunk_sz]
            sub_text = " ".join(w["word"] for w in sub_words)
            return sub_text, active_i - ci
    return "", -1


def setup_engine(width, height, renderer=TownRenderer):
    e = renderer(width=width, height=height, shadow_size=2048)
    for name, verts in (
        ("box", m.make_box(1, 1, 1)),
        ("rbox", m.make_rounded_box(1, 1, 1, r=0.14, segs=3)),
        ("head_round", m.make_rounded_box(1, 1, 1, r=0.29, segs=7)),
        ("cyl", m.make_cylinder(0.5, 1.0, segs=20)),
        ("sphere", m.make_sphere(0.5, stacks=10, slices=16)),
        ("cone", m.make_cone(0.5, 1.0, segs=12)),
        ("wedge", m.make_wedge(1, 1, 1)),
    ):
        e.register_mesh(name, verts)
    for name, verts in geometry.meshes().items():
        e.register_mesh(name, verts)
    for name, verts in sc.ALL_CUSTOM_MESHES.items():
        e.register_mesh(name, verts)

    # Authentic High-Res Pixar/Roblox Character Face Textures (matching head_round UVs!)
    e.register_texture_pil("face_mc_sad", m.make_face_texture((242, 206, 172), "sad", (82, 48, 24)))
    e.register_texture_pil("face_mc_determined", m.make_face_texture((242, 206, 172), "determined", (82, 48, 24)))
    e.register_texture_pil("face_mc_shocked", m.make_face_texture((242, 206, 172), "shocked", (82, 48, 24)))
    e.register_texture_pil("face_mc_smirk", m.make_face_texture((242, 206, 172), "smirk", (82, 48, 24)))
    e.register_texture_pil("face_town1", m.make_face_texture((168, 122, 88), "happy", (52, 34, 20)))
    e.register_texture_pil("face_town2", m.make_face_texture((235, 198, 165), "happy", (48, 76, 104)))
    e.register_texture_pil("face_jock_smirk", m.make_face_texture((225, 185, 150), "smirk", (58, 38, 24)))
    e.register_texture_pil("face_inmate_tough", m.make_face_texture((205, 162, 128), "determined", (48, 32, 20)))

    # 2050 Holographic & Architectural Signboard Textures!
    for sign_key, (label, bg, fg) in a.SIGN_SPECS.items():
        img = Image.new("RGBA", (1024, 256), (*bg, 255))
        d = ImageDraw.Draw(img, "RGBA")
        # Subtle 2050 cyber scanlines + crisp neon border
        for sy in range(0, 256, 6):
            d.line([(0, sy), (1024, sy)], fill=(255, 255, 255, 14), width=1)
        d.rectangle([10, 10, 1014, 246], outline=(*fg, 220), width=6)
        fnt = eng.load_font(96)
        bb = d.textbbox((0, 0), label, font=fnt)
        if (bb[2] - bb[0]) > 920:
            fnt = eng.load_font(72)
            bb = d.textbbox((0, 0), label, font=fnt)
        tx = (1024 - (bb[2] - bb[0])) // 2
        ty = (256 - (bb[3] - bb[1])) // 2 - 8
        d.text((tx, ty), label, font=fnt, fill=(*fg, 255))
        e.register_texture_pil(sign_key, img)

    return e


def save_storyboard(frames_labeled, out_path):
    cols = 4
    rows = (len(frames_labeled) + cols - 1) // cols
    tw, th = frames_labeled[0][1].shape[1], frames_labeled[0][1].shape[0]
    grid = Image.new("RGB", (cols * tw, rows * th), (10, 12, 16))
    draw = ImageDraw.Draw(grid)
    font = eng.load_font(max(16, tw // 22))
    for i, (ts, arr) in enumerate(frames_labeled):
        r, c = divmod(i, cols)
        tile = Image.fromarray(arr)
        grid.paste(tile, (c * tw, r * th))
        draw.rectangle([c * tw + 6, (r + 1) * th - 30, c * tw + 92, (r + 1) * th - 4], fill=(0, 0, 0))
        draw.text((c * tw + 12, (r + 1) * th - 28), f"{ts:05.2f}s", font=font, fill=(240, 245, 255))
    grid.save(out_path, quality=92)
    print(f"Saved storyboard: {out_path}")


