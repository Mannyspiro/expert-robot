# Merlin modular profiles — draft 0.1

Start here: **[DRAFT_SPEC.md](DRAFT_SPEC.md)**. This is a small open proposal with a working local software reference, three specialized profile manifests, and an unbuilt storage-node interface concept. It is not an accredited international standard, a bootable ISO, or deployed model/hardware.

Run with Python 3.10+ on a local POSIX filesystem. No third-party package is needed:

```sh
python -B profile_handoff.py bundle
python -B -m unittest -v test_profile_handoff.py
python -B run_demo.py
python -B verify.py
```

`author_fixtures.py` regenerates the exact synthetic bundle. The demo writes `demo_state.json` and `demo_evidence.json`, measuring local time, Python allocations and retained bytes. It opens a fresh simulator between stages and returns to the researcher's preserved state after visiting builder and verifier. Its temporary runtime is removed after measurement; the library API below accepts a persistent caller-chosen runtime path.

`verify.py` saves `test_results.txt` and `verification.json`, binding the observed test result to exact source and bundle hashes. A generic JSON Schema engine is not installed or claimed tested; the included Python functions enforce the implemented record semantics.

```python
from profile_handoff import Simulator

sim = Simulator("my-profile-runtime", "bundle", session_id="public-task-1")
sim.write_state(sim.acquire(), "research-note-1", {"note": "public synthetic note"})
handoff = sim.begin_handoff(sim.acquire(), "builder", "switch-1")

# These calls can happen in separate processes after reopening the same paths.
for _ in range(3):
    handoff = sim.advance_handoff("switch-1", handoff["generation"])
assert handoff["phase"] == "complete"
assert sim.read_state(sim.acquire()) == {}  # Builder's own state.
```

An interrupted stage resumes from `sim.status()["pending"]`. Never infer progress from time elapsed. On corruption, the API raises and keeps the pending transition; it does not erase state or claim success.

## What is implemented

- One shared immutable synthetic base fixture, three separately hashed manifests and three isolated state namespaces.
- Generation/revision fencing, atomic local control, bounded records, repeatable operation IDs and exact checkpoint readback.
- Tests for competing processes, interrupted commits, changed immutable candidates, corrupt/rehashed mismatched checkpoints, stale writers and source/qualification boundaries.
- Evidence categories that keep actual measurements, simulation and unperformed hardware/qualification work distinct.
- An electronics concept manifest covering mechanical, power, data, thermal, repair and evidence contracts, with unknown physical values null.

The manifests contain no actual model weights, credentials, executable prompts or external permissions. They do not launch three Merlin instances. Production authorization, real USB/Ethernet compatibility, physical safe removal, electrical ratings, authentication and whole-store rollback protection are outside the reference implementation.

Original files in this folder are offered under the included MIT license. Informative third-party source links retain their own licenses.
