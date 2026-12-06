"""Authored model/software/research/math/CAD capability outcomes."""

DESIGNS = {
"models": """
[model_selection]
@models.model_selection.small_model_trial
task_profile|Describe the task before choosing a model|A profile names output format, language, context need, error tolerance and baseline
candidate_filter|Filter model candidates against task and access constraints|Exclude incompatible modality/license/access candidates and retain unknowns as unresolved
multilingual_fixture|Compare candidate behavior on a declared language fixture|Use matched content across languages and report errors without extrapolating to all languages
upgrade_gate|Define a measured trigger for a larger model|The gate names a baseline failure threshold and a maximum added resource budget
[artifact_provenance]
weight_manifest|Record exact model-weight identities|Every selected weight file has publisher, revision, reported size and digest provenance
local_weight_hash|Verify a downloaded model file before loading|A correct public fixture hash passes and a one-byte alteration fails before execution
tokenizer_compatibility|Check that a tokenizer matches its selected model artifact|A mismatched tokenizer revision is rejected and known special-token IDs match the declared configuration
conversion_lineage|Trace a converted model to its upstream source|The conversion manifest records source revision, converter revision and changed representation
artifact_completeness|Check all required model companion files|A missing tokenizer or required configuration blocks the readiness receipt
[quantization]
quantization_plan|Choose a bounded quantization comparison|Two selected formats share the same source model and declared evaluation fixture
quality_delta|Measure quantization output-quality changes|Report per-case quality differences alongside exact retained artifact sizes
runtime_memory_delta|Measure quantization peak-memory changes|Compare the same context and batch settings and distinguish weights from peak process memory
numerical_tolerance|Compare numeric outputs across representations|A fixed set of numerical prompts records deviations against declared tolerances
quantization_rollback|Retain a reference model for representation rollback|The tested source/reference artifact remains addressable after a quantized candidate is rejected
[inference_runtime]
runtime_probe|Probe a configured inference endpoint with a bounded request|Record model identity, deadline and actual result without equating model listing with successful inference
local_process_plan|Specify one isolated optional inference process|The plan names lifecycle, limits and interface without installing or starting the runtime
context_limit_check|Reject input beyond a declared context boundary|A boundary fixture is counted with the selected tokenizer and overflow is explicit
batch_trial|Measure a bounded inference batch-size tradeoff|Compare throughput, tail latency and peak memory on identical tasks
runtime_failure_map|Categorize inference startup and request failures|Missing binary, unavailable model, timeout and malformed response remain distinct
[context_management]
prompt_budget|Allocate context among instructions, evidence and output|The total fits the declared token boundary and unavailable tokenization remains unknown
evidence_selection|Select source chunks under a context limit|Keep the highest-priority supported chunks and list excluded evidence references
context_compaction|Evaluate a lossy context summary beside originals|All original references remain retained and omitted facts are tested explicitly
conversation_partition|Separate task state from unnecessary conversation history|A task fixture reconstructs required state without unrelated historical content
cache_accounting|Estimate and then measure context-cache growth|Report cache assumptions and actual memory observations separately across context lengths
[structured_generation]
schema_output_trial|Evaluate structured model output against a strict schema|For a fixed fixture, count valid outputs, repairs and rejected outputs separately
tool_argument_check|Validate proposed tool arguments before dispatch|Unknown fields and unauthorized operation types are rejected without tool execution
bounded_repair|Repair a malformed output within a fixed retry budget|After the allowed repair count, unresolved output remains failed rather than silently accepted
citation_generation|Require model claims to name retained source references|Every cited ID resolves and unsupported references are counted as failures
abstention_trial|Test whether the model abstains on missing evidence|A held-out unsupported set produces measured abstention/error rates without assumed calibration
[model_routing]
role_route|Map task roles to explicitly selected model endpoints|Each role has one configured route or an unavailable status with no invented fallback
cheap_first_trial|Compare a small-first route with one larger-model baseline|Use identical inputs and count quality, escalation rate, latency and unknown usage
fallback_policy|Specify a bounded fallback after model failure|The policy limits attempts and preserves the failed model's exact evidence record
route_explanation|Explain why a task selected a model|The receipt names the triggering rule, candidate set and measured evidence used
route_drift|Detect a changed model behind a stable endpoint|A reported model/revision change invalidates prior route-qualification evidence
[multimodal_adapters]
vision_fixture|Qualify image understanding on a small labeled fixture|Report per-image answers and errors with exact input/model identities
audio_fixture|Qualify speech recognition on a public audio fixture|Measure transcript errors and preserve timing/unknown-speaker limitations
image_preprocessing|Record reversible image preprocessing for inference|Dimensions, crop and color transforms are recorded and source imagery remains retained
audio_preprocessing|Record audio resampling and segmentation for inference|Sample rate, segment offsets and gain changes reproduce the processed fixture
modality_fallback|Return an explicit unsupported-modality outcome|A text-only route never pretends to inspect an image or hear audio
[adaptation]
adaptation_need|Test whether prompting or retrieval solves the task before training|Compare the same fixture across the existing baseline and two lighter interventions
training_data_manifest|Describe a public-only adaptation dataset|Every record has source/license scope and train/evaluation split identity
adapter_trial_plan|Plan one bounded parameter-efficient adaptation experiment|The plan fixes model, data, stopping criteria and resource caps without starting training
forgetting_check|Evaluate retained abilities after a candidate adaptation|Use a frozen regression fixture and report every degraded case
adapter_reversion|Restore the original model route after a failed adaptation|The baseline model/config references remain intact and routing can return deterministically
[compute_fit]
weight_memory_floor|Compute a declared weight-storage/memory floor|Separate file bytes from runtime RAM and label missing tensor/runtime details unknown
context_compute_sweep|Measure context-length effects on one selected runtime|Keep task/model fixed and report latency, memory and truncation across three lengths
hardware_fit_unknown|Represent model hardware compatibility without owned-device assumptions|Unavailable RAM/GPU/ISA facts remain unknown and cannot yield an available-now claim
offload_trial|Compare two declared CPU/GPU offload configurations|Use identical prompts and record measured memory, time and failures before selecting one
compute_purchase_gate|Specify evidence required before considering compute hardware|A gate requires a failed bounded baseline and a quantified workload, not a model-size guess
""",
"software": """
[repository_inspection]
repository_map|Map source modules and their ownership boundaries|Every selected module has entry points, dependencies and applicable local instructions
change_surface|Identify the minimal source surface for a requested change|The plan names affected contracts and excludes unrelated modules with reasons
dependency_inventory|Inventory direct and transitive software dependencies|Distinguish declared dependencies from actually installed versions and unknown transitives
existing_capability|Locate an existing implementation before adding another|A search report names reused code or documents the concrete missing behavior
source_provenance|Pin the source revision used for a software review|Every review finding references a specific revision or explicitly uncommitted local content
[api_contracts]
function_contract|Specify function inputs, outputs and failure modes|Boundary fixtures cover valid, missing, wrong-type and out-of-range inputs
serialization_contract|Define a stable software serialization format|Round-trip fixtures preserve supported values and unknown schema versions reject
error_surface|Design fixed error categories without secret payloads|Injected exceptions map to safe categories without including source exception bodies
compatibility_test|Check a public API change against prior callers|Supported old requests retain behavior and breaking cases are explicitly identified
resource_contract|Document algorithm input-size and resource bounds|A boundary fixture enforces the declared maximum instead of silently expanding work
[implementation]
small_patch|Implement one narrowly scoped behavior change|The patch changes only required modules and passes its named acceptance fixture
stdlib_solution|Build a small solution using the existing standard library|No new package is added and the required behavior is demonstrated by a bounded fixture
pure_core|Separate deterministic logic from external effects|The core runs on injected inputs with zero network/filesystem side effects
adapter_injection|Inject a replaceable provider adapter|A fake adapter exercises success and failure without credentials or live services
bounded_parser|Implement a parser with explicit size and nesting limits|Oversized or over-nested fixtures fail without unbounded recursion or allocation
[refactoring]
extract_boundary|Extract a module boundary without changing behavior|A frozen behavior fixture remains identical before and after extraction
remove_duplicate_logic|Consolidate genuinely duplicated logic|Two callers share one tested implementation while their public outputs remain unchanged
rename_contract|Rename an interface with an explicit migration path|Old and new names follow the documented compatibility window
state_isolation|Move runtime state out of source directories|A fixture writes all state under its configured runtime root
dependency_reduction|Remove an unnecessary runtime dependency|The behavior fixture passes and the dependency is absent from the resulting manifest
[unit_verification]
@software.unit_verification.typed_evidence
boundary_fixture|Verify numeric and size boundaries explicitly|Exact-limit fixtures pass and adjacent invalid values fail
property_fixture|Check a declared invariant over generated synthetic cases|Seeded cases reproduce and every counterexample is retained
metamorphic_fixture|Verify a transformation relationship without an oracle|Input permutation or scale transformation produces the declared output relationship
golden_fixture|Compare deterministic output with a pinned reference|A changed output produces an inspectable diff rather than silently updating the baseline
[integration_tests]
restart_test|Test an integration across process-style reconstruction|Persistent state restores expected behavior after recreating all controllers
fault_injection|Inject one failure at a publication boundary|The resulting state is valid, recoverable or explicitly failed with no invented completion
adapter_contract_test|Run the same contract against fake and selected adapters|All required adapter behaviors agree or the difference is surfaced
end_to_end_slice|Verify the smallest useful end-to-end workflow|A bounded synthetic input produces a validated, retrievable final artifact
side_effect_test|Assert that a rejected operation has no external effect|The fake transport/process adapter records zero calls for rejected inputs
[debugging]
minimal_reproducer|Reduce a failure to a deterministic reproducer|The minimal fixture fails before the fix and passes after it
trace_causality|Trace a failure through observed events|Each causal link is supported by a recorded state transition rather than an inferred log story
resource_leak_check|Check a repeated operation for bounded resource growth|A fixed repetition run reports handles/memory growth within a declared test limit
race_reproducer|Reproduce a known concurrency race with controlled interleaving|The interleaving reliably shows the fault and the corrected implementation rejects it
regression_scope|Choose tests tied to the concrete remaining risk|Every selected test names a failure mode and unrelated broad reruns are not required
[static_checks]
syntax_check|Check syntax of modified source files|Every changed source compiles/parses under the declared interpreter/tool version
type_boundary_check|Check type contracts at module boundaries|The selected checker or explicit runtime validation finds planted mismatches
secret_literal_scan|Scan intended public changes for credential-shaped literals|A synthetic secret fixture is flagged and the report does not reproduce the secret
path_safety_review|Review file paths for traversal and overwrite hazards|Absolute, traversal and collision fixtures cannot escape the declared target root
dependency_license_scan|List unresolved software license obligations|Every included dependency has a source/license record or an explicit blocker
[reproducible_builds]
build_manifest|Record the exact inputs of a build|Source revision, toolchain, dependency lock and configuration are captured
clean_build|Build from a clean declared environment|The output is produced without undocumented local artifacts
build_digest_compare|Compare two deterministic build outputs|Report identical hashes or explain the exact nondeterministic fields
package_contents|Verify the contents of a release archive|Every required runtime file is present and unneeded credentials/state files are absent
rollback_artifact|Retain the prior known artifact before a proposed release|The prior version remains hash-addressable with an explicit restoration procedure
[quality_evaluation]
task_benchmark|Build a small labeled task benchmark|Each fixture has a known target, source and scoring rule
blind_comparison|Compare two outputs with concealed variant labels|Scoring records hide variant identity until judgments are complete
judge_calibration|Compare an automated judge against known examples|Report agreement and failure cases without treating judge confidence as accuracy
error_taxonomy|Classify observed task failures by actionable cause|Every failure belongs to a documented category or an explicit uncategorized bucket
regression_dashboard|Summarize quality changes with denominators|Show counts, total cases, missing cases and per-case changes rather than a lone percentage
""",
"research": """
[questions]
research_question|Turn a broad topic into a bounded research question|The question names scope, decision use and what evidence could answer it
falsifiable_claim|Rewrite a proposed mechanism as a falsifiable claim|The claim names an observable and at least one possible disconfirming result
scope_exclusions|State what a research brief does not establish|Excluded populations, settings and mechanisms are explicit and tied to missing evidence
alternative_hypotheses|List competing explanations for an observation|At least two alternatives differ in a testable prediction
decision_relevance|Connect a research question to a practical decision|The brief states how each possible answer changes the next action
[search_plans]
search_terms|Build a query plan with synonyms and exclusions|The plan covers each concept and records terms likely to create irrelevant hits
primary_source_plan|Prioritize direct papers, standards and official records|Each required claim category names an appropriate primary-source type
search_log|Keep a reproducible search-strategy record|Record queries, sources, dates and unresolved coverage gaps
negative_search|Record unsuccessful searches without inventing absence|A no-result search is labeled a coverage observation, not proof the evidence does not exist
update_window|Choose an evidence freshness window explicitly|Time-sensitive and stable claims receive different documented recheck requirements
[source_triage]
publisher_identity|Identify the responsible publisher and document type|Each source distinguishes author, host, publisher and secondary commentary
primary_secondary|Separate original evidence from summaries|A review article and its underlying experiment are labeled distinctly
source_conflict|Compare sources that disagree on the same proposition|Differences in date, population, method and measurement are recorded before synthesis
retraction_check_plan|Check correction and retraction status where relevant|A selected paper has an observed status source or an explicit unchecked status
source_relevance|Score source relevance against the bounded question|Every retained source maps to a required claim rather than topic similarity alone
[evidence_capture]
@research.evidence_capture.source_manifest
method_snapshot|Capture the method details needed to interpret a result|The record includes population/model, intervention, comparator, outcome and limitations where applicable
quote_capture|Retain a short exact quote with location and context|The quote matches the source span and is separated from the analyst's paraphrase
data_table_capture|Capture a reported result table with units|All extracted values retain headings, units, denominators and uncertainty labels
source_version|Distinguish preprint, revised and published source versions|Each cited result names the exact version and differences are not silently merged
[claim_ledgers]
@research.claim_ledgers.claim_support
claim_type|Classify statement status as observation, inference or proposal|Ten mixed statements are separated and unsupported factual assertions are flagged
evidence_strength|Describe evidence limitations without a false universal score|Each claim records directness, sample/method limitations and remaining uncertainty
counterevidence|Retain evidence opposing the preferred explanation|A conflicting source appears in the ledger with its actual scope
claim_dependencies|Map conclusions to their underlying assumptions|Removing one assumption identifies exactly the dependent conclusions
[method_audits]
control_audit|Check whether the comparison isolates the proposed effect|Identify uncontrolled differences between the stated experimental arms
measurement_audit|Check how the outcome was measured|The audit names instrument, proxy, calibration and missing validity evidence
sample_audit|Inspect sample selection and exclusion rules|Document selection method, exclusions and the population to which results can apply
confounder_audit|Identify plausible confounders in the causal interpretation|Each confounder names a pathway and a possible control or measurement
reproducibility_audit|Check whether another investigator could repeat the method|Missing parameters, code, data or environmental details are enumerated
[comparative_reviews]
evidence_matrix|Compare studies using a common extraction table|Rows retain method and population differences rather than flattening them into one score
mechanism_comparison|Contrast competing mechanisms by predicted observations|Each mechanism has a differentiating observation or is labeled currently indistinguishable
baseline_comparison|Compare a new method with a clearly specified baseline|The comparison uses matching tasks and reports any unmatched conditions
external_validity|Describe where a result may not transfer|Every proposed transfer names changed assumptions and evidence still required
review_conclusion|Write a bounded conclusion proportional to evidence|The conclusion separates established observations, plausible interpretations and open questions
[citations]
citation_resolution|Resolve each cited reference to its actual source|All citations identify a retrievable document or an explicit unresolved reference
claim_citation_fit|Check that a citation supports its nearby claim|A planted irrelevant citation is rejected despite sharing keywords
reference_metadata|Normalize bibliographic metadata without guessing|Missing author/date/DOI fields remain unknown rather than fabricated
quote_paraphrase_boundary|Distinguish verbatim quotation from paraphrase|Every direct quote is marked and paraphrases preserve meaning without invented detail
source_bibliography|Produce a compact source list with role annotations|Each source names which claim or method it supports
[uncertainty]
unknowns_table|List unresolved research questions and what would resolve them|Each unknown has a proposed measurement or source search
confidence_language|Calibrate wording to available evidence|Tentative mechanisms are not written as established facts in the final brief
sensitivity_assumptions|Test whether a conclusion depends on one assumption|Report the conclusion under at least two defensible assumption choices
absence_vs_negative|Separate missing evidence from observed negative results|A failed search and a controlled null result receive distinct labels
scope_receipt|Attach an evidence-scope receipt to a research result|The receipt names tested scope, untested transfers and prohibited overclaims
[research_updates]
new_source_diff|Compare newly captured evidence with an existing brief|Identify claims affected by the new source and leave unrelated claims unchanged
claim_expiry|Flag claims that need rechecking after a declared interval|Time-sensitive claims expire according to policy without deleting historical evidence
contradiction_alert|Flag new evidence contradicting a retained conclusion|The alert links both versions and states the exact conflicting proposition
research_backlog|Rank unresolved questions by decision value and tractability|Every priority score exposes editorial inputs and unknown expected benefit
living_review_snapshot|Freeze a version of a changing evidence review|Old citations and conclusions remain reproducible after subsequent updates
""",
"math": """
[arithmetic_units]
exact_arithmetic|Evaluate exact integer and rational calculations|Known fixtures produce exact fractions without unintended floating-point rounding
decimal_money|Calculate decimal-valued totals with explicit rounding|A cent-level fixture reconciles exactly under the declared rounding policy
dimensional_analysis|Check dimensions in an engineering formula|Reject addition of unlike dimensions and verify a declared derived unit
unit_conversion|Convert values using explicit unit definitions|Round-trip compatible conversions meet tolerance and ambiguous units require clarification
interval_arithmetic|Propagate bounded values through basic arithmetic|Results contain every tested endpoint combination and division across zero is flagged
[algebra]
linear_equations|Solve a small linear equation system|Solutions satisfy the original equations within the declared residual tolerance
polynomial_roots|Find roots of a bounded polynomial|Substitution residuals pass tolerance and repeated/complex roots are labeled
symbolic_simplification|Simplify an expression while retaining domain restrictions|Equivalent fixtures agree and cancelled denominators retain excluded values
constraint_feasibility|Check whether algebraic constraints are jointly satisfiable|Known feasible and contradictory fixtures are distinguished with a witness or reason
parameter_rearrangement|Rearrange a formula for a requested parameter|Substitution into the original relation verifies the rearranged result and domain
[calculus]
derivative_check|Compute and verify a derivative|Symbolic or analytic derivatives agree with finite-difference checks away from singularities
definite_integral|Evaluate a bounded definite integral|Compare with an analytic reference and report numerical error estimates
root_finding|Solve a scalar equation within a declared bracket|The solver retains the bracket and reports nonconvergence rather than fabricating a root
series_approximation|Compare a truncated series with its reference function|Report approximation error across a declared interval and truncation order
gradient_check|Verify a multivariable objective gradient|Analytic gradients match centered finite differences within scale-aware tolerance
[linear_algebra]
matrix_factorization|Factor a matrix and report conditioning|Reconstruction residual passes and near-singularity is explicitly identified
least_squares|Fit an overdetermined linear model|Report coefficient, residual and rank information with a known synthetic solution
eigen_analysis|Analyze eigenvalues of a small system matrix|Each eigenpair satisfies its residual test and complex components are preserved
projection_basis|Project data onto a declared orthonormal basis|Projection residual and basis orthogonality meet the chosen tolerance
sparse_matrix|Represent and multiply a bounded sparse system|Results agree with a dense reference while stored nonzero count is reported
[optimization]
bounded_minimum|Minimize a scalar function on a bounded interval|The returned point respects bounds and improves or matches known fixture candidates
linear_program|Solve a small linear resource-allocation problem|The solution satisfies all constraints and matches a hand-checkable objective
constrained_nonlinear|Optimize a nonlinear model with explicit constraints|Report feasibility residuals and solver status rather than only the objective value
multiobjective_front|Construct a sampled multiobjective tradeoff frontier|Every retained point is nondominated within the sampled candidate set
optimization_sensitivity|Test solution changes under input perturbations|Report parameter ranges where the chosen solution or active constraints change
[probability]
distribution_summary|Summarize a declared probability distribution|Probabilities normalize and mean/variance match an analytic fixture
bayes_update|Update a discrete prior with explicit likelihoods|Posterior values sum to one and match a hand-calculated example
random_sampling|Generate reproducible samples from a stated distribution|Same seed reproduces samples and basic diagnostics are reported without proving the model true
monte_carlo_error|Estimate Monte Carlo sampling uncertainty|Increasing sample counts report estimated error alongside actual draws and seeds
rare_event_bound|Calculate a justified bound for a rare-event probability|State every assumption and compare the bound with an exact small fixture
[inference]
confidence_interval|Calculate a confidence interval under explicit assumptions|A known synthetic fixture matches the stated method and interpretation
hypothesis_test|Run a predeclared statistical test|Report statistic, sample size, assumptions and p-value without treating significance as effect size
effect_size|Report practical effect size with uncertainty|A paired fixture includes absolute change, standardized measure and uncertainty scope
bootstrap_interval|Estimate an interval by seeded bootstrap resampling|Retain resampling count/seed and compare with a known reference fixture
multiple_comparisons|Adjust a family of tests using a declared procedure|The adjusted results match a hand-checkable p-value fixture
[time_series]
trend_decomposition|Separate trend and seasonal assumptions in a time series|A synthetic trend/seasonality fixture produces reported residuals and edge limitations
autocorrelation|Measure serial dependence at bounded lags|Known white-noise and autocorrelated fixtures are compared with explicit finite-sample uncertainty
forecast_baseline|Build a naive forecast baseline before a complex model|Hold-out errors are computed without training on future observations
change_point|Detect a declared type of time-series change|A planted shift is localized within a stated tolerance and false alarms are counted
rolling_evaluation|Evaluate forecasts with chronological splits|Every training window precedes its evaluation window with no future leakage
[causal_design]
random_assignment|Generate a reproducible treatment assignment|Assignment counts meet the design and seed reproduction is exact
confounding_diagram|Represent a proposed causal structure explicitly|Observed, assumed and unmeasured variables are separately labeled
paired_design|Construct a matched or paired comparison fixture|Each pair uses declared matching criteria and unmatched cases are retained as excluded
sample_size_plan|Plan sample size from explicit effect and variability assumptions|The plan shows sensitivity to assumptions and does not claim unknown variance is measured
causal_limits|Check whether a proposed causal claim exceeds the design|An observational association is not promoted to causal proof without stated identification assumptions
[sensitivity]
@math.sensitivity.propagate_uncertainty
one_at_a_time|Measure output sensitivity to one input at a time|Use the same baseline and report signed change per declared perturbation
global_sensitivity|Compare joint input perturbations in a bounded sweep|Record the sampled parameter domain and distinguish interaction from marginal effects
break_even|Solve for a decision break-even threshold|Substitution above and below the threshold reverses the declared preference as expected
robust_decision|Identify options that remain acceptable across scenarios|Every selected option passes all declared scenario constraints or is marked conditional
""",
"cad": """
[parametric_parts]
dimensioned_sketch|Create a fully constrained 2D part sketch|All intended degrees of freedom are constrained without contradictory dimensions
extruded_part|Generate a dimensioned extrusion from a profile|Bounding dimensions and volume match a simple analytic fixture
revolved_part|Generate a rotational part from an axial profile|The model closes at the seam and matches specified axial/radial dimensions
pattern_features|Create a parameterized feature pattern|Count, pitch and orientation match the declared pattern after parameter changes
part_variants|Generate a bounded family of part variants|All requested parameter sets regenerate or produce explicit constraint failures
[assemblies]
assembly_datums|Define component datums and assembly transforms|A three-part assembly reproduces intended relative positions and orientations
assembly_constraints|Constrain a simple mechanical assembly|The intended degrees of freedom remain and accidental free motion is reported
interference_check|Detect solid interference between assembled parts|A planted collision is found while a declared clearance remains nonintersecting
exploded_view|Generate an assembly exploded-view recipe|Each part remains identifiable and the view preserves its assembly relation
assembly_bom|Extract a bill of materials from an assembly|Part identities, quantities and revision references reconcile with the assembly tree
[fit_tolerance]
clearance_stack|Calculate a dimensional clearance stack|Worst-case synthetic limits reproduce the expected minimum and maximum clearance
hole_shaft_fit|Compare declared hole and shaft tolerances|The resulting clearance/interference interval is reported without manufacturing certification
tolerance_chain|Propagate tolerances through a dimensional chain|Every contributor is included with a stated worst-case or statistical assumption
thermal_fit|Estimate dimensional fit change with temperature|Use explicit expansion coefficients and temperature range with unknown material values retained
inspection_dimensions|Select dimensions needed to inspect a part|Each critical requirement maps to a measurable dimension and stated datum
[mechanisms]
linkage_motion|Simulate a simple planar linkage geometry|Joint lengths remain invariant through the allowed motion and singular poses are flagged
gear_ratio|Calculate a declared gear-train ratio|Speed and direction match a hand-checked gear-count fixture
cam_profile|Generate a bounded cam motion profile|Displacement and declared velocity/acceleration continuity meet specified boundary conditions
belt_path|Estimate a two-pulley belt path|The geometry obeys declared center distance and identifies infeasible overlapping pulleys
motion_envelope|Compute a moving part's swept-space envelope|All sampled poses lie inside the envelope and protected volumes are checked
[enclosures]
@cad.enclosures.parametric_enclosure
connector_cutouts|Place connector openings from a port layout|Opening centers and dimensions match the interface contract with declared clearance
board_mounts|Place PCB mounting features in an enclosure|Mount centers match the board pattern and no boss intersects reserved component space
service_access|Check access for a declared assembly/service path|A simple tool/part envelope fits the proposed access route or identifies the blocking surface
vent_area|Calculate declared enclosure vent open area|Open area and obstruction assumptions reconcile without claiming thermal adequacy
[technical_drawings]
orthographic_views|Produce dimension-consistent orthographic views|Projected features align across views and the drawing scale is explicit
section_view|Create a section view through a declared datum|The cut plane and exposed internal geometry match the source solid
dimension_annotations|Annotate manufacturing-relevant dimensions|No required dimension is missing or duplicated with a conflicting value
revision_block|Attach drawing revision and source references|The drawing names the exact model revision, unit system and unresolved specifications
drawing_export|Export a reviewable vector drawing|Text, dimensions and line types remain legible at the declared page size
[additive_planning]
print_orientation|Compare part orientations for a proposed print|Report support/height/critical-surface tradeoffs as estimates, not measured print success
minimum_feature|Check a part against declared printer feature limits|Features below the selected process limit are flagged with locations
support_regions|Identify overhang regions under a declared rule|The same angle threshold classifies known fixture surfaces consistently
layer_budget|Estimate layer count and material volume|Declared layer height and solid/infill assumptions produce transparent estimated totals
mesh_print_check|Check an exported print mesh for basic validity|Detect nonmanifold edges, holes and inverted components in synthetic fixtures
[subtractive_planning]
tool_access|Check simplified cutter access to a pocket|A declared tool envelope reaches the intended region without intersecting protected geometry
stock_allowance|Compute stock bounds and machining allowance|The stock encloses the part plus the declared allowance on each relevant face
setup_plan|Describe a bounded machining setup sequence|Each operation states datum, clamp region and required access without issuing machine commands
corner_radius|Check internal radii against a declared tool radius|Infeasible sharp internal corners are flagged for redesign or a different process
cut_volume|Estimate material removed from stock|Stock minus retained part volume reconciles under the stated geometric assumptions
[materials_selection]
property_table|Build a material-property table with provenance|Every property includes units, condition/source and unknown values where unavailable
material_screen|Screen materials against explicit non-safety constraints|Candidates violating any declared requirement are excluded with the failing property
mass_estimate|Estimate part mass from geometry and density|A simple solid matches the analytic volume-times-density result
thermal_expansion|Compare dimensional expansion of candidate materials|The report states temperature range and coefficient assumptions and retains uncertainty
material_cost_scenario|Compare material cost under explicit price assumptions|Separate material mass, waste factor and assumed unit cost without presenting live quotes
[bom_manufacturability]
standard_parts|Identify opportunities to use standard part interfaces|The proposal names the exact interface requirement and retains uncertain standard compliance
fastener_count|Count fasteners from the assembly plan|Quantity, size and placement reconcile with all declared joints
assembly_sequence|Order assembly operations by access prerequisites|No fixture step traps a part required by a later operation
manufacturing_questions|List unresolved fabrication decisions before release|Each question names the affected feature and required supplier/process evidence
prototype_packet|Package a mechanical prototype review packet|Include model, drawings, BOM, assumptions and untested requirements without claiming fabrication approval
""",
}
