"""PyReels v1.5.1 Chromium-Grade 2D Subtitle & Caption Engine.

Delivers browser/CSS-caliber typography for YouTube Shorts:
- 3x supersampled anti-aliased vector rendering with Gaussian drop shadows,
  thick crisp outlines, balanced multi-line wrapping, active-word spring pop,
  vibrant per-word color cycling, and optional rounded glass/neon pills.
- Optional real headless Chromium/Edge HTML+CSS rendering backend when
  ``backend="chromium"`` is explicitly requested and Chrome/Edge is installed
  (gracefully falls back to the 3x supersampled engine when unavailable).
"""
from __future__ import annotations

import html
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SUBTITLE_PRESETS: dict[str, dict[str, Any]] = {
    "hormozi_pop": {
        "description": "ALL-CAPS ultra-bold white with thick black outline, soft shadow, active-word 1.15x pop & vibrant color cycle.",
        "uppercase": True,
        "font_scale": 0.068,
        "text_color": (255, 255, 255, 255),
        "outline_color": (10, 12, 18, 255),
        "outline_px": 0.0085,
        "shadow_color": (0, 0, 0, 210),
        "shadow_blur": 0.010,
        "shadow_offset": (0.0, 0.007),
        "active_colors": [
            (74, 222, 128, 255),   # neon green
            (250, 204, 21, 255),   # bright yellow
            (56, 189, 248, 255),   # electric cyan
            (244, 114, 182, 255),  # vivid magenta
            (192, 132, 252, 255),  # vibrant purple
        ],
        "active_pop": 1.15,
        "active_pill": False,
        "box_bg": None,
        "max_words_per_line": 3,
        "y": 0.76,
    },
    "clean_cinematic": {
        "description": "Bold white sentence-case with crisp outline and soft Gaussian drop shadow in lower-third safe zone.",
        "uppercase": False,
        "font_scale": 0.052,
        "text_color": (255, 255, 255, 255),
        "outline_color": (12, 14, 20, 245),
        "outline_px": 0.0055,
        "shadow_color": (0, 0, 0, 195),
        "shadow_blur": 0.012,
        "shadow_offset": (0.0, 0.006),
        "active_colors": [(255, 255, 255, 255)],
        "active_pop": 1.04,
        "active_pill": False,
        "box_bg": None,
        "max_words_per_line": 5,
        "y": 0.78,
    },
    "neon_pill": {
        "description": "Active word highlighted inside a glowing rounded pill with spring pop and smooth drop shadow.",
        "uppercase": True,
        "font_scale": 0.060,
        "text_color": (248, 250, 252, 255),
        "outline_color": (10, 14, 24, 230),
        "outline_px": 0.0045,
        "shadow_color": (0, 0, 0, 185),
        "shadow_blur": 0.010,
        "shadow_offset": (0.0, 0.005),
        "active_colors": [(255, 255, 255, 255)],
        "active_pill": True,
        "active_pill_color": (37, 99, 235, 245),
        "active_pop": 1.10,
        "box_bg": None,
        "max_words_per_line": 4,
        "y": 0.76,
    },
    "explainer_box": {
        "description": "Sleek translucent dark glass card with crisp border and electric cyan active-word highlight.",
        "uppercase": False,
        "font_scale": 0.048,
        "text_color": (241, 245, 249, 255),
        "outline_color": None,
        "outline_px": 0.0,
        "shadow_color": (0, 0, 0, 170),
        "shadow_blur": 0.012,
        "shadow_offset": (0.0, 0.006),
        "active_colors": [(56, 189, 248, 255)],
        "active_pop": 1.06,
        "active_pill": False,
        "box_bg": (15, 23, 42, 215),
        "box_border": (56, 189, 248, 170),
        "max_words_per_line": 5,
        "y": 0.79,
    },
    "comic_burst": {
        "description": "Punchy bold yellow-and-white comic typography with heavy dark outline and hard offset shadow.",
        "uppercase": True,
        "font_scale": 0.066,
        "text_color": (254, 240, 138, 255),
        "outline_color": (15, 15, 20, 255),
        "outline_px": 0.009,
        "shadow_color": (15, 15, 20, 235),
        "shadow_blur": 0.003,
        "shadow_offset": (0.006, 0.008),
        "active_colors": [(255, 255, 255, 255), (251, 146, 60, 255)],
        "active_pop": 1.16,
        "active_pill": False,
        "box_bg": None,
        "max_words_per_line": 3,
        "y": 0.75,
    },
    "minimal_glow": {
        "description": "Pure crisp white typography with soft dark ambient halo, zero hard box clutter.",
        "uppercase": False,
        "font_scale": 0.050,
        "text_color": (255, 255, 255, 255),
        "outline_color": None,
        "outline_px": 0.0,
        "shadow_color": (0, 0, 0, 235),
        "shadow_blur": 0.018,
        "shadow_offset": (0.0, 0.002),
        "active_colors": [(253, 224, 71, 255)],
        "active_pop": 1.05,
        "active_pill": False,
        "box_bg": None,
        "max_words_per_line": 5,
        "y": 0.80,
    },
    "quick_1word": {
        "description": "Quick 1-2 word pop style: flashes 1-2 bold ALL-CAPS white words at a time with thick black outline.",
        "uppercase": True,
        "single_chunk": True,
        "chunk_size": 2,
        "font_scale": 0.076,
        "text_color": (255, 255, 255, 255),
        "outline_color": (10, 12, 16, 255),
        "outline_px": 0.0105,
        "shadow_color": (0, 0, 0, 215),
        "shadow_blur": 0.009,
        "shadow_offset": (0.0, 0.006),
        "active_colors": [(255, 255, 255, 255)],
        "active_pop": 1.12,
        "active_pill": False,
        "box_bg": None,
        "max_words_per_line": 2,
        "y": 0.78,
    },
}

_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def _load_bold_font(size_px: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (max(8, int(size_px)), bool(bold))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = [
        # Windows modern geometric/heavy sans fonts (Chromium-like crispness)
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/bahnschrift.ttf",
        # Linux / macOS equivalents
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "DejaVuSans-Bold.ttf",
    ]
    if not bold:
        candidates = [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ] + candidates
    for p in candidates:
        try:
            fnt = ImageFont.truetype(p, key[0])
            _FONT_CACHE[key] = fnt
            return fnt
        except OSError:
            continue
    fnt = ImageFont.load_default()
    _FONT_CACHE[key] = fnt
    return fnt


def _parse_rgba(val: Any, default: tuple[int, int, int, int] | None) -> tuple[int, int, int, int] | None:
    if val is None:
        return default
    if isinstance(val, str):
        s = val.strip().lstrip("#")
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
        if len(s) == 8:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16))
        return default
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        return (int(val[0]), int(val[1]), int(val[2]), int(val[3]) if len(val) >= 4 else 255)
    return default


def _find_chromium_exe() -> str | None:
    """Locate a local headless Chromium / Chrome / Edge binary if available."""
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    for win_path in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(win_path).is_file():
            return win_path
    return None


def _normalize_words(spec: dict[str, Any], t: float, uppercase: bool) -> tuple[list[dict[str, Any]], int]:
    """Return ``(words_list, active_index)`` from either explicit ``words`` or ``text`` + ``start``/``end``."""
    raw_words = spec.get("words")
    if isinstance(raw_words, list) and raw_words:
        words = []
        active_idx = -1
        for i, w in enumerate(raw_words):
            txt = str(w.get("word", w.get("text", ""))).strip()
            if not txt:
                continue
            if uppercase:
                txt = txt.upper()
            ws = float(w.get("start", 0.0))
            we = float(w.get("end", ws + 0.35))
            words.append({"text": txt, "start": ws, "end": we})
            if ws <= t <= we:
                active_idx = len(words) - 1
        return words, active_idx

    text = str(spec.get("text", "")).strip()
    if not text:
        return [], -1
    if uppercase:
        text = text.upper()
    parts = text.split()
    start = float(spec.get("start", 0.0))
    end = float(spec.get("end", start + max(1.0, len(parts) * 0.35)))
    span = max(0.05, end - start)
    step = span / max(1, len(parts))
    words = []
    active_idx = -1
    for i, p in enumerate(parts):
        ws = start + i * step
        we = ws + step
        words.append({"text": p, "start": ws, "end": we})
        if ws <= t <= we:
            active_idx = i
    if active_idx == -1 and start <= t <= end and words:
        active_idx = len(words) - 1
    return words, active_idx


def _balanced_lines(words: list[dict[str, Any]], max_words_per_line: int) -> list[list[tuple[int, dict[str, Any]]]]:
    """Split words into visually balanced lines (avoiding awkward 1-word orphan lines)."""
    n = len(words)
    if n == 0:
        return []
    m = max(1, int(max_words_per_line))
    if n <= m:
        return [[(i, w) for i, w in enumerate(words)]]
    num_lines = math.ceil(n / m)
    per_line = math.ceil(n / num_lines)
    lines: list[list[tuple[int, dict[str, Any]]]] = []
    for start_i in range(0, n, per_line):
        lines.append([(i, words[i]) for i in range(start_i, min(n, start_i + per_line))])
    return lines


def _render_chromium_overlay(
    words: list[dict[str, Any]],
    active_idx: int,
    cfg: dict[str, Any],
    width: int,
    height: int,
) -> Image.Image | None:
    """Optional real headless Chromium/Edge HTML+CSS transparent PNG renderer."""
    exe = _find_chromium_exe()
    if not exe:
        return None
    font_px = max(16, int(round(width * float(cfg["font_scale"]))))
    y_pct = float(cfg["y"]) * 100.0
    spans = []
    for i, w in enumerate(words):
        esc = html.escape(w["text"])
        if i == active_idx:
            ac = cfg["active_colors"][i % len(cfg["active_colors"])]
            col_css = f"rgba({ac[0]},{ac[1]},{ac[2]},{ac[3]/255:.2f})"
            pop = float(cfg.get("active_pop", 1.12))
            if cfg.get("active_pill"):
                pc = cfg.get("active_pill_color", (37, 99, 235, 245))
                bg_css = f"rgba({pc[0]},{pc[1]},{pc[2]},{pc[3]/255:.2f})"
                spans.append(f'<span class="w active pill" style="color:{col_css};background:{bg_css};transform:scale({pop:.2f})">{esc}</span>')
            else:
                spans.append(f'<span class="w active" style="color:{col_css};transform:scale({pop:.2f})">{esc}</span>')
        else:
            spans.append(f'<span class="w">{esc}</span>')

    tc = cfg["text_color"]
    tc_css = f"rgba({tc[0]},{tc[1]},{tc[2]},{tc[3]/255:.2f})"
    stroke_px = max(0, int(round(width * float(cfg.get("outline_px", 0.0)))))
    oc = cfg.get("outline_color")
    stroke_css = f"-webkit-text-stroke:{stroke_px}px rgba({oc[0]},{oc[1]},{oc[2]},{oc[3]/255:.2f});paint-order:stroke fill;" if oc and stroke_px > 0 else ""

    html_doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    html,body{{margin:0;padding:0;width:{width}px;height:{height}px;background:transparent;overflow:hidden;}}
    .wrap{{position:absolute;left:6%;right:6%;top:{y_pct:.1f}%;transform:translateY(-50%);text-align:center;
      font-family:'Segoe UI','Arial Black',system-ui,sans-serif;font-weight:900;font-size:{font_px}px;line-height:1.18;
      color:{tc_css};{stroke_css}text-shadow:0 {max(2,font_px//12)}px {max(6,font_px//4)}px rgba(0,0,0,0.85);}}
    .w{{display:inline-block;margin:0 {max(4,font_px//7)}px;}}
    .pill{{padding:4px 16px;border-radius:16px;}}
    </style></head><body><div class="wrap">{''.join(spans)}</div></body></html>"""

    with tempfile.TemporaryDirectory() as tmp:
        hpath = Path(tmp) / "cap.html"
        opath = Path(tmp) / "cap.png"
        hpath.write_text(html_doc, encoding="utf-8")
        cmd = [
            exe,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            f"--window-size={width},{height}",
            f"--screenshot={opath}",
            hpath.as_uri(),
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=15)
            if opath.is_file():
                return Image.open(opath).convert("RGBA").resize((width, height), Image.Resampling.LANCZOS)
        except Exception:  # noqa: BLE001
            return None
    return None


def render_subtitle_overlay(
    spec: dict[str, Any],
    t: float,
    width: int,
    height: int,
) -> Image.Image:
    """Render a transparent RGBA Chromium-grade subtitle layer for timestamp ``t``.

    Supports presets (``hormozi_pop``, ``clean_cinematic``, ``neon_pill``, ``explainer_box``,
    ``comic_burst``, ``minimal_glow``), active-word spring pop, Gaussian drop shadows,
    crisp multi-pass strokes, and optional headless Chromium backend.
    """
    start = float(spec.get("start", 0.0))
    end = float(spec.get("end", 9999.0))
    if not (start <= t <= end):
        return Image.new("RGBA", (width, height), (0, 0, 0, 0))

    preset_name = str(spec.get("preset", "hormozi_pop")).lower()
    cfg = dict(SUBTITLE_PRESETS.get(preset_name, SUBTITLE_PRESETS["hormozi_pop"]))

    # Allow per-caption overrides
    if "uppercase" in spec:
        cfg["uppercase"] = bool(spec["uppercase"])
    if "font_scale" in spec:
        cfg["font_scale"] = float(spec["font_scale"])
    if "y" in spec:
        cfg["y"] = float(spec["y"])
    if "max_words_per_line" in spec:
        cfg["max_words_per_line"] = int(spec["max_words_per_line"])
    if "text_color" in spec:
        cfg["text_color"] = _parse_rgba(spec["text_color"], cfg["text_color"])
    if "outline_color" in spec:
        cfg["outline_color"] = _parse_rgba(spec["outline_color"], cfg.get("outline_color"))
    if "active_color" in spec:
        ac = _parse_rgba(spec["active_color"], (250, 204, 21, 255))
        if ac is not None:
            cfg["active_colors"] = [ac]

    words, active_idx = _normalize_words(spec, t, bool(cfg["uppercase"]))
    if not words:
        return Image.new("RGBA", (width, height), (0, 0, 0, 0))

    # Quick single-chunk single-chunk mode: show only the active 1-2 word window!
    if cfg.get("single_chunk") and active_idx >= 0:
        csz = max(1, int(spec.get("chunk_size", cfg.get("chunk_size", 2))))
        chunk_start = (active_idx // csz) * csz
        words = words[chunk_start : chunk_start + csz]
        active_idx = active_idx - chunk_start

    # Optional real Chromium backend
    if str(spec.get("backend", "supersampled")).lower() == "chromium":
        chr_img = _render_chromium_overlay(words, active_idx, cfg, width, height)
        if chr_img is not None:
            return chr_img

    # High-DPI supersampled vector typography (2x-3x)
    ss = 2 if width >= 720 else 3
    rw, rh = width * ss, height * ss
    base_font_px = max(14, int(round(rw * float(cfg["font_scale"]))))
    pop_scale = float(cfg.get("active_pop", 1.12))

    # Entry pop animation for smooth browser-grade feel
    entry_u = min(1.0, max(0.0, (t - start) / 0.14))
    entry_scale = 0.88 + 0.12 * (1.0 - (1.0 - entry_u) ** 3)
    base_font_px = max(12, int(round(base_font_px * entry_scale)))

    # Word-level spring bounce on active word
    active_extra = 1.0
    if 0 <= active_idx < len(words):
        w_dt = max(0.0, t - float(words[active_idx]["start"]))
        w_u = min(1.0, w_dt / 0.12)
        # Overshoot spring pop
        active_extra = 1.0 + (pop_scale - 1.0) * math.sin(w_u * math.pi * 0.65)

    lines = _balanced_lines(words, int(cfg.get("max_words_per_line", 4)))
    font_norm = _load_bold_font(base_font_px, bold=True)
    font_act = _load_bold_font(max(12, int(round(base_font_px * active_extra))), bold=True)

    probe = ImageDraw.Draw(Image.new("RGBA", (16, 16), (0, 0, 0, 0)))
    space_w = max(8, int(base_font_px * 0.28))
    stroke_w = max(0, int(round(rw * float(cfg.get("outline_px", 0.0)))))

    # Measure all lines
    measured_lines: list[dict[str, Any]] = []
    max_line_w = 0
    total_h = 0
    line_gap = int(base_font_px * 0.24)
    for line in lines:
        items = []
        lw = 0
        lh = 0
        for idx, wobj in line:
            is_act = idx == active_idx
            fnt = font_act if is_act else font_norm
            bb = probe.textbbox((0, 0), wobj["text"], font=fnt, stroke_width=stroke_w)
            tw = bb[2] - bb[0]
            th = bb[3] - bb[1]
            pill_pad_x = int(base_font_px * 0.28) if (is_act and cfg.get("active_pill")) else 0
            items.append({"idx": idx, "text": wobj["text"], "active": is_act, "font": fnt, "w": tw, "h": th, "bbox": bb, "pad_x": pill_pad_x})
            lw += tw + pill_pad_x * 2
            lh = max(lh, th)
        lw += space_w * max(0, len(items) - 1)
        measured_lines.append({"items": items, "w": lw, "h": lh})
        max_line_w = max(max_line_w, lw)
        total_h += lh
    total_h += line_gap * max(0, len(measured_lines) - 1)

    center_x = rw * 0.5
    center_y = rh * float(cfg.get("y", 0.76))
    top_y = center_y - total_h * 0.5

    # Separate layers: box -> shadow (Gaussian blurred) -> pills -> crisp stroked text
    overlay = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay, "RGBA")

    # Optional translucent glass box (explainer_box)
    box_bg = cfg.get("box_bg")
    if box_bg is not None:
        pad_x = int(base_font_px * 0.65)
        pad_y = int(base_font_px * 0.42)
        bx0 = center_x - max_line_w * 0.5 - pad_x
        by0 = top_y - pad_y
        bx1 = center_x + max_line_w * 0.5 + pad_x
        by1 = top_y + total_h + pad_y
        border = cfg.get("box_border")
        odraw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=max(12, int(base_font_px * 0.38)),
            fill=box_bg,
            outline=border,
            width=max(2, ss * 2) if border else 0,
        )

    shadow_layer = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow_layer, "RGBA")
    text_layer = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(text_layer, "RGBA")

    sh_col = cfg.get("shadow_color", (0, 0, 0, 200))
    sh_ox = int(round(rw * float(cfg.get("shadow_offset", (0.0, 0.006))[0])))
    sh_oy = int(round(rh * float(cfg.get("shadow_offset", (0.0, 0.006))[1])))
    out_col = cfg.get("outline_color")
    active_colors = cfg.get("active_colors", [(250, 204, 21, 255)])

    cur_y = top_y
    for ml in measured_lines:
        cur_x = center_x - ml["w"] * 0.5
        lh = ml["h"]
        for it in ml["items"]:
            fnt = it["font"]
            tw, th = it["w"], it["h"]
            pad_x = it["pad_x"]
            # Vertically align each word's center on the line
            wx = cur_x + pad_x - it["bbox"][0]
            wy = cur_y + (lh - th) * 0.5 - it["bbox"][1]

            if it["active"] and cfg.get("active_pill"):
                pcol = cfg.get("active_pill_color", (37, 99, 235, 245))
                py_pad = int(base_font_px * 0.16)
                odraw.rounded_rectangle(
                    [cur_x, cur_y - py_pad, cur_x + tw + pad_x * 2, cur_y + lh + py_pad],
                    radius=max(10, int(base_font_px * 0.30)),
                    fill=pcol,
                )

            # Soft shadow silhouette
            if sh_col:
                sdraw.text(
                    (wx + sh_ox, wy + sh_oy),
                    it["text"],
                    font=fnt,
                    fill=sh_col,
                    stroke_width=stroke_w,
                    stroke_fill=sh_col,
                )

            # Foreground crisp text + stroke
            fill_col = active_colors[it["idx"] % len(active_colors)] if it["active"] else cfg["text_color"]
            if out_col and stroke_w > 0:
                tdraw.text(
                    (wx, wy),
                    it["text"],
                    font=fnt,
                    fill=fill_col,
                    stroke_width=stroke_w,
                    stroke_fill=out_col,
                )
            else:
                tdraw.text((wx, wy), it["text"], font=fnt, fill=fill_col)

            cur_x += tw + pad_x * 2 + space_w
        cur_y += lh + line_gap

    blur_r = max(0.0, rw * float(cfg.get("shadow_blur", 0.010)))
    if blur_r >= 0.8:
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=blur_r))

    out = Image.alpha_composite(overlay, shadow_layer)
    out = Image.alpha_composite(out, text_layer)
    return out.resize((width, height), Image.Resampling.LANCZOS)


def composite_subtitles_2d(rgb: np.ndarray, raw: dict[str, Any], t: float) -> np.ndarray:
    """Composite all active ``subtitles`` entries (global + active shot) onto an RGB uint8 frame."""
    h, w = rgb.shape[:2]
    subs: list[dict[str, Any]] = list(raw.get("subtitles") or [])

    # Also collect active shot subtitles shifted by shot start time
    cur = 0.0
    for s in raw.get("shots") or []:
        d = max(0.01, float(s.get("duration", 1.0)))
        if cur <= t < cur + d:
            for sub in s.get("subtitles") or []:
                shifted = dict(sub)
                shifted["start"] = float(sub.get("start", 0.0)) + cur
                shifted["end"] = float(sub.get("end", d)) + cur
                if isinstance(sub.get("words"), list):
                    shifted["words"] = [
                        {**wobj, "start": float(wobj.get("start", 0.0)) + cur, "end": float(wobj.get("end", 0.0)) + cur}
                        for wobj in sub["words"]
                    ]
                subs.append(shifted)
            break
        cur += d

    if not subs:
        return rgb

    base = Image.fromarray(rgb, mode="RGB").convert("RGBA")
    for sub in subs:
        ov = render_subtitle_overlay(sub, t, w, h)
        base = Image.alpha_composite(base, ov)
    return np.array(base.convert("RGB"), dtype=np.uint8)
