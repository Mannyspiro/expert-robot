# Interactive research demo: implementation contract
User instruction: 2026-12-05, America/Phoenix.
Status: requested behavior recorded; chat, dynamic question-driven directing, automatic archival and ratings are NOT implemented or deployed by this document.

## Visitor permissions
Keep the existing named-invite Sites audience and viewer roles. Viewing permits replay, research/STEM questions and their implications, and ratings; it grants no site editing, production tools, arbitrary commands, file browsing, account administration or broader sharing. Authorize every server operation using platform identity and the current audience; never trust a client-supplied user ID. Service credentials do not identify a viewer and cannot submit ratings or questions.

## Question-to-demo flow
1. Display that demo questions must contain public STEM material only, and that accepted generated animations are shared with the named demo audience. Do not archive raw prompts, visitor identity or conversation history in public GitHub.
2. Enforce input length, per-visitor and aggregate admission limits, idempotency, one active request per visitor, total family resource reservations and cancellation. Server-side scope checks must reject non-STEM requests, attempts to access business records/host state and instructions to bypass the scope. Uncertain classification does not authorize model/tool execution. A keyword filter alone is not sufficient.
3. Prefer an exact approved answer/scene cache matched to source revisions, or deterministic rendering of an existing exhibit. Otherwise use one bounded qualified Production Merlin request, through the visitor's supported consent/connection or another explicitly qualified service path. Never expose an owner's connector credentials. No paid API fallback.
4. Treat model output as untrusted declarative data. The director selects allowlisted scene types: question, source evidence, equation, chart, bounded simulation, comparison, uncertainty and implications. Validate schema, counts, numeric domains, duration, approved citations and text limits. Never execute returned JavaScript, arbitrary HTML, URLs, browser commands, CSS or tool calls.
5. Render approved scene data immediately with reusable browser components. Stream explanatory text only when independently supported; otherwise show actual pending state, not invented progress. Provide pause, previous/next, replay, reduced motion and a readable transcript. Preserve scientific scope: observation, hypothesis, simulation, proof and implication are distinct.
6. Save the immutable question-summary, sanitized answer, citations, scene JSON, renderer version, seeds and parameter values as a replayable animation. This compact scene artifact is the primary recording: replays require no inference. It does not imply that a rendered video was uploaded.
7. Where supported and admitted, capture only the presentation canvas, encode one bounded delivery video, validate size/type/hash and attach it to the same private library record. Never capture desktop, microphone or other tabs. If encoding/upload fails, keep the replayable scene and explicit pending/failed video status; do not claim an upload.
8. Publish to the named-invite library only after public/synthetic-content and scientific-scope checks pass. Ambiguous/private content remains excluded. Do not overwrite earlier demos. Store new versions and source relationships.

## Ratings
Use durable private D1 records keyed by server-established Site user ID and immutable animation revision. Allow one current integer rating 1–5 per invitee per revision, with idempotent replacement of that invitee's own rating. Show aggregate average and number of distinct raters; do not disclose emails or other viewers' identities. Validate identity, same-origin requests, content type, body size, rating range and referenced ready demo. Viewers cannot rate as another user, alter another rating or create/edit library entries through the rating endpoint. Ratings are feedback, not scientific verification or permission for automatic model training.

## Storage and cost
GitHub: sanitized schemas, source scenes, renderer code and deployment evidence. No visitor raw text or rating identities in public repositories.
Private D1: demo metadata, scene JSON and ratings.
Private object storage: admitted encoded videos and posters through authenticated same-origin allowlisted media routes, with seek support and no bucket listing.
Prefer replayable scene JSON over repeated video generation; store a compact video once where useful. Deduplicate by content plus renderer/source identity. Enforce artifact and cumulative storage ceilings before writes, and record actual bytes, wall time, model/runner use and failure costs. Preserve current family 2% monitored Codex target, reconciled Avrea allowance, backup-before-deletion policy and five performance dimensions.
Sub-bots remain off unless Merlin records evidence, named specialists and the minimum justified count. A director is initially a deterministic scene planner/renderer, not an automatic extra model agent.

## Qualification and acceptance
Current native status: bridge connected, Studio/model/text chat available, literature queue ready; core_protocol_healthy=false. This is not evidence that the actual visitor chat/consent route or Titan protection is qualified. Existing demo supports one fixed public research read only. Do not replace it with a general production proxy.
Before live visitor chat: qualify the exact content route and its deployment receipt; verify actual hosted connector actions, consent, timeout, cancellation, admission and response minimization. Minimum control and synthetic tests may continue.
Before release: verify signed-in invited user success; anonymous and non-invite rejection; cross-origin and impersonation rejection; STEM scope failures and prompt injection; valid/invalid director scene data; no executable model output; duplicate and concurrent submissions; resource saturation; cancellation; scene replay with zero inference; upload interruption; private media access; rating isolation/upsert/aggregation; desktop/mobile/reduced-motion behavior. Distinguish synthetic fixtures, service checks and real visitor tests.

## Next implementation milestones
A. Implement private D1 schemas and deterministic scene/rating service with synthetic fixtures; keep live question dispatch gated.
B. Implement visitor UI, template director, replay and source/implication labels.
C. Qualify the real production content path and budget/consent gate; then connect bounded STEM answering.
D. Add private video storage and validated archival, test invited visitor workflow, and publish without audience expansion.
