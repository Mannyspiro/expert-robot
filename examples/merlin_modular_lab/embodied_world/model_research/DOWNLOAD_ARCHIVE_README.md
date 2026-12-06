# Retired filesystem/mount archive route

**Live execution is disabled.** `download_archive.py --run`, `archive(..., run=True)` and the live cell in `Download_DeepSeek_Archive.ipynb` now refuse immediately. They cannot enable the old filesystem/mount transfer route. The API refusal precedes manifest, destination, space-probe and transport access; the notebook refuses before authentication.

## Current prepared route

Use [the direct streaming notebook](../model_stream/Stream_DeepSeek_to_Drive.ipynb) and [its current instructions](../model_stream/README.md). That implementation binds the exact original manifest to the three-model commercial allowlist, applies explicit cost admission before authentication and every live run, preserves provider quota checks, and verifies size/SHA-256 before final naming. It uses bounded 8 MiB payloads without a local weight spool.

The integration is implemented and mock-tested. **A complete authenticated frontier archive transfer has not been performed or qualified.** No complete frontier model or complete frontier shard is represented as downloaded. The separately verified small Qwen pilot is storage evidence, not a frontier inference deployment.

Unknown cost stays unknown and blocks live admission. A numeric zero estimate and zero spending cap are declarations, not provider billing enforcement or a billing receipt. The notebook cannot certify free compute, account billing tier, electricity, transfer or storage. Model license permissions are separate from those operating costs. See [the model policy](../model_policy/README.md) and [the current release policy](CURRENT_POLICY.md).

## Read-only functions retained here

From this directory, the default command only inspects the pinned manifest and destination metadata and prints a plan:

```sh
python download_archive.py deepseek_archive_manifest.json /your/existing/local/archive
```

To rehash files that are already accessible:

```sh
python download_archive.py deepseek_archive_manifest.json /your/existing/local/archive --offline
```

These modes make no explicit HTTP requests or filesystem writes. Verification reads existing file bytes. If the destination is a cloud-backed mount, its filesystem may independently fetch data; this is not a guarantee of offline access, free service or remote durability. This retired notebook never authenticates or mounts Drive. No model is loaded and no publisher code is executed.

The old largest-shard plus reserve estimate was 112,275,344,880 bytes of reported local free space. It remains historical planning context only. It does not enable live execution, qualify DriveFUSE, or describe the direct streaming client's local spool requirement.

## Historical archive and evidence

`Merlin_Frontier_Archive_Research.zip` is immutable historical evidence. It still contains the older source and instructions; those live instructions are **superseded and unsupported for execution**. Do not use the historical archive to bypass the current model/cost admission route.

`DOWNLOADER_VERIFICATION.json`, `DOWNLOADER_TEST_RESULTS.txt` and earlier notebooks/source receipts retain their original snapshot hashes. They are not test claims for the retired live entry points. `FILESYSTEM_ROUTE_RETIREMENT.json` binds the changed current files and records the single targeted refusal check. The experiment's actual rejected result is documented in `../improvement/README.md`; its source, results and earlier receipts are unchanged.

## Source and license

The original planner/downloader/notebook code remains MIT-licensed under `ARCHIVE_RUNNER_LICENSE.txt`. Publisher documents and weights retain their original licenses. The DeepSeek manifest still describes 48 original weight shards plus seven inert supporting files, totaling 510,310,573,012 bytes; a manifest is not a completed archive or an inference host.
