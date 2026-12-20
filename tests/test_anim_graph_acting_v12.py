"""Phase D tests: 105+ total actions, Animation Graph 2.0 (layers, additive, masks, 1D/2D blend, events), and deterministic Procedural Acting."""
from __future__ import annotations

import unittest

import numpy as np

from pyreels.town.performance import ACTIONS as BASE_ACTIONS
from pyreels.acting import PERSONALITY_PROFILES, ProceduralActor
from pyreels.actions_v12 import V12_ACTION_CATALOG, evaluate_v12_action
from pyreels.anim_graph import AnimationGraph, AnimationLayer, BlendTree1D, BlendTree2D, ease


class TestAnimationEngine20V12(unittest.TestCase):
    def test_over_100_distinct_actions_and_all_v12_evaluate_cleanly(self):
        total = BASE_ACTIONS | set(V12_ACTION_CATALOG.keys())
        self.assertGreaterEqual(len(total), 100, f"Expected >=100 actions, got {len(total)}")
        # Check all 4 categories exist
        cats = {m["category"] for m in V12_ACTION_CATALOG.values()}
        self.assertEqual(cats, {"Locomotion", "Social Interaction", "Emotional Acting", "Object Interaction"})
        for act in V12_ACTION_CATALOG:
            pos, yaw, scale, pose = evaluate_v12_action({"action": act}, 0.6, 2.0)
            self.assertTrue(np.isfinite(pos).all(), act)
            self.assertTrue(np.isfinite(yaw), act)
            self.assertGreater(scale, 0.0)
            self.assertIsInstance(pose, dict)

    def test_animation_graph_simultaneous_walk_talk_look_and_events(self):
        graph = AnimationGraph()
        # Base full-body walk
        graph.add_layer(AnimationLayer("locomotion", lambda t, d: {"hip_y": -0.08, "spine_pitch": 0.12, "head_yaw": 0.0, "r_elbow": 0.4}, weight=1.0, mask="full_body"))
        # Upper-body gesture override
        graph.add_layer(AnimationLayer("gesture", lambda t, d: {"r_elbow": 1.45, "hip_y": -0.99}, weight=1.0, mask="right_arm"))
        # Additive head look-at
        graph.add_layer(AnimationLayer("look", lambda t, d: {"head_yaw": 0.42}, weight=1.0, mask="head", additive=True))
        graph.add_event(0.5, "footstep_left", {"foot": "l"})
        graph.add_event(1.0, "attach_prop", {"prop": "flashlight"})

        pose = graph.evaluate(0.5, 2.0)
        # hip_y must stay from locomotion (not overwritten by right_arm mask!)
        self.assertAlmostEqual(pose["hip_y"], -0.08, places=4)
        # r_elbow overridden by right_arm layer
        self.assertAlmostEqual(pose["r_elbow"], 1.45, places=4)
        # head_yaw additively applied
        self.assertAlmostEqual(pose["head_yaw"], 0.42, places=4)
        ev = graph.fired_events(0.4, 0.6)
        self.assertEqual([e.name for e in ev], ["footstep_left"])

    def test_blend_trees_and_easing(self):
        bt1 = BlendTree1D([(0.0, lambda t, d: {"spine_pitch": 0.0}), (1.0, lambda t, d: {"spine_pitch": 0.4})])
        self.assertAlmostEqual(bt1.evaluate(0.5, 0.0, 1.0)["spine_pitch"], 0.2, places=4)

        bt2 = BlendTree2D([
            (0.0, 0.0, lambda t, d: {"head_yaw": 0.0}),
            (1.0, 0.0, lambda t, d: {"head_yaw": 1.0}),
            (0.0, 1.0, lambda t, d: {"head_yaw": -1.0}),
        ])
        res = bt2.evaluate(0.5, 0.0, 0.0, 1.0)
        self.assertAlmostEqual(res["head_yaw"], 4.0 / 11.0, places=3)
        self.assertAlmostEqual(ease(0.5, "ease_in_out"), 0.5, places=4)
        self.assertGreater(ease(0.5, "bounce"), 0.5)


class TestProceduralActingV12(unittest.TestCase):
    def test_deterministic_replay_and_seed_variation(self):
        a1 = ProceduralActor(seed=123, personality="nervous", fatigue=0.2)
        a2 = ProceduralActor(seed=123, personality="nervous", fatigue=0.2)
        b1 = ProceduralActor(seed=999, personality="nervous", fatigue=0.2)

        r1 = a1.evaluate(1.35, speaking=True, speech_intensity=0.8, emotion="fear", look_target=(1.5, 2.0, 2.0), reflex_events=[(1.2, 0.9)])
        r2 = a2.evaluate(1.35, speaking=True, speech_intensity=0.8, emotion="fear", look_target=(1.5, 2.0, 2.0), reflex_events=[(1.2, 0.9)])
        r3 = b1.evaluate(1.35, speaking=True, speech_intensity=0.8, emotion="fear", look_target=(1.5, 2.0, 2.0), reflex_events=[(1.2, 0.9)])

        self.assertEqual(r1["pose_additive"], r2["pose_additive"])
        self.assertEqual(r1["gaze"], r2["gaze"])
        self.assertGreater(r1["reflex"], 0.2)
        self.assertNotEqual(r1["pose_additive"]["head_yaw"], r3["pose_additive"]["head_yaw"])

    def test_all_personalities_and_fatigue(self):
        for p in PERSONALITY_PROFILES:
            act = ProceduralActor(seed=7, personality=p, fatigue=0.0)
            out = act.evaluate(2.1, listening=True)
            self.assertIn("pose_additive", out)
            self.assertIn("facial", out)
        tired = ProceduralActor(seed=7, personality="calm", fatigue=0.9).evaluate(2.1)
        fresh = ProceduralActor(seed=7, personality="calm", fatigue=0.0).evaluate(2.1)
        self.assertGreater(tired["pose_additive"]["spine_pitch"], fresh["pose_additive"]["spine_pitch"])


if __name__ == "__main__":
    unittest.main()
