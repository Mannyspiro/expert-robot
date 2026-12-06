# Current model, archive and cost policy

This document supersedes the eligibility and transfer-status recommendations in
the dated `MODEL_RESEARCH.md` and `SELECTION_ADDENDUM.md` snapshots. Their older
4 TB assumptions, benchmark comparisons and custom-license analysis remain
historical evidence, not current authorization.

## Exact eligibility

The executable registry is [`../model_policy/policy.json`](../model_policy/policy.json).
It admits archive operations for exactly three immutable model revisions, license
digests and complete explicit file manifests. Other models are refused even if
they share a publisher or permissive license label. Custom licenses are excluded.

| Model | Revision | License | Selected archive bytes | Current status |
|---|---|---|---:|---|
| deepseek-ai/DeepSeek-V4.1-Flash-1017 | `08c8657f02291e11b6f6b63e0e16014f8e748518` | MIT | 510,310,573,012 | Full archive pending; 48 original weight shards and seven inert files |
| Qwen/Qwen4-35B-A3B-FP8 | `4d35041fcd017a5608bd83bb65388757919d029c` | Apache-2.0 | 60,170,449,768 | Not archived; 37-file inert subset, not a qualified runtime |
| Qwen/Qwen3-0.6B-GGUF, Q8_0 | `23749fefcc72300e3a2ad315e1317431b06b590a` | Apache-2.0 | 639,464,468 | Full pilot readback verified; no execution |

The pilot includes the 639,446,688-byte weight file, 6,236-byte README and
11,544-byte LICENSE. All three were restored from Drive and matched their pinned
digests. See `../evidence/pilot_documents_drive_restore.json` and the retained
weight-restoration evidence. License/card provenance and exact obligations are
recorded in `../model_policy/LICENSE_REVIEW.json`; permissive licenses do not
make storage, electricity or compute free.

## Inference and spending

All new inference is blocked in both the browser and the Site `callTool` boundary
**before native queue insertion**. Status, reads and cancellation remain
available. No current runtime supplies the trusted model/license/host/resource
and cost qualification needed to enable inference. Self-attested Boolean flags
cannot qualify a host.

The cap on **new external spend is $0**. Unknown or nonzero cost estimates are
denied. Explicit numeric zero estimates and caps are admission conditions, not
provider billing receipts or independent enforcement of an account's bill. A
live adapter must enforce its provider budget separately. No paid model API or
paid compute is authorized by this policy.

The owner-only Site is published at **v23**, commit
`342a4ccc31bbed0a16475e68d26de05869653a9a`, with MCP present. Publication and the
policy block are separate from native host health. An earlier text request
failed after about 120 seconds; its root cause remains unknown.

## Storage and transfer

The user reports **5,000,000,000,000 bytes available** and separately **14 GB
used**. This is not verified provider quota. Do not deduct the used amount again
from the reported available amount. The authenticated Drive quota check remains
required before archival writes.

The direct-API route is now implemented in `../model_stream/`; statements in the
older research that it was unimplemented describe that earlier snapshot. Its
notebook defaults to dry run without authentication. The approved model/license/
manifest/cost guard runs before live authorization, then provider quota is checked
before writes. It streams at most 8 MiB of payload at a time and retains original
shard names only after exact provider size and SHA-256 verification. The bound is
on payload buffering, not all Python/kernel memory.

**23 mock/guard tests** and bounded public-source range probes passed. No complete
authenticated frontier archive has been transferred. Active-kernel retries use
acknowledged offsets; after kernel loss, completed files are verified and skipped
and the incomplete file restarts in place. Live execution of the old filesystem/
mounted-Drive route is retired. Its prior 112,275,344,880-byte local-space gate,
old execution instructions and immutable research archive are historical
snapshots, not supported executable releases. Read-only planning/verification
does not enable transfer; see `FILESYSTEM_ROUTE_RETIREMENT.json`.

## Product and experiment status

The original Models & Cost UI reads this registry and exports a storage plan. It
does not install, infer or spend. Standalone delivery has four HTML files:
`Merlin_World_Forge.html`, `Merlin_Originals.html` and
`Merlin_Models_and_Cost.html` and `Merlin_Research_Log.html`. Current core/boundary/replay coverage is 21+8+14 =
43 tests; the Site has 32 scoped tests. Browser review exercised planning,
available-space validation, actual JSON export and the disabled model control.

The two-generation parameter experiment in `../improvement/` retained the
baseline: its held-out gain was 2.2333 ready seconds against a predefined 5-second
minimum. The baseline's 4.5667 seconds of remaining headroom made that gate
infeasible on the chosen held-out set; it was not weakened afterward. Generation
2 added no gain. This is bounded synthetic parameter search, not demonstrated
recursive frontier-model self-improvement. No production policy was promoted.

A separately preregistered v2 is now complete. All 12 development evaluations saturated at 600/600 ready seconds, so the baseline was frozen before final evaluation. The final mean was 592.9333 seconds on both sides: zero gain against a feasible one-second gate, with no alternative evaluated on final cases. The baseline remains retained. Exact results and independent review are in `../improvement_v2/`; the read-only Research Log preserves both negative outcomes. See the latest `../plan.json` for the single active continuation milestone.
