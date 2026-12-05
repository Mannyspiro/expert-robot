import unittest
from hashlib import sha256
import json
from unittest.mock import mock_open, patch

from merlin import council

from merlin.council import (
    CouncilMap, Position, build_deliberation_packets, close_council,
    record_position, self_map,
)


class CouncilTests(unittest.TestCase):
    def test_default_six_and_visual_do_not_load_optional_profile(self):
        with patch.object(council, "_research_profiles", side_effect=AssertionError("unexpected profile read")):
            packets = build_deliberation_packets("Synthetic question")
            self.assertEqual([p["persona"]["persona_id"] for p in packets],
                             [p.persona_id for p in council.PERSONAS])
            self.assertEqual(len(packets), 6)
            self.assertEqual(len(build_deliberation_packets("Synthetic question", visual_specialist_only=True)), 1)

    def test_selected_roles_preserve_order_and_exact_contract(self):
        raw = council.RESEARCH_PROFILE_PATH.read_bytes()
        profile = json.loads(raw)
        packets = build_deliberation_packets("Synthetic question",
            role_ids=["rsi_experimenter", "mathematician", "rsi_idea_generator"])
        self.assertEqual([p["persona"]["persona_id"] for p in packets],
                         ["rsi_experimenter", "mathematician", "rsi_idea_generator"])
        for packet in packets:
            self.assertIn(profile["shared_instructions"], packet["instructions"])
            self.assertEqual(packet["research_profile_sha256"], sha256(raw).hexdigest())
            self.assertEqual(packet["policy_enforcement"], "prompt_guidance_only")
        catalog = council.optional_research_roles()
        self.assertEqual(len(catalog["roles"]), 3)
        self.assertFalse(catalog["automatic_dispatch_enabled"])

    def test_invalid_explicit_selection_is_not_a_default_fallback(self):
        for roles in ([], "mathematician", {}, ["unknown"], [1], [["skeptic"]],
                      ["skeptic", "skeptic"], ["skeptic"] * 7):
            with self.subTest(roles=roles), self.assertRaises(ValueError):
                build_deliberation_packets("Synthetic question", role_ids=roles)
        with self.assertRaises(ValueError):
            build_deliberation_packets("Synthetic question", role_ids=["mathematician"],
                                       visual_specialist_only=True)

    def test_missing_or_malformed_contract_only_blocks_optional_roles(self):
        raw = council.RESEARCH_PROFILE_PATH.read_bytes()
        profile = json.loads(raw)
        duplicate = raw.replace(b'"family": "mathematician-rsi",',
                                b'"family": "mathematician-rsi", "family": "mathematician-rsi",')
        malformed = dict(profile, agents=[profile["agents"][0]] * 3)
        for body in (b'[]', b'{', duplicate, b' ' * 64_001, b'[' * 30_000 + b'0' + b']' * 30_000,
                     json.dumps(dict(profile, shared_instructions=[])).encode(),
                     json.dumps(malformed).encode()):
            with self.subTest(body=body[:40]), patch.object(council.Path, "open", mock_open(read_data=body)):
                with self.assertRaises(ValueError):
                    build_deliberation_packets("Synthetic question", role_ids=["mathematician"])
                self.assertEqual(len(build_deliberation_packets("Synthetic question")), 6)
                self.assertFalse(council.optional_research_roles()["available"])
        with patch.object(council.Path, "open", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                build_deliberation_packets("Synthetic question", role_ids=["mathematician"])

    def test_research_position_round_trips_without_expanding_default_self_map(self):
        state = CouncilMap("Synthetic question")
        self.assertEqual(len(self_map(state)), 6)
        record_position(state, Position("mathematician", "unverified", .5), 1)
        self.assertEqual(self_map(state)["mathematician"]["current_position"]["stance"], "unverified")
        self.assertEqual(len(self_map(state)), 7)
        with self.assertRaises(ValueError):
            record_position(state, Position("mathematician", "accepted", .8), 2)

    def test_personas_have_distinct_deliberation_packets(self):
        packets = build_deliberation_packets("Should we add hybrid routing?", verbosity="lively")
        self.assertGreaterEqual(len(packets), 5)
        self.assertEqual(len({p["persona"]["temperament"] for p in packets}), len(packets))
        self.assertTrue(all("Do not invent sources" in p["instructions"] for p in packets))

    def test_self_map_tracks_changed_position(self):
        council = CouncilMap("Should we switch strategies?")
        record_position(council, Position("skeptic", "against", .8), 1)
        record_position(council, Position(
            "skeptic", "conditional support", .7,
            changed_mind_from="against",
            change_reason="Paired benchmark showed repeatable quality-preserving gains.",
        ), 2)
        mapped = self_map(council)
        self.assertEqual(mapped["skeptic"]["current_position"]["stance"], "conditional support")
        self.assertEqual(len(mapped["skeptic"]["position_history"]), 2)

    def test_council_cannot_authorize_promotion(self):
        council = close_council(
            CouncilMap("Question"), "pilot only", ["Evidence is promising."], ["More trials needed."]
        )
        self.assertFalse(council.promotion_authorized)

    def test_stance_change_requires_reason(self):
        council = CouncilMap("Question")
        record_position(council, Position("builder", "yes", .6), 1)
        with self.assertRaises(ValueError):
            record_position(council, Position("builder", "no", .7), 2)


if __name__ == "__main__":
    unittest.main()
