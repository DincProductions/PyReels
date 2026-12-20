"""Unified AI-operable CLI for PyReels 1.1 (`pyreels <command> [--json]`)."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path
from typing import Any

from .capabilities import get_capabilities
from .doctor import run_doctor
from .errors import (
    EXIT_ENV,
    EXIT_IO,
    EXIT_LINT,
    EXIT_OK,
    EXIT_VALIDATION,
    PyReelsError,
    emit_error,
    emit_json,
    envelope_ok,
)
from .lint import lint_project
from .preview import generate_preview
from .render_runner import estimate_render, render_project_resumable
from .schema import load_and_validate, project_schema


def _require_file(raw: str) -> Path:
    p = Path(raw)
    if not p.is_file():
        raise PyReelsError(f"File not found: '{raw}'.", code="FILE_NOT_FOUND", exit_code=EXIT_IO)
    return p.resolve()


def _cmd_doctor(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    data = run_doctor()
    code = EXIT_OK if (data["ready"]["render_3d"] or data["ready"]["render_2d"]) else EXIT_ENV
    return code, data


def _cmd_capabilities(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    return EXIT_OK, get_capabilities()


def _cmd_schema(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    schema = project_schema()
    if args.output:
        Path(args.output).write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")
    return EXIT_OK, {"schema": schema, "written_to": str(Path(args.output).resolve()) if args.output else None}


def _cmd_validate(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    path = _require_file(args.project)
    try:
        _, report = load_and_validate(path, check_files=not args.no_file_check)
    except json.JSONDecodeError as exc:
        raise PyReelsError(
            f"Invalid JSON syntax at line {exc.lineno}, column {exc.colno}: {exc.msg}",
            code="JSON_SYNTAX_ERROR",
            exit_code=EXIT_VALIDATION,
        ) from exc
    code = EXIT_OK if report["valid"] else EXIT_VALIDATION
    return code, report


def _cmd_estimate(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    path = _require_file(args.project)
    _, report = load_and_validate(path, check_files=True)
    if not report["valid"]:
        raise PyReelsError(
            "Project validation failed before estimate.",
            code="VALIDATION_FAILED",
            exit_code=EXIT_VALIDATION,
            details=report["errors"],
        )
    data = estimate_render(
        path,
        target_width=args.width,
        target_height=args.height,
        fps=args.fps,
        probe_width=args.probe_width,
        samples=args.samples,
    )
    return EXIT_OK, data


def _cmd_preview(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    path = _require_file(args.project)
    _, report = load_and_validate(path, check_files=True)
    if not report["valid"]:
        raise PyReelsError(
            "Project validation failed before preview.",
            code="VALIDATION_FAILED",
            exit_code=EXIT_VALIDATION,
            details=report["errors"],
        )
    out_dir = Path(args.out_dir) if args.out_dir else path.parent / f"{path.stem}_preview"
    data = generate_preview(
        path,
        out_dir,
        width=args.width,
        fps=args.fps,
        sheet_frames=args.tiles,
        include_clip=not args.no_clip,
    )
    return EXIT_OK, data


def _cmd_lint(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    path = _require_file(args.project)
    _, report = load_and_validate(path, check_files=True)
    if not report["valid"]:
        raise PyReelsError(
            "Project validation failed before lint.",
            code="VALIDATION_FAILED",
            exit_code=EXIT_VALIDATION,
            details=report["errors"],
        )
    data = lint_project(
        path,
        width=args.width,
        check_visual=not args.no_visual,
        shorts=not args.no_shorts,
    )
    code = EXIT_OK if data["passed"] else EXIT_LINT
    return code, data


def _cmd_render(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    path = _require_file(args.project)
    _, report = load_and_validate(path, check_files=True)
    if not report["valid"]:
        raise PyReelsError(
            "Project validation failed before render.",
            code="VALIDATION_FAILED",
            exit_code=EXIT_VALIDATION,
            details=report["errors"],
        )
    out_mp4 = Path(args.output) if args.output else path.with_suffix(".mp4")
    data = render_project_resumable(
        path,
        out_mp4,
        width=args.width,
        height=args.height,
        fps=args.fps,
        clean=args.clean,
        cache_dir=Path(args.cache_dir) if args.cache_dir else None,
        max_seconds=args.max_seconds,
        chunk_frames=args.chunk_frames,
    )
    return EXIT_OK, data


def _cmd_compile(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .story import compile_story_file

    src = _require_file(args.story)
    out = Path(args.output).resolve() if args.output else src.with_name(f"{src.stem}_project.json")
    data = compile_story_file(src, out)
    return EXIT_OK, data


def _cmd_character(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .character import build_character, load_character, save_character, validate_character

    action = args.char_cmd
    if action == "create":
        cfg = {
            "character": {
                "name": args.name,
                "style": args.style,
                "preset": args.preset,
                "height": args.height,
                "haircut": args.haircut,
                "outer_layer": args.outer_layer,
                "hat": args.hat,
                "glasses": args.glasses,
            }
        }
        cfg["character"].update(age=args.age,gender=args.gender,fabric=args.fabric,beard=args.beard,wrinkles=args.wrinkles,build=args.build)
        cfg["character"]={k:v for k,v in cfg["character"].items() if v is not None}
        if ('age' in cfg['character'] or 'gender' in cfg['character']) and args.preset is None:
            cfg['character'].pop('preset',None)
        rep=validate_character(cfg['character'])
        if not rep['valid']:return EXIT_VALIDATION,rep
        spec = build_character(cfg)
        out_path = save_character(spec, args.output)
        return EXIT_OK, {"character": spec.to_dict(), "written_to": str(out_path)}
    if action == "inspect":
        p = _require_file(args.file)
        spec = load_character(p)
        return EXIT_OK, {
            "character": spec.to_dict(),
            "proportions": spec.proportion_modifiers(),
            "scale_multiplier": spec.scale_multiplier,
        }
    if action == "validate":
        p = _require_file(args.file)
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
        rep = validate_character(raw)
        return (EXIT_OK if rep["valid"] else EXIT_VALIDATION), rep
    raise PyReelsError(f"Unknown character subcommand '{action}'.", code="CLI_ERROR", exit_code=EXIT_VALIDATION)


def _cmd_animation(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .anim_qc import auto_fix_project, run_animation_qc

    action = args.anim_cmd
    if action == "list":
        caps = get_capabilities()["actions"]
        if args.category:
            cat_l = args.category.lower()
            caps = {k: v for k, v in caps.items() if str(v.get("group", "")).lower() == cat_l}
        return EXIT_OK, {"count": len(caps), "actions": caps}
    if action == "preview":
        import tempfile

        caps = get_capabilities()["actions"]
        if args.name not in caps:
            raise PyReelsError(f"Unknown action '{args.name}'.", code="UNKNOWN_ACTION", exit_code=EXIT_VALIDATION)
        out_dir = Path(args.out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        mini = {
            "schema_version": "1.1",
            "width": 1080,
            "height": 1920,
            "fps": 15,
            "shots": [
                {
                    "title": args.name.upper(),
                    "set": "studio",
                    "duration": float(args.duration),
                    "camera": {"eye": [0, 1.9, 4.2], "target": [0, 1.65, 0], "fov": 48},
                    "actors": [{"id": "hero", "action": args.name, "pos": [0, 0, 0]}],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / f"{args.name}.json"
            p.write_text(json.dumps(mini), encoding="utf-8")
            prev = generate_preview(p, out_dir, width=args.width, fps=8, sheet_frames=4, include_clip=not args.no_clip)
        return EXIT_OK, prev
    if action == "validate":
        p = _require_file(args.project)
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
        applied: list[str] = []
        if args.auto_fix:
            raw, applied = auto_fix_project(raw)
            if args.output:
                Path(args.output).write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        rep = run_animation_qc(raw, project_dir=p.parent)
        rep["auto_fixes_applied"] = applied
        return (EXIT_OK if rep["passed"] else EXIT_LINT), rep
    raise PyReelsError(f"Unknown animation subcommand '{action}'.", code="CLI_ERROR", exit_code=EXIT_VALIDATION)


def _cmd_lipsync(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .lipsync import LipSyncTrack, generate_lipsync

    action = args.ls_cmd
    if action=='project':
        from .dialogue import voice_project
        try:return EXIT_OK,voice_project(_require_file(args.audio),args.output,args.model,args.transcript)
        except ValueError as e:raise PyReelsError(str(e),code='VOICE_INVALID',exit_code=EXIT_VALIDATION) from e
    if action == "generate":
        audio = _require_file(args.audio)
        tr = generate_lipsync(
            audio,
            fps=float(args.fps),
            transcript=args.transcript,
            fallback_amplitude_only=bool(args.fallback),
        )
        out = tr.save_cache(args.output)
        return EXIT_OK, {"written_to": str(out), "summary": tr.summary()}
    if action == "inspect":
        p = _require_file(args.file)
        tr = LipSyncTrack.load_cache(p)
        return EXIT_OK, {"file": str(p), "summary": tr.summary()}
    raise PyReelsError(f"Unknown lipsync subcommand '{action}'.", code="CLI_ERROR", exit_code=EXIT_VALIDATION)


def _cmd_rig(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .rig import UniversalSkeleton
    from .skeleton import GenericSkeleton

    action = args.rig_cmd
    if args.gltf:
        p = _require_file(args.gltf)
        gs = GenericSkeleton.from_gltf(p)
        if action == "inspect":
            return EXIT_OK, gs.to_dict()
        return EXIT_OK, {"valid": len(gs.joints) > 0, "joint_count": len(gs.joints), "canonical_map": gs.canonical_map()}
    skel = UniversalSkeleton()
    if action == "inspect":
        return EXIT_OK, skel.inspect()
    val = skel.validate_hierarchy()
    return (EXIT_OK if val["valid"] else EXIT_VALIDATION), val


def _cmd_template(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .shorts_templates import build_shorts_template, list_shorts_templates

    action = args.tpl_cmd
    if action == "list":
        tpls = list_shorts_templates()
        return EXIT_OK, {"count": len(tpls), "templates": tpls}
    if action == "create":
        try:
            proj = build_shorts_template(args.name, title=args.title, branding=bool(args.branding))
        except ValueError as exc:
            raise PyReelsError(str(exc), code="UNKNOWN_TEMPLATE", exit_code=EXIT_VALIDATION) from exc
        out_path = Path(args.output).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(proj, ensure_ascii=False, indent=2), encoding="utf-8")
        return EXIT_OK, {
            "template": args.name,
            "written_to": str(out_path),
            "mode": proj["mode"],
            "shots": len(proj["shots"]),
        }
    raise PyReelsError(f"Unknown template subcommand '{action}'.", code="CLI_ERROR", exit_code=EXIT_VALIDATION)


def _cmd_assets3d(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    from .modeling3d import build_3d_asset, list_3d_assets

    action = args.a3d_cmd
    if action == "list":
        items = list_3d_assets()
        return EXIT_OK, {"count": len(items), "assets": items}
    if action == "inspect":
        try:
            mesh = build_3d_asset(args.name)
        except ValueError as exc:
            raise PyReelsError(str(exc), code="UNKNOWN_ASSET", exit_code=EXIT_VALIDATION) from exc
        bmin = mesh[:, :3].min(axis=0).tolist() if len(mesh) else [0.0, 0.0, 0.0]
        bmax = mesh[:, :3].max(axis=0).tolist() if len(mesh) else [0.0, 0.0, 0.0]
        return EXIT_OK, {
            "name": args.name,
            "vertex_count": int(len(mesh)),
            "triangle_count": int(len(mesh) // 3),
            "bbox_min": [round(float(v), 4) for v in bmin],
            "bbox_max": [round(float(v), 4) for v in bmax],
        }
    raise PyReelsError(f"Unknown assets3d subcommand '{action}'.", code="CLI_ERROR", exit_code=EXIT_VALIDATION)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyreels",
        description="PyReels 1.5 — AI-operable 2D & 3D YouTube Shorts video engine.",
    )
    parser.add_argument("--json", dest="json_output", action="store_true", help="Emit versioned machine-readable JSON.")

    sub = parser.add_subparsers(dest="command", required=True)

    def add_json_flag(p: argparse.ArgumentParser) -> None:
        p.add_argument("--json", dest="json_output", action="store_true", default=argparse.SUPPRESS,
                       help="Emit versioned machine-readable JSON.")

    p_doc = sub.add_parser("doctor", help="Check GL/GPU, ffmpeg, fonts, and optional packages.")
    add_json_flag(p_doc)
    p_doc.set_defaults(func=_cmd_doctor)

    p_cap = sub.add_parser("capabilities", help="List all actions, moods, sets, costumes, moves, and effects.")
    add_json_flag(p_cap)
    p_cap.set_defaults(func=_cmd_capabilities)

    p_sch = sub.add_parser("schema", help="Emit JSON Schema (draft 2020-12) for project files.")
    p_sch.add_argument("-o", "--output", help="Optional path to write schema JSON.")
    add_json_flag(p_sch)
    p_sch.set_defaults(func=_cmd_schema)

    p_val = sub.add_parser("validate", help="Validate a project JSON and report all errors with suggestions.")
    p_val.add_argument("project", help="Path to project JSON.")
    p_val.add_argument("--no-file-check", action="store_true", help="Skip checking referenced files on disk.")
    add_json_flag(p_val)
    p_val.set_defaults(func=_cmd_validate)

    p_est = sub.add_parser("estimate", help="Measure per-frame speed and estimate full render duration.")
    p_est.add_argument("project", help="Path to project JSON.")
    p_est.add_argument("--width", type=int, default=1080)
    p_est.add_argument("--height", type=int, default=1920)
    p_est.add_argument("--fps", type=int, default=30)
    p_est.add_argument("--probe-width", type=int, default=270)
    p_est.add_argument("--samples", type=int, default=3)
    add_json_flag(p_est)
    p_est.set_defaults(func=_cmd_estimate)

    p_prev = sub.add_parser("preview", help="Generate timestamped contact sheet, low-res clip, and preview.html.")
    p_prev.add_argument("project", help="Path to project JSON.")
    p_prev.add_argument("-o", "--out-dir", help="Output directory for preview artifacts.")
    p_prev.add_argument("--width", type=int, default=270)
    p_prev.add_argument("--fps", type=int, default=10)
    p_prev.add_argument("--tiles", type=int, default=8)
    p_prev.add_argument("--no-clip", action="store_true", help="Skip generating low-res preview.mp4.")
    add_json_flag(p_prev)
    p_prev.set_defaults(func=_cmd_preview)

    p_lint = sub.add_parser("lint", help="Check AOV framing, camera collisions, subtitles, audio, and Shorts rules.")
    p_lint.add_argument("project", help="Path to project JSON.")
    p_lint.add_argument("--width", type=int, default=180)
    p_lint.add_argument("--no-visual", action="store_true", help="Skip 3D AOV rendering checks.")
    p_lint.add_argument("--no-shorts", action="store_true", help="Disable YouTube Shorts-specific rules.")
    add_json_flag(p_lint)
    p_lint.set_defaults(func=_cmd_lint)

    p_ren = sub.add_parser("render", help="Chunked, resumable frame-cached MP4 renderer.")
    p_ren.add_argument("project", help="Path to project JSON.")
    p_ren.add_argument("-o", "--output", help="Output MP4 path.")
    p_ren.add_argument("--width", type=int, default=1080)
    p_ren.add_argument("--height", type=int, default=1920)
    p_ren.add_argument("--fps", type=int, default=30)
    p_ren.add_argument("--clean", action="store_true", help="Omit built-in debug title overlays.")
    p_ren.add_argument("--cache-dir", help="Directory for manifest.json and cached PNG frames.")
    p_ren.add_argument("--max-seconds", type=float, help="Pause cleanly after this many seconds (resumable).")
    p_ren.add_argument("--chunk-frames", type=int, help="Render at most N new frames in this invocation.")
    add_json_flag(p_ren)
    p_ren.set_defaults(func=_cmd_render)

    p_comp = sub.add_parser("compile", help="Compile a high-level story.json into a PyReels project JSON.")
    p_comp.add_argument("story", help="Path to story.json.")
    p_comp.add_argument("-o", "--output", help="Output project JSON path.")
    add_json_flag(p_comp)
    p_comp.set_defaults(func=_cmd_compile)

    # v1.2 Character CLI
    p_char = sub.add_parser("character", help="Create, inspect, or validate Character System 2.0 JSON files.")
    char_sub = p_char.add_subparsers(dest="char_cmd", required=True)
    pc_cr = char_sub.add_parser("create", help="Create a parametric character JSON.")
    pc_cr.add_argument("--name", default="Hero")
    pc_cr.add_argument("--style", default="stylized_cartoon")
    from .character import CHARACTER_PRESETS
    from .people import FABRICS
    pc_cr.add_argument("--preset",choices=tuple(CHARACTER_PRESETS))
    pc_cr.add_argument("--gender",choices=['female','male','neutral'])
    pc_cr.add_argument("--age",type=float)
    pc_cr.add_argument("--fabric",choices=FABRICS)
    pc_cr.add_argument("--beard",choices=['auto','none','stubble','short','full'])
    pc_cr.add_argument("--build",choices=['average','slim','athletic','heavy'])
    pc_cr.add_argument("--wrinkles",type=float)
    pc_cr.add_argument("--height", type=float, default=1.0)
    pc_cr.add_argument("--haircut")
    pc_cr.add_argument("--outer-layer", default="jacket")
    pc_cr.add_argument("--hat", default="none")
    pc_cr.add_argument("--glasses", action="store_true", default=None)
    pc_cr.add_argument("-o", "--output", required=True)
    add_json_flag(pc_cr)
    pc_cr.set_defaults(func=_cmd_character)

    pc_in = char_sub.add_parser("inspect", help="Inspect a character JSON file.")
    pc_in.add_argument("file")
    add_json_flag(pc_in)
    pc_in.set_defaults(func=_cmd_character)

    pc_va = char_sub.add_parser("validate", help="Validate a character JSON file.")
    pc_va.add_argument("file")
    add_json_flag(pc_va)
    pc_va.set_defaults(func=_cmd_character)

    # v1.2 Animation CLI
    p_anim = sub.add_parser("animation", help="List, preview, or QC-validate animations.")
    anim_sub = p_anim.add_subparsers(dest="anim_cmd", required=True)
    pa_ls = anim_sub.add_parser("list", help="List all 105+ available actions.")
    pa_ls.add_argument("--category", help="Filter by category (e.g. Locomotion, Social Interaction).")
    add_json_flag(pa_ls)
    pa_ls.set_defaults(func=_cmd_animation)

    pa_pr = anim_sub.add_parser("preview", help="Render a quick contact sheet preview of a single action.")
    pa_pr.add_argument("name", help="Action name.")
    pa_pr.add_argument("-o", "--out-dir", required=True)
    pa_pr.add_argument("--duration", type=float, default=1.5)
    pa_pr.add_argument("--width", type=int, default=180)
    pa_pr.add_argument("--no-clip", action="store_true")
    add_json_flag(pa_pr)
    pa_pr.set_defaults(func=_cmd_animation)

    pa_va = anim_sub.add_parser("validate", help="Run 14-rule Animation Quality Control on a project.")
    pa_va.add_argument("project")
    pa_va.add_argument("--auto-fix", action="store_true", help="Apply safe deterministic auto-fixes.")
    pa_va.add_argument("-o", "--output", help="Optional path to save auto-fixed project JSON.")
    add_json_flag(pa_va)
    pa_va.set_defaults(func=_cmd_animation)

    # v1.2 LipSync CLI
    p_ls = sub.add_parser("lipsync", help="Generate or inspect 13-viseme automatic lip sync caches.")
    ls_sub = p_ls.add_subparsers(dest="ls_cmd", required=True)
    from .people import PEOPLE
    project_voice=ls_sub.add_parser('project',help='Create a talking character project from a local ElevenLabs export.')
    project_voice.add_argument('audio')
    project_voice.add_argument('--model',choices=PEOPLE,default='woman')
    project_voice.add_argument('--transcript')
    project_voice.add_argument('-o','--output',required=True)
    add_json_flag(project_voice)
    project_voice.set_defaults(func=_cmd_lipsync)
    pl_gn = ls_sub.add_parser("generate", help="Generate lip sync JSON cache from WAV/MP3/OGG.")
    pl_gn.add_argument("audio")
    pl_gn.add_argument("-o", "--output", required=True)
    pl_gn.add_argument("--fps", type=float, default=30.0)
    pl_gn.add_argument("--transcript", help="Optional transcript text for text-aligned visemes.")
    pl_gn.add_argument("--fallback", action="store_true", help="Force low-accuracy amplitude-only fallback.")
    add_json_flag(pl_gn)
    pl_gn.set_defaults(func=_cmd_lipsync)

    pl_in = ls_sub.add_parser("inspect", help="Inspect a lip sync cache JSON.")
    pl_in.add_argument("file")
    add_json_flag(pl_in)
    pl_in.set_defaults(func=_cmd_lipsync)

    # v1.2 Rig CLI
    p_rig = sub.add_parser("rig", help="Inspect or validate Universal Skeleton or glTF rigs.")
    rig_sub = p_rig.add_subparsers(dest="rig_cmd", required=True)
    pr_in = rig_sub.add_parser("inspect", help="Inspect rig bone hierarchy and attachments.")
    pr_in.add_argument("--gltf", help="Optional glTF/GLB file to inspect.")
    add_json_flag(pr_in)
    pr_in.set_defaults(func=_cmd_rig)

    pr_va = rig_sub.add_parser("validate", help="Validate rig hierarchy.")
    pr_va.add_argument("--gltf", help="Optional glTF/GLB file to validate.")
    add_json_flag(pr_va)
    pr_va.set_defaults(func=_cmd_rig)

    # v1.5 Viral YouTube Shorts 2D Templates CLI
    p_tpl = sub.add_parser("template", help="List or scaffold viral YouTube Shorts 2D projects.")
    tpl_sub = p_tpl.add_subparsers(dest="tpl_cmd", required=True)
    pt_ls = tpl_sub.add_parser("list", help="List built-in viral 2D Shorts templates.")
    add_json_flag(pt_ls)
    pt_ls.set_defaults(func=_cmd_template)

    pt_cr = tpl_sub.add_parser("create", help="Create a ready-to-render 2D Shorts project JSON from a template.")
    pt_cr.add_argument("name", help="Template name (e.g. stickman_story, explainer_facts, quiz_countdown, ranking_bars, dialogue_sketch, kinetic_quote).")
    pt_cr.add_argument("-o", "--output", required=True, help="Output project JSON path.")
    pt_cr.add_argument("--title", help="Optional custom headline title.")
    pt_cr.add_argument("--branding", action="store_true", help="Include PyReels version badge overlay.")
    add_json_flag(pt_cr)
    pt_cr.set_defaults(func=_cmd_template)

    # v2.0 Phase 1 Procedural 3D Asset Library CLI
    p_a3d = sub.add_parser("assets3d", help="List or inspect built-in v2.0 procedural 3D assets.")
    a3d_sub = p_a3d.add_subparsers(dest="a3d_cmd", required=True)
    pa3_ls = a3d_sub.add_parser("list", help="List built-in procedural 3D assets.")
    add_json_flag(pa3_ls)
    pa3_ls.set_defaults(func=_cmd_assets3d)

    pa3_in = a3d_sub.add_parser("inspect", help="Inspect vertex/triangle count and bounding box of a 3D asset.")
    pa3_in.add_argument("name", help="Asset name (e.g. streetlamp, car_stylized, tree_stylized).")
    add_json_flag(pa3_in)
    pa3_in.set_defaults(func=_cmd_assets3d)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else EXIT_VALIDATION

    as_json = bool(getattr(args, "json_output", False))
    cmd = getattr(args, "command", "pyreels")
    try:
        if as_json:
            with contextlib.redirect_stdout(io.StringIO()):
                exit_code, payload = args.func(args)
            out = envelope_ok(cmd, payload)
            out["ok"] = exit_code == EXIT_OK
            out["exit_code"] = exit_code
            emit_json(out, stream=sys.stdout)
        else:
            exit_code, payload = args.func(args)
            emit_json(payload, stream=sys.stdout)
        return exit_code
    except PyReelsError as err:
        return emit_error(cmd, err, as_json=as_json)
    except Exception as exc:  # noqa: BLE001
        err = PyReelsError(f"Unexpected error: {exc}", code="INTERNAL_ERROR")
        return emit_error(cmd, err, as_json=as_json)


if __name__ == "__main__":
    raise SystemExit(main())
