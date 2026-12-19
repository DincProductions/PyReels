# PyReels v1.2 API Reference

## Core Modules (`pyreels.*`)
- `pyreels.character`: `CharacterSpec`, `build_character`, `save_character`, `load_character`, `validate_character`, `CHARACTER_STYLES`, `CHARACTER_PRESETS`
- `pyreels.rig`: `UniversalSkeleton`, `BoneDef`, `JointConstraint`, `AttachmentPoint`, `RootMotion`, `solve_two_bone_ik`, `solve_fabrik`, `solve_foot_placement`, `solve_look_at`, `quat_slerp`, `mat_slerp`, `build_skeleton_debug_objects`
- `pyreels.facial`: `FacialState`, `EMOTION_PRESETS`, `compose_facial_state`, `sample_facial_track`, `emotion_body_modifiers`, `paint_face_v2`, `to_legacy_face`
- `pyreels.lipsync`: `VISEMES`, `VISEME_SHAPES`, `LipSyncTrack`, `generate_lipsync`, `decode_audio_pcm`, `text_to_visemes`
- `pyreels.anim_graph`: `AnimationGraph`, `AnimationLayer`, `AnimationEvent`, `BlendTree1D`, `BlendTree2D`, `mix_poses`, `ease`
- `pyreels.actions_v12`: `V12_ACTION_CATALOG`, `is_v12_action`, `evaluate_v12_action`
- `pyreels.acting`: `ProceduralActor`, `PERSONALITY_PROFILES`
- `pyreels.interaction`: `InteractionSystem`, `SceneProp`, `ContactConstraint`, `solve_pick_up_from_table`, `solve_door_open`, `solve_sit_on_chair`, `solve_two_char_handshake`, `solve_two_char_hug`, `solve_object_handoff`, `solve_enter_vehicle`, `build_flashlight_prop`, `build_phone_prop`
- `pyreels.timeline_events`: `TimelineState`, `evaluate_timeline_events`, `VALID_EVENT_TYPES`
- `pyreels.anim_qc`: `run_animation_qc`, `auto_fix_project`
- `pyreels.perf`: `QUALITY_PRESETS`, `get_quality_preset`, `PoseCache`, `select_lod`, `frustum_cull_sphere`
- `pyreels.backends`: `register_backend`, `get_backend`, `list_backends`
- `pyreels.cli`: unified `--json` CLI entry point (`pyreels` / `python -m pyreels`)
