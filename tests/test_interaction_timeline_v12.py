"""Phase E tests: Character Interaction (9 scenarios) & seekable Timeline Events."""
from __future__ import annotations

import unittest

import numpy as np

from pyreels.interaction import (
    InteractionSystem,
    SceneProp,
    build_flashlight_prop,
    build_phone_prop,
    solve_door_open,
    solve_enter_vehicle,
    solve_object_handoff,
    solve_pick_up_from_table,
    solve_sit_on_chair,
    solve_two_char_handshake,
    solve_two_char_hug,
)
from pyreels.timeline_events import evaluate_timeline_events


class TestInteractionAndTimelineV12(unittest.TestCase):
    def test_all_nine_interaction_scenarios(self):
        # 1. Pick up from table
        pu_early = solve_pick_up_from_table([0, 0, 0], [0.2, 0.8, 0.5], 0.2, 0.0, 2.0)
        pu_late = solve_pick_up_from_table([0, 0, 0], [0.2, 0.8, 0.5], 1.6, 0.0, 2.0)
        self.assertFalse(pu_early["attached"])
        self.assertTrue(pu_late["attached"])

        # 2. Prop attach/detach/transfer via sockets
        sys_int = InteractionSystem([SceneProp(id="medkit", pos=[0.0, 0.5, 0.0])])
        sockets = {
            "a": {"r_hand": np.eye(4, dtype="f4")},
            "b": {"r_hand": np.array([[1, 0, 0, 1.2], [0, 1, 0, 1.3], [0, 0, 1, 0.0], [0, 0, 0, 1]], dtype="f4")},
        }
        sys_int.attach("medkit", "a", "r_hand")
        m_a = sys_int.world_matrix("medkit", sockets)
        self.assertAlmostEqual(float(m_a[0, 3]), 0.0, places=3)
        sys_int.transfer("medkit", "a", "b", "r_hand")
        m_b = sys_int.world_matrix("medkit", sockets)
        self.assertAlmostEqual(float(m_b[0, 3]), 1.2, places=3)
        self.assertEqual(len(sys_int.draw_objects(sockets)), 1)

        # 3. Door open handle tracking
        d0 = solve_door_open([0, 0, 0], [0.9, 1.0, 0.0], 0.0, 0.0, 1.0)
        d1 = solve_door_open([0, 0, 0], [0.9, 1.0, 0.0], 1.0, 0.0, 1.0)
        self.assertAlmostEqual(d0["door_angle_deg"], 0.0)
        self.assertAlmostEqual(d1["door_angle_deg"], 75.0)
        self.assertNotEqual(d0["handle_world"], d1["handle_world"])

        # 4. Sit on chair
        sit = solve_sit_on_chair([0.0, 0.0, -1.0], seat_height=0.52)
        self.assertAlmostEqual(sit["pelvis_pos"][1], 0.58, places=3)

        # 5. Two-character handshake
        hs = solve_two_char_handshake([-0.6, 0, 0], [0.6, 0, 0], 0.5, 0.0, 1.0)
        self.assertEqual(hs["hand_a_world"], hs["hand_b_world"])
        self.assertAlmostEqual(hs["contact_world"][0], 0.0, places=3)

        # 6. Two-character hug
        hug = solve_two_char_hug([-0.4, 0, 0], [0.4, 0, 0], 0.5, 0.0, 1.0)
        self.assertAlmostEqual(hug["wrap_weight"], 1.0, places=3)

        # 7. Object hand-off
        ho_pre = solve_object_handoff([-0.6, 0, 0], [0.6, 0, 0], 0.25, 0.0, 1.0)
        ho_post = solve_object_handoff([-0.6, 0, 0], [0.6, 0, 0], 0.75, 0.0, 1.0)
        self.assertEqual(ho_pre["owner"], "a")
        self.assertEqual(ho_post["owner"], "b")
        self.assertTrue(ho_post["transferred"])

        # 8. Enter vehicle
        v0 = solve_enter_vehicle([0, 0, 0], [0.6, 0.3, 0], 0.2, 0.0, 1.0)
        v2 = solve_enter_vehicle([0, 0, 0], [0.6, 0.3, 0], 0.9, 0.0, 1.0)
        self.assertEqual(v0["phase"], "open_door")
        self.assertEqual(v2["phase"], "seated")

        # 9. Flashlight & phone props
        fl_objs, fl_light = build_flashlight_prop(np.eye(4, dtype="f4"))
        self.assertEqual(len(fl_objs), 2)
        self.assertEqual(len(fl_light), 3)
        self.assertEqual(len(build_phone_prop(np.eye(4, dtype="f4"))), 2)

    def test_seekable_timeline_events(self):
        props = [{"id": "can", "pos": [0.0, 0.2, 0.5]}]
        events = [
            {"time": 1.0, "type": "attach", "prop": "can", "actor": "alex", "socket": "r_hand"},
            {"time": 2.0, "type": "transfer_prop", "prop": "can", "from_actor": "alex", "to_actor": "sam", "socket": "l_hand"},
            {"time": 2.5, "type": "emotion_transition", "actor": "alex", "emotion": "fear", "intensity": 0.9},
            {"time": 3.0, "type": "time_scale", "scale": 0.5},
        ]
        s0 = evaluate_timeline_events(events, 0.5, initial_props=props)
        s1 = evaluate_timeline_events(events, 1.5, initial_props=props)
        s2 = evaluate_timeline_events(events, 2.6, initial_props=props)
        s3 = evaluate_timeline_events(events, 3.2, initial_props=props)
        self.assertIsNone(s0.interactions.props["can"].attached_to)
        self.assertEqual(s1.interactions.props["can"].attached_to, "alex")
        self.assertEqual(s2.interactions.props["can"].attached_to, "sam")
        self.assertEqual(s2.emotions["alex"][0], "fear")
        self.assertAlmostEqual(s3.time_scale, 0.5)


if __name__ == "__main__":
    unittest.main()
