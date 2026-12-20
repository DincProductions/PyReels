"""Fast preview generator: timestamped contact sheet + low-res MP4 + serverless single-file preview.html."""
from __future__ import annotations

import base64
import html
import io
import json
import subprocess
from pathlib import Path
from typing import Any

import imageio_ffmpeg
from PIL import Image, ImageDraw

from .render_runner import render_single_frame_rgb


def _make_contact_sheet(tiles: list[tuple[float, str, Image.Image]], cols: int = 4) -> Image.Image:
    if not tiles:
        return Image.new("RGB", (320, 180), (18, 20, 26))
    tw, th = tiles[0][2].size
    rows = (len(tiles) + cols - 1) // cols
    pad = 8
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad), (16, 18, 24))
    for i, (ts, label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad)
        tile = im.copy()
        draw = ImageDraw.Draw(tile)
        tag = f"t={ts:.2f}s  {label}"
        draw.rectangle([0, 0, tw, 22], fill=(0, 0, 0))
        draw.text((6, 4), tag[:36], fill=(96, 245, 210))
        sheet.paste(tile, (x, y))
    return sheet


def _build_preview_html(
    project_name: str,
    shots: list[dict[str, Any]],
    sheet_b64: str,
    clip_rel: str | None,
    total_dur: float,
) -> str:
    rows_html = []
    cur = 0.0
    for i, s in enumerate(shots):
        d = float(s.get("duration", 0))
        rows_html.append(
            f"<tr><td>{i+1}</td><td>{html.escape(str(s.get('title', '')))}</td>"
            f"<td>{html.escape(str(s.get('set', 'studio')))}</td>"
            f"<td>{cur:.2f}s – {cur+d:.2f}s ({d:.2f}s)</td>"
            f"<td>{len(s.get('actors', []))}</td></tr>"
        )
        cur += d
    video_block = (
        f'<video controls playsinline style="max-width:320px;border-radius:10px;border:1px solid #2b3240" src="{html.escape(clip_rel)}"></video>'
        if clip_rel
        else "<p>Low-res MP4 clip skipped.</p>"
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>PyReels Preview — {html.escape(project_name)}</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; background:#0f1218; color:#e6eaf2; margin:24px; }}
  h1 {{ color:#56ebce; margin-bottom:4px; }}
  .meta {{ color:#9aa4b5; margin-bottom:20px; }}
  .grid {{ display:flex; gap:24px; flex-wrap:wrap; align-items:flex-start; }}
  img.sheet {{ max-width:100%; border-radius:10px; border:1px solid #2b3240; }}
  table {{ border-collapse:collapse; margin-top:20px; width:100%; max-width:900px; }}
  th, td {{ border:1px solid #262d3b; padding:8px 12px; text-align:left; }}
  th {{ background:#181d26; color:#56ebce; }}
</style>
</head>
<body>
  <h1>PyReels 1.5 Preview — {html.escape(project_name)}</h1>
  <div class="meta">Total duration: {total_dur:.2f}s &bull; Shots: {len(shots)} &bull; Serverless standalone preview</div>
  <div class="grid">
    <div>{video_block}</div>
    <div style="flex:1;min-width:300px">
      <h2>Contact Sheet (Timestamped)</h2>
      <img class="sheet" src="data:image/png;base64,{sheet_b64}" alt="Contact sheet">
    </div>
  </div>
  <h2>Shot Timeline</h2>
  <table>
    <thead><tr><th>#</th><th>Title</th><th>Set</th><th>Window</th><th>Actors</th></tr></thead>
    <tbody>{''.join(rows_html)}</tbody>
  </table>
</body>
</html>
"""


def generate_preview(
    project_path: Path,
    out_dir: Path,
    *,
    width: int = 270,
    fps: int = 10,
    sheet_frames: int = 8,
    include_clip: bool = True,
) -> dict[str, Any]:
    """Produce contact_sheet.png, preview.mp4 (optional), and serverless preview.html."""
    from .backends import get_backend

    backend = get_backend("town")
    project_path = Path(project_path).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    raw = json.loads(project_path.read_text(encoding="utf-8-sig"))
    shots = raw.get("shots", [])
    from .limits import duration
    total_dur = duration(shots)
    proj_w = int(raw.get("width", 1080))
    proj_h = int(raw.get("height", 1920))
    height = max(16, int(round(width * proj_h / float(proj_w))) // 2 * 2)

    is_2d = raw.get("mode") in ("2d", "motion_graphics") or all(s.get("set") == "none" for s in shots)
    engine = None if is_2d else backend.create_engine(width, height)
    proj = None if is_2d else backend.load_project(engine, Path(project_path))

    # Build shot lookup for labels
    def shot_label(t: float) -> str:
        acc = 0.0
        for idx, s in enumerate(shots):
            d = float(s.get("duration", 0))
            if t <= acc + d or idx == len(shots) - 1:
                return f"S{idx+1}:{s.get('title') or s.get('set', '')}"
            acc += d
        return ""

    tiles: list[tuple[float, str, Image.Image]] = []
    sheet_path = out_dir / "contact_sheet.png"
    clip_path = out_dir / "preview.mp4"
    html_path = out_dir / "preview.html"

    try:
        n_tiles = max(1, min(sheet_frames, 24))
        for i in range(n_tiles):
            ts = total_dur * (i + 0.5) / n_tiles
            rgb, _ = render_single_frame_rgb(project_path, ts, width, height, engine=engine, proj=proj)
            tiles.append((ts, shot_label(ts), Image.fromarray(rgb)))

        sheet = _make_contact_sheet(tiles, cols=min(4, len(tiles)))
        sheet.save(sheet_path)

        clip_created = False
        if include_clip:
            clip_frames = max(1, int(round(total_dur * fps)))
            ff = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ff, "-y", "-v", "error", "-nostdin",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(clip_path),
            ]
            audio=raw.get('audio') or raw.get('voice')
            if audio:
                ix=cmd.index('-c:v')
                cmd[ix:ix]=['-i',str(project_path.parent/audio),'-map','0:v:0','-map','1:a:0',
                             '-af','apad','-t',str(clip_frames/fps),'-c:a','aac']
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            assert proc.stdin is not None
            try:
                for fi in range(clip_frames):
                    ts = fi / float(fps)
                    rgb, _ = render_single_frame_rgb(project_path, ts, width, height, engine=engine, proj=proj)
                    proc.stdin.write(rgb.tobytes())
            finally:
                proc.stdin.close()
                proc.wait()
            if proc.returncode != 0:
                raise RuntimeError(f"ffmpeg preview encode exited with {proc.returncode}")
            clip_created = clip_path.is_file()
    finally:
        if engine is not None:
            engine.ctx.release()

    buf = io.BytesIO()
    sheet.save(buf, format="PNG")
    sheet_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    html_text = _build_preview_html(
        project_path.name,
        shots,
        sheet_b64,
        clip_path.name if include_clip and clip_created else None,
        total_dur,
    )
    html_path.write_text(html_text, encoding="utf-8")

    return {
        "project": str(project_path),
        "out_dir": str(out_dir),
        "resolution": [width, height],
        "contact_sheet": str(sheet_path),
        "preview_clip": str(clip_path) if include_clip and clip_created else None,
        "preview_html": str(html_path),
        "tiles": [{"time_s": round(ts, 3), "label": lbl} for ts, lbl, _ in tiles],
    }
