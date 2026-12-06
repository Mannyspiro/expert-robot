# Small resumable Merlin experiments

Review date: December 5, 2026, America/Phoenix. This extends the synthetic BioBrain qualification with one small serial experiment graph. It is development code, not a deployment receipt.

## Implemented result

`merlin.experiment_graph` runs typed proposer, challenger, verifier and synthesis stages over the existing `MerlinRegistry`, canonical artifact references, branch validation and `MerlinEventOutbox`. The first exercised workflow is **propose → check → save**. Only one run/definition/accounting table is added to the existing registry database. No new third-party package, provider framework, model weight, service or daemon is required.

Long work consists of bounded stages with durable intermediate results. Reopening the controller resumes its recorded state. Completed work is not dispatched again; stale workers cannot commit; the deadline is not extended by reopening. An external provider run ID can be bound to the current attempt, so polling does not require a second request. The dispatcher must enforce its provider request deadline; the controller rejects late output but cannot forcibly preempt arbitrary Python functions.

The graph does not infer truth from a role name. Ordinary results are proposals or observations. A verifier result is accepted only by an injected deterministic check, and its `verified_result` label is scoped to that configured check. It is not general scientific, business or production approval.

## Measured comparison

The [benchmark JSON](Experiment_Graph_Benchmark.json) compares the same deterministic propose/check/save operations directly and through durable state. Four proposal faults are deliberately injected into sixteen integer-addition fixtures.

| Measurement | Direct checked execution | Durable graph |
| --- | ---: | ---: |
| Correct final fixtures | 16/16 | 16/16 |
| Wall time | 0.569 ms | 183.367 ms |
| Process CPU time | 0.546 ms | 74.377 ms |
| Peak Python allocation | 12,349 bytes | 75,648 bytes |
| All retained file bytes | 475 | 126,913 |

The unchecked proposal has 12/16 correct fixtures. The identical deterministic check repairs all four faults in both modes. The durable mode adds approximately 182.8 ms and 126 KB in this one local run, retaining definitions, intermediate evidence and database metadata. This demonstrates a recovery/accounting tradeoff, not an accuracy advantage from extra models. The direct baseline retains only its final output. Python allocation peaks exclude native memory and do not measure process RSS. No model or API call occurs in this benchmark.

The core's `result_bytes` budget bounds result artifacts, not the complete database, definitions or filesystem footprint. The benchmark reports the latter separately.

## Native Merlin observations

A separate public idea request completed in approximately 111.048 seconds. Its useful proposal was a direct-versus-checked comparison. Its inference that an improvement proves extra calls necessary was rejected, and it did not honor the requested 60-word response length. Two native literature searches returned zero records; they are not evidence of successful paper retrieval.

One new native stage was claimed and bound to a provider run before polling. The invented invoice requested structured fields for two notebooks at 150 cents and three pens at 200 cents. The provider ultimately reported `failed` after approximately **120.046 seconds**, with no answer. It returned no detailed error cause. The controller's 120-second result deadline was retained, cancellation was requested, and the graph was stopped with one attempt and zero automatic retries. No proposed invoice was accepted, checked or synthesized. See [native qualification evidence](Native_Stage_Qualification.json).

This is not a successful live end-to-end model workflow. A failure after roughly two minutes is not enough evidence to diagnose the model, CPU, transport or core binary. Further live model trials should follow a narrowly scoped host diagnostic or a measured provider change, not an automatic retry loop.

The exposed native interface provides no enforceable token ceiling or measured token/cost usage. Native qualification therefore uses `Budget(tokens=None, cost_microusd=None)` and `CallLimits(token_ceiling=None, cost_ceiling_microusd=None)`. Unknown actual totals remain `null` with attempt counts. A finite token or monetary budget blocks a dispatch when its corresponding adapter-enforced ceiling is absent. Integer ceilings are dispatcher contracts; request wording does not enforce them. Ledger fields named `charged` are conservative budget debits, not necessarily measured provider bills. Known overspend remains recorded even when its result is rejected.

## Drive recovery evidence

A **21,193-byte ZIP** contains fourteen archive members, totaling **271,865 uncompressed bytes**: consistent SQLite backups, exact content-addressed blobs, checkpoints, public/synthetic evidence and a manifest. It covers one completed deterministic graph and one cancelled native attempt. It is a small qualification snapshot, not a production host backup or a new compression benchmark.

Archive SHA-256: `a889643b8dbab6b57c9cc7cb71241b57eaf8661576391eb2e803c057b370fc5c`.

The snapshot was uploaded through the connected Drive account, metadata was checked, the complete raw file was downloaded, and every manifest member was verified. Both databases passed SQLite integrity checks. Both graph states matched their saved checkpoints apart from elapsed time; all five referenced artifacts were readable and verified. Neither restored graph dispatched another stage. The native failure remained visible. See [restore receipt](Drive_Checkpoint_Restore.json).

This proves a small connector-mediated backup/restore. It does not establish host-side Drive OAuth, a qualified Titan route, current free capacity, or 4-TB-scale performance. Keep Drive as durable cold storage and a small local working set for active computation. The existing accordion/film-roll prototype remains separately measured in [BioBrain results](BIOBRAIN_RESULTS.md); do not generalize its repeated-data compression benefit to arbitrary files.

## Small capability inventory

One pinned Apache-2.0 upstream webapp-testing skill was archived with its license, helper, examples and a verification manifest. Six upstream files contain 22,394 bytes; including the manifest gives 26,388 uncompressed bytes and an **11,311-byte ZIP**. Its complete Drive download matched SHA-256 `6f7beac1bc898f2c2b442a411a108a72400ec9b47fc994bd498accf4a47a5cb1`.

The archive remains inert. Activating its Playwright/browser workflow has a separate unmeasured footprint. No upstream script was executed and no new browser package was installed.

The [capability review](OPEN_SOURCE_CAPABILITY_REVIEW.md) and [machine-readable catalog](open_source_catalog.json) pin sources, licenses, known byte counts, unknown measurements and adoption conditions. OpenBot's full stack, LangGraph, rclone and llama.cpp are deferred. Two small open-weight model artifacts are listed for conditional measurement; none was downloaded. Existing public/synthetic model access is not a qualified private-content route.

## Reproduce and integrate

Run the local demo with a new state directory:

```sh
python scripts/merlin_experiment_graph_demo.py --state-dir /tmp/merlin-experiment-example --output /tmp/merlin-experiment-result.json
PYTHONPATH=python python -m unittest discover -s tests -p test_experiment_graph.py -q
```

For a separately dispatched native call, claim a graph stage, start the provider request, then call `bind_external_run(dispatch, provider="merlin-production", external_run_id=provider_run_id)`. Reopen the same registry and use `current_dispatch(run_id, worker_id)` to recover the existing lease. Finish with a `StepResult` only while the original deadline and lease remain valid. Do not expose lease/fencing identifiers in exported user-facing checkpoints. A later process must not start another request just because it lost its in-memory handle.

Twenty focused graph tests passed. Independent bounded review reproduced and confirmed fixes for late verifier commits, lost known overspend, completion recovery after acknowledgment, changed candidates after a pre-acknowledgment crash, and malformed node definitions. It also checked finite versus unmetered token handling. The combined graph/BioBrain/Drive/diagnostic suite passed **69 tests**. No paid CI runner was requested.

## Qualification boundary

This change accepts public/synthetic classifications only; classification is a caller assertion, not a private-content detector. It includes no private source-file contents, deployed host adapter, automatic research service, Titan deployment receipt, model training, frontier-quality claim, reconstructed insect connectome, or biologically validated brain. Capability should expand only when a matched evaluation shows a useful improvement in quality, recovery or resource use.

Primary research supporting selective extra computation, with results limited to the papers' respective settings:

- [Scaling LLM Test-Time Compute Optimally Can Be More Effective than Scaling Model Parameters](https://arxiv.org/abs/2408.03314)
- [Compute-normalized comparison of debate and self-correction](https://arxiv.org/abs/2605.00914)
