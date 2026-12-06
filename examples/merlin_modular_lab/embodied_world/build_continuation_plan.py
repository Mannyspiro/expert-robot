"""Render the human-readable continuation plan from the canonical plan.json."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
plan = json.loads((ROOT / "plan.json").read_text())
flow = plan["continuation"]
rows = [
    "# Merlin continuation plan",
    f"\nCanonical plan revision **{plan['revision']}**. This is a readable projection of `plan.json`, not a second task store.",
    "\n## Working rule",
    "\n" + flow["instruction"],
    "\n" + flow["selection_rule"],
    "\nA completed experiment may be a negative result. Evidence of completion does not imply that its candidate passed or that Production is qualified.",
    "\n## Current bounded goal",
    f"\n**{flow['active_goal']}**",
]
if flow.get("active_steps"):
    rows += ["\n| Small step | Output and check | Budget / stopping boundary |", "|---|---|---|"]
    for step in flow["active_steps"]:
        rows.append(f"| {step['id']} | {step['output']}. {step['check']} | {step['budget']} |")
rows += ["\n## Completed checkpoints", "\n| Milestone | Observed outcome | Evidence |", "|---|---|---|"]
for done in flow["completed_this_revision"]:
    rows.append(f"| {done['goal']} | {done['scope']} | " + "; ".join(done["evidence"]) + " |")
rows += ["\n## Small ready steps", "\nThese are candidates after the active goal closes. Choose one; do not launch the list in parallel.", "\n| Goal | Specific output | Measurable completion | Limit |", "|---|---|---|---|"]
for item in flow.get("small_ready_queue", []):
    rows.append(f"| {item['id']} | {item['specific']} Output: {item['output']} | {item['measure']} | {item['budget']} |")
rows += ["\n## Concrete blockers", "\n| Goal | Missing prerequisite |", "|---|---|"]
for blocked in flow["blocked_goals"]:
    rows.append(f"| {blocked['goal']} | {blocked['reason']} |")
storage = plan["bounds"]["storage_inputs"]
rows += [
    "\n## Drive and resources",
    f"\nPlanning uses **{storage['reported_available_bytes']:,} bytes available** and separately **{storage['reported_used_bytes']:,} bytes used**, as reported by the user. The used amount is not subtracted again. Provider quota is still unverified.",
    "\nThe paid external model/API/compute allowance is **$0**. Exact commercial license and resource admission remain necessary. Drive space is not inference RAM, and zero external API use does not measure electricity or total cost.",
    "\n## Resume protocol",
    "\n1. Read the latest canonical plan and the active goal's receipt/checkpoint.",
    "2. Reuse completed work whose evidence still matches its source.",
    "3. Run one smallest useful ready step with a fixed output, baseline, acceptance check and limit.",
    "4. Record actual time, bytes, memory and quality where measured; keep unknowns explicit.",
    "5. Save the result, update this same plan, then choose the next step. A blocker changes the queue; it does not authorize bypasses, paid fallbacks or private-content routing.",
]
target = ROOT / "deliverables/Merlin_Continuation_Plan.md"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text("\n".join(rows) + "\n")
print(json.dumps({"revision": plan["revision"], "path": str(target), "bytes": target.stat().st_size}))
