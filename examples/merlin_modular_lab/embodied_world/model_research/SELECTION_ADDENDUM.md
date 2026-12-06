# Model-selection audit: current policy supersedes eligibility

## Current policy supersession

The active rules are in [CURRENT_POLICY.md](CURRENT_POLICY.md) and the exact
`../model_policy/policy.json` allowlist. Only pinned DeepSeek-V4.1-Flash-1017
(MIT), Qwen4-35B-A3B-FP8 (Apache-2.0) and the Qwen3-0.6B Q8 pilot (Apache-2.0)
are eligible for their explicit archive scopes. Custom-license models and other
unreviewed releases are excluded regardless of historical benchmark rank.

All new inference is blocked in the browser and Site `callTool` before queue
insertion. The cap on new external spend is $0; unknown costs are denied.
Declared zero cost is not provider billing enforcement. The user now reports
5,000,000,000,000 bytes **available**, separately from 14 GB used; provider quota
still requires verification. The full 639,464,468-byte pilot, including README
and LICENSE, has been restored and verified. The policy-gated direct streaming
route has 23 mock/guard tests and defaults to dry run without authentication;
full frontier transfer remains pending. Legacy filesystem live execution is
retired; old execution instructions and immutable research archives are
historical snapshots, not supported releases.

## Historical selection review

The comparison below is the dated review as originally recorded. Its uses of
“current,” “remains” and commercial alternatives refer to that snapshot, not
current eligibility. Exact model/license/manifest pins, not these rankings,
control the active policy.

Reviewed December 5, 2026, America/Phoenix. Public sources only. This addendum records a second review after the original research archive was frozen; it does not alter that archive's historical hashes.

The first permissively licensed frontier archive target remains **deepseek-ai/DeepSeek-V4.1-Flash-1017**, pinned in `deepseek_archive_manifest.json`. The exact publisher MIT license was retrieved and retained. Its 48 weights plus seven inert supporting files occupy 510,310,573,012 bytes. This is a storage target, not a claim that an inference host is qualified or that the model is universally best.

Current Artificial Analysis Intelligence Index v5.0.2 reports 32 for [DeepSeek Flash 1017](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017) and 47 for [Kimi K3.1 Pro](https://artificialanalysis.ai/models/kimi-k3-1-pro). Kimi therefore remains the stronger externally measured aggregate option in this reviewed pair, with its own custom commercial terms and a much larger pinned archive. Those results are external endpoint/harness measurements, not local measurements of the downloaded checkpoints.

The smaller [Qwen4-35B-A3B-FP8](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8) candidate declares Apache-2.0 and has a pinned 60,165,780,266-byte weight set. It belongs in a later host qualification and task-quality comparison; it was not downloaded or executed here.

An additional candidate is [XiaomiMiMo/MiMo-V2.6-Pro-MOPD](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-MOPD), whose official card declares MIT and exposes downloadable weights. A standalone license file was not retrieved in this audit. The current [MiMo-V2.6-Pro benchmark page](https://artificialanalysis.ai/models/mimo-v2-6-pro) reports 30, but it does not identify MOPD as the exact checkpoint tested. This is insufficient evidence to replace the pinned DeepSeek target. No MiMo archive was downloaded.

The current higher-scoring MiniMax-M4 and GLM-5.4 API entries are not substitutes for downloadable weights at this review date. Step 5's current scored API and the separately downloadable Step-5-Preview are different versions; Preview carries a custom StepFun license. Cached older GLM-5.2 scores from a previous benchmark version were excluded from the comparison. Model family names, cached leaderboard values and labels such as “Apache-style” do not substitute for checking the exact release and license.

“Open weights” here means the weights are available. A permissive weight license alone is not an audit of the complete training system or an assertion of compliance with every open-source-AI definition. Retain upstream copyright/license notices, and keep model licensing separate from the original Merlin application's MIT/GPL scopes.

The decision rule is capability on useful tasks, business-use terms, storage, host memory, latency and total cost. Only storage bytes and external benchmark results are currently available for the frontier candidates. Inference quality, real host resource use and monetary cost in Merlin remain unmeasured.
