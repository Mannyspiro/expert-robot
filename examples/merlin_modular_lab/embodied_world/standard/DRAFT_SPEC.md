# Merlin Modular Interface Draft 0.1

**Status: original open design proposal and local reference simulator.** This is not an ISO/IEC standard, accreditation, USB certification, bootable ISO, or running production clone. The immediate goal is a small contract that makes one specialized software profile replaceable without losing or mixing its state, alongside a clear description of what a physical module would still need to prove.

## 1. Scope and version

Version 0.1 implements three logical profiles: researcher, builder, verifier. Each references the same immutable synthetic base/model **fixture**. The fixture contains no model weights or executable code. Only one profile is active at a time in the reference simulator. Their state is stored separately; sharing a base does not merge conversations, grant cross-profile access, share process RAM/KV caches, or create parallel workers.

The six-drive storage-node manifest is an informative unbuilt electronics concept. It names established interface families while leaving all unselected physical ratings and measurements null. Schema changes that alter interpretation require a new version and an explicit migration; unknown fields are rejected in this version.

An eventual international proposal would require stakeholder review, independent interoperable implementations and an appropriate standards-development process. ISO describes consensus work through experts, technical committees and national members; publishing this draft is not that process [1].

## 2. Six modular electronics contracts

| Contract | Required before a physical implementation can claim compatibility | This reference |
|---|---|---|
| Mechanical and mounting | Versioned envelope, units, reference origin, mating coordinates, tolerances, clearances, mass and retention method | Millimeters declared; geometry and mass null |
| Electrical power | Actual connector, direction, voltage/current/power limits, startup load, negotiation, isolation/protection, fault behavior and test record | Separately powered low-voltage candidate; ratings and protection evidence null |
| Data and protocol | Host/device roles, exact protocol/version, identity discovery, payload framing, error/retry behavior, measured concurrent operation | USB storage-host and Ethernet network-peer candidates; selected versions and throughput null |
| Thermal and environment | Component-rated operating envelope, measurement locations, cooling arrangement, simultaneous-load temperatures and limits | All temperatures, heat measurements and limits null |
| Identity, version and repair | Unique build identity, manifest/firmware revisions, replaceable parts, isolation/service procedure, restore verification and change history | Four proposed replaceable parts; no real serial number or service procedure |
| Evidence | Exact build binding, procedure, raw artifact digest, instrument/environment, result, limitations and assessor when applicable | Software evidence only; physical and qualified records are `not_run` |

`storage_node_module.json` instantiates these groups for six intended storage slots, a data hub, a compute host and a separate power-supply candidate. The existing modular storage design example is informative context; neither its estimates nor this manifest are measured hardware ratings.

No new connector or pinout is defined. A USB-shaped port alone is not a complete power/data contract. USB-IF has its own product compliance program and test criteria [2], including peripheral-power policies [3]. IEEE 802.3 maintains Ethernet standards [4]. A Linux USB gadget requires device-controller support; an ordinary host port cannot be assumed to provide that role [5]. These references identify existing interface authorities, not conformity of this concept. Mains design, electrical certification and hardware hot-unplug are outside this draft.

## 3. Profile and artifact contract

The bundle pins exact SHA-256 digests and byte counts for the shared fixture and all three profile manifests. Every profile declares its role, isolated state namespace, state schema, one bounded capability, permitted content-class labels and absent external authority. Network, process execution, hardware control, and cross-profile state-read permissions are false. The simulator executes no role prompt, model or tool.

State includes session, profile, manifest, base, revision and written-generation identities. State input is bounded JSON: at most 8,192 encoded bytes, depth eight, 64 entries per container, finite numbers and bounded strings. Caller labels `synthetic` and `public` are supported; `private` and unknown labels are rejected. This is classification enforcement, not detection of private content hidden under a false label.

The runtime and immutable bundle have separate roots. State files remain under their own profile namespace. Control is one atomic local record; state/checkpoint candidates are immutable once published, including after an interrupted commit. All retained bytes, including orphan candidates, count against the one-MiB runtime limit. The small session supports 32 writes and 16 handoffs without discarding idempotency history.

## 4. Resumable handoff

1. **Freeze:** validate the current token, target manifest and source/target state; atomically increment the generation and persist the handoff intent. No writer can acquire or commit while it is pending.
2. **Checkpoint:** publish the immutable record pinning source/target heads, exact bundle/base, operation ID and generation. Read back the published bytes. Credit this stage only after its control update commits.
3. **Verify:** reopen and hash-check checkpoint, base and both state heads, and check all semantic identities. Persist the verified stage.
4. **Activate:** repeat readback immediately before atomically changing the active profile and committing the terminal receipt. The target resumes its own prior state; no source state is copied into it.

Each stage can be retried after reopening. A repeated operation with identical intent returns its prior result; changed intent under the same ID is rejected. A duplicate acknowledgement replay is read-only and may return the old committed result without reviving its writer. A token carries session, profile, manifest, generation and expected state revision. A new write needs all of them to match. Re-entering a previous profile does not resurrect its old token.

The reference uses an advisory process lock, same-directory atomic replacement, file flush/fsync and directory fsync. Python documents the underlying operations [6][7]. Successful software tests cover cooperative local processes and injected exceptions at publication/acknowledgement boundaries. They do not simulate physical power loss, a dishonest drive cache, a network filesystem, or multiple independently copied stores. No distributed fencing, hardware removal or anti-rollback guarantee is implied.

Corruption leaves the handoff pending. It is not silently reset or labeled completed. Recovery requires restoring exact known-good bytes or an explicit future repair mechanism; automatic destructive rollback is not implemented.

## 5. Integrity and trust

Record envelopes hold exact UTF-8 JSON payload text and its SHA-256. Descriptors also pin the complete record file's size/hash. Hash exact payload bytes across languages; the reference's sorted Python JSON encoding is not a claim of RFC 8785 support. SHA-256 is integrity checking, not author authentication, authorization, encryption or a qualification receipt.

The control validator checks profile namespace, generation/revision chains, operation uniqueness and checkpoint/source/target relationships. An attacker who can replace the whole directory and rewrite all hashes can fabricate a self-consistent history. A copied store can fork. Production isolation would need an actual executor and storage authority; the repository's existing canonical artifact/Forge APIs remain the integration path. This simulator introduces no production queue or competing service.

## 6. Conformance and real-world usefulness

`evidence.schema.json` and `validate_evidence()` distinguish four categories:

| Kind | Permitted conclusion |
|---|---|
| `software_test` | A specific local software contract passed/failed under its recorded method |
| `simulation` | A declared synthetic scenario reached a checked result |
| `physical_measurement` | Reserved here; no apparatus tested, so `not_run` |
| `qualified_assessment` | Reserved here; no provider integration or assessment receipt, so `not_run` |

A software pass never promotes physical or qualified status. Actual costs are finite measured values or null. Benefits identify whether they were measured, derived from fixture arithmetic, or hypothesized. Unknown cost is not zero. The JSON Schema describes the record shape; the dependency-free Python validator performs the implemented semantic checks and rejects unsupported qualification claims.

The useful current result is recoverable profile state with exact base identity and stale-writer rejection. Before adding a real model, compare one direct task with the profile workflow on the same public inputs: correctness, evidence quality, wall time, total tokens, peak memory, retained bytes and failure recovery. Adopt role switching only if the task needs the distinct state/permissions or its measured benefit justifies the extra work. One shared file avoids duplicated file bytes; it does not by itself reduce live inference memory or improve answers.

For hardware, first select one actual host/hub/drive/supply combination and produce a reviewable design with all six contracts filled. Then perform the manifest's mechanical, simultaneous-power, transfer/hash, thermal and power-isolated repair tests. Tests need declared acceptance thresholds before execution. This draft authorizes none of those future ratings and reports no completed physical test.

## 7. Informative primary sources

1. ISO, standards-development process: https://www.iso.org/developing-standards.html
2. USB-IF, compliance program: https://www.usb.org/compliance
3. USB-IF, compliance policies: https://compliance.usb.org/index.asp?UpdateFile=Policies
4. IEEE 802.3 Ethernet Working Group: https://www.ieee802.org/3/
5. Linux kernel, USB gadget/configfs: https://docs.kernel.org/usb/gadget_configfs.html
6. Python, `os.fsync` and `os.replace`: https://docs.python.org/3.11/library/os.html
7. Python, Unix `fcntl.flock`: https://docs.python.org/3.11/library/fcntl.html

These links are informative anchors. Third-party standards/text retain their own rights; none are copied into or relicensed by this original draft.
