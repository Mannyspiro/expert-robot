"""Follow a model-generated research plan using bounded analytical operations."""
from __future__ import annotations

import json
from math import gcd, lcm
from time import monotonic
from typing import Callable

MAX_STEPS = 6
MAX_ROUNDS = 2
MAX_REPLY_CHARS = 24_000
OPERATIONS = {"gcd": gcd, "lcm": lcm, "remainder": lambda x, y: x % y}
MODES = {"inductive", "deductive"}


def _text(value, limit=1_000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("research plan requires bounded nonempty text")
    return value


def _object(raw):
    if not isinstance(raw, str) or len(raw) > MAX_REPLY_CHARS:
        raise ValueError("research model reply exceeds its text budget")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("research model must return one JSON object")
    return value


def _validate_plan(plan, remaining):
    if set(plan) != {"goal", "ideas", "steps"}:
        raise ValueError("research plan requires goal, ideas and steps")
    _text(plan["goal"])
    ideas, steps = plan["ideas"], plan["steps"]
    if not isinstance(ideas, list) or not 2 <= len(ideas) <= 17:
        raise ValueError("research plan must select 2–17 ideas")
    for idea in ideas:
        _text(idea, 300)
    if len(set(ideas)) != len(ideas):
        raise ValueError("research plan ideas must have distinct roles")
    if not isinstance(steps, list) or not 2 <= len(steps) <= min(4, remaining):
        raise ValueError("research plan exceeds its remaining step budget")
    modes = set()
    for step in steps:
        if (not isinstance(step, dict)
                or set(step) != {"mode", "action", "task", "check"}
                or not isinstance(step["mode"], str) or step["mode"] not in MODES
                or step["action"] not in ("analyze", "measure")):
            raise ValueError("research step must declare reasoning mode, action, task and check")
        modes.add(step["mode"])
        _text(step["task"])
        _text(step["check"])
    if modes != MODES:
        raise ValueError("research plan must include induction and deduction")
    return plan


def _measure(raw):
    spec = _object(raw)
    if set(spec) != {"operation", "cases"}:
        raise ValueError("measurement requires an operation and cases")
    operation, cases = spec["operation"], spec["cases"]
    if (not isinstance(operation, str) or operation not in OPERATIONS
            or not isinstance(cases, list) or not 1 <= len(cases) <= 16):
        raise ValueError("unsupported bounded arithmetic measurement")
    for case in cases:
        if (not isinstance(case, list) or len(case) != 2
                or any(type(n) is not int or abs(n) > 10**12 for n in case)
                or (operation == "remainder" and case[1] == 0)):
            raise ValueError("invalid arithmetic observation inputs")
    return {"operation": operation, "cases": cases,
            "values": [OPERATIONS[operation](*case) for case in cases]}


PLAN_PROMPT = (
    "Generate a research plan as JSON with exactly goal (string), ideas "
    "(2–17 distinct strings, each with a necessary role), and steps (2–4 objects). "
    "Each step has mode (inductive or deductive), action (analyze or measure), "
    "task, and check. Include both modes. Induce from observations or bounded "
    "examples. Deduce predictions or derive claims from explicit premises. "
    "Use analogies to simplify a hard step and say what must survive translation "
    "back. The only measured operations are gcd, lcm and integer remainder. "
    "A formal proof requires a separate Lean check. Respect the remaining budget."
)


def run_research(complete: Callable[[str, dict, float], str], goal: str,
                 *, timeout: float = 120) -> dict:
    """Generate, execute and optionally revise a plan on the same request.

    The provider can propose bounded arithmetic inputs, but cannot execute code,
    select endpoints, or assert a measurement on the executor's behalf.
    """
    _text(goal, 12_000)
    deadline = monotonic() + timeout

    def ask(instructions, state):
        seconds = deadline - monotonic()
        if seconds <= 0:
            raise TimeoutError("autonomous research deadline expired")
        reply = complete(instructions, state, seconds)
        if not isinstance(reply, str) or len(reply) > MAX_REPLY_CHARS:
            raise ValueError("invalid bounded research model reply")
        return reply

    plans, results = [], []
    review = None
    try:
        for _ in range(MAX_ROUNDS):
            remaining = MAX_STEPS - len(results)
            plan = _validate_plan(_object(ask(PLAN_PROMPT, {
                "request": goal, "completed_steps": results, "previous_review": review,
                "remaining_steps": remaining,
            })), remaining)
            plans.append(plan)
            for step in plan["steps"]:
                context = {"goal": plan["goal"], "ideas": plan["ideas"], "step": step,
                           "prior_step_results": results}
                if step["action"] == "measure":
                    value = _measure(ask(
                        "Translate the planned test into JSON with operation (gcd, lcm or remainder), "
                        "and cases (1–16 pairs of bounded integers). Provide inputs only.", context))
                    status = "computed"
                else:
                    value = _text(ask(
                        "Do the named plan step now. Give the actual argument or conjecture "
                        "and check it against its stated criterion. Try a simpler analogous "
                        "representation if blocked, and translate the result back. "
                        "Do not claim tool execution or Lean verification.", context), 4_000)
                    status = "model_analysis"
                results.append({"plan": len(plans), "step": step, "status": status, "result": value})
            review = _object(ask(
                "Review the executed results against the goal. Return exactly JSON status "
                "(complete or revise) and summary (string). Separate measured results "
                "from deductions, conjectures and unverified Lean drafts. Revise only if "
                "a specific obstacle remains and there is enough budget.",
                {"request": goal, "plan": plan, "results": results,
                 "remaining_steps": MAX_STEPS - len(results)}))
            if set(review) != {"status", "summary"} or review["status"] not in ("complete", "revise"):
                raise ValueError("invalid research review")
            _text(review["summary"], 8_000)
            if review["status"] == "complete":
                return {"status": "completed", "plans": plans, "steps": results, "summary": review["summary"]}
            if MAX_STEPS - len(results) < 2:
                break
    except (ValueError, TypeError, TimeoutError, OSError) as exc:
        return {"status": "blocked", "plans": plans, "steps": results,
                "summary": "Research stopped on a bounded execution error.",
                "error_type": type(exc).__name__}
    return {"status": "budget_exhausted", "plans": plans, "steps": results,
            "summary": review["summary"]}
