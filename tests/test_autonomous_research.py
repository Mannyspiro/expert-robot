"""Exercise the actual plan, observation, and revision loop with a fake model."""
import json
import unittest

from merlin.autonomous_research import run_research


def generated_plan():
    return {
        "goal": "Compare two periods",
        "ideas": [f"Idea {i} has a declared role" for i in range(17)],
        "steps": [
            {"mode": "inductive", "action": "measure", "task": "Look at common periods",
             "check": "Compare the computed periods"},
            {"mode": "deductive", "action": "analyze", "task": "Derive a prediction",
             "check": "State a consequence under the stated assumptions"},
        ],
    }


class AutonomousResearchTests(unittest.TestCase):
    def test_follows_both_modes_then_replans_from_actual_observations(self):
        requests = []
        sequence = iter([generated_plan(), {"operation": "lcm", "cases": [[6, 8]]},
                         "A common period is divisible by both periods.",
                         {"status": "revise", "summary": "Check a control."},
                         generated_plan(), {"operation": "remainder", "cases": [[24, 8]]},
                         "The control agrees with divisibility.",
                         {"status": "complete", "summary": "The control agreed."}])

        def complete(prompt, state, timeout):
            requests.append(state)
            value = next(sequence)
            return value if isinstance(value, str) else json.dumps(value)

        result = run_research(complete, "Compare periods")
        self.assertEqual(result["status"], "completed")
        self.assertEqual([step["result"]["values"] for step in result["steps"]
                          if step["status"] == "computed"], [[24], [0]])
        self.assertEqual(len(result["plans"]), 2)
        self.assertEqual(requests[4]["completed_steps"][0]["result"]["values"], [24])

    def test_rejects_other_operations_without_running_them(self):
        replies = iter((generated_plan(), {"operation": "shell", "cases": [[1, 2]]}))
        result = run_research(lambda *_: json.dumps(next(replies)), "Try a plan")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["steps"], [])
