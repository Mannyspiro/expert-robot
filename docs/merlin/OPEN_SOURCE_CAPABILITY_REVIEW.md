# Merlin: small open-source capability review

**Review date: December 5, 2026 (America/Phoenix).**

## Decision

Keep the current zero-dependency BioBrain core and existing runtime. Add one component only after a concrete task exposes a missing capability. The immediate reusable addition is an **inert, licensed UI-testing reference archive of 22,394 source bytes**. No platform, model weights, or runtime dependency was installed or executed in this review.

The shortlist is three optional components plus the specifically examined **CopilotKit/OpenBot** workspace. The machine-readable [catalog](open_source_catalog.json) records full commit identities, licenses, source URLs, exact available sizes, adoption triggers, and unknown measurements. Default-branch heads and release tags are separate observations; neither implies that a later release cannot appear.

## Three optional components

| Component and observed release | Useful when | Cost and smallest integration |
| --- | --- | --- |
| **[rclone v1.76.0](https://github.com/rclone/rclone/releases/tag/v1.76.0), MIT** | Qualified runtime Drive transfers need operations beyond the bounded archive adapter. | An optional CLI for immutable pack copies and verification. The Linux amd64 ZIP is **32,194,302 bytes** according to release metadata. Installed size and memory were not measured. |
| **[llama.cpp v1.1.1](https://github.com/ggml-org/llama.cpp/releases/tag/v1.1.1), MIT** | A measured task needs a local model and the current endpoint is insufficient. | One optional inference process and one selected model. Runtime binary size remains unknown: the latest release response exposed a tiny nightly-tag pointer, which is not a runtime-size measurement. |
| **[LangGraph 1.2.25](https://github.com/langchain-ai/langgraph/releases/tag/1.2.25), MIT** | Branching, interrupts, and restart recovery become materially harder than the current bounded state machine. | One isolated experimental graph and persistent checkpointer. The reviewed package requires Python 3.11+ and declares six direct dependencies; transitive installed size is unknown. |

The exact observed heads were rclone `2884f218a14ffca51dee2b29eca395b1e4c0d020`, llama.cpp `7258196bf3df9cd7d78e8a00111f5412cf8c55da`, and LangGraph `1947e3b58703d9a1f62db6a29af3376c44ad0c25`. License evidence: [rclone](https://github.com/rclone/rclone/blob/2884f218a14ffca51dee2b29eca395b1e4c0d020/COPYING), [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/7258196bf3df9cd7d78e8a00111f5412cf8c55da/LICENSE), [LangGraph](https://github.com/langchain-ai/langgraph/blob/1947e3b58703d9a1f62db6a29af3376c44ad0c25/LICENSE). Dependency evidence: [LangGraph package manifest](https://github.com/langchain-ai/langgraph/blob/1947e3b58703d9a1f62db6a29af3376c44ad0c25/libs/langgraph/pyproject.toml).

For rclone, begin with explicit copy and verification operations. Its [copy command](https://rclone.org/commands/rclone_copy/) does not delete destination files. Host-side [Drive configuration](https://rclone.org/drive/) needs runtime OAuth credentials and scopes; access through the ChatGPT connector does not provide those credentials to a separate process. MIT licensing does not eliminate storage, network, host, or electricity costs.

LangGraph provides graph checkpoints and application stores. Its in-memory checkpointer loses state on restart, and retained checkpoints consume storage. A persistent checkpointer is necessary for a restart experiment. External effects still need operation identifiers and deduplication in the application; adopting a graph framework does not establish exactly-once effects. Keep content in BioBrain and pass references through graph state where practical. See the [official persistence documentation](https://docs.langchain.com/oss/python/langgraph/persistence).

## Exact OpenBot workspace fit

This review examines **[CopilotKit/OpenBot](https://github.com/CopilotKit/OpenBot)**, the workspace at open.bot. The phrase “open bot” alone is ambiguous; OpenClaw, OpenHands, OpenJarvis, and robotics OpenBot were not substituted or installed.

Observed release: **v1.2.11**. Observed head: **`7f1cdb883bb3931f28e477e809bdee0ff062a3de`**. The application template is [MIT licensed](https://github.com/CopilotKit/OpenBot/blob/7f1cdb883bb3931f28e477e809bdee0ff062a3de/LICENSE). **CopilotKit Intelligence is separately licensed**: the publisher describes a free local license for personal experimentation, an evaluation trial, and a production license beyond evaluation. No production price was verified. This prevents treating the entire production workspace as a free MIT-only dependency. See the [pinned README](https://github.com/CopilotKit/OpenBot/blob/7f1cdb883bb3931f28e477e809bdee0ff062a3de/README.md).

The [package manifest](https://github.com/CopilotKit/OpenBot/blob/7f1cdb883bb3931f28e477e809bdee0ff062a3de/package.json) pins Bun 1.4.3 and defines app, shared, extension, management-agent, and tokens workspaces. The full deployment also involves published API/Bot images, PostgreSQL, computer/browser services, Intelligence, and configured model access. AG-UI connects agents; MCP connects tools. The publisher's Kubernetes evaluation requests about 3.15 vCPU plus 0.4 vCPU during installation jobs; that is a configuration claim, not a measured Merlin requirement. Fully local operation still involves initial downloads, account sign-in, and license renewal. [Source](https://github.com/CopilotKit/OpenBot/blob/7f1cdb883bb3931f28e477e809bdee0ff062a3de/README.md).

| Scope examined | Exact available size | What the figure means |
| --- | ---: | --- |
| [`shared/plan.ts`](https://github.com/CopilotKit/OpenBot/blob/7f1cdb883bb3931f28e477e809bdee0ff062a3de/shared/plan.ts) | **4,435 bytes** | Selected source file, read without execution. |
| Source file plus MIT notice | **5,502 bytes** | Source and attribution only; excludes dependencies and integration work. |
| [Mac arm64 installer](https://github.com/CopilotKit/OpenBot/releases/tag/v1.2.11) | **98,387,745 bytes** | Release-asset metadata; excludes Docker images, models, database, and working data. |

The smallest worthwhile unit identified is the plan/checklist contract. It has four statuses, at most eight steps, and a strict schema. Direct reuse imports **Zod** and requires TypeScript integration. It represents visible progress stored in conversation messages; it is not a durable job engine or a complete permission system. The source is useful reference material if Merlin needs this UI behavior. **Do not integrate OpenBot, Zod, or this module by default.** No unmet requirement currently justifies that expansion.

## One reusable skill archive

The prepared archive is [Anthropic's webapp-testing skill](https://github.com/anthropics/skills/tree/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/webapp-testing), pinned to **`c82f95bc9d46711013adb11f692bcd915f559ce0`**. Its [per-skill license](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/webapp-testing/LICENSE.txt) is Apache-2.0. This is a narrowly useful reference for future Merlin UI verification.

The six upstream files are `SKILL.md`, `LICENSE.txt`, `scripts/with_server.py`, and three examples: console logging, element discovery, and static HTML automation. Their total is **22,394 UTF-8 bytes**, excluding the authored manifest and eventual archive-container overhead. Every file's bytes matched its upstream Git blob SHA-1; locally calculated SHA-256 values, source permalinks, and sizes are in the manifest and catalog.

Archive contents remain inert. The examples require Python Playwright and a compatible Chromium browser; their installed footprint was not measured. The helper's imports use the Python standard library, and an actual target app has its own dependencies. A small source archive is therefore not a claim that activating the whole browser workflow is equally small. Preserve the license and source identities. Do not automatically enable every instruction or waiting heuristic in the upstream guide.

## One small model, one conditional upgrade

Use the existing configured model for public/synthetic qualification first; its protected-content route is not yet qualified. If a new local qualification is justified, the two candidates below are sufficient.

| Model and selected GGUF | Exact single-file storage | Role |
| --- | ---: | --- |
| **Qwen3.5-0.8B Q8_0** | **833,590,240 bytes** (about 834 MB) | First bounded text extraction, classification, or short drafting experiment. |
| **Qwen3.5-4B Q4_K_M** | **3,032,091,584 bytes** (about 3.03 GB) | Upgrade only after a concrete quality limitation in the smaller candidate. |

Both original model cards specify Apache-2.0: [0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/README.md), [4B](https://huggingface.co/Qwen/Qwen3.5-4B/blob/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a/README.md). Qwen publishes the original models; ggml-org, the runtime maintainer, publishes the reviewed conversions: [0.8B artifact](https://huggingface.co/ggml-org/Qwen3.5-0.8B-GGUF/blob/1c0b5292de5ccd62235595d1557c0d70d46c3d9d/Qwen3.5-0.8B-Q8_0.gguf), [4B artifact](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/blob/8d43d974efc48399cb58957ad49c8b26bf5a109c/Qwen3.5-4B-Q4_K_M.gguf). Exact sizes and hashes come from publisher LFS metadata; no weights were downloaded or locally hashed.

The 0.8B card positions that scale for prototyping and research/development. Start with text only and one loaded model. Peak RAM, latency, accuracy, and hardware compatibility remain unmeasured. Context/cache, execution buffers, the operating system, and any separate vision projector require additional resources. Drive capacity provides storage, not inference memory or free compute. Neither candidate is established here as a frontier-model substitute.

## Small next experiment

Run one bounded public/synthetic business workflow through the current core: produce an evidence-backed research brief or extract a structured record, retain exact input/output references, interrupt once, then resume. Define the task's time and resource budget before running it.

Measure correctness, source fidelity, schema validity, elapsed time, peak memory, retries, duplicated effects, and total retained bytes. Use the same inputs when evaluating an optional component or larger model. Add LangGraph only for a demonstrated graph-state problem, rclone only for a demonstrated transfer need, or llama.cpp only for a demonstrated local inference need.

This review qualifies public source provenance and a small archive's integrity. It does **not** qualify production Titan routing, runtime OAuth, actual Drive quota, private data handling, 4 TB operation, or production model quality.
