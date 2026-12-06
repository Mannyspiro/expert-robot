# Bio-brain Drive archive: synthetic protocol qualification

## Implemented scope

`merlin.drive_archive.DriveArchive` is a bounded transfer prototype for synthetic
binary packs. It checks provider-reported capacity, an explicit local archive
budget, resumable progress and full SHA-256 readback. It is **not deployed** to
Production Merlin and has no qualified Titan content route. All classifications
other than `synthetic` are rejected before content requests. Setting the label is
a caller assertion, not a detector that recognizes private content.

No OAuth consent, refresh-token acquisition, model downloads, real business
payloads, custom cryptography or network calls occur in its tests. A connected
ChatGPT Drive tool does not automatically give a Merlin host its own OAuth grant.
Any future production path requires real runtime authorization and independent
qualification of the exact Titan route; no boolean in this adapter enables it.

## API

```python
from merlin.drive_archive import DriveArchive

archive = DriveArchive(
    transport,                       # injectable object with request(...)
    "/private/runtime/drive-transfers",  # dedicated directory, never committed
    storage_budget_bytes=8 * 1024 * 1024,
    reserve_bytes=1024 * 1024,
)
quota = archive.read_quota()         # provider values; no assumed 4 TB
receipt = archive.upload_pack(
    "/path/to/generated-synthetic-pack.bin",
    folder_id="verified_drive_folder_id",
    classification="synthetic",
)
```

Transport contract:

```python
request(method, url, *, headers, body, max_response_bytes) -> DriveResponse
```

`UrllibDriveTransport` accepts an externally supplied short-lived access-token
provider. It permits only HTTPS requests to `www.googleapis.com` on the expected
Drive paths, refuses redirects, caps response bytes and sanitizes transport
exceptions. It does not log or store access tokens. Its live behavior has not been
qualified by the fake-transport suite.

`download_range(file_id, start, end, total_bytes=..., expected_sha256=...)` uses
inclusive offsets. It requires HTTP 206, exact `Content-Range`, exact byte count,
and at most one configured chunk. The optional hash covers the returned range.
Upload success requires a fresh readback of **every byte**, not just server
metadata or a hash that the client attached during upload.

## Recovery and bounded operation

- Default pack ceiling: 64 MiB, configurable up to this prototype's 256 MiB ceiling.
- Default chunk: 256 KiB. Configured chunks are multiples of 256 KiB up to 8 MiB.
- The input is captured once as bounded immutable bytes. Its content hash and
  destination folder determine the transfer key.
- A pre-generated Drive file ID is persisted before resumable initialization.
  Completion loss and session expiry can therefore be checked against the same
  ID, instead of creating an unrelated duplicate.
- Before sending a chunk, persist the maximum submitted offset. After interruption,
  ask the provider which bytes it acknowledges. Reject acknowledgements that skip
  unsent data, regress, or do not begin at byte zero.
- An expired session probes its reserved file ID. A completed object is read back;
  a missing one may start a new session for that same ID.
- Request loops are bounded. Temporary transport/429/5xx failures return a
  `DriveRetryableError`; a worker can retry later under its normal budget. Other
  provider errors are surfaced without copying potentially sensitive bodies.
- Pending and completed packs count against the local byte budget. Reservations
  are retained after failure. Capacity is a preflight observation, not a guarantee
  against concurrent external usage or proof of a purchased allocation.

The private SQLite transfer ledger uses mode 0600 in a mode-0700 directory. It
contains resumable session URLs, which must be treated as secrets, excluded from
repository artifacts/backups shared with others, and protected by the host's
normal secret-storage controls. File permissions are not encryption or Titan
qualification. Session URLs are cleared from the current row after verification;
SQLite may retain historical pages, so do not treat the database as securely erased.
Access tokens are never persisted. POSIX locking serializes uploads per state
directory; non-POSIX upload operation fails closed.

Returned receipts contain provider IDs, size, digest, verification time and
`production_qualified: false`. A repeated successful upload returns the original
dated receipt; it does **not** claim a fresh integrity check. Callers must not log
private state or transport response bodies. Use a dedicated local state directory
owned by the runtime; this prototype does not harden a hostile local filesystem.

## Existing Merlin integration

The transfer ledger is operational state. `MerlinRegistry`, immutable
`ArtifactRef` versions and `MerlinEventOutbox` remain the canonical artifact and
workflow records. A future worker should:

1. Claim the existing archive event under its outbox lease.
2. Resolve the exact registry artifact and verify its digest.
3. Submit an authorized pack through the independently qualified content route.
4. Register the non-secret transfer receipt as an artifact with source linkage.
5. Acknowledge the outbox event only after complete readback verification.

This adapter does not register capabilities as qualified, change policy, create a
second semantic-memory index, or acknowledge an outbox event on its own.

## Run protocol tests

```sh
PYTHONPATH=python python -m unittest discover -s tests -p test_drive_archive.py -v
```

The tests use synthetic bytes and a fake provider. They exercise interrupted
partial chunks, acknowledgement bounds, restart, expired sessions, lost completion,
checksum corruption, quota/budget failures, bounded ranges, origin restrictions,
redirection responses and sanitized credential-provider errors. Passing these tests
does not prove current account capacity, runtime authorization, real transfer
performance, Titan deployment, or model inference capability.

## Primary protocol references

Reviewed December 5, 2026, America/Phoenix:

- [Provider quota fields](https://developers.google.com/workspace/drive/api/reference/rest/v3/about)
- [Resumable upload, 256 KiB multiples and session recovery](https://developers.google.com/workspace/drive/api/guides/manage-uploads)
- [Blob downloads and HTTP ranges](https://developers.google.com/workspace/drive/api/guides/manage-downloads)
- [Pre-generated file IDs](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/generateIds)
- [File creation and retry using pre-generated IDs](https://developers.google.com/workspace/drive/api/guides/create-file)
- [Per-file OAuth scope](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [Current quota policy and transition dates](https://developers.google.com/workspace/drive/api/guides/quotas)

Do not hard-code old request-count quotas or treat storage as free inference.
Cold archives must stage required model bytes onto a suitable execution host.
