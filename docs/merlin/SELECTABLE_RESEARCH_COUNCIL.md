# Selectable Merlin research council roles

This candidate wires the reviewed `config/agents/mathematician_rsi.json` contract
into Merlin's existing local council model requests. It does not create or edit
an OpenAI API agent, deploy a service, or activate a local scheduler.

The default council remains the same six roles. An explicit `role_ids` array
selects one to six distinct roles in the requested order. The optional roles are:

- `mathematician` — Expert Quantum Mathematician
- `rsi_idea_generator` — RSI Idea Generator
- `rsi_experimenter` — RSI Experimenter

`GET /api/council/roles` retains its default `roles` list and reports the optional
contract's availability under `optional_research`. Both `POST /api/council/prepare`
and `POST /api/council/run` accept, for example:

```json
{
  "question": "For a synthetic two-state system, propose invariants and a falsifying test.",
  "context": "Public/synthetic qualification example; no private content.",
  "role_ids": ["mathematician", "rsi_idea_generator"],
  "rounds": 1
}
```

Omitting selection or supplying `null` retains default behavior. Empty,
duplicate, unknown, non-string and oversized selections are rejected. Two rounds
require at least two selected roles. The existing internal visual-only mode is
unchanged and cannot be combined with explicit selection.

Deploy the contract at its repository-relative path together with the Python
source; an optional role fails closed if that file is missing or malformed.
Default and visual-only calls do not load it. Each invocation reads the contract
once and retains its exact SHA-256 in prepared packets and the execution
transcript, binding the instructions used across all selected roles and rounds.

Shared research instructions and policy data enter the actual system messages.
The model must already pass the existing local-model qualification gate; the
adapter remains loopback-only. These are **advisory text roles**: this council
does not execute Lean, simulations, source edits, or Hermes handoffs. Any later
Hermes delivery must use `PromptOutboxPublisher` with registered recipients and
its existing admission checks. This change adds no consumer or publication.

The family 2% rolling-24-hour Codex target is monitored guidance, not a guaranteed
cap. Prompt instructions do not enforce resource budgets or qualify Titan/private
content protection. The profile records an enabled external daily automation;
its local automatic dispatch remains disabled. This code does not change that
external automation. Prepared demo scenes must not be presented as live agents.

Validation uses synthetic HTTP fixtures and captured request bodies, with zero
real model calls. Run from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=python python -m unittest discover -s tests -p 'test_council*.py'
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=python python -m unittest discover -s tests -p 'test_app_model_transport.py'
```
