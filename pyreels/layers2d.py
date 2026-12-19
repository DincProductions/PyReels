"""2D layer system: word-highlighted captions, titles, lower-thirds, counters, image overlays, and 2D motion-graphics mode."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .schema import check_safe_path


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    size = max(10, int(size))
    for cand in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(cand).is_file():
            try:
                return ImageFont.truetype(cand, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _parse_color(val: Any, default: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    if isinstance(val, str) and val.startswith("#") and len(val) in (7, 9):
        r = int(val[1:3], 16)
        g = int(val[3:5], 16)
        b = int(val[5:7], 16)
        a = int(val[7:9], 16) if len(val) == 9 else 255
        return (r, g, b, a)
    if isinstance(val, (list, tuple)) and len(val) in (3, 4):
        vals = [int(v * 255) if isinstance(v, float) and v <= 1.0 else int(v) for v in val]
        return (vals[0], vals[1], vals[2], vals[3] if len(vals) == 4 else 255)
    return default


def _draw_layer(im: Image.Image, layer: dict[str, Any], local_t: float, base_dir: Path | None) -> None:
    start = float(layer.get("start", 0.0))
    end = float(layer.get("end", 1e9))
    if not (start <= local_t <= end):
        return

    w, h = im.size
    draw = ImageDraw.Draw(im, "RGBA")
    ltype = layer.get("type")

    if ltype == "karaoke_caption":
        text = str(layer.get("text", "")).strip()
        if not text:
            return
        words = text.split()
        dur = max(0.05, end - start)
        progress = min(0.999, max(0.0, (local_t - start) / dur))
        active_idx = int(progress * len(words))
        emphasis = {str(x).lower() for x in (layer.get("emphasis") or [])}
        ft = _load_font(round(w * 0.062))
        y_center = int(h * float(layer.get("y", 0.72)))
        hi_col = _parse_color(layer.get("highlight_color"), (255, 218, 64, 255))
        base_col = _parse_color(layer.get("color"), (250, 252, 255, 255))

        # Word-wrap into lines inside 82% safe width
        lines: list[list[tuple[int, str]]] = [[]]
        for idx, word in enumerate(words):
            cand = " ".join([w0 for _, w0 in lines[-1]] + [word])
            if lines[-1] and draw.textlength(cand, font=ft) > w * 0.82:
                lines.append([])
            lines[-1].append((idx, word))

        line_h = int(w * 0.085)
        y0 = y_center - int((len(lines) - 1) * line_h * 0.5)
        stroke = max(2, round(w * 0.008))
        for li, row in enumerate(lines):
            full = " ".join(w0 for _, w0 in row)
            x = (w - draw.textlength(full, font=ft)) * 0.5
            y = y0 + li * line_h
            for idx, word in row:
                is_hot = idx == active_idx or word.strip(".,!?").lower() in emphasis
                col = hi_col if is_hot else base_col
                draw.text((round(x), round(y)), word, font=ft, fill=col, stroke_width=stroke, stroke_fill=(8, 10, 18, 255))
                x += draw.textlength(word + " ", font=ft)

    elif ltype == "title":
        text = str(layer.get("text", "")).strip()
        if not text:
            return
        ft = _load_font(round(w * 0.068))
        y = int(h * float(layer.get("y", 0.18)))
        tw = draw.textlength(text, font=ft)
        pad_x, pad_y = int(w * 0.04), int(w * 0.025)
        bg = _parse_color(layer.get("bg_color"), (10, 14, 26, 210))
        fg = _parse_color(layer.get("color"), (255, 255, 255, 255))
        x0 = max(int(w * 0.05), int((w - tw) * 0.5) - pad_x)
        x1 = min(int(w * 0.95), int((w + tw) * 0.5) + pad_x)
        draw.rounded_rectangle([x0, y - pad_y, x1, y + int(w * 0.08) + pad_y], radius=14, fill=bg)
        draw.text((w * 0.5, y + int(w * 0.04)), text, font=ft, fill=fg, anchor="mm")

    elif ltype == "lower_third":
        title = str(layer.get("title", "")).strip()
        sub = str(layer.get("subtitle", "")).strip()
        y = int(h * float(layer.get("y", 0.78)))
        x = int(w * 0.06)
        bw = int(w * 0.76)
        bh = int(w * 0.14)
        accent = _parse_color(layer.get("accent_color"), (86, 235, 206, 255))
        draw.rounded_rectangle([x, y, x + bw, y + bh], radius=10, fill=(10, 14, 24, 215))
        draw.rectangle([x, y, x + max(6, int(w * 0.015)), y + bh], fill=accent)
        ft1 = _load_font(round(w * 0.042))
        ft2 = _load_font(round(w * 0.030))
        draw.text((x + int(w * 0.04), y + int(bh * 0.2)), title, font=ft1, fill=(255, 255, 255, 255))
        if sub:
            draw.text((x + int(w * 0.04), y + int(bh * 0.58)), sub, font=ft2, fill=(195, 208, 224, 255))

    elif ltype == "counter":
        v0 = float(layer.get("from", 0))
        v1 = float(layer.get("to", 100))
        dur = max(0.05, end - start)
        u = min(1.0, max(0.0, (local_t - start) / dur))
        val = v0 + (v1 - v0) * u
        fmt = f"{int(round(val))}" if float(v0).is_integer() and float(v1).is_integer() else f"{val:.1f}"
        label = f"{layer.get('prefix', '')}{fmt}{layer.get('suffix', '')}"
        ft = _load_font(round(w * 0.11))
        y = int(h * float(layer.get("y", 0.30)))
        col = _parse_color(layer.get("color"), (86, 235, 206, 255))
        draw.text((w * 0.5, y), label, font=ft, fill=col, anchor="mm", stroke_width=max(2, round(w * 0.01)), stroke_fill=(8, 10, 18, 255))

    elif ltype == "image" and base_dir is not None and layer.get("src"):
        ok, _, resolved = check_safe_path(str(layer["src"]), base_dir)
        if ok and resolved and resolved.is_file():
            ov = Image.open(resolved).convert("RGBA")
            target_w = max(16, int(w * float(layer.get("width", 0.4))))
            target_h = max(16, int(round(target_w * ov.height / float(max(1, ov.width)))))
            ov = ov.resize((target_w, target_h), Image.Resampling.LANCZOS)
            opacity = min(1.0, max(0.0, float(layer.get("opacity", 1.0))))
            if opacity < 0.999:
                a = ov.getchannel("A").point(lambda p: int(p * opacity))
                ov.putalpha(a)
            px = int(w * float(layer.get("x", 0.5)) - target_w * 0.5)
            py = int(h * float(layer.get("y", 0.45)) - target_h * 0.5)
            im.alpha_composite(ov, (px, py))


def composite_project_layers(
    frame_rgb: np.ndarray,
    project_data: dict[str, Any],
    t: float,
    *,
    base_dir: Path | None = None,
) -> np.ndarray:
    """Composite global and active shot 2D layers onto an RGB uint8 frame."""
    im = Image.fromarray(frame_rgb).convert("RGBA")
    # Global layers
    for layer in project_data.get("layers", []) or []:
        _draw_layer(im, layer, t, base_dir)
    # Active shot layers
    acc = 0.0
    for s in project_data.get("shots", []):
        d = float(s.get("duration", 0))
        if acc <= t <= acc + d or s is project_data["shots"][-1]:
            local_t = max(0.0, t - acc)
            for layer in s.get("layers", []) or []:
                _draw_layer(im, layer, local_t, base_dir)
            break
        acc += d
    return np.asarray(im.convert("RGB"), dtype=np.uint8)


def render_motion_graphics_frame(
    project_data: dict[str, Any],
    t: float,
    width: int,
    height: int,
    *,
    base_dir: Path | None = None,
) -> np.ndarray:
    """Render a 3D-characterless 2D motion-graphics frame with animated gradient background + 2D layers."""
    ys = np.linspace(0.0, 1.0, height, dtype="f4")[:, None]
    xs = np.linspace(0.0, 1.0, width, dtype="f4")[None, :]
    wave = 0.5 + 0.5 * math.sin(t * 1.4)
    r = np.clip((16 + 24 * ys + 18 * wave * xs), 0, 255).astype(np.uint8)
    g = np.clip((20 + 36 * (1.0 - ys) + 22 * (1.0 - wave) * xs), 0, 255).astype(np.uint8)
    b = np.broadcast_to(np.clip((38 + 68 * ys + 34 * wave), 0, 255).astype(np.uint8), (height, width))
    bg = np.stack([r, g, b], axis=-1)
    return composite_project_layers(bg, project_data, t, base_dir=base_dir)
