# Download the pinned DeepSeek archive to your Drive

**Conditional and unqualified for a full cloud transfer.** The largest original shard is **101,537,926,640 bytes**. The notebook refuses a new live transfer unless reported local free space is at least that shard plus 10 GiB: **112,275,344,880 bytes** (112.28 GB decimal). This conservative spool allowance is not a measured DriveFUSE requirement or proof of suitability. The present research host, with roughly 18 GB free, cannot run this job. A free Colab runtime must not be assumed capable.

The notebook and runner are prepared, not executed against a live model archive. They download inert files only and do not load model weights, render the chat template, run publisher Python, start inference, or connect Production Merlin. A large-archive worker that streams directly into Drive resumable upload sessions would remove the full-shard local-cache concern, but **that worker is not implemented here**.

## Payload

- Model: `deepseek-ai/DeepSeek-V4.1-Flash-1017`.
- Revision: `08c8657f02291e11b6f6b63e0e16014f8e748518`.
- License: MIT; original `LICENSE` is included.
- Weights: 48 original `.safetensors` files, **510,296,708,312 bytes**.
- Metadata: original `LICENSE`, `README.md`, `config.json`, `chat_template.jinja`, `model.safetensors.index.json`, `tokenizer.json`, `tokenizer_config.json`, **13,864,700 bytes**.
- Total: **510,310,573,012 bytes**, about **510.31 GB decimal**, plus small runner receipts. No model-source scripts are included or executed.

The machine-readable plan is `deepseek_archive_manifest.json`. Every file has a pinned official HTTPS URL, exact byte count and SHA-256. Weight hashes come from publisher LFS metadata. The seven documents were separately downloaded and checked against the publisher's Git blob hash, then SHA-256 hashed.

## Colab workflow

Open `Download_DeepSeek_Archive.ipynb` in Google Colab. It contains the manifest and the complete original downloader; no package installation or remote script execution is needed.

1. Run the definitions and settings cells with `RUN_DOWNLOAD = False`. The default preflight is read-only and makes no network requests or authentication request.
2. Check actual available capacity for the intended Drive account. A claimed plan size or the mount's filesystem report does not establish Google account free quota. The settings expose `CONFIRMED_DRIVE_FREE_BYTES`; leave it `None` until checked. The default plan requires the remaining payload plus a 50 GB account reserve.
3. Use a host that passes the 112.28 GB conservative local-space gate. Set `RUN_DOWNLOAD = True`, enter the confirmed Drive capacity, and run the transfer cell. Insufficient local space stops the notebook before authentication. Otherwise, Google Colab's own `drive.mount` flow authenticates the selected account. No credential strings are read, printed, exported or placed in the notebook.
4. Use one active notebook/runtime writer. On interruption, stop the previous runtime before running another. Reopen the same notebook and use the same destination to resume. Do not rename or edit `.part` files while it runs.

The notebook checks the full-shard allowance on `/content` before authentication, then checks both the reported mount filesystem space and `/content` local space for live preflight and every bounded range. Standalone use must point its free-space probe at the actual filesystem/cache used by the chosen host; a mount's advertised capacity alone is insufficient. Mount reports are not provider quota. Drive's cache behavior and cloud writeback remain unqualified even if the guard passes. Failure preserves an incomplete file without crediting it as a completed shard.

Colab runtime duration, network availability, account quotas and any charges are outside this archive's control. A 510 GB job may need multiple sessions. No transfer speed, free runtime availability, or completion time is promised.

## Standalone commands

From the directory containing the three files:

```bash
python download_archive.py deepseek_archive_manifest.json /your/mounted/drive/deepseek-flash
```

That command is a dry-run. An explicit live command also requires the current confirmed free-byte value:

```bash
python download_archive.py deepseek_archive_manifest.json /your/mounted/drive/deepseek-flash \
  --run --confirmed-drive-free-bytes "$CONFIRMED_FREE_BYTES" \
  --local-cache-path /actual/local/cache/filesystem \
  --max-total-bytes 520000000000 --max-new-bytes 520000000000
```

Set `CONFIRMED_FREE_BYTES` yourself from the correct account's storage view; it is not inferred from a 4 TB subscription claim. `--max-total-bytes` caps the selected payload, not unrelated files or filesystem metadata. `--max-new-bytes` caps bytes appended in a successful invocation; lowering it deliberately pauses in the current shard and leaves it resumable.

Read-only verification of already downloaded final files:

```bash
python download_archive.py deepseek_archive_manifest.json /your/mounted/drive/deepseek-flash --offline
```

Offline mode makes no HTTP requests or filesystem writes. It reports missing/partial files separately and rehashes completed files. A complete 510 GB readback can take substantial time and bandwidth through a Drive mount.

## Integrity and recovery behavior

Each request covers at most 64 MiB; memory reads/writes are at most 1 MiB. Original shards retain their names. Responses must acknowledge the exact requested `Content-Range` and total. A server returning a full file to a partial/resumed request is rejected. Plain `200` is accepted only when the request covers that entire file.

The runner appends to `filename.part`, resumes from its actual byte length, and enforces per-range space reserves. A short/interrupted response preserves the prefix. An overlong response rolls back that unaccepted range. It streams the whole completed partial back from the mounted destination and compares exact size and SHA-256 before `os.replace` promotes it to the original filename. There is no second full-sized verification copy. On restart, completed files are rehashed before being skipped.

Wrong hashes, oversized partials, unexpected existing final sizes and path/URL violations stop the operation. A corrupt file is preserved for inspection; the runner does not silently overwrite or delete it. The expected good checksum cannot repair arbitrary corrupt bytes. To retry a confirmed corrupt partial, move it out of the archive directory yourself and rerun.

`os.replace` provides a filesystem promotion operation after verification. These tests do **not** prove remote Drive atomicity, remote checksum agreement, cloud durability, or power-loss behavior. The receipt explicitly says that verification was a mounted-file readback. Local POSIX locking protects cooperating writers on one host; it is not a distributed lease across multiple Colab mounts.

The downloader permits only the pinned official repository/revision and inert file types. HTTPS redirects are limited to Hugging Face/HF hosts; a new publisher CDN hostname stops with a clear error for review. No OAuth acquisition code, token storage, API calls to a model provider, or execution of downloaded files exists in the runner.

## Validation scope

Run the bounded synthetic suite with:

```bash
python -B -m unittest -v test_download_archive.py
```

The suite covers default no-network behavior, exact range recovery, short bodies, incorrect ranges, ignored ranges, oversized bodies, corrupt readback, lost promotion, verified-file skipping, offline checks, capacity limits, unsafe paths/URLs and sanitized transport failures. `DOWNLOADER_VERIFICATION.json` and `DOWNLOADER_TEST_RESULTS.txt` record the final actual run. No test downloads real weights or authenticates Drive.

The notebook's default path was also executed without Google authentication, model requests, inference or destination creation. Full Drive transport remains **not run**.

## Source and license

Original downloader/test/notebook code in this folder is MIT-licensed under `ARCHIVE_RUNNER_LICENSE.txt`. Publisher documents and weights keep the included original DeepSeek MIT license. Research material records its primary sources separately in `MODEL_RESEARCH.md`; no claim is made that all referenced model families share this license.
