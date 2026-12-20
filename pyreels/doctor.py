"""Environment diagnostics (GL/GPU vs software, ffmpeg, fonts, optional packages)."""
from __future__ import annotations

import importlib.util
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

CORE_PACKAGES = ["numpy", "scipy", "PIL", "moderngl", "imageio_ffmpeg", "cv2"]
OPTIONAL_PACKAGES = {
    "mediapipe": "Video pose capture (pip install mediapipe)",
    "faster_whisper": "Word-level audio transcription (pip install faster-whisper)",
    "pybullet": "Rigid-body physics baking (pip install pybullet)",
    "numba": "Optional JIT skinning acceleration (pip install numba)",
}


def _check_gl() -> dict[str, Any]:
    info: dict[str, Any] = {
        "available": False,
        "renderer": None,
        "vendor": None,
        "version": None,
        "mode": "unavailable",
        "backend": "egl" if sys.platform.startswith("linux") else "default",
        "error": None,
    }
    try:
        import moderngl

        kwargs = {"backend": "egl"} if sys.platform.startswith("linux") else {}
        ctx = moderngl.create_standalone_context(require=330, **kwargs)
        try:
            renderer = str(ctx.info.get("GL_RENDERER", ""))
            vendor = str(ctx.info.get("GL_VENDOR", ""))
            version = str(ctx.info.get("GL_VERSION", ""))
            is_sw = any(
                tok in renderer.lower() or tok in vendor.lower()
                for tok in ("llvmpipe", "softpipe", "swrast", "swiftshader", "microsoft basic render")
            ) or os.getenv("LIBGL_ALWAYS_SOFTWARE") == "1"
            info.update(
                {
                    "available": True,
                    "renderer": renderer,
                    "vendor": vendor,
                    "version": version,
                    "mode": "software" if is_sw else "hardware_gpu",
                }
            )
        finally:
            ctx.release()
    except Exception as exc:  # noqa: BLE001
        info["error"] = str(exc)
        if sys.platform.startswith("linux"):
            info["hint"] = "On headless Linux, install Mesa EGL and set LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless."
    return info


def _check_ffmpeg() -> dict[str, Any]:
    exe = None
    source = None
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        source = "imageio_ffmpeg"
    except Exception:  # noqa: BLE001
        exe = shutil.which("ffmpeg")
        source = "PATH" if exe else None

    if not exe or not Path(exe).exists():
        return {
            "available": False,
            "path": None,
            "version": None,
            "hint": "Install imageio-ffmpeg (pip install imageio-ffmpeg) or system ffmpeg.",
        }

    version = None
    try:
        out = subprocess.check_output([exe, "-version"], stderr=subprocess.STDOUT, text=True, timeout=10)
        version = out.splitlines()[0].strip() if out else None
    except Exception:  # noqa: BLE001
        version = None
    return {"available": True, "source": source, "path": exe, "version": version}


def _check_fonts() -> dict[str, Any]:
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/segoeuib.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        Path("/System/Library/Fonts/Helvetica.ttc"),
    ]
    found = [str(p) for p in candidates if p.is_file()]
    return {
        "available": len(found) > 0,
        "found": found,
        "fallback": "PIL default bitmap font" if not found else found[0],
    }


def run_doctor() -> dict[str, Any]:
    gl = _check_gl()
    ff = _check_ffmpeg()
    fonts = _check_fonts()

    core = {pkg: importlib.util.find_spec(pkg) is not None for pkg in CORE_PACKAGES}
    optional = {
        pkg: {"installed": importlib.util.find_spec(pkg) is not None, "purpose": purpose}
        for pkg, purpose in OPTIONAL_PACKAGES.items()
    }

    recommendations: list[str] = []
    if not gl["available"]:
        recommendations.append("OpenGL 3.3 context unavailable: 3D rendering will fail until a GPU driver or Mesa EGL is installed.")
    elif gl["mode"] == "software":
        recommendations.append("Software OpenGL detected (~0.4s/frame at 270px). Use 'pyreels preview' here and run final 1080p render on a GPU machine.")
    if not ff["available"]:
        recommendations.append("ffmpeg missing: install imageio-ffmpeg or add ffmpeg to PATH.")
    if not fonts["available"]:
        recommendations.append("No TrueType system fonts detected; captions will fall back to PIL default font.")
    if sys.platform != "win32":
        recommendations.append("Windows SAPI TTS is unavailable on this OS; provide pre-generated voice audio (.mp3/.wav) or use external TTS.")

    ready_3d = bool(gl["available"] and ff["available"] and all(core.values()))
    ready_2d = bool(ff["available"] and core.get("PIL") and core.get("numpy"))

    return {
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "ready": {"render_3d": ready_3d, "render_2d": ready_2d},
        "opengl": gl,
        "ffmpeg": ff,
        "fonts": fonts,
        "core_packages": core,
        "optional_packages": optional,
        "recommendations": recommendations,
    }
