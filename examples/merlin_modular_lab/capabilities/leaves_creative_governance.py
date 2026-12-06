"""Authored creative/world/governance leaves; creative tests are acceptance targets."""

DESIGNS = {
"geometry": """
[heightfields]
@geometry.heightfields.seeded_heightfield
ridged_terrain|Generate a bounded ridged terrain variant|All height values are finite and remain within the declared relief envelope
slope_height_masks|Derive terrain slope and elevation masks|Mask values stay within zero-to-one and known boundary fixtures classify correctly
tiled_heightfields|Generate adjacent terrain tiles with matching seams|Shared edge samples agree within the declared tolerance
erosion_style_compare|Compare a terrain-shaping filter with an unmodified control|Retain the original heightfield and report elevation changes without claiming physical erosion validation
[construction]
curve_extrusion|Create a decorative mesh by curve extrusion|The mesh has the requested cross-section, end count and finite vertex coordinates
lathe_mesh|Generate an artistic rotational mesh|The seam closes and declared radial bounds hold
spline_sweep|Sweep a decorative profile along a spline|Normals remain finite and the declared minimum bend-radius condition is checked
boolean_kit|Combine a bounded kit of artistic solids|The result is a closed mesh or returns an explicit failed-boolean status
hex_tile_mesh|Generate a hexagonal tile mesh with axial coordinates|Mesh centers reproduce the expected axial-neighbor distances
[mesh_cleanup]
weld_vertices|Merge duplicate mesh vertices within a declared tolerance|Vertex count decreases without moving protected boundaries beyond tolerance
normal_orientation|Repair inconsistent mesh-normal orientation|A closed test mesh has consistent outward-facing orientation
retopology_trial|Compare field-aligned retopology against a source mesh|Report face count and measured silhouette deviation before adoption
mesh_decimation|Create level-of-detail meshes within error bounds|Triangle counts decrease while declared silhouette/bounds tolerances are checked
uv_pack|Pack UV islands with explicit overlap and density rules|Forbidden overlaps are zero and texel density stays in the selected range
[foliage]
seeded_branches|Generate a reproducible branching plant asset|The same seed produces the same branch count and bounds
leaf_orientation|Place leaves under a declared canopy orientation rule|Leaf normals and canopy extents satisfy the rule across a seeded fixture
plant_family|Generate variations that preserve a declared plant style|Different seeds change form while all required structural style constraints remain
foliage_lod|Create foliage detail levels with stable overall bounds|Each lower level reduces triangles and preserves canopy bounds within tolerance
foliage_wind|Create a looping low-amplitude plant deformation|Loop-end transforms agree within tolerance and roots remain anchored
[scattering]
poisson_instances|Scatter instances with minimum point separation|Every pair of accepted centers respects the declared spacing threshold
slope_exclusion|Exclude terrain placements above a slope limit|No instance is placed on a fixture cell exceeding the selected threshold
habitat_density|Scatter by a declared habitat-density field|Counts by mask bin meet the chosen tolerance across a fixed seed set
@geometry.scattering.route_clearance
instance_retention|Preserve instancing instead of duplicating source meshes|Repeated assets retain shared mesh identity until an explicit realization step
[materials]
packed_orm|Pack occlusion, roughness and metallic texture channels|Diagnostic swatches appear in exactly the declared output channels
seamless_pbr_tile|Create a tileable PBR material recipe|Opposite-edge differences pass a declared tolerance for every required map
real_scale_mapping|Map a material at a declared scene scale|A known one-meter reference receives the expected texture repetition
texture_colorspace|Assign color and noncolor texture interpretations explicitly|Base-color and numeric data maps match their declared color-space treatment
normal_displacement_bake|Bake normal or displacement data from a source surface|A reference comparison checks sign, range, bit depth and geometric alignment
[interchange]
gltf_roundtrip|Round-trip an artistic scene through glTF|Scale, bounding boxes and required mesh/material counts are preserved
hierarchy_transfer|Preserve named scene parent-child relationships on export|The exported/imported hierarchy matches the declared tree
tangent_validation|Check exported tangent vectors and handedness|No tangent contains invalid values and the diagnostic normal map renders consistently
texture_relocation|Package texture paths for a portable scene|Import from a new directory resolves every required external texture
asset_provenance|Record source and rights status for mesh dependencies|Each dependency has URL/revision/hash and verified or explicitly unresolved license status
[architecture]
modular_snap|Snap artistic architectural pieces to a shared grid|Every joint aligns with the declared grid and orientation rules
doorway_clearance|Check a world doorway against a simulated character envelope|The test capsule fits the declared doorway clearance without claiming building-code compliance
stair_kit|Generate a consistent world-building stair kit|Rise/run and total height match the declared artistic geometry parameters
facade_variations|Generate seeded facade variants under a style grammar|All required style rules hold across the selected seed set
roof_shell|Check an artistic roof shell for mesh gaps|The closed-surface fixture has no unintended boundary edges
[world_layout]
poi_clusters|Place points of interest within declared regions|Every point obeys region inclusion and minimum-spacing rules
road_centerlines|Generate a visual road-centerline layout|Required visual connections are present and declared slope/curvature warnings are reported
river_corridor|Carve a continuous artistic river corridor|The corridor is continuous and has no unexplained upward breaks under its selected shaping rule
parcel_regions|Partition a world blockout into nonoverlapping parcels|The parcels cover the declared region without overlaps or uncovered interior cells
landmark_views|Check visibility of a landmark from planned viewpoints|Each required viewpoint has a recorded visible/occluded result using the declared scene model
[asset_optimization]
texture_atlas|Combine compatible materials into a texture atlas|UV remapping reproduces diagnostic colors with no unintended tile bleed
mesh_sharing|Identify repeated meshes suitable for shared instances|Every proposed sharing group has identical geometry and compatible material requirements
proxy_colliders|Generate simple collision proxies for artistic assets|The proxy covers the declared collision-critical region within a selected error bound
texture_budget|Enforce a scene texture-resolution budget|All retained texture bytes and dimensions are counted before accepting the export
asset_cost_report|Report scene asset counts and retained file sizes|Mesh, instance, triangle and texture totals reconcile with the exported scene
""",
"worlds": """
[entity_state]
@worlds.entity_state.entity_relationships
component_schema|Validate component data on world entities|Each component matches its schema and unknown required components fail explicitly
state_mutation|Apply a world-state event through one authority|A repeated event ID changes state exactly once
save_state|Save and reload a small world-state snapshot|Entity identities, component values and required links survive the round trip
inventory_capacity|Enforce capacity in a simulated inventory|Overflow is rejected without losing existing or incoming items
[spatial_rules]
grounded_walk|Move a simulated player along a collision surface|A declared hundred-step trace remains on the supported surface
slope_limit|Enforce a declared walkable-slope limit|The steep test ramp blocks ascent while the allowed ramp remains traversable
jump_land|Implement one jump and grounded reset per input event|One press triggers one jump and landing restores the declared grounded state
crouch_clearance|Prevent standing inside a low ceiling|The fixture permits crouching but rejects the blocked standing volume
safe_spawn|Select a destination pose with valid occupancy|An occupied candidate is rejected and a clear declared spawn is accepted
[navigation]
route_query|Find a world route between connected areas|The returned path joins start/goal using only allowed cells or links
unreachable_goal|Return a truthful no-path result|A disconnected destination yields no invented route
dynamic_obstacle|Replan a world route around a changed obstacle|The new path avoids the blocked region or returns explicit failure
multifloor_link|Traverse a declared stair or door between floors|The path uses only the designated inter-floor transition
waypoint_patrol|Follow an ordered world patrol loop|The agent visits every required waypoint in order and restarts the loop
[interaction]
proximity_focus|Select the nearest eligible interactable target|Only the nearest unblocked target within range receives focus
hold_action|Trigger a held interaction exactly once|The action fires only after the declared threshold and does not repeat while held
pickup_drop|Transfer ownership of a simulated object|Pickup and drop each change ownership/transform once with no duplicate object
lock_key|Gate a door by a matching world inventory key|Only the correct key changes the locked door's state
terminal_focus|Open and close an in-world readable terminal|Input focus returns to its prior owner when the terminal closes
[agent_behavior]
guard_states|Drive a simple guard with explicit state transitions|Idle, patrol and alert transitions match a fixed event fixture
perception_cone|Limit an agent's perception by angle and occlusion|Behind-camera and occluded targets are excluded from the sensed set
memory_expiry|Expire an agent's remembered target after a declared interval|The target disappears from memory exactly under the specified expiry rule
agent_handoff|Assign each world task to one current agent|A handoff fixture never gives simultaneous ownership to two agents
crowd_steering|Steer a bounded crowd toward goals|Agents respect declared speed limits and collisions are measured rather than assumed absent
[world_economy]
resource_nodes|Model finite harvestable resource nodes|Harvest cannot exceed remaining stock and depletion changes node state once
crafting_recipe|Apply a simulated crafting recipe atomically|Required ingredients are consumed only if all inputs exist and exactly one output is created
trade_transaction|Exchange virtual goods with balanced ledgers|Both parties' inventory changes reconcile and a failed trade changes neither side
price_rule|Evaluate a declared fictional-market pricing rule|A synthetic supply/demand fixture reproduces the specified bounded prices
economy_loop|Detect an unintended resource-creation loop in game recipes|A planted profitable cycle is reported with its exact recipe chain
[quests]
quest_prerequisites|Gate a quest by completed prerequisites|A locked quest cannot start until all required flags are present
objective_counter|Count quest progress from deduplicated events|Repeated objective events do not inflate progress
exclusive_branch|Activate exactly one exclusive quest branch|Conflicting branch choices are rejected or resolved by an explicit rule
reward_ledger|Grant a quest reward exactly once|Repeated completion events produce one reward receipt
quest_recovery|Reset a failed quest without dangling state|Active objectives, ownership and rewards reconcile after the reset
[simulation_time]
day_phase|Advance a world day-phase clock consistently|The phase wraps at the declared period and survives save/reload
pause_rule|Pause simulation while retaining menu interaction|World ticks stop while declared interface actions remain usable
scheduled_events|Fire a world event at its declared simulation time|The event fires once despite multiple frame updates across its threshold
resource_respawn|Respawn a depleted resource after a declared delay|Exactly one respawn occurs when the condition is satisfied
time_acceleration|Scale simulation time without changing event order|A sped-up fixture reaches the same scheduled-event order as normal speed
[multiplayer_state]
authority_map|Assign ownership of shared world-state fields|Every replicated field has one declared authority and conflicting owners are rejected
state_delta|Apply a versioned state delta to a replica|The correct base version updates and a stale base yields an explicit resync request
join_snapshot|Initialize a new simulated peer from a world snapshot|The peer reproduces the authoritative fixture state before accepting live deltas
interpolation_buffer|Interpolate remote poses from timestamped samples|The buffer obeys declared delay and avoids extrapolation beyond its configured bound
partition_recovery|Reconcile a simulated world peer after disconnection|Conflicting state remains explicit and accepted updates do not duplicate gameplay effects
[playtesting]
input_replay|Replay a recorded synthetic player-input trace|The final declared world-state hash matches the reference run
checkpoint_seek|Seek a replay from a saved checkpoint|Checkpoint plus suffix produces the same state as replaying from the beginning
corrupt_save|Reject a corrupted world save while preserving the last valid one|A modified byte is detected and the valid snapshot remains retrievable
action_remapping|Test remapped player actions|New bindings trigger the intended action without duplicate dispatch
playtest_report|Summarize a bounded world-playtest session|Report task completion, stuck states, errors and missing cases with reproducible event refs
""",
"narrative": """
[world_briefs]
@narrative.world_briefs.bounded_world_brief
audience_intent|State the intended player/reader experience|The brief names audience assumptions and three observable experience goals
tone_palette|Define a consistent narrative tone palette|Five sample passages follow declared tone constraints or receive explicit revision notes
scope_budget|Bound the narrative production scope|Location, character, scene and word-count targets are explicit and reconciled
creative_references|Build an attributed creative-reference board|Each reference has source/rights status and the intended design lesson rather than copied content
[lore_rules]
world_axioms|Specify a fictional world's invariant rules|Ten scenario checks do not contradict the declared physical or magical axioms
technology_limits|Define fictional technology capabilities and limits|Each device/mechanism has explicit permitted effects and constraints
world_history|Build a chronological fictional event timeline|Dates and causal prerequisites are consistent with no unexplained ordering contradiction
geography_lore|Link fictional geography to narrative consequences|Every major region has location, access and one justified story consequence
canon_register|Track canon facts separately from proposals|A speculative lore note cannot silently overwrite an approved fictional fact
[characters]
character_goal|Define a character's goal, obstacle and stakes|Each of five characters has distinguishable motivations and a testable scene objective
character_arc|Map a character change across story beats|Every turning point follows from an observed fictional event or explicit choice
relationship_graph|Build a directional character-relationship graph|Each edge states attitude, cause and current narrative status
voice_profile|Create distinct character voice constraints|Anonymous sample lines are distinguishable under the declared vocabulary/rhythm rules
character_consistency|Check actions against established character knowledge|A character cannot use information they have not acquired unless explicitly explained
[story_structure]
beat_sheet|Outline a bounded story as causal beats|Every beat changes a state, reveals information or creates a decision
scene_contract|Specify a scene's purpose and exit condition|Each scene names viewpoint, conflict, information change and resulting next state
causal_chain|Check that major plot transitions have causes|A planted unexplained reversal is flagged rather than patched by an invented fact
tension_curve|Plan a declared tension progression|Scene-level intensity annotations match the intended rise/fall pattern and remain subjective
ending_payoff|Map ending outcomes to earlier setup|Every major payoff references an established setup or is marked unsupported
[dialogue]
dialogue_objective|Write dialogue around conflicting scene objectives|Each speaker's lines advance or resist a declared objective
subtext_revision|Revise a line to express indirect intent|The revision retains literal plausibility while its intended subtext is documented
exposition_control|Identify dialogue that exists only to explain lore|Flag lines whose information is already known to both speakers for deliberate revision
dialogue_branch|Create a small dialogue branch with clear state effects|Each choice has a defined response and no dangling continuation
dialogue_readthrough|Prepare a timed dialogue read-through script|Speaker labels, pauses and pronunciation questions are present without fabricated performance timings
[fictional_cultures]
customs_system|Invent a fictional custom with internal consequences|The custom connects to at least two fictional institutions or daily practices
institution_map|Describe fictional institutions and their incentives|Every institution names authority, resources, constraints and conflicts
ritual_calendar|Create a fictional ritual calendar|Dates and durations fit the declared calendar and seasonal assumptions
material_culture|Connect fictional artifacts to local materials and practices|Each artifact's design follows stated setting constraints rather than an unexplained generic style
culture_diversity|Differentiate individuals within an invented culture|The cast contains internal variation rather than one deterministic cultural stereotype
[fictional_languages]
phoneme_inventory|Design a small fictional sound inventory|Sample words use only declared sounds and permitted combinations
naming_grammar|Generate names from a consistent fictional naming grammar|A seed fixture obeys the grammar and duplicate names are flagged
lexicon_register|Maintain a fictional lexicon with meanings and origins|Each term has one canonical form and contradictory meanings are explicitly resolved
script_mapping|Define a fictional writing-system mapping|Every supported symbol maps consistently to its declared sound or concept
translation_consistency|Check repeated fictional phrases for consistent translation|Identical canonical phrases retain the same meaning unless a documented context rule applies
[interactive_narrative]
branch_map|Map a bounded interactive story's decision graph|Every reachable choice leads to an ending or a defined continuation
stateful_choices|Make narrative choices depend on declared story state|Unavailable choices stay unavailable and state updates occur exactly once
consequence_visibility|Show a player how a meaningful choice changes the story|Each major choice has an observable immediate or delayed consequence
branch_rejoin|Rejoin branches without losing important prior state|Shared scenes preserve the relevant differences from both incoming paths
narrative_save|Serialize interactive-story state for continuation|A saved branch position and variables reproduce the next available choices
[continuity]
timeline_consistency|Check scene chronology against the fictional timeline|All planted date/order contradictions are identified
object_continuity|Track the location and ownership of key story objects|An object cannot appear in two exclusive locations without an explicit event
knowledge_continuity|Track what each character knows in each scene|A planted premature revelation is flagged with its missing information event
rule_continuity|Check story events against the world's declared rules|A rule-breaking event requires an explicit exception rather than an unnoticed contradiction
revision_impact|Identify scenes affected by a changed canon fact|All referenced dependent scenes appear in the revision review set
[editorial_revision]
structure_edit|Revise a draft against its causal outline|Removed or added scenes have an explicit effect on the story's intended progression
line_edit|Edit prose for clarity under a declared style brief|Meaning and viewpoint remain intact while flagged ambiguity/repetition is addressed
point_of_view|Check consistency of narrative viewpoint|Unpermitted access to another character's private thoughts is flagged
reading_level|Estimate readability while preserving creative intent|Report the chosen metric and examples; do not treat the metric as literary quality
revision_packet|Package a story revision with its rationale|The packet includes old/new excerpts, affected canon refs and unresolved creative decisions
""",
"media": """
[camera]
establishing_frame|Frame all declared scene landmarks|Every required landmark lies inside the selected safe frame
matched_camera|Keep the camera identical across style comparisons|View/projection matrices, lens and framing parameters match exactly
dolly_path|Plan a camera path without scene intersections|Sampled camera volumes avoid protected geometry along the entire path
focus_pull|Animate focus distance along a declared target path|Focus distances match target depths within tolerance at sampled frames
orthographic_comparison|Render specimens at identical orthographic scale|Projection scale and specimen framing remain consistent across variants
[lighting]
@media.lighting.reference_rig
day_night_style|Create day and night styles on unchanged geometry|Geometry hash remains constant while declared light/material settings differ
exposure_sweep|Compare a bounded range of render exposure settings|Clipped diagnostic patches and shadow visibility are reported for every setting
emissive_readability|Check an emissive indicator at delivery resolution|The indicator remains distinguishable at the target preview size
environment_rotation|Rotate environmental lighting while preserving the scene|Highlight/shadow changes follow the declared lighting rotation with unchanged geometry
[rendering]
beauty_output|Render a final image to a declared delivery manifest|Resolution, color transform and file format match the manifest
depth_pass|Export a depth pass with declared units|Known fixture distances map to the expected depth values
normal_pass|Export a valid surface-normal pass|Required normals are finite and normalized under the declared coordinate convention
segmentation_pass|Render object-identity masks|Every declared object ID appears in the correct visible pixels
transparent_render|Render a scene with a valid alpha channel|Background alpha and edge compositing pass a checkerboard comparison
[animation]
keyframe_curve|Animate a property with a specified interpolation rule|The curve hits required keys and obeys declared continuity at transitions
rig_motion|Animate a simple rig without breaking its constraints|Joint limits and required attachments hold across sampled frames
loop_animation|Create an animation loop with a continuous seam|Endpoint pose and relevant derivative differences stay within the chosen tolerance
event_sync|Synchronize a motion event with a declared timeline cue|The event occurs on the required frame within the stated tolerance
animation_manifest|Record animation range, rate and source settings|Frame start/end, timebase, rig revision and seed are sufficient to reconstruct the clip
[audio_synthesis]
oscillator_tone|Synthesize a bounded test tone|The spectral peak matches the requested frequency within FFT resolution
amplitude_envelope|Apply a declared note amplitude envelope|Attack and release durations match the requested sample counts
seeded_ambience|Generate a reproducible synthetic ambient sound|Same seed/config yields the same audio-sample hash
cue_sequence|Place synthesized cues at declared timeline events|Every onset matches the requested sample or frame position
spatial_pan|Pan a synthetic source within bounded channel gains|Channel gains remain in range and the declared panning trajectory is reproducible
[audio_editing]
peak_limit|Limit audio peaks to a declared ceiling|No output sample exceeds the stated peak bound
loudness_target|Normalize a clip to a declared loudness target|Report measured integrated loudness and any peak-limited inability to reach the target
dialogue_duck|Attenuate background audio during declared dialogue intervals|Gain changes follow the interval plan and retain configured attack/release behavior
noise_region|Measure and control a declared noise-only region|Report before/after RMS and avoid claiming separation of unknown overlapping speech
ambience_loop|Create an audio ambience loop with a bounded seam|Boundary amplitude/slope discontinuity stays below the selected threshold
[music_design]
tempo_grid|Build a musical timing grid|Beat and bar positions match the declared tempo, meter and duration
chord_plan|Draft an original bounded harmonic progression|Each chord fits the declared key/exception plan and timing grid
melodic_motif|Generate an original motif under stated pitch/rhythm constraints|The motif obeys range, duration and repetition limits without copying a source melody
arrangement_layers|Arrange musical layers around dialogue space|Instrument entrances and density changes match the scene's declared audio priorities
music_stems|Export separately aligned original music stems|All stems share duration/timebase and sum to the declared reference mix within tolerance
[video_editing]
shot_assembly|Assemble shots in a declared order|Timeline order and durations match the approved shot list
exact_trim|Trim a clip to an exact frame interval|The output contains exactly the selected inclusive/exclusive frame count
crossfade|Apply a transition of declared frame length|The transition begins and ends at the requested timeline positions
speed_ramp|Apply a monotonic source-time mapping|The ramp never reverses source time unless explicitly requested
video_loop|Check a final video loop for a visible or audible seam|Endpoint image/audio differences are measured against the chosen acceptance limits
[captions]
caption_timing|Align caption intervals to a declared script|Cues are ordered, nonoverlapping where required and remain within media duration
caption_wrapping|Lay out captions within a bounded text region|No rendered text exceeds the target box at delivery resolution
glyph_fallback|Handle missing caption glyphs explicitly|Unsupported characters trigger a recorded fallback rather than silent deletion
subtitle_roundtrip|Round-trip caption text and timing through SRT or VTT|All cue text and timestamps survive the supported-format round trip
caption_coverage|Check that scripted speech has caption coverage|Every declared speech segment has a corresponding cue or an explicit missing-coverage item
[delivery_quality]
sequence_integrity|Verify an image sequence before encoding|Frame indices are contiguous and every image has the declared dimensions
av_alignment|Check audio/video duration alignment|Duration difference and start offset remain within the stated delivery tolerance
contact_sheet|Build a labeled contact sheet for exact output review|Every shot appears once with readable labels and its actual output reference
aspect_reframe|Create an alternate aspect-ratio version|Critical content remains within the declared safe area after reframing
delivery_manifest|Package final media with provenance and checksums|Every delivered file decodes and matches its recorded digest, settings and rights status
""",
"governance": """
[content_scope]
@governance.content_scope.public_synthetic_gate
scope_receipt|Record the declared content scope of a run|The receipt preserves the caller assertion and does not claim automated private-content detection
scope_transition|Require new qualification before changing a workflow's content scope|A public-only qualification cannot silently authorize protected inputs
synthetic_fixture_policy|Describe how a qualification fixture was synthesized|The fixture has a reproducible construction method and no claimed private-source provenance
data_minimization|Limit a task to the fields it actually needs|A fixture excludes unrelated fields while preserving the declared task outcome
[permissions]
operation_authority|Record the authority for an external action|Each proposed action has an applicable user authorization or remains blocked
least_scope|Choose the minimum connector scope required by a task|Unneeded write or broad-account permissions are excluded from the proposed scope
reviewable_action|Prepare the concrete result before requesting final approval|The review packet shows exact destination, content and effect before the authorized action
permission_boundary|Separate read-only inspection from mutation authority|A read-only fixture cannot invoke the mutating adapter path
revocation_state|Represent a revoked or unavailable permission honestly|A revoked capability becomes unavailable without a silent alternate credential path
[secrets]
secret_reference|Use opaque secret references instead of stored secret values|Runtime configuration contains references and no credential literals
error_redaction|Sanitize external-provider exceptions|A synthetic token-bearing error becomes a fixed safe category without secret echo
secret_output_scan|Check an intended public artifact for credential-like content|Known synthetic secret patterns are detected and the report omits their values
credential_handoff|Define a provider-supported credential handoff boundary|The plan avoids copying connector credentials into a separate process
secret_rotation_plan|Describe a credential rotation procedure without secret disclosure|The plan identifies consumers and verification steps while retaining no credential material
[network_boundaries]
egress_allowlist|Declare allowed destinations for an optional module|A fake request outside the declared set is rejected before transport
loopback_probe|Restrict a local diagnostic to explicit loopback endpoints|Nonloopback and unsupported schemes are rejected without a request
request_payload_scope|Review what data an external request would transmit|The preview identifies exact public fields and excludes private/unqualified content
download_verification|Verify a selected dependency before any later execution|Source, exact revision, expected hash and license status are recorded first
network_off_switch|Run a supported synthetic test with network access disabled|The fixture completes or reports an explicit required-network limitation
[audit]
event_receipts|Record structured operation receipts without raw conversations|Receipts include IDs, category, result refs and measured-or-unknown usage only
audit_integrity|Detect modification of an immutable audit artifact|An altered audit fixture fails its exact digest check
audit_linking|Link an action receipt to its authorization and result|Both references resolve and the action's scope matches its authority
audit_retention|Apply an explicit policy to retained diagnostic records|Required evidence is kept and unneeded sensitive detail is excluded
public_export|Create a bounded public evidence export|The export contains only declared public/synthetic artifacts and a manifest of omissions
[observability]
health_categories|Report service health using supported observed categories|Startup, core protocol, model listing and successful inference remain distinct observations
freshness_timestamp|Attach observation time to a health measurement|A stale cached probe cannot be presented as a current successful test
stage_telemetry|Record per-stage start, finish and failure timing|Completed, in-flight and timed-out attempts have distinct states and units
unknown_metrics|Preserve unavailable resource measurements as unknown|Absent tokens, money, hardware or quota values remain null with explicit reasons
diagnostic_minimum|Collect the minimum status needed to investigate one failure|The report excludes private conversations, secret values and unrelated system context
[resource_measurement]
@governance.resource_measurement.matched_baseline
process_memory|Measure peak process memory for a bounded local fixture|Report the measurement method and distinguish Python allocations from full process RSS
retained_bytes|Count all persisted files for a feature trial|Include database, manifests, indexes, originals, packs and temporary retained artifacts separately
energy_scenario|Estimate operating energy from explicit power/time assumptions|Keep assumed watts, duration and price separate from any actual energy measurement
total_cost_scenario|Compare lifecycle costs under declared assumptions|Include host, storage, network, backup, maintenance and unknown items without a fake total
[reliability]
restore_evidence|Require a successful restore test before claiming recoverability|A public fixture restores with matching hashes or recoverability remains unproven
failure_injection_plan|Choose a bounded failure scenario before a reliability test|The plan names failure point, expected invariant and stop condition
single_failure_test|Exercise one synthetic component failure at a time|The test records retained service and actual data loss rather than assumed redundancy
rollback_readiness|Check that a proposed change has a usable prior state|The prior artifact and restoration path are present and independently identified
incident_record|Write a minimal factual incident record|Separate observed timeline, plausible cause, confirmed cause and unresolved evidence
[licensing]
license_scope|Separate code, model, data, asset and service terms|Each included artifact role has its own license/status record
license_pin|Pin the exact license text for a selected revision|A recorded license URL/ref resolves to the reviewed revision rather than an unpinned homepage
attribution_bundle|Assemble required notices for selected reused files|Each included file maps to its required notice and source identity
license_uncertainty|Block adoption when required reuse terms remain unresolved|An unknown or conflicting license cannot become a verified permissive claim
original_design_scope|Scope a license only to newly authored deliverables|The license notice explicitly excludes unrelated repository code and third-party assets
[adoption_gates]
need_evidence|Require an observed task gap before adding a component|The adoption record names the failing baseline case and the intended improvement
bounded_trial|Limit a proposed capability trial by resources and scope|The plan declares inputs, stop conditions, time/storage limits and unknown costs
benefit_cost_review|Compare measured benefit with measured overhead|The decision includes matched quality results and all observed resource differences
defer_expansion|Keep an unneeded capability dormant|A capability without an unmet acceptance target remains planned rather than installed
promotion_receipt|Record exactly what a successful trial qualifies|The receipt names tested version, fixture and scope without promoting all future tasks
""",
}
