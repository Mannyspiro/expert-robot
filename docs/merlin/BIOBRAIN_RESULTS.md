# BioBrain synthetic qualification results

Date: December 5, 2026 (America/Phoenix).

**Outcome:** the prototype preserves exact synthetic episodes, distinguishes lossy
summaries, reopens durable memory, and verifies independently readable archive
frames. Exact-payload deduplication helps the repeated fixture. It does not produce
a universal compression improvement, and it does not reclaim retained originals.

Evidence: `BioBrain_Benchmark.json`, schema `merlin-biobrain-benchmark/1`, seed
`20261205`, Python 3.12.16, zlib 1.3.2. Exact report SHA-256:

```text
576597a32a6970a9b6ab2903c35c86d50e7e95a36d45e77971a7818f2873739c
```

The report contains one local run on deterministic synthetic fixtures. No model
weights, private records or business data were used. This is **not production,
Titan, live Drive transfer, biological, LLM inference, or 4-TB-scale qualification**.

## Measured storage tradeoffs

All representation sizes below include their serialized indexes and envelopes.
The independent baseline compresses each episode separately without deduplication;
the monolithic baseline compresses its entire raw representation. The film roll
stores each distinct exact payload once, using zlib only when smaller than raw.

| Fixture | Episodes / unique payloads | Raw plus index | Independent compressed | Film roll | Monolithic compressed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeated JSON | 128 / 16 | 548,260 B | 77,097 B | 36,241 B | 6,448 B |
| Revised JSON | 128 / 128 | 549,946 B | 77,803 B | 87,830 B | 12,331 B |
| Incompressible control | 64 / 64 | 544,866 B | 544,866 B | 549,901 B | 529,313 B |

Compared with independent compression, the film roll is **52.99% smaller** on
repeated JSON, **12.89% larger** on revised JSON, and **0.92% larger** on the
incompressible control. The control's payload frames remain raw; its growth comes
from archive metadata. Monolithic compression is smallest in all three fixtures.
It has no independently decodable frames: access to later bytes requires decoding
the relevant prefix, not necessarily the entire stream. Its random-read latency
was not benchmarked.

Original content-addressed blobs remain in the canonical registry alongside the
archive. Actual persisted file lengths reconcile as follows:

| Fixture | Retained original bytes | Archive bytes | SQLite bytes | All file bytes |
| --- | ---: | ---: | ---: | ---: |
| Repeated JSON | 62,518 | 36,241 | 90,112 | 188,871 |
| Revised JSON | 501,634 | 87,830 | 233,472 | 822,936 |
| Incompressible control | 524,288 | 549,901 | 167,936 | 1,242,125 |

These are file lengths, not allocated filesystem blocks. Encryption was not
applied, so no encryption overhead was measured. Archive-size reductions are not
net local disk savings. The 16,384-byte working payload cache remained within its
budget; that ceiling does not bound the process's indexes or total RAM use.

All **320 episodes** recovered byte-for-byte, reopened and replayed correctly;
each deliberately corrupted pack was rejected. Opening a `FilmRoll` first hashes
the whole pack against an externally supplied expected digest. Later reads check
the selected stored and decoded frame. Warm-local-file random-read p95 values were
0.013901, 0.014452 and 0.015583 ms respectively, from 128, 128 and 64 observations.
These are single-run observations, not cloud or deployment latency promises.

## Recall and biological interpretation

On 12 synthetic exact-label queries, lexical recall returned the intended top
result **12/12** times; the optional fixed sparse projection returned it **9/12**
times. Lexical recall remains the default. The sparse motif provides an experiment
to compare, not a demonstrated improvement. Neither result measures semantic
understanding or performance on unseen workloads.

“Brain,” “accordion” and “film roll” name software roles. The sparse projection is
not a reconstructed insect connectome, a biological brain simulation, or learned
neural dynamics. Summaries are explicitly `lossy_derived`; exact evidence comes
from `retrieve()`, not from treating a summary as its original.

## Reproduce the checks

From the repository root on POSIX, with Python and a modern Node runtime providing
Web Crypto and `CompressionStream`:

```sh
PYTHONPATH=python:tests python -m unittest test_biobrain test_drive_archive test_biobrain_demo test_biobrain_doctor -v
python scripts/merlin_biobrain_benchmark.py --output BioBrain_Benchmark.json
```

Recorded focused result: **49 tests passed**—19 core, 23 Drive protocol, 1 actual
HTML-encoder/Python-reader compatibility test, and 6 offline diagnostic tests.
The compatibility test is skipped if Node is absent; that would not reproduce all
49 passes. It executes the HTML's encoder in Node, not visual browser interaction.
Drive and diagnostic tests use fakes; passing them does not establish live access.
Benchmark timing and report digest vary between runs, while the fixed fixture
representation sizes should remain reproducible with compatible codecs.

Independent review fixed a stale-instance publication bug that could commit
conflicting episode IDs and prevent reopening. Cooperating writers now lock the
canonical registry database inode, refresh the catalogue, then validate and
publish. Regressions cover stale and overlapping writers. Drive review also added
current-budget enforcement on resume and sanitization of external token-provider
exceptions. These are scoped code/test findings, not production assurances.

## Core and reader usage

Run Python with `PYTHONPATH=python`. The following creates only synthetic data:

```python
from tempfile import TemporaryDirectory
from merlin.biobrain import BioBrain, FilmRoll, SyntheticEpisode
from merlin.project_registry import MerlinRegistry

with TemporaryDirectory() as directory:
    registry = MerlinRegistry(directory)
    brain = BioBrain(registry, working_set_bytes=16_384)
    receipt = brain.consolidate([
        SyntheticEpisode("water-001", b"synthetic exact state", ("water",),
                         "A lossy example summary"),
        SyntheticEpisode("water-002", b"synthetic exact state", ("water",)),
    ], "0001")
    assert brain.retrieve("water-001") == b"synthetic exact state"
    assert brain.recall("water")[0]["exact_payload_loaded"] is False
    ref = receipt["artifact_ref"]
    path = registry.blobs / ref["sha256"][:2] / ref["sha256"][2:]
    roll = FilmRoll(path, expected_sha256=ref["sha256"])
    assert roll.retrieve("water-002") == b"synthetic exact state"
    reopened = BioBrain(MerlinRegistry(directory))
    assert list(reopened.replay()) == list(brain.replay())
```

Roll IDs are immutable; replay sorts roll IDs lexicographically, then preserves
episode order within each roll. Use monotonic IDs. The core format is
`merlin-film-roll/1`; the HTML encoder now exports compatible `.mbr` packs. A reader
needs a trusted expected digest; computing a hash of an untrusted file does not
authenticate its publisher. Existing `MerlinRegistry`/`ArtifactRef` records remain
the artifact authority.

## Drive interface and continuation boundary

With an explicitly supplied synthetic test transport and verified test folder:

```python
from merlin.drive_archive import DriveArchive

def qualify_synthetic_transfer(transport, state_dir, folder_id, synthetic_pack):
    archive = DriveArchive(transport, state_dir,
                           storage_budget_bytes=8 * 1024 * 1024)
    quota = archive.read_quota()
    receipt = archive.upload_pack(synthetic_pack, folder_id=folder_id,
                                  classification="synthetic")
    return quota, receipt
```

`download_range(file_id, start, end, total_bytes=..., expected_sha256=...)` accepts
inclusive bounded byte ranges; its optional digest covers that slice. Upload
success requires complete readback verification. Sessions and acknowledged offsets
persist privately for interruption recovery; returned receipts omit session URLs
and state `production_qualified: false`. A replayed receipt retains its original
verification time rather than claiming a new remote check.

The adapter checks provider quota and an explicit local budget; it never assumes
4 TB is available. Its optional HTTPS transport accepts an external short-lived
token provider, but does not implement OAuth acquisition or qualify Titan. A
ChatGPT connector grant does not establish runtime OAuth access. Other content
classifications are rejected; `synthetic` is a caller assertion, not a content
detector. See [Drive protocol details](BIOBRAIN_DRIVE_PROTOCOL.md).

## Advisory storage choice

For sequential cold backup, the measured monolithic representation is the
smallest candidate in every fixture. For independent episode access, compare
complete indexed sizes: the film roll wins for repeated payloads, while the
independent baseline wins for revised and random payloads. Use measured bytes and
the required access pattern; no duplicate-percentage threshold is established.

This is **advisory guidance only**. The core currently reads and publishes its
film-roll format; independent and monolithic representations are benchmark
baselines, not implemented selectable archive backends. The smallest next step is
an explicit recommendation field, followed by reader/recovery tests before any
new backend can be selected. Keep originals until a separately authorized and
verified retention policy permits reclamation.

The next integration gate is a qualified content route and bounded real-provider
roundtrip on the intended runtime, with observed quota, recovery and digest
readback. No deployment, 4-TB migration, model download, model training or automatic
production promotion is established by this report. The initial criteria and
public sources are in [the qualification plan](BIOBRAIN_QUALIFICATION_PLAN.md).
