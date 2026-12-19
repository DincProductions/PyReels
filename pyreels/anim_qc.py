"""Advanced Animation Quality Control — 14 animation checks + safe deterministic auto-fix."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import numpy as np

from .rig import UniversalSkeleton


def _issue(
    category: str,
    code: str,
    severity: str,
    scene_id: str,
    actor_id: str | None,
    timestamp: float,
    description: str,
    value: Any,
    threshold: Any,
    suggestion: str,
    *,
    auto_fixable: bool = False,
) -> dict[str, Any]:
    return {
        "category": category,
        "code": code,
        "severity": severity,
        "scene_id": scene_id,
        "actor_id": actor_id,
        "timestamp": round(float(timestamp), 3),
        "description": description,
        "value": value,
        "threshold": threshold,
        "suggestion": suggestion,
        "auto_fixable": auto_fixable,
    }


def _check_curve(spec: Any, scene_id: str, actor_id: str | None, field_name: str, issues: list[dict[str, Any]]) -> None:
    if isinstance(spec, dict) and "keys" in spec:
        keys = spec["keys"]
        times = [r[0] for r in keys if isinstance(r, list) and len(r) >= 2]
        if len(times) != len(keys) or any(b <= a for a, b in zip(times, times[1:])):
            issues.append(
                _issue(
                    "curve", "INVALID_ANIMATION_CURVE", "error", scene_id, actor_id, 0.0,
                    f"Non-monotonic or malformed curve keys in '{field_name}'.",
                    times, "strictly increasing", "Sort keyframe times so t[i] < t[i+1].",
                )
            )
        if spec.get("mode", "bezier") == "bezier":
            for r in keys:
                if isinstance(r, list) and len(r) > 2 and isinstance(r[2], list) and len(r[2]) == 4:
                    ax, _, bx, _ = r[2]
                    if not (0.0 <= ax <= bx <= 1.0):
                        issues.append(
                            _issue(
                                "curve", "INVALID_ANIMATION_CURVE", "error", scene_id, actor_id, float(r[0]),
                                f"Bezier handles cross in '{field_name}' ({ax}, {bx}).",
                                [ax, bx], "0 <= ax <= bx <= 1", "Clamp Bezier X handles to [0, 1] with ax <= bx.",
                                auto_fixable=True,
                            )
                        )


def run_animation_qc(
    project_data: dict[str, Any],
    *,
    project_dir: Path | None = None,
    sample_fps: float = 10.0,
) -> dict[str, Any]:
    """Run all 14 animation quality checks on a PyReels project dict."""
    from .backends import get_backend

    pose_at, town_skeleton = get_backend("town").get_pose_and_skeleton()

    issues: list[dict[str, Any]] = []
    seen: set[tuple[str, str | None, str]] = set()

    def add(item: dict[str, Any]) -> None:
        key = (item["scene_id"], item["actor_id"], item["code"])
        if key not in seen:
            seen.add(key)
            issues.append(item)

    # 13. Skeleton hierarchy integrity
    skel_val = UniversalSkeleton().validate_hierarchy()
    if not skel_val["valid"]:
        add(
            _issue(
                "skeleton", "BROKEN_SKELETON_HIERARCHY", "error", "global", None, 0.0,
                f"UniversalSkeleton hierarchy invalid: {skel_val['errors']}",
                skel_val["errors"], "valid tree", "Fix parent references in skeleton definition.",
            )
        )

    shots = project_data.get("shots", [])
    total_dur = sum(float(s.get("duration", 0.0)) for s in shots)

    # 10. Audio-animation desync check
    audio_rel = project_data.get("audio") or project_data.get("voice")
    if audio_rel and project_dir is not None:
        ap = (Path(project_dir) / audio_rel).resolve()
        if ap.is_file():
            from .story import measure_audio_duration

            adur = measure_audio_duration(ap)
            diff = abs(adur - total_dur)
            if diff > 3.0:
                add(
                    _issue(
                        "audio", "AUDIO_ANIM_DESYNC", "warning", "global", None, 0.0,
                        f"Audio duration ({adur:.2f}s) differs from animation duration ({total_dur:.2f}s) by {diff:.2f}s.",
                        round(diff, 2), 3.0, "Adjust shot durations or trim audio to match.",
                    )
                )

    airborne_actions = {"jump", "celebrate", "jumping_jack", "vault", "climb"}
    acc_t = 0.0

    for si, shot in enumerate(shots):
        sid = f"shot_{si}"
        dur = max(0.05, float(shot.get("duration", 1.0)))
        actors = shot.get("actors", []) or []

        # Curve validation on camera
        cam = shot.get("camera") or {}
        _check_curve(cam.get("eye"), sid, None, "camera.eye", issues)
        _check_curve(cam.get("target"), sid, None, "camera.target", issues)

        # Sample actor kinematics across the shot
        n_steps = max(2, min(30, int(round(dur * sample_fps)) + 1))
        ts = np.linspace(0.0, dur, n_steps)
        actor_positions_per_t: dict[int, list[tuple[str, np.ndarray]]] = {k: [] for k in range(n_steps)}

        for a in actors:
            aid = str(a.get("id", "actor"))
            act_name = str(a.get("action", "idle"))

            # 9. Missing lip sync check
            if a.get("speech") and not (project_data.get("voice") or a.get("lipsync")):
                add(
                    _issue(
                        "lipsync", "MISSING_LIP_SYNC", "warning", sid, aid, acc_t,
                        f"Actor '{aid}' has speech windows but no 'voice' audio or 'lipsync' track.",
                        a.get("speech"), "voice or lipsync required", "Add 'voice' audio or precomputed 'lipsync' cache.",
                    )
                )

            # 11. Excessive facial deformation check
            facial_ov = a.get("facial") or {}
            if isinstance(facial_ov, dict):
                for fk, fv in facial_ov.items():
                    if isinstance(fv, (int, float)) and abs(float(fv)) > 1.25:
                        add(
                            _issue(
                                "facial", "EXCESSIVE_FACIAL_DEFORM", "error", sid, aid, acc_t,
                                f"Facial channel '{fk}={fv}' exceeds safe range [-1.25, 1.25].",
                                fv, [-1.0, 1.0], "Clamp facial intensity to [0.0, 1.0].",
                                auto_fixable=True,
                            )
                        )

            # 12. Unnatural eye movement check
            look = a.get("look")
            if isinstance(look, list) and look:
                pts = look if isinstance(look[0], list) else [[0.0, look]]
                for row in pts:
                    if isinstance(row, list) and len(row) >= 2 and isinstance(row[1], list) and len(row[1]) == 2:
                        lx, ly = float(row[1][0]), float(row[1][1])
                        if abs(lx) > 1.15 or abs(ly) > 1.15:
                            add(
                                _issue(
                                    "facial", "UNNATURAL_EYE_MOVEMENT", "warning", sid, aid, acc_t + float(row[0]),
                                    f"Eye gaze [{lx}, {ly}] exceeds anatomical [-1, 1] range.",
                                    [lx, ly], [-1.0, 1.0], "Clamp look gaze values to [-1.0, 1.0].",
                                    auto_fixable=True,
                                )
                            )

            # 14. Pose curve checks
            for pk, pv in (a.get("pose") or {}).items():
                _check_curve(pv, sid, aid, f"pose.{pk}", issues)

            # Kinematic sampling: foot sliding, ground penetration, floating, joint rotation, limb stretch, snapping
            prev_pose = None
            prev_feet: dict[str, np.ndarray] = {}
            for ti, t_local in enumerate(ts):
                pos, yaw, scale, p = pose_at(a, float(t_local), dur)
                actor_positions_per_t[ti].append((aid, np.asarray(pos, dtype=float)))
                bones = town_skeleton(p)
                ground_y = float(a["terrain"][0]) if isinstance(a.get("terrain"), list) and a["terrain"] else 0.0

                # 2. Ground penetration & 3. Floating character
                l_y = float(bones["l_foot"][1, 3]) * scale + float(pos[1])
                r_y = float(bones["r_foot"][1, 3]) * scale + float(pos[1])
                min_foot_y = min(l_y, r_y)
                if min_foot_y < ground_y + 0.06:
                    add(
                        _issue(
                            "contact", "GROUND_PENETRATION", "error", sid, aid, acc_t + float(t_local),
                            f"Actor '{aid}' foot penetrates ground (ankle_y={min_foot_y:.3f}m < {ground_y + 0.06:.3f}m).",
                            round(min_foot_y, 3), round(ground_y + 0.06, 3), "Raise actor pos[1] or enable foot placement.",
                            auto_fixable=True,
                        )
                    )
                if act_name not in airborne_actions and min_foot_y > ground_y + 0.45:
                    add(
                        _issue(
                            "contact", "FLOATING_CHARACTER", "error", sid, aid, acc_t + float(t_local),
                            f"Actor '{aid}' is floating above ground (min_ankle_y={min_foot_y:.3f}m).",
                            round(min_foot_y, 3), round(ground_y + 0.45, 3), "Set actor pos[1] = 0.0.",
                            auto_fixable=True,
                        )
                    )

                # 1. Foot sliding check for planted stationary feet
                for side in ("l", "r"):
                    f_world = np.asarray(bones[f"{side}_foot"][:3, 3], dtype=float) * scale + np.asarray(pos, dtype=float)
                    if abs(f_world[1] - (ground_y + 0.14 * scale)) < 0.015:
                        if side in prev_feet and act_name in ("idle", "talk", "think", "listen", "present"):
                            drift = float(np.linalg.norm(f_world[[0, 2]] - prev_feet[side][[0, 2]]))
                            if drift > 0.05:
                                add(
                                    _issue(
                                        "locomotion", "FOOT_SLIDING", "warning", sid, aid, acc_t + float(t_local),
                                        f"Actor '{aid}' {side}_foot slid {drift:.3f}m while planted.",
                                        round(drift, 3), 0.05, "Lock foot IK contact target during stance phase.",
                                    )
                                )
                        prev_feet[side] = f_world
                    else:
                        prev_feet.pop(side, None)

                # 4. Invalid joint rotation (raw pose overrides before clamp)
                raw_pose = a.get("pose") or {}
                for jname, (lo, hi) in (("l_elbow", (0.0, 2.75)), ("r_elbow", (0.0, 2.75)), ("l_knee", (0.0, 2.85)), ("r_knee", (0.0, 2.85))):
                    if jname in raw_pose and isinstance(raw_pose[jname], (int, float)):
                        val = float(raw_pose[jname])
                        if not (lo <= val <= hi):
                            add(
                                _issue(
                                    "rig", "INVALID_JOINT_ROTATION", "error", sid, aid, acc_t + float(t_local),
                                    f"Joint '{jname}'={val:.2f} rad outside anatomical range [{lo}, {hi}].",
                                    val, [lo, hi], f"Clamp {jname} to [{lo}, {hi}] rad.",
                                    auto_fixable=True,
                                )
                            )

                # 5. Unnatural limb stretching
                for side in ("l", "r"):
                    arm_d = float(np.linalg.norm(bones[f"{side}_hand"][:3, 3] - bones[f"{side}_clavicle"][:3, 3]))
                    if arm_d > 0.85:  # l1=0.38 + l2=0.39 = 0.77m
                        add(
                            _issue(
                                "rig", "UNNATURAL_LIMB_STRETCH", "error", sid, aid, acc_t + float(t_local),
                                f"Actor '{aid}' {side}_arm stretched to {arm_d:.3f}m (>0.85m).",
                                round(arm_d, 3), 0.85, "Bring hand IK target within 0.75m of shoulder.",
                            )
                        )

                # 6. Transition snapping check
                if prev_pose is not None:
                    dt_step = float(ts[ti] - ts[ti - 1])
                    if dt_step > 0:
                        for jk in ("spine_pitch", "head_yaw", "l_sh_z", "r_sh_z"):
                            delta = abs(float(p.get(jk, 0.0)) - float(prev_pose.get(jk, 0.0)))
                            if delta > 1.45:
                                add(
                                    _issue(
                                        "animation", "TRANSITION_SNAPPING", "warning", sid, aid, acc_t + float(t_local),
                                        f"Abrupt snap on '{jk}' ({delta:.2f} rad in {dt_step:.2f}s).",
                                        round(delta, 3), 1.45, "Increase transition fade duration (>= 0.25s).",
                                    )
                                )
                prev_pose = dict(p)

        # 7. Hand-object misalignment check on attached props
        for prop in shot.get("props", []) or []:
            if prop.get("attached_to") and isinstance(prop.get("grip_offset"), list):
                off_d = float(np.linalg.norm(np.asarray(prop["grip_offset"], dtype=float)))
                if off_d > 0.35:
                    add(
                        _issue(
                            "interaction", "HAND_OBJECT_MISALIGNMENT", "warning", sid, str(prop["attached_to"]), acc_t,
                            f"Prop '{prop.get('id')}' grip_offset norm={off_d:.3f}m (>0.35m) may float away from hand.",
                            round(off_d, 3), 0.35, "Keep grip_offset within 0.15m of hand socket.",
                            auto_fixable=True,
                        )
                    )

        # 8. Character-character intersection check
        for ti, entries in actor_positions_per_t.items():
            for i in range(len(entries)):
                for j in range(i + 1, len(entries)):
                    id_a, pa = entries[i]
                    id_b, pb = entries[j]
                    dist = float(np.linalg.norm(pa - pb))
                    if dist < 0.42:
                        add(
                            _issue(
                                "interaction", "CHARACTER_INTERSECTION", "error", sid, f"{id_a},{id_b}", acc_t + float(ts[ti]),
                                f"Actors '{id_a}' and '{id_b}' intersect (distance={dist:.3f}m < 0.42m).",
                                round(dist, 3), 0.42, "Separate actor positions by at least 0.55m.",
                                auto_fixable=True,
                            )
                        )

        acc_t += dur

    error_count = sum(1 for i in issues if i["severity"] == "error")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")
    return {
        "passed": error_count == 0,
        "error_count": error_count,
        "warning_count": warning_count,
        "issues": issues,
    }


def auto_fix_project(project_data: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Apply safe deterministic fixes for auto-fixable animation QC issues."""
    fixed = copy.deepcopy(project_data)
    applied: list[str] = []

    for si, shot in enumerate(fixed.get("shots", [])):
        actors = shot.get("actors", []) or []
        for a in actors:
            aid = a.get("id", "actor")
            # Fix floating / ground penetration on grounded actions
            if isinstance(a.get("pos"), list) and len(a["pos"]) == 3:
                if a["pos"][1] < 0.0 or (a.get("action", "idle") not in {"jump", "celebrate", "vault", "climb"} and a["pos"][1] > 0.35):
                    a["pos"][1] = 0.0
                    applied.append(f"shot_{si}/{aid}: snapped pos[1] to 0.0")
            # Clamp invalid pose joint rotations
            pose = a.get("pose")
            if isinstance(pose, dict):
                for jn, (lo, hi) in (("l_elbow", (0.0, 2.7)), ("r_elbow", (0.0, 2.7)), ("l_knee", (0.0, 2.75)), ("r_knee", (0.0, 2.75))):
                    if jn in pose and isinstance(pose[jn], (int, float)):
                        clamped = max(lo, min(hi, float(pose[jn])))
                        if clamped != pose[jn]:
                            pose[jn] = clamped
                            applied.append(f"shot_{si}/{aid}: clamped pose.{jn} to {clamped}")
            # Clamp excessive facial overrides
            if isinstance(a.get("facial"), dict):
                for fk, fv in list(a["facial"].items()):
                    if isinstance(fv, (int, float)) and abs(float(fv)) > 1.0:
                        a["facial"][fk] = max(-1.0, min(1.0, float(fv)))
                        applied.append(f"shot_{si}/{aid}: clamped facial.{fk}")
            # Clamp unnatural look gaze
            if isinstance(a.get("look"), list) and a["look"]:
                if isinstance(a["look"][0], (int, float)) and len(a["look"]) == 2:
                    a["look"] = [max(-1.0, min(1.0, float(a["look"][0]))), max(-1.0, min(1.0, float(a["look"][1])))]
                    applied.append(f"shot_{si}/{aid}: clamped look gaze")
        # Separate overlapping actors
        for i in range(len(actors)):
            for j in range(i + 1, len(actors)):
                pa = actors[i].get("pos", [0.0, 0.0, 0.0])
                pb = actors[j].get("pos", [0.0, 0.0, 0.0])
                if isinstance(pa, list) and isinstance(pb, list) and len(pa) == 3 and len(pb) == 3:
                    d = float(np.linalg.norm(np.asarray(pa) - np.asarray(pb)))
                    if d < 0.42:
                        actors[i]["pos"] = [round(pa[0] - 0.32, 3), pa[1], pa[2]]
                        actors[j]["pos"] = [round(pb[0] + 0.32, 3), pb[1], pb[2]]
                        applied.append(f"shot_{si}: separated intersecting actors")
        # Fix excessive grip_offset
        for prop in shot.get("props", []) or []:
            if isinstance(prop.get("grip_offset"), list) and len(prop["grip_offset"]) == 3:
                v = np.asarray(prop["grip_offset"], dtype=float)
                if float(np.linalg.norm(v)) > 0.35:
                    prop["grip_offset"] = [0.0, -0.05, 0.08]
                    applied.append(f"shot_{si}/prop_{prop.get('id')}: reset grip_offset to hand socket")
    return fixed, applied
