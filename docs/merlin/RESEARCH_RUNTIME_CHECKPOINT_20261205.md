# Merlin research and runtime checkpoint — 2026-12-05

This record separates current operations, tested candidates, and missing evidence. Only public/synthetic research and minimum control-plane diagnostics were used.

## Active operation

- Existing daily research automation enabled for 09:00 America/Phoenix, first next occurrence 2026-12-06.
- One bounded native research submission per occurrence; prefer deterministic tools and OCI/Production Merlin local models; no Codex subagents by default.
- Combined ChatGPT/Codex use is a monitored 2% rolling-24-hour target, not an enforceable hard cap. Account and per-family usage are not verified here. No separately billed API fallback is enabled.
- Avrea ceiling: 100 summed runner-minutes per Phoenix day only when unused, otherwise subtract reconciled use and reservations. This work launched zero Avrea jobs.
- GitLab remains repository-read/download only. No files were deleted.

## Verified public research

Production Merlin literature job `255a24be974e45cbbc1e7be347200e09` completed for “efficient neural inference KV cache memory management” using Crossref, limit 2. Raw response SHA-256: `dd451f4c5aa886d897ef93eb710b8b8741378ab9cc341489c34d12128bbb7e5e`. Retrieval errors: none. Claims remain NOT_VERIFIED.

- https://doi.org/10.1109/iicaiet70567.2026.11805447
- https://doi.org/10.52202/085713-3773

The real interface is enqueue with `merlin_research_submit`, then inspect the exact ID with `merlin_research_get`. No separate wake API was verified. Literature retrieval does not compile Lean or execute architecture simulations.

## Reviewable source changes

- [PR 241](https://github.com/Mannyspiro/expert-robot/pull/241): budget qualification ledger; 25 synthetic tests. No provider authority adapter or live hard cap.
- [PR 242](https://github.com/Mannyspiro/expert-robot/pull/242): evidence-capturing searches stop retaining unusable summary cache entries; 4 offline regressions. Synthetic 100-job comparison retained 100 entries before and zero after with matching results/evidence. Targets compatible operations branch; not deployed. Direct-call eviction remains out of scope.
- [PR 243](https://github.com/Mannyspiro/expert-robot/pull/243): three selectable mathematician/RSI council roles; 41 synthetic tests. Existing six default roles remain unchanged. Prepared OpenAI agent payloads are separate from the executable council integration. No Hermes consumer or delivery receipt was established.
- [Cace PR 122](https://github.com/morganaspim/Cace-app/pull/122): safe stage-specific OCI HTTP diagnostic; 13 offline tests. Targets compatible gateway branch.

No changes above were merged or deployed. CI was skipped on source candidates. Explicit OCI control probes below used only the existing self-hosted runner.

## OCI blocker

- Earlier [run 47571147152](https://github.com/morganaspim/Cace-app/actions/runs/47571147152): generic HTTPError, 9 seconds.
- Candidate [run 47573166660](https://github.com/morganaspim/Cace-app/actions/runs/47573166660): initialization at the fixed configured MCP endpoint returned HTTP 404, 11 seconds. Receipt reports no host mutations and no qualification.
- Public service unit, server module, installer, and README all agree with the probed endpoint. No alternate route is established.
- Missing live evidence: identity/source digest of the listener, effective nonsecret bind/path, installed MCP SDK version, and binding to the intended release. Existing tools do not expose these fields. No arbitrary routes or environment files were inspected.
- Total runner time for these two probes: 20 seconds on existing self-hosted OCI. No Avrea or paid GitHub runner.

## Private demo boundary

Merlin Demo Room is a private Sites deployment with named viewers. It contains public citations, synthetic cellular-automaton experiments, equivalent representations, prepared director scenes, and canvas-only local recording. It has no business data, host-status endpoint, arbitrary proxy, model-generation endpoint, or guest research-submission endpoint.

An optional connected-app check verifies one fixed approved public record using the visitor's own consent/connection. Hosted visitor consent has not been tested. Browser fixtures, successful publication, and native Merlin reads do not establish hosted connector success.

All 256 elementary rules were compared at widths 3, 5, and 121 for 71 generations. Exact final states matched for full-history and rolling-row algorithms. The display reports logical storage cells, not measured process RAM or general formal proof. The demo does not reproduce the cited AI papers.

## Coverage and remaining access

- GitHub: inspected relevant source revisions, PRs, workflow definitions and exact OCI job logs. This is scoped coverage, not every repository or historical commit.
- Production Merlin: native status, text-chat availability probes in the prior work, and the public literature queue. Core protocol readiness and protected-content route qualification are separate and remain unverified.
- OpenAI setup chats: earlier implementation was not completed and no saved agent/session was created. Current Agents API list attempt with configured project credentials returned HTTP 401. No write/session/inference request followed. Current official create/list/update contracts were checked; reusable definitions are prepared in this PR.
- Morgan Drive: private build-history contents not ingested; signed-in local Chrome is not attached to this Cloud workspace. The Titan route prerequisite remains unresolved.
- GitLab: read/download-only scope; private repository contents not ingested.
- Other useful sources: exact OCI release/service manifests, model/council registries, authenticated Hermes outbox receipts, primary papers and corrections, official Lean/mathlib releases, reproducible benchmark artifacts. Track each source's version, access, license, and evidence class rather than claiming “full context.”
- Local Windows performance: not measured or changed from this Cloud computer. No deletion or backup claim.

## Next discriminating tests

1. Obtain the minimal OCI listener/release control-plane evidence to explain the 404; do not infer authentication failure from it.
2. Qualify the exact Titan route before private business/Drive processing.
3. Supply valid project-scoped Agents API access for saved-definition creation/readback; automatic paid API sessions remain disabled.
4. Review and deploy compatible source candidates through the existing release process with rollback and measured capability/performance checks.
5. Verify the private demo's live evidence check as an invited visitor; record actual consent and tool result separately from publication.

## Performance-awareness update — 2026-12-05

The user requires all Merlin work to balance at least capability/quality gains, current storage, RAM/VRAM, active resources, and goal/research cost-benefit. [The standing policy](PERFORMANCE_AWARENESS_20261205.md) covers shared accounting, freshness, effective headroom, cheaper alternatives, marginal value, monitoring overhead, and deployment acceptance. Shared council instructions and all three prepared OpenAI definitions now include identical guidance. In-memory existing council parser/packet construction passed for all three roles; six default roles remain available. No model was called.

This remains advisory policy until actual workers and dispatch paths enforce it. Native status exposes no disk/RAM utilization and reports core_protocol_healthy=false. Do not substitute Cloud measurements or model assertions for production telemetry. Unknown or stale essential measurements defer heavy work/expansion; minimal control/recovery and already bounded authorized public retrieval remain available. No new collector, scheduler, paid inference, cleanup, merge or deployment is implied. The existing daily automation is updated separately and retains its existing schedule and usage limits.
