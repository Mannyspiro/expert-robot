"""Check bounded composition through the typed research protocol."""
from dataclasses import replace
from itertools import combinations
import unittest

from dot_ai_os.research_protocol import (
    Compatibility, Primitive, Synthesis, bounded_ideonomy, research_episode_demo,
)


class CohesiveIdeonomyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.episode = research_episode_demo({})
        cls.plan = cls.episode["research_plan"]
        cls.primitives = tuple(
            Primitive(name, name, "Proposed operation", ("Toy fixture",),
                      ("Transfer to other inputs",), "Observable differs",
                      ("output-voltage",), ("fixed-input",))
            for name in ("alpha", "beta", "gamma", "delta", "epsilon")
        )
        cls.pairs = tuple(
            Compatibility(a.primitive_id, b.primitive_id, "Declared compatible roles", ("fixed-input",))
            for a, b in combinations(cls.primitives, 2)
        )

    def proposal(self, count):
        return Synthesis(
            {p.primitive_id: "Use " + p.primitive_id for p in self.primitives[:count]},
            "Preserve output voltage", "output-voltage", "Original fixture",
            "Fewer evaluations", "Compare both outputs for every declared input",
        )

    def search(self, syntheses, **limits):
        return bounded_ideonomy(self.plan, self.primitives, self.pairs, trigger="Compare two circuits",
                                max_size=5, syntheses=syntheses, **limits)

    def test_normal_episode_reports_a_provisional_composition(self):
        record = self.episode["lacuna_proposals"]
        self.assertEqual(record["provisional_selection"]["idea_count"], 3)
        self.assertFalse(record["qualification"])

    def test_search_allows_five_ideas_and_chooses_fewer_on_a_tie(self):
        record = self.search((self.proposal(5), self.proposal(3)))
        self.assertEqual(record["coverage"]["examined_combinations"], 26)
        self.assertEqual(record["coverage"]["examined_without_synthesis"], 24)
        self.assertEqual([len(row["primitive_ids"]) for row in record["candidates"]], [3, 5])
        self.assertEqual(record["provisional_selection"]["idea_count"], 3)

    def test_reaching_budget_keeps_a_later_composition_unexamined(self):
        record = self.search((self.proposal(5),), examine_limit=25)
        self.assertEqual(record["coverage"]["unexamined_combinations"], 1)
        self.assertIsNone(record["provisional_selection"])

    def test_pairwise_compatibility_does_not_replace_a_shared_outcome(self):
        record = self.search(())
        self.assertEqual(record["candidates"], [])
        self.assertIsNone(record["provisional_selection"])

    def test_shared_measurement_must_bind_every_contributor(self):
        with self.assertRaisesRegex(ValueError, "same declared measurement"):
            self.search((replace(self.proposal(3), measurement_id="candidate-power"),))


if __name__ == "__main__":
    unittest.main()
