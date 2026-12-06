# Incremental Merlin experiments — working plan

Date: December 5, 2026 (America/Phoenix). Parent: BioBrain qualification, commit ccab703a4f194388c7e4f239463db30d6f27782d.

## Goal and user steering

Make long research useful through bounded stages, persistent progress, recovery and verification. Start with one small end-to-end workflow; expand capability only when measured benefit justifies resource use. Useful operator-created learning, research and project materials are in scope; photos and unrelated personal material are excluded. Private source contents remain gated by the existing Titan requirement unless the operator explicitly grants a narrower route exception.

## Initial frame

- Baseline: direct deterministic execution, plus one current-model response where a model is useful.
- Candidate: propose → check → save, serial execution using existing registry artifacts and event-outbox leases.
- Observable: verified task outcome; retries/recovered checkpoints; wall time, CPU time, Python tracked peak memory and persisted bytes where locally observable.
- Unknowns: hosted model tokens, CPU, memory and marginal dollar cost unless returned by the provider. Unknown is not zero.
- Falsifier: no improved outcome or recovery with greater cost means keep the simpler baseline.
- Budget: no paid CI or new service provisioning; no bulk model downloads; one small upstream skill archive; no general multi-agent framework installation.
- Novelty: connection patterns are experimental configurations, not claims of a novel biological brain or frontier performance.

## Execution milestones

1. Ask Production Merlin for a bounded public experiment idea and inspect primary research on test-time compute and agent verification.
2. Reuse the canonical registry/outbox to implement persistent three-stage execution with fencing, explicit cancellation, retry and budgets.
3. Execute the smallest synthetic demonstration, then one bounded live model stage if the current tool permits it. Verify independently.
4. Save a consistent checkpoint and evidence to the connected Drive account. Verify upload integrity and recovery.
5. Archive one small licensed upstream skill with pinned source and exact byte/digest manifest. Load it only when an actual task needs it.
6. Record a tiny capability shortlist with source/license/resource evidence and reasons to defer additions.
7. Keep created-file discovery metadata separate from public artifacts. Read content only within the approved scope and protection route.

## Acceptance

- A completed stage is not repeated on restart.
- A stale or cancelled worker cannot commit a result.
- Timeout preserves prior checkpoints and does not imply successful reasoning.
- Evidence is not promoted by role name or agreement alone.
- A finite monetary/token budget requires an adapter-enforced ceiling. Unknown actual usage stays null; conservative reservations are not provider bills. The native interface uses an explicitly unmetered token/cost setting.
- Exact archive hash and recovered checkpoint match after a small Drive roundtrip.
- No new third-party runtime package is required for the core.
- Any framework/model recommendation separates published requirements, locally measured results and unmeasured costs.

## Relevant evidence and revisions

Merlin's first idea request completed in about 111 seconds. The useful part is a baseline-versus-extra-check comparison. Its inference that any improvement proves extra calls necessary is invalid and is rejected. The requested 60-word output bound was not obeyed. Two native arXiv searches completed with zero records; these are retained as null retrievals, not described as successful paper acquisition.

Independent primary-source reading supports adaptive extra compute and warns against assuming unguided homogeneous debate is beneficial:
- https://arxiv.org/abs/2408.03314
- https://arxiv.org/abs/2605.00914

The scope was reduced after the operator said to start small. Reuse existing state/lease machinery instead of adding another scheduler. Defer OpenBot's full service stack, Zod, rclone, llama.cpp and LangGraph unless a measured unmet requirement warrants them.

## Lens decisions

| Lens | Decision and reason |
| --- | --- |
| Xenomaths | Exploratory analogy only: connected brain roles map to a typed stage graph; compare in ordinary latency, bytes and correctness. |
| Glyph math | Display notation only for role/dependency identities. |
| Phase maths | Deferred; no phase-based computation is needed for checkpoint recovery. |
| Simplex | Deferred until there are measured routing choices to normalize. |
| N-ality | Bookkeeping: preserve separate quality, cost, latency, storage and authority axes. |
| Continuum math | Not applicable to finite task-state transitions. |
| Fuzzy logic | Deferred for relevance ranking; integrity, content scope and authorization remain exact checks. |

## Continuation boundary

This stage does not install a full business platform, download frontier-model weights, train a model, change sharing, grant new privileges or prove Titan deployment. Independent components are added only after their exact benefit and complete required footprint are established.
