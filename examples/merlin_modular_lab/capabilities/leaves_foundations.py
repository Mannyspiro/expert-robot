"""Authored foundation leaves. Each line is slug | action | acceptance target.

An @ marker includes the separately reviewed rich sample row verbatim.
"""

DESIGNS = {
"systems": """
[requirements]
goal_contract|Turn a module concept into a measurable goal contract|Each of five goals names an output, unit, target and evaluation fixture
constraint_register|Separate hard constraints from preferences|Ten requirements are classified and a deliberately infeasible hard constraint is reported
assumption_ledger|Record unknown design assumptions with consequences|Every unknown in a three-module concept names the calculation it can invalidate
system_boundary|Draw an explicit system boundary|Every external input, output and excluded responsibility appears in a bounded interface list
requirement_trace|Trace requirements to design tests|Each of ten requirements has one test or an explicit untested status
[interfaces]
@systems.interfaces.module_contract
unit_type_contract|Attach units and dimensional types to module ports|Reject a voltage supplied to a current port and reject mixed unconverted length units
error_contract|Define recoverable and terminal interface failures|Five injected port failures map to explicit retry, reject or stop outcomes
version_handshake|Check interface version compatibility|A major-version mismatch fails closed while documented backward-compatible pairs pass
adapter_stub|Generate an inert adapter stub from a contract|Generated methods match required ports and raise explicit not-implemented errors without side effects
[compatibility]
@systems.compatibility.compatibility_matrix
protocol_match|Match producer and consumer protocol features|A ten-pair fixture identifies required missing features without assuming optional support
mount_pattern|Check mechanical mounting-pattern compatibility|Compare hole centers, fastener sizes and datum orientation for five declared patterns
power_envelope|Match supply and load operating envelopes|Reject undervoltage, insufficient current and unspecified polarity in synthetic component pairs
firmware_profile|Validate a module firmware capability profile|Reject a feature request absent from the declared firmware profile or supported version range
[configuration]
configuration_schema|Validate a complete system configuration|Reject unknown fields, missing required modules and out-of-range settings in ten fixtures
default_provenance|Expose the origin of effective defaults|Every resolved setting identifies explicit, inherited or default origin without silent substitution
configuration_overlay|Apply ordered configuration overlays|Three overlays produce deterministic precedence and detect forbidden overrides
configuration_digest|Fingerprint a resolved module configuration|Equivalent key order yields one hash and any effective setting change yields another
variant_lock|Freeze a named system variant|A saved variant restores exact component revisions and flags unavailable references
[architecture]
functional_decomposition|Decompose a goal into bounded module responsibilities|Each responsibility has one owner and no required function is unassigned
dependency_matrix|Construct a design dependency matrix|A six-module fixture reproduces declared links and identifies the deliberately coupled pair
control_data_split|Separate control messages from payload paths|Each flow is classified and no bulk payload is accidentally routed through a control-only port
replaceability_check|Test a module substitution at its boundary|A mock replacement satisfies all contract fixtures without changing neighboring modules
state_ownership|Assign one authoritative owner for each state record|A duplicated-authority fixture is rejected and each persisted field has one owner
[trade_studies]
candidate_screen|Screen component candidates against hard constraints|All candidates violating any required constraint are excluded with the failing constraint recorded
bottleneck_upgrade|Identify which component upgrade can relieve a system bottleneck|For three modular fixtures, upgrading a nonlimiting component gives no modeled end-to-end improvement
weighted_tradeoff|Rank alternatives under explicit preference weights|Weights sum to one and score recomputation exactly matches a hand-calculated fixture
weight_sensitivity|Find rankings that depend on fragile weights|Report each rank reversal over a declared weight grid without declaring a universal winner
decision_record|Write a reversible architecture decision record|The record names alternatives, evidence, uncertainty, rollback condition and review date
[resource_contracts]
power_allocation|Allocate a system power budget across modules|Sum steady and transient demands separately and reject a synthetic shared-supply overload
bandwidth_allocation|Allocate shared-link bandwidth across consumers|A four-consumer fixture never allocates more than the declared usable shared budget
memory_envelope|Specify model and working-set memory envelopes|Keep weights, cache, buffers and operating-system reserve separate with unknowns explicit
storage_envelope|Separate retained data from temporary storage needs|A task contract accounts for original, intermediate, archive and scratch categories without double-counting
latency_budget|Distribute an end-to-end latency target across stages|The stage budget sum plus explicit slack equals the declared end-to-end limit
[failure_domains]
failure_tree|Map shared host, hub, supply and network failure domains|A replica fixture exposes both copies behind one shared hub as a common failure
single_point_failure|Find single components whose loss disconnects a requirement|Removing each node from a small topology identifies the expected articulation failures
blast_radius|Estimate the scope of one module failure|A dependency traversal lists all and only affected functions in the synthetic graph
degraded_modes|Specify useful operation after module loss|Each of three failure cases has an explicit retained service and a disabled service
recovery_order|Order restoration by functional prerequisites|A seven-module recovery plan never restores a dependent before its required supplier
[design_provenance]
design_basis|Attach source and assumption references to design values|Every nontrivial design value cites a source, calculation or explicit assumption
revision_diff|Compare two system-design revisions semantically|Report changed ports, requirements and dependencies while ignoring field order
decision_lineage|Link revised decisions to superseded decisions|A three-revision chain retains the original rationale and identifies the active decision
evidence_freeze|Freeze the evidence used for a design review|All cited artifact references remain resolvable after later source versions are added
unknown_register|Maintain an unresolved design-evidence register|Each unresolved issue names owner, blocking decision and proposed measurement
[design_reviews]
interface_review|Review cross-module contracts for contradictions|Find every planted type, unit and version contradiction in a six-link fixture
design_fmea|Draft a scoped design failure-mode table|Five failure modes each name cause, effect, detection and proposed mitigation without invented reliability numbers
simulation_readiness|Check whether a concept is ready for simulation|Reject a model missing units, boundary conditions, solver assumptions or an acceptance observable
prototype_gate|Define evidence needed before a physical prototype|List untested safety, fabrication and measurement assumptions without authorizing hardware operation
design_release_manifest|Package a design snapshot for independent review|The manifest includes exact revision refs, test status, unresolved risks and no fabricated approval
""",
"execution": """
[identity]
request_identity|Assign a durable request identity|Reopening returns the same request while a changed definition under that ID is rejected
stage_identity|Assign stable identities to graph stages|Stage IDs remain stable across serialization and duplicate IDs fail validation
attempt_identity|Distinguish retry attempts from logical stages|Three attempts share one stage identity and retain three separate attempt records
request_manifest|Capture the complete bounded request manifest|The manifest contains input refs, declared scope, stage roles and resource limits
external_correlation|Correlate provider and local request identifiers|One provider result maps to one local attempt and ambiguous mappings are rejected
[stage_contracts]
typed_stage_input|Validate each stage's input object|A required missing field and an incorrect field type are rejected before dispatch
typed_stage_output|Validate the stage-result envelope|Every accepted output declares payload, evidence kind and explicit known-or-unknown usage
role_contract|Constrain a stage to its declared role|An undeclared role and a worker-forged role change are rejected
dependency_snapshot|Deliver canonical dependency bytes to a stage|Mutating a worker snapshot cannot alter the original dependency used by verification
effect_declaration|Declare external effects before stage execution|A stage lists intended effects and a missing declaration blocks a synthetic effect adapter
[dependency_graphs]
acyclic_validation|Reject a cyclic stage graph|A three-node cycle fails and its acyclic counterpart has a valid topology
reference_validation|Reject missing stage prerequisites|Every referenced prerequisite resolves and a planted dangling reference is reported
readiness_set|Compute the runnable stage set|Only stages with all prerequisite acknowledgements appear in five transition fixtures
graph_bounds|Enforce stage and edge count limits|Graphs exactly at the declared limit pass and one beyond either limit is rejected
deterministic_order|Order simultaneously ready stages deterministically|Repeated reconstruction yields the same lexicographic tie-break order
[leases]
@execution.leases.stale_worker_fence
lease_owner|Assign exactly one current stage lease|Two competing local claims yield one lease owner and one no-work response
lease_expiry|Recover a stage after its lease expires|A synthetic expired lease becomes retryable while the old token cannot acknowledge
lease_identity_check|Check lease ownership against run and stage IDs|A valid token paired with a different run or stage is rejected
lease_recovery|Recover the same trusted worker's live lease|Reopening restores the same attempt and token without starting another provider call
[deadlines]
@execution.deadlines.honest_budget_guard
verification_deadline|Recheck the deadline after deterministic verification|A verifier crossing the deadline cannot publish an accepted result
publication_deadline|Recheck the deadline after artifact publication|Slow storage cannot convert an overdue candidate into an acknowledged result
run_elapsed_limit|Stop new dispatch after the run wall-time limit|A run beyond its elapsed limit issues zero new stage leases
remaining_time|Expose the remaining bounded request time|Remaining time monotonically decreases and never exceeds the original per-call boundary
[checkpoints]
@execution.checkpoints.restart_stage
ack_reconciliation|Recover completion after an acknowledgement/checkpoint crash|An acknowledged final stage remains completed even if recovery happens after the run deadline
immutable_candidate|Recover an immutable result candidate before acknowledgement|Identical recovery succeeds and a changed candidate creates no second artifact version
external_run_binding|Persist a started external provider run ID|Reopening preserves the ID and rejects binding a different run to the same attempt
reference_only_checkpoint|Keep large payloads outside checkpoint control state|A large result is represented by its exact artifact reference rather than a duplicate payload
[retries]
failure_taxonomy|Classify retryable and terminal stage failures|Ten synthetic errors map to fixed sanitized categories without raw provider strings
attempt_ceiling|Enforce a per-stage attempt ceiling|The next attempt after the configured maximum is refused and earlier history remains intact
backoff_plan|Calculate bounded retry delays|A synthetic delay sequence respects its cap and total remaining deadline
idempotent_retry|Reuse the logical operation ID across retries|A fake effect adapter observes one logical effect across three repeated requests
usage_after_failure|Preserve measured usage when rejecting a result|Known overrun values remain measured while unknown failed-attempt usage remains null or conservatively reserved
[cancellation]
cancel_pending|Cancel queued work without issuing a lease|A cancelled pending stage cannot later be claimed
cancel_active|Fence the result of a cancelled active stage|An in-flight worker result is rejected after cancellation
retain_completed|Preserve completed evidence when cancelling later stages|References from completed stages resolve after the remaining graph is cancelled
cancel_dependents|Explain which downstream stages cannot run|Every cancelled prerequisite produces an explicit blocked-dependent list
cancel_receipt|Produce a durable cancellation receipt|A reopened run records the same requester category, terminal state and retained result refs
[experiment_runs]
parameter_grid|Expand a bounded experiment parameter grid|A declared 2x3 grid produces six unique configurations and rejects an oversized grid
paired_inputs|Keep experiment arms on identical input fixtures|Both arms resolve the same immutable fixture hashes
seed_schedule|Assign reproducible seeds to experiment repetitions|Rebuilding a run matrix yields identical seed assignments without seed reuse where prohibited
metric_contract|Register experiment observables before execution|Each observable names unit, aggregation, missing-data rule and acceptance threshold
partial_progress|Report completed and missing experiment cases separately|An interrupted grid counts only completed cases and never fabricates missing outcomes
[result_promotion]
proposal_separation|Retain proposals without treating them as proof|Proposal and observation outputs remain distinct from configured-check verification
verification_scope|Attach the exact scope of an evidence check|A math checker receipt cannot be represented as production or scientific validation
partial_result|Publish a clearly incomplete experiment summary|Missing arms and unresolved cases remain explicit in a partial report
completion_idempotence|Return the same receipt for identical completion|A repeated identical finish returns the original reference and a changed finish is rejected
terminal_summary|Summarize final run state from authoritative events|Completed, failed, cancelled and budget-exhausted fixtures produce the correct terminal status
""",
"storage": """
[canonical_artifacts]
@storage.canonical_artifacts.immutable_ref
content_addressing|Store exact content by its digest|Identical bytes share one canonical blob while different bytes never overwrite it
append_versions|Retain append-only artifact versions|Three revisions remain independently resolvable after the logical path advances
atomic_publication|Publish a complete artifact atomically|An interrupted write never exposes a partial blob as a valid artifact
artifact_inventory|Inventory canonical objects and logical references|Every reference resolves and orphan counts are reported separately from referenced bytes
[episode_memory]
@storage.episode_memory.exact_episode
episode_identity|Assign stable episode IDs independently of pack location|Moving an episode between packs preserves its exact ID and content hash
summary_separation|Store lossy summaries beside retained originals|Deleting a derived summary cannot remove or alter its original episode
ordered_replay|Replay a requested episode sequence exactly|A five-episode replay preserves requested order including repeated episode references
memory_window|Bound the decoded working memory window|An oversized access sequence never leaves cached decoded bytes above the declared limit
[frame_packing]
independent_frames|Compress episodes into independently decodable frames|Decode one middle frame without reading or inflating its neighboring frames
frame_index|Index frame offsets and lengths|Every frame offset falls inside the pack and resolves to its declared content
codec_selection|Select raw or compressed representation by retained size|An incompressible control is stored raw when compression would enlarge it
frame_corruption|Reject malformed or corrupted frame headers|Truncation, impossible length, wrong hash and unsupported codec fixtures are rejected
packing_baseline|Compare pack overhead with honest compression baselines|Report raw, independent, monolithic and pack bytes plus retained originals separately
[deduplication]
exact_payload_dedup|Deduplicate byte-identical episode payloads|Ten identical episodes reference one frame without losing ten logical identities
cross_pack_dedup|Locate existing canonical content before adding a pack|A repeated digest is reused or its duplicated retained bytes are explicitly counted
reference_counts|Count live references before deleting shared content|A blob referenced by two episodes is retained after one reference is removed
dedup_audit|Explain logical versus physically retained byte totals|A duplicate-rich fixture reconciles logical bytes, unique bytes and metadata overhead
collision_verification|Verify stored content when a digest already exists|A corrupted same-path blob triggers integrity failure instead of silent reuse
[archive_formats]
archive_manifest|Build a self-describing archive manifest|Every member names format, length, digest and logical identity
archive_roundtrip|Restore a complete synthetic archive|All restored payload hashes equal the original fixture hashes
format_versioning|Reject unsupported archive format versions|Known versions parse and an unknown version stops before payload interpretation
chunk_size_trial|Compare bounded archive chunk sizes|For three sizes, report metadata, read amplification and actual retained bytes
portable_export|Export an archive without runtime-specific absolute paths|Restoration in a new directory succeeds with no references to the source machine
[drive_transfers]
@storage.drive_transfers.resume_upload
range_download|Read a bounded verified Drive byte range|A fake transport respects requested bounds and rejects truncated or mismatched ranges
quota_parse|Parse provider storage-quota fields defensively|Missing, unlimited, malformed and finite quotas remain distinguishable
upload_readback|Verify full-object readback after upload|The uploaded public fixture is accepted only after exact length and SHA-256 agreement
transfer_secret_boundary|Sanitize transfer credential-provider failures|Injected callback exceptions cannot place tokens or raw credential text in output
[capacity_accounting]
projected_quota|Reject uploads exceeding the current projected budget|Used plus reserved plus proposed bytes never pass the declared cap
reserve_revalidation|Revalidate an upload reservation before resumption|A reduced current budget blocks continuation of an earlier larger reservation
replicated_capacity|Calculate usable replicated capacity with reserve|A declared device fixture separates raw, reserved and replication-adjusted capacity
metadata_budget|Count all persisted archive indexes and manifests|The reported retained total equals filesystem bytes for the synthetic archive
temporary_headroom|Estimate peak temporary storage during repacking|The plan includes old pack, new pack and retained original overlap before promotion
[integrity_restore]
scheduled_scrub_plan|Plan bounded integrity scrubs over retained artifacts|A schedule covers every fixture digest within the declared scan window
corrupt_copy_restore|Restore from an independently verified alternate copy|A bad first copy is rejected and the second restores the exact original digest
missing_member|Detect missing archive members before claiming restoration|One removed member produces an incomplete restore receipt naming its logical identity
restore_drill|Measure a complete public-fixture restore drill|Report restored hashes, elapsed time and missing bytes without claiming hardware-wide reliability
placement_diversity|Check replica placement against shared failure domains|No declared independent replicas reside exclusively behind the same shared hub or host
[retention]
retention_policy|Evaluate an explicit artifact-retention policy|Synthetic age/class fixtures produce an auditable keep/archive/delete proposal
dependency_preservation|Protect evidence still referenced by retained results|A referenced source cannot appear in an eligible-deletion set
deletion_preview|Preview exact objects affected by a deletion plan|The preview lists logical refs, shared blobs and recoverability before any mutation
archive_tombstone|Represent deliberate deletion with a tombstone|A removed logical item remains distinguishable from corruption or an unknown ID
retention_reconciliation|Reconcile retention rules with measured storage growth|Explain growth by category and flag rules that exceed the declared storage budget
[tiered_cache]
cache_eviction|Evict decoded frames by an explicit bounded policy|A known access sequence yields the expected victims and byte ceiling
hotset_profile|Measure which immutable episodes are repeatedly accessed|Report per-ID access counts without confusing frequency with importance or truth
cold_reference|Represent cold content without fetching its payload|A cold record retains location, hash and retrieval requirement with zero payload download
prefetch_trial|Compare small prefetch batches against no prefetch|Measure useful hits, wasted bytes and peak cache for the same access trace
tier_promotion|Promote content only after a measured access trigger|A fixture below the threshold stays cold and one above it receives a recorded promotion proposal
""",
"data": """
[file_intake]
bounded_read|Read an input file within declared byte limits|Reject a fixture larger than the limit before loading its full contents
media_type_check|Check declared versus observed file format|Known header mismatches are reported rather than interpreted using the wrong parser
encoding_detection|Handle declared text encodings without silent loss|UTF-8 and one explicit legacy fixture decode exactly; invalid bytes are surfaced
archive_member_safety|Inspect archive member paths before extraction|Absolute paths, traversal and duplicate-target fixtures are rejected
intake_manifest|Record a source-file intake manifest|Each intake records exact bytes, hash, declared type and origin without inventing provenance
[document_extraction]
pdf_text_layout|Extract PDF text with page-level locations|A public fixture retains page references and flags unreadable or image-only pages
html_main_text|Extract article text while retaining source anchors|Navigation noise is excluded by declared rules and paragraph links remain traceable
office_text|Extract headings and paragraphs from a document|A synthetic document preserves heading order, tables-as-marked and unresolved embedded content
ocr_trial|Evaluate OCR on a public image fixture|Compare recognized text against a known transcription and report character errors
table_from_document|Extract a bounded document table with coordinates|Every cell in a known fixture is placed correctly or explicitly marked ambiguous
[tabular_normalization]
@data.tabular_normalization.schema_csv
column_mapping|Map heterogeneous table headers to a declared schema|Five header variants map correctly and an ambiguous header requires explicit resolution
unit_normalization|Normalize table quantities into declared units|Known conversions preserve values within tolerance and incompatible dimensions are rejected
missing_value_policy|Apply a visible missing-value policy|Blank, zero, not-applicable and unknown remain distinct across import and export
duplicate_rows|Identify repeated rows using an explicit key|Report exact duplicates and conflicting same-key records separately
[api_ingestion]
pagination_state|Resume a paginated public API import|An interrupted fake API import resumes without skipped or duplicated record IDs
rate_limit_plan|Respect a declared public API request budget|A fake rate-limit response schedules bounded retry without exceeding the configured count
response_schema|Validate external API response structure|Unexpected fields, missing required fields and type changes produce explicit schema notices
incremental_cursor|Track an API change cursor without losing history|Two simulated updates retain old versions and advance the cursor only after durable intake
api_provenance|Attach endpoint and observation provenance to imported records|Every imported row names the source request identity and capture timestamp
[text_segmentation]
section_chunks|Split a document on structural boundaries|Headings remain attached to their following text and no chunk exceeds the configured bound
overlap_chunks|Create bounded overlapping text windows|Reassembly covers every source character and overlap size matches the declared policy
table_chunks|Keep table rows with their column headers|Every emitted row chunk includes enough header context to interpret its values
code_chunks|Split source code around syntax boundaries|No emitted function chunk is silently cut mid-definition in the supported fixture
chunk_locations|Map each text chunk back to exact source offsets|Every chunk's recorded interval reproduces its original source text
[lexical_retrieval]
@data.lexical_retrieval.keyword_baseline
phrase_query|Retrieve exact phrases with source positions|Known phrases return their correct offsets and near-matches do not count as exact matches
field_filters|Filter retrieval by declared metadata fields|Date/type/tag filters return precisely the expected subset of a fixed corpus
bm25_trial|Compare a BM25 ranker with simple lexical matching|Evaluate both on the same labeled queries and report per-query relevance changes
query_explanation|Explain lexical ranking with matched terms|Each returned item exposes the fields and terms contributing to its score
[semantic_retrieval]
embedding_trial|Evaluate one embedding index against the lexical baseline|Use identical queries and report recall, latency and full index/model bytes
vector_identity|Bind each embedding to exact source and model revisions|A changed source or embedding revision invalidates its prior vector identity
hybrid_ranking|Combine lexical and semantic scores explicitly|A fixed fixture reproduces the weighted ranking and exposes component scores
reranker_trial|Measure whether a reranker improves a bounded shortlist|Compare relevance gain against added latency and memory on the same candidates
sparse_motif_trial|Compare a fly-inspired sparse associative code with lexical retrieval|Use the same labeled queries and report recall, index bytes and latency without connectome or biological-fidelity claims
[knowledge_graphs]
entity_resolution|Link entity mentions using explicit identity evidence|A same-name different-person fixture is kept separate while a documented alias is linked
typed_relations|Store typed relationships with source references|Every relation matches its schema and retains the evidence artifact supporting it
conflicting_facts|Retain conflicting facts without overwriting either source|A contradictory two-source fixture produces separate claims and a conflict marker
temporal_facts|Represent facts with validity and observation time|A changed-status fixture supports both historical and current queries correctly
graph_query|Answer a bounded path query over a knowledge graph|Return all expected paths within the hop limit with no unsupported inferred edges
[query_planning]
query_decomposition|Split a question into independently answerable subqueries|Each required information need maps to a subquery and no invented answer is added
retrieval_budget|Bound retrieval by query count and result bytes|A fan-out query stops at its declared budget and reports unsearched branches
query_cache|Reuse only a query result with matching source revisions|A source revision change invalidates the cached answer fixture
query_expansion|Evaluate a bounded synonym expansion|Report additional relevant and irrelevant hits against the original-query baseline
answerability_check|Determine whether retrieved evidence supports an answer|A fixture missing a required fact yields an explicit unanswered field
[source_linking]
span_citations|Attach a claim to exact retrieved source spans|Each citation resolves to the quoted or paraphrased supporting interval
link_integrity|Check retained source links for unresolved references|A deliberately removed artifact is reported without silently replacing its identity
provenance_chain|Follow transformed data back to its source artifact|A three-step transformation records each input/output reference and operation
derived_table_trace|Trace derived table cells to source rows and formulas|Ten computed cells reproduce from their listed inputs and formula versions
retrieval_receipt|Save a reproducible retrieval-result manifest|The manifest records query, filters, index revision, scores and selected source refs
""",
"networks": """
[topology]
network_graph|Describe a proposed network as typed nodes and links|Every link has two existing endpoints and an explicit direction/capacity assumption
shared_bus_map|Map shared USB buses and controllers|Synthetic devices sharing a controller are grouped rather than treated as independent links
host_device_roles|Check USB host versus device-role feasibility|A proposed gadget path without declared device-controller capability is marked unknown or incompatible
route_reachability|Check service reachability in a topology|All required endpoint pairs have a declared route or an explicit disconnection
failure_cutsets|Find bounded network cut sets|Enumerating one-link failures identifies the known disconnection points in a small graph
[transport_limits]
@networks.transport_limits.path_bottleneck
payload_efficiency|Separate raw link rate from assumed payload throughput|A report labels overhead assumptions and never presents raw signaling rate as measured file throughput
concurrent_streams|Model bandwidth sharing between concurrent streams|A two-stream fixture cannot exceed the shared upstream limit
latency_components|Decompose link latency into propagation, queue and transfer terms|The synthetic total equals its separately declared terms with unknown terms retained
transfer_time_bound|Estimate transfer time under a declared usable-rate bound|A known-size fixture yields consistent seconds after bit/byte conversion and reports unavailable lower bounds
[service_contracts]
service_schema|Specify a service request/response contract|Required fields, response errors and version identity are explicit in five request fixtures
health_contract|Separate liveness, readiness and dependency health|A synthetic dependency failure does not become an invented process crash
timeout_contract|Set distinct connection and response deadlines|Each simulated stall reaches the correct bounded timeout category
request_dedup|Design idempotent service requests with operation IDs|A fake service returns one logical effect after duplicate deliveries
capability_negotiation|Negotiate only mutually supported service features|The enabled feature set equals the intersection of declared peer capabilities
[message_delivery]
delivery_semantics|Specify at-most-once or at-least-once message behavior|A loss/duplicate fixture matches the chosen semantics without claiming exactly-once side effects
sequence_gaps|Detect missing messages from monotonic sequence IDs|A known stream with gaps identifies every missing interval exactly
reorder_buffer|Bound message reordering before delivery|A fixture reorders within the window and reports packets beyond the declared bound
backpressure|Apply bounded backpressure to a simulated producer|Queue length never exceeds the configured limit and rejected work is counted
dead_letter_record|Preserve an undeliverable message receipt|A failed message retains reason, attempt count and exact payload reference
[time_sync]
clock_domains|Label timestamps by clock domain|Wall-clock and monotonic values cannot be subtracted without an explicit conversion basis
clock_skew_model|Simulate bounded clock skew between two nodes|Known offsets and drift produce the expected ordering ambiguities
logical_clock|Order causally related synthetic events|A message-receive event always follows its send event despite wall-clock skew
timestamp_uncertainty|Represent timestamp uncertainty intervals|Overlapping intervals are reported as uncertain order rather than falsely sorted facts
timeout_clock|Use a monotonic clock for local duration limits|A synthetic wall-clock jump does not extend the local elapsed-time budget
[replication_protocols]
replica_manifest|Describe replica identities and generations|Each copy names the same content digest and an independently identified placement
stale_replica|Detect a stale replica using version metadata|A lower-generation copy is not advertised as current
quorum_simulation|Simulate bounded read/write quorum combinations|A small node fixture identifies availability and intersection properties under declared failures
split_brain_scenario|Expose conflicting writes during a simulated partition|Both divergent versions are retained with an explicit unresolved conflict
reconciliation_policy|Apply a declared conflict-reconciliation rule|A fixture produces deterministic resolution or explicit manual review without data loss
[traffic_analysis]
@networks.traffic_analysis.synthetic_packet_trace
flow_accounting|Count transferred payload and protocol overhead separately|A synthetic trace reconciles total bytes with payload plus declared headers
queue_occupancy|Calculate queue occupancy over an event trace|The derived queue lengths match a hand-checked enqueue/dequeue sequence
burst_detection|Detect bursts relative to a declared traffic threshold|A planted burst is identified with its exact time window and chosen threshold
fairness_report|Compare per-flow throughput fairness|For a known two-flow fixture, report individual rates and the selected fairness statistic
[network_simulation]
loss_channel|Simulate a seeded packet-loss channel|The same seed reproduces lost packet IDs and zero-loss configuration drops none
delay_channel|Simulate declared latency and jitter distributions|Sampled delays stay within the configured support and seed reproduction matches
partition_schedule|Inject a bounded network partition schedule|Only links inside the declared partition are unavailable during its active interval
congestion_scenario|Compare two queue policies under the same workload|Both policies receive identical events and report dropped bytes and delay separately
recovery_scenario|Test reconnection without duplicate logical effects|A simulated disconnect/reconnect preserves operation identities and reports repeated deliveries
[edge_links]
offline_queue|Queue bounded work while an edge link is unavailable|A disconnected fixture retains work up to the cap and reports overflow explicitly
selective_sync|Select an offline synchronization subset by declared priorities|The selected public content fits the available transfer-byte budget and all deferred items remain listed
compression_tradeoff|Compare transfer compression with CPU cost|For compressible and random fixtures, report actual bytes saved and measured encode/decode time
link_energy_model|Estimate communication energy from declared assumptions|Separate transmit, idle and duration assumptions and preserve unknown device power
intermittent_schedule|Plan synchronization during declared link windows|All scheduled transfers fit the available windows or remain explicitly unfinished
[interoperability]
protocol_adapter|Translate one bounded service message schema into another|A round-trip fixture preserves all supported fields and lists lossy fields
endianness_fixture|Verify binary field byte order|Known integer patterns decode identically on the declared wire format
serialization_roundtrip|Verify structured network message round trips|Unicode, null, arrays and numeric boundary fixtures survive the supported encoding exactly
version_downgrade|Reject unsupported protocol downgrades|A peer cannot silently negotiate below a declared required feature/version floor
connection_manifest|Package a network integration plan without credentials|The manifest lists endpoints by role, protocols, scopes and unknowns without secret values
""",
}
