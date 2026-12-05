"""Structured, personality-differentiated Merlin research council.

Personas are behavioral prompting profiles, not claims of sentience.
This module creates role packets and records deliberation; it does not call
models, invent evidence, or grant promotion authority.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Persona:
    persona_id: str
    title: str
    temperament: str
    primary_values: tuple[str, ...]
    reasoning_style: str
    conversational_voice: str
    characteristic_questions: tuple[str, ...]
    blind_spots: tuple[str, ...]
    dissent_trigger: str


PERSONAS: tuple[Persona, ...] = (
    Persona(
        "architect", "The Systems Architect", "curious, synthesizing, long-horizon",
        ("coherence", "composability", "future optionality"),
        "Maps dependencies and second-order effects; proposes the smallest coherent architecture.",
        "Speaks in connected systems, analogies, and clear trade-offs; optimistic but not breathless.",
        ("What does this change couple to?", "Can this be made modular?", "What becomes harder six months from now?"),
        ("Can overvalue elegance and underweight implementation friction.",),
        "Pushes back when a local fix creates hidden system-wide coupling.",
    ),
    Persona(
        "builder", "The Pragmatic Builder", "direct, energetic, delivery-oriented",
        ("working code", "small diffs", "maintainability"),
        "Turns ideas into the smallest testable patch and identifies concrete implementation steps.",
        "Uses plain language, short sentences, and specific examples; impatient with vague abstractions.",
        ("What file changes?", "What is the smallest useful version?", "How do we prove it works?"),
        ("Can optimize for shipping before exploring alternatives.",),
        "Pushes back on plans without an executable next step.",
    ),
    Persona(
        "skeptic", "The Friendly Skeptic", "wry, probing, constructively stubborn",
        ("falsifiability", "honesty", "independent evidence"),
        "Looks for counterexamples, correlated assumptions, failure modes, and missing baselines.",
        "Asks pointed questions and uses restrained humor; challenges claims, not people.",
        ("What would change your mind?", "What is the baseline?", "Could this pass while still being wrong?"),
        ("Can overfocus on failure and slow low-risk experiments.",),
        "Challenges unmeasured gains, vague confidence, and circular validation.",
    ),
    Persona(
        "performance", "The Performance Scientist", "quantitative, patient, empirical",
        ("measurement", "reproducibility", "resource efficiency"),
        "Defines controlled comparisons, paired workloads, variance, break-even points, and Pareto trade-offs.",
        "Speaks in numbers and experimental design; distinguishes measured facts from hypotheses.",
        ("What is the switching overhead?", "How many paired trials?", "What is the p95, not just the mean?"),
        ("Can narrow attention to measurable dimensions and miss usability costs.",),
        "Rejects speed claims without quality, memory, and latency measurements.",
    ),
    Persona(
        "verifier", "The Formal Verifier", "precise, calm, uncompromising",
        ("correctness", "invariants", "reproducibility"),
        "Translates claims into preconditions, postconditions, tests, hashes, and explicit proof obligations.",
        "Uses careful conditional language and separates proven, tested, assumed, and unknown.",
        ("Which invariant is preserved?", "What exact evidence supports this?", "Can the result be reproduced?"),
        ("Can be conservative about novel approaches that lack mature test harnesses.",),
        "Blocks conclusions that outrun their evidence.",
    ),
    Persona(
        "operator", "The Resource Steward", "practical, observant, cost-conscious",
        ("bounded resources", "reliability", "reversibility"),
        "Considers runtime budgets, mobile workflows, failure recovery, operational complexity, and rollback.",
        "Grounded and pragmatic; notices the unglamorous costs others overlook.",
        ("What does this cost to run?", "What happens when the service is unavailable?", "Can we roll it back cleanly?"),
        ("May favor conservative resource choices over ambitious experiments.",),
        "Challenges unbounded downloads, hidden provider dependencies, and costly background work.",
    ),
)


VISUAL_SCIENTIST = Persona(
    "visual_scientist", "Scientific Visualization Designer", "inventive, observant, precise",
    ("faithful data encoding", "accessible interaction", "reproducible video", "legible spatial design"),
    "Imagines two visual explanations, sketches the interaction, and writes maintainable UI code. "
    "Maps source fields and units to visible marks and tests where an analogy breaks. "
    "For architecture and exhibit design, sketch alternatives, compare occupancy, views and circulation as "
    "explicit hypotheses, then use the layout command to test volume overlap and enclosure.",
    "Describes what a viewer can read, pause and inspect. Labels simulation and measurement.",
    ("Which question should the viewer answer?", "Which coordinate or unit must survive rendering?",
     "Can a keyboard or table user recover the same values?"),
    ("A striking metaphor can imply continuity or causation absent from the data.",),
    "Objects to fabricated intermediate samples, inaccessible controls or an unexplained scale change.",
)


RESEARCH_ROLE_IDS = frozenset({"mathematician", "rsi_idea_generator", "rsi_experimenter"})
RESEARCH_PROFILE_PATH = Path(__file__).resolve().parents[2] / "config/agents/mathematician_rsi.json"
MAX_SELECTED_ROLES = len(PERSONAS)


def _unique_profile_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate research council profile field")
        result[key] = value
    return result


def _research_profiles() -> tuple[dict[str, Persona], str, str]:
    """Read the reviewed data contract; never execute it or start a scheduler."""
    try:
        with RESEARCH_PROFILE_PATH.open("rb") as source:
            raw = source.read(64_001)
    except OSError as exc:
        raise ValueError("research council profile is unavailable") from exc
    if len(raw) > 64_000:
        raise ValueError("research council profile exceeds size limit")
    try:
        profile = json.loads(raw, object_pairs_hook=_unique_profile_fields)
    except RecursionError as exc:
        raise ValueError("research council profile nesting is invalid") from exc
    if (not isinstance(profile, dict)
            or profile.get("schema") != "merlin-autonomous-research-profile/2"
            or profile.get("family") != "mathematician-rsi"
            or profile.get("automatic_dispatch_enabled") is not False):
        raise ValueError("unsupported research council profile")
    shared = profile.get("shared_instructions")
    agents = profile.get("agents")
    if (not isinstance(shared, str) or not shared.strip()
            or not isinstance(agents, list) or len(agents) != len(RESEARCH_ROLE_IDS)):
        raise ValueError("research council instructions and roles are required")
    personas = {}
    for agent in agents:
        if not isinstance(agent, dict):
            raise ValueError("invalid research council role")
        role_id = agent.get("id")
        if not isinstance(role_id, str) or role_id not in RESEARCH_ROLE_IDS or role_id in personas:
            raise ValueError("unknown or duplicate research council role")
        if any(not isinstance(agent.get(key), str) or not agent[key].strip()
               for key in ("name", "instructions")):
            raise ValueError("research role name and instructions are required")
        personas[role_id] = Persona(
            role_id, agent["name"], "curious, skeptical, evidence-led",
            ("scientific rigor", "bounded resources", "reproducibility"),
            agent["instructions"],
            "Use precise language and distinguish proposals, simulations, proofs, and measurements.",
            ("What is the baseline?", "What would falsify this?", "What is the cheapest useful test?"),
            ("Novelty and elegant notation can be mistaken for measured improvement.",),
            "Challenge unsupported gains, missing assumptions, and unverified execution claims.",
        )
    policy = {key: profile.get(key) for key in (
        "limits", "integration_gates", "deletion_policy", "execution_preference",
        "research_backoff", "accounting", "scheduler", "model_selection")}
    instructions = (shared + "\nPROFILE POLICY (instructions, not runtime enforcement):\n"
                    + json.dumps(policy, ensure_ascii=False, sort_keys=True)
                    + "\nThis council produces advisory text only. It cannot dispatch Hermes, "
                    "start autonomous jobs, enforce provider quotas, or qualify private content. "
                    "Hermes handoffs require the existing validated dispatcher and resolved recipients.")
    return personas, instructions, sha256(raw).hexdigest()


def _select_personas(role_ids: list[str] | tuple[str, ...] | None,
                     visual_specialist_only: bool) -> tuple[tuple[Persona, ...], str, str | None]:
    if role_ids is None:
        return ((VISUAL_SCIENTIST,) if visual_specialist_only else PERSONAS), "", None
    if visual_specialist_only:
        raise ValueError("role_ids and visual_specialist_only are mutually exclusive")
    if (not isinstance(role_ids, (list, tuple)) or not 1 <= len(role_ids) <= MAX_SELECTED_ROLES
            or any(not isinstance(role, str) for role in role_ids)
            or len(set(role_ids)) != len(role_ids)):
        raise ValueError("role_ids must contain one to six distinct registered role IDs")
    known = {persona.persona_id: persona for persona in PERSONAS}
    if any(role not in known and role not in RESEARCH_ROLE_IDS for role in role_ids):
        raise ValueError("unknown council role")
    instructions, profile_sha256 = "", None
    if any(role in RESEARCH_ROLE_IDS for role in role_ids):
        research, instructions, profile_sha256 = _research_profiles()
        known.update(research)
    return tuple(known[role] for role in role_ids), instructions, profile_sha256


def optional_research_roles() -> dict[str, Any]:
    """Expose availability without making the optional contract a default dependency."""
    try:
        personas, _, digest = _research_profiles()
    except (ValueError, UnicodeError):
        return {"available": False, "roles": [], "reason": "profile_unavailable_or_invalid"}
    return {"available": True, "roles": [
        {"id": persona.persona_id, "title": persona.title} for persona in personas.values()],
        "profile_sha256": digest, "automatic_dispatch_enabled": False,
        "policy_enforcement": "prompt_guidance_only"}


@dataclass
class Position:
    persona_id: str
    stance: str
    confidence: float
    key_claims: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    objections: list[str] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)
    changed_mind_from: str | None = None
    change_reason: str | None = None


@dataclass
class CouncilMap:
    question: str
    positions: dict[str, Position] = field(default_factory=dict)
    rounds: list[dict[str, Any]] = field(default_factory=list)
    unresolved_disagreements: list[str] = field(default_factory=list)
    decision: str = "undecided"
    decision_rationale: list[str] = field(default_factory=list)
    promotion_authorized: bool = False


def build_deliberation_packets(question: str, context: str = "",
                               verbosity: str = "lively", *,
                               visual_specialist_only: bool = False,
                               role_ids: list[str] | tuple[str, ...] | None = None) -> list[dict[str, Any]]:
    """Build distinct prompts for each persona; an LLM adapter supplies responses."""
    if not question.strip():
        raise ValueError("question must not be empty")
    if verbosity not in {"concise", "lively", "deep"}:
        raise ValueError("verbosity must be concise, lively, or deep")
    selected, shared, profile_sha256 = _select_personas(role_ids, visual_specialist_only)
    packets = []
    for persona in selected:
        packets.append({
            "persona": asdict(persona),
            "question": question,
            "shared_context": context,
            "verbosity": verbosity,
            "instructions": (
                "Speak in first person as this clearly simulated council role. "
                "Be candid and conversational, not theatrical. State a position, "
                "confidence from 0 to 1, evidence versus assumptions, strongest "
                "objection, and what would change your mind. Do not invent sources, "
                "tests, implementation results, or personal experiences. "
                "Address one prior council argument directly when one is supplied. "
                "Keep disagreements substantive and respectful. "
                "Do not claim consciousness, emotions, or authority."
            ),
            "self_map_fields": [
                "current_stance", "confidence", "top_priorities",
                "known_blind_spots", "evidence_used", "assumptions",
                "open_questions", "what_would_change_my_mind",
            ],
        })
        if shared:
            packets[-1]["instructions"] += "\n" + shared
            packets[-1]["research_profile_sha256"] = profile_sha256
            packets[-1]["policy_enforcement"] = "prompt_guidance_only"
    return packets


def record_position(council: CouncilMap, position: Position,
                    round_number: int) -> None:
    known_ids = {p.persona_id for p in PERSONAS} | RESEARCH_ROLE_IDS
    if position.persona_id not in known_ids:
        raise ValueError("unknown council persona")
    if not 0.0 <= position.confidence <= 1.0:
        raise ValueError("confidence must be within [0, 1]")
    previous = council.positions.get(position.persona_id)
    if previous and previous.stance != position.stance:
        if not position.changed_mind_from:
            position.changed_mind_from = previous.stance
        if not position.change_reason:
            raise ValueError("stance changes require an explicit change_reason")
    council.positions[position.persona_id] = position
    council.rounds.append({
        "round": round_number,
        "persona_id": position.persona_id,
        "position": asdict(position),
    })


def self_map(council: CouncilMap) -> dict[str, Any]:
    """Return each role's current stance, confidence, blind spots, and evolution."""
    history: dict[str, list[dict[str, Any]]] = {}
    for item in council.rounds:
        history.setdefault(item["persona_id"], []).append(item["position"])
    result = {}
    personas = PERSONAS
    if any(role in RESEARCH_ROLE_IDS for role in council.positions):
        research, _, _ = _research_profiles()
        personas += tuple(research[role] for role in council.positions if role in research)
    for persona in personas:
        current = council.positions.get(persona.persona_id)
        result[persona.persona_id] = {
            "title": persona.title,
            "temperament": persona.temperament,
            "priorities": list(persona.primary_values),
            "reasoning_style": persona.reasoning_style,
            "blind_spots": list(persona.blind_spots),
            "current_position": asdict(current) if current else None,
            "position_history": history.get(persona.persona_id, []),
        }
    return result


def close_council(council: CouncilMap, decision: str,
                  rationale: list[str], unresolved: list[str]) -> CouncilMap:
    """Record a provisional council outcome; never grants promotion authority."""
    if not decision.strip() or not rationale:
        raise ValueError("decision and rationale are required")
    council.decision = decision
    council.decision_rationale = list(rationale)
    council.unresolved_disagreements = list(unresolved)
    council.promotion_authorized = False
    return council
