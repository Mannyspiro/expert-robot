# Historical model archive research and current-policy supersession

## Current status — read before the historical snapshot

[CURRENT_POLICY.md](CURRENT_POLICY.md) supersedes the eligibility and execution
recommendations below. The exact allowlist permits only DeepSeek-V4.1-Flash-1017
(MIT), Qwen4-35B-A3B-FP8 (Apache-2.0) and the Qwen3-0.6B Q8 pilot (Apache-2.0),
with immutable revision, license and explicit archive-manifest pins. The custom-
license comparisons below do not authorize those models; another model with an
MIT label is also not automatically approved.

The current browser and Site `callTool` refuse all new inference before queue
insertion. New external spend is capped at $0 and unknown costs are denied;
zero cost declarations are not billing receipts or provider billing enforcement.
The owner-only Site is now published at v22, source
`c2b10e6fcefb71c2fad0b734dbc18e7514b51aad`. Native host qualification is separate;
the earlier approximately 120-second text failure still has an unknown cause.

The latest storage input is **5,000,000,000,000 bytes available**, with **14 GB
used** reported separately. Both are user reports, not verified provider quota;
the used amount must not be deducted again from available space. Earlier 4 TB
assumptions below and in the capability catalogue remain historical.

The three-file pilot now has **639,464,468 verified restored bytes**, including
README and LICENSE. The direct Drive resumable client in `../model_stream/` is
implemented with 23 mock/guard tests; it is dry-run by default with no
authentication, and checks the exact model/license/manifest/cost policy before
live authorization. Full authenticated frontier transfer remains pending.
Statements below that this route was unimplemented describe the old snapshot.
The filesystem runner's live route is retired; its old execution instructions,
notebook snapshots and immutable research archive are not supported executable
releases. See `FILESYSTEM_ROUTE_RETIREMENT.json` for the current refusal evidence.

The bounded two-generation simulation search did not pass its held-out adoption
gate: +2.2333 ready seconds against a fixed 5-second requirement. The held-out
baseline left only 4.5667 seconds of possible headroom, making the gate infeasible
on that set; it was not retuned afterward. The baseline remains accepted. This
is not a demonstration of recursive frontier-model self-improvement.

## Historical snapshot — 5 December 2026

The following research is retained as a historical comparison. “Current” and
“recommendation” in this section refer to its review date; live authorization
comes only from the current policy and implementation.

Reviewed 5 December 2026, America/Phoenix. This is public-source research and a prepared transfer workflow. No flagship weights, inference service, or production-model runtime was installed or activated.

## Recommendation

**Archive the official MIT-licensed DeepSeek-V4.1-Flash-1017 first**, once an authenticated transfer host and actual free Drive capacity are available. Its 48 published weight files total **510,296,708,312 bytes**. The prepared archive adds seven inert metadata files, bringing the exact planned payload to **510,310,573,012 bytes**. Keep one immutable copy and let specialized Merlin profiles reference its revision and hashes. Profile duplication does not require duplicating these weights; it also does not imply shared RAM, KV cache, or three running models.

**Kimi K3.1 Pro is the stronger capability candidate on the independent general benchmark inspected**, subject to its custom commercial terms. Artificial Analysis currently identifies it as the highest-ranked open-weight model in its Intelligence Index, with 47; DeepSeek V4.1 Flash 1017 at maximum effort scores 32. This is one evaluator's current suite and hosted configuration, not a measurement of Merlin or a guarantee on every business task. [Independent leaderboard](https://artificialanalysis.ai/leaderboards/models), [Kimi result](https://artificialanalysis.ai/models/kimi-k3-1-pro), [DeepSeek result](https://artificialanalysis.ai/models/deepseek-v4-1-flash-1017), [methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking).

The independent index uses nine evaluations across knowledge work, coding, science and general knowledge, primarily in English. Publisher results also show tradeoffs: Moonshot's table reports Terminal-Bench 4.0 at 65.7 for Kimi versus 42.3 for DeepSeek, but DeepSWE v1.1 at 75.5 versus 77.0. Its footnotes identify different harnesses and source reports for some comparisons. These figures should guide a bounded Merlin task evaluation, not substitute for one. [Kimi official model card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro), [DeepSeek official model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017).

## Exact publisher snapshots

All totals below are sums of the publisher's per-file metadata at the pinned revision. The per-shard sizes, immutable URLs and publisher LFS SHA-256 values are in the matching `*_manifest.json` files. Flagship hash values have **not** been independently checked against downloaded weight bytes. Decimal GB/TB are used; a reported 4 TB is not a verified free quota.

| Candidate | Published weight bytes | Weight files | License | Decision |
|---|---:|---:|---|---|
| DeepSeek-V4.1-Flash-1017 | 510,296,708,312 | 48 | MIT | First frontier archive; explicit business permission and smaller footprint |
| DeepSeek-V4-Pro-0813 | 892,744,322,880 | 66 | MIT | Larger, older alternative; name and parameter count do not establish superiority |
| Kimi-K3.1-Pro | 1,561,293,160,568 | 96 | Kimi K3.1-Pro custom license | Strongest independent result inspected; commercial conditions apply |
| Qwen3.8-2.4T-A95B | 4,892,365,649,336 | 213 | Qwen3.8-Max custom license | Exceeds 4 TB before metadata or reserve |
| Qwen3.8-2.4T-A95B-FP8 | 2,496,102,697,232 | 213 | Qwen3.8-Max custom license | Official quantized option; large footprint and custom terms |
| Qwen4-35B-A3B-FP8 | 60,165,780,266 | 33 | Apache-2.0 | Smaller current candidate for a later hardware fit test |

Pinned revisions:

- DeepSeek Flash: `08c8657f02291e11b6f6b63e0e16014f8e748518` — [files](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/tree/08c8657f02291e11b6f6b63e0e16014f8e748518).
- DeepSeek Pro: `72e1d3230f6c080a530b0a1d46f8eb4602340597` — [files](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro-0813/tree/72e1d3230f6c080a530b0a1d46f8eb4602340597).
- Kimi: `80aff651e9b2d2f5b9f70f92a0a7a77054418e16` — [files](https://huggingface.co/moonshotai/Kimi-K3.1-Pro/tree/80aff651e9b2d2f5b9f70f92a0a7a77054418e16).
- Qwen large original: `4f885e51d6bbfee5866446d56d3f96f336c39723` — [files](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B/tree/4f885e51d6bbfee5866446d56d3f96f336c39723).
- Qwen large FP8: `20eb193648df645e73f4572dbf53df50cb4d9fdd` — [files](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B-FP8/tree/20eb193648df645e73f4572dbf53df50cb4d9fdd).
- Qwen4 FP8: `4d35041fcd017a5608bd83bb65388757919d029c` — [files](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/4d35041fcd017a5608bd83bb65388757919d029c).

The DeepSeek configuration declares FP8 quantization with FP4 experts. Kimi's own card specifies MXFP4 weights and MXFP8 activations from quantization-aware training. The Qwen FP8 repositories belong to Qwen itself. These are publisher releases, not an unreviewed community conversion. Lower-bit storage changes numerical representation; it is distinct from lossless archival compression. [DeepSeek pinned config](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/config.json), [Kimi card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro), [Qwen FP8 card](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B-FP8).

Qwen4-35B-A3B was released on 4 December 2026; its name does not include approximately 20.5B additional per-layer n-gram embedding parameters. Use actual archive sizes, not a simple name-to-memory conversion. The largest inspected downloadable Qwen release remains Qwen3.8-2.4T-A95B; the existence of Qwen4-Max as an API product does not establish downloadable weights. [Official Qwen4 repository](https://github.com/QwenLM/Qwen4), [Qwen/Hugging Face release explanation](https://huggingface.co/blog/qwen4), [official large Qwen card](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B).

## Business-use terms

DeepSeek's pinned license grants use, modification, distribution and sale, retaining its copyright and license notice. The card explicitly applies MIT to both the repository and weights. Qwen4 FP8 and the small Qwen pilot use Apache-2.0; retain the license and applicable attribution/notice obligations. These are permissions to use the artifacts, not free storage, bandwidth, inference, or training. [DeepSeek MIT](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/LICENSE), [Qwen4 Apache license](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/4d35041fcd017a5608bd83bb65388757919d029c/LICENSE).

Kimi K3.1-Pro permits commercial use with conditions. If a licensee or affiliate operates a Model-as-a-Service business and aggregate annual revenue exceeds US$20M over any consecutive twelve months, a separate Moonshot agreement is required for commercial use. Its definition excludes specified embedded features and mere relaying. Products above 100M monthly active users or US$20M monthly revenue also have a branding condition. Section 4 excludes defined internal use and use through official/certified services from those two requirements. Preserve the exact license, rather than describing it as MIT. [Pinned Kimi license](https://huggingface.co/moonshotai/Kimi-K3.1-Pro/blob/80aff651e9b2d2f5b9f70f92a0a7a77054418e16/LICENSE).

Qwen3.8-Max has a separate-license threshold above US$50M aggregate annual revenue for a Model-as-a-Service **or AI Work Assistant** business, with a defined internal-use exception. It also has branding conditions above 100M MAU or US$20M monthly product revenue. This matters to a general coding/work assistant such as a future Merlin product. Smaller Qwen models do not automatically have the same license as the largest one. [Pinned Qwen3.8-Max license](https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B-FP8/blob/20eb193648df645e73f4572dbf53df50cb4d9fdd/LICENSE).

A bounded check of other highly ranked releases did not establish a cleaner permissive-license substitute: Amazon Ergo has an open-weights license with a use policy and a US$20M MaaS threshold; GLM-5.3 also has custom terms. Tencent Hy4's card identifies a custom Tencent Hy license; its full license was not audited here. These were screened, not downloaded or exhaustively evaluated. [Amazon primary license FAQ](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0-license.html), [GLM primary license](https://huggingface.co/zai-org/GLM-5.3/blob/main/LICENSE), [Tencent primary card](https://huggingface.co/tencent/Hy4).

These releases are described here as **open-weight**. A permissive weight license alone does not establish that training code and training-data information meet the Open Source AI Definition. This review did not audit training reproducibility. [OSI definition](https://opensource.org/ai/open-source-ai-definition).

## Storage, transfer and inference are separate

Drive stores files; it does not supply inference RAM, GPU memory, an execution server, or a model API. The selected archive is about 510 GB even in its publisher-supplied mixed precision. The actual host, context-length budget, concurrency and backend compatibility are unknown. DeepSeek Pro's publisher gives a 4×GB300 example, illustrating the scale of one supported deployment—not a measured minimum for Merlin. [DeepSeek Pro deployment example](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro-0813).

The current connector route was observed by the parent workflow to impose a 512 MiB local-upload ceiling and a separate 100 MiB remote-fetch ceiling. At 64 MiB per object, the selected DeepSeek weights would require **7,642** Drive objects; Kimi would require **23,344**. These are derived per-shard ceilings, not upload measurements. The prepared filesystem option preserves original filenames but requires a suitable transfer host. Direct Drive API streaming remains unimplemented, and no upload limit bypass was attempted.

`Download_DeepSeek_Archive.ipynb` is a **conditional, unqualified filesystem-transfer option**, not a proven route for a free Colab runtime. The largest shard is 101,537,926,640 bytes. A hard conservative gate requires that plus 10 GiB of reported local free space: **112,275,344,880 bytes**, checked before authentication. The present roughly 18 GB host cannot run it. Passing that gate does not prove DriveFUSE cache behavior or remote durability.

The notebook embeds the pinned manifest and original standard-library downloader, defaults to dry-run and contains no model inference or publisher-code execution. A capacity-sufficient host and intended Drive account still have to be supplied. The user must confirm actual Drive free capacity; filesystem reports are not account quota. A direct Drive API worker that streams bounded source ranges into resumable sessions would be the better large-archive route, but it is **not implemented or authenticated here**. See `DOWNLOAD_ARCHIVE_README.md` for exact behavior and remaining limits.

For a future direct Drive API transport, query provider `storageQuota`, keep one resumable upload per original shard, use bounded chunks aligned to 256 KiB, and advance from the server's acknowledged `Range`. Persist the session URI privately and restart expired sessions; never treat bytes merely sent as bytes retained. Google documents a 5 TB file maximum and a 750 GB/day upload/copy rule for Workspace users; applicability and subscription limits must be checked for the actual account. The notebook uses a Drive mount, so it does not claim to implement that HTTP upload protocol. [Quota fields](https://developers.google.com/workspace/drive/api/reference/rest/v3/about), [resumable upload protocol](https://developers.google.com/workspace/drive/api/guides/manage-uploads), [Drive quotas](https://developers.google.com/workspace/drive/api/guides/quotas).

## What was actually downloaded

The small transfer pilot is **Qwen/Qwen3-0.6B-GGUF**, revision `23749fefcc72300e3a2ad315e1317431b06b590a`, file `Qwen3-0.6B-Q8_0.gguf`: **639,446,688 bytes**, SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`. The ordinary HTTPS transfer took **35.36580206 seconds** in this environment; this is not an inference or Drive-throughput benchmark. Exact bytes matched the official LFS pointer. Its unchanged card and Apache license are retained. The parent workflow owns the separate chunked Drive transfer. [Pinned official file](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf).

Seven DeepSeek documents, totaling **13,864,700 bytes**, were also downloaded from the immutable revision. Each matched its publisher Git blob SHA-1 and was independently SHA-256 hashed for the executable archive manifest. The 48 weight hashes remain publisher metadata until the future runner downloads and verifies them. The pilot is an integration check, not the requested frontier model.

## Herdr.org: independently reuse ideas

The intended service is [herdr.org](https://herdr.org/). Its public page describes task routing, workflow memory, human approval gates and observability. The inspected landing page had no source-repository or license link, and bounded official-domain searches did not establish an open-source release. That is an evidence limit, not proof that no source exists. `herdrdev/herdr` and `herdr.dev` are a different namesake and were not substituted.

Use the concepts in independently authored Merlin code: explicit role/capability declarations, a shared immutable artifact reference, isolated profile state, resumable handoff receipts, bounded task budgets and visible human decision points. Keep existing lightweight contracts until an actual unmet requirement justifies an orchestration platform. No Herdr assets, code or service connection was installed. `herdr_org_public_inspection.json` records the public URL, link inspection and response digest.
