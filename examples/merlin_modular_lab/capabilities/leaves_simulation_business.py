"""Authored electronics/control/simulation/business/product capability leaves."""

DESIGNS = {
"electronics": """
[circuit_basics]
ohms_law|Calculate passive low-voltage resistor-network quantities|Known series/parallel fixtures satisfy voltage, current and power identities
nodal_analysis|Solve a small linear circuit by node voltages|Computed node currents satisfy Kirchhoff balance within tolerance
component_tolerance|Sweep declared passive-component tolerances|The report retains nominal and worst sampled output values with assumptions
power_dissipation|Estimate resistor and load dissipation|Every component's calculated power is compared with an explicitly assumed rating
open_short_faults|Simulate an open or short in a passive test circuit|The model reports changed currents and invalid singular cases without issuing hardware instructions
[analog_models]
@electronics.analog_models.rc_step
rl_transient|Simulate a low-voltage RL transient|The numerical current agrees with the declared analytic time constant
filter_response|Calculate a simple filter frequency response|Cutoff and gain at reference frequencies match a hand-checkable fixture
opamp_ideal|Compare an ideal op-amp model with declared saturation|The ideal result and clipped result are separated with model limitations
noise_estimate|Estimate a declared analog noise contribution|Units and bandwidth assumptions are explicit and unmodeled sources remain unknown
[digital_logic]
truth_table|Generate a combinational circuit truth table|Every input combination maps to the specified Boolean output
logic_minimize|Simplify a Boolean function without changing its table|The minimized expression matches all original truth-table rows
state_machine|Specify a finite-state digital controller|Every state/input pair has a defined next state or an explicit illegal condition
timing_budget|Calculate a declared digital timing margin|Propagation, setup and clock assumptions reconcile and negative slack is flagged
debounce_model|Simulate switch debouncing from a synthetic trace|A bouncing fixture produces one logical press under the declared timing policy
[power_budgets]
rail_budget|Sum steady current demands by supply rail|Each rail has declared voltage and current totals with unknown loads preserved
startup_peak|Estimate a staged startup current envelope|Concurrent startup peaks are not confused with steady-state demand
battery_scenario|Model battery runtime from declared usable energy and load|Separate nominal energy, usable fraction and unknown conversion losses
regulator_loss|Estimate regulator input/output power and loss|The synthetic power balance closes under stated efficiency assumptions
shared_supply|Flag a shared-supply overload in a module concept|A deliberately overloaded scenario fails the stated reserve/current requirement
[schematics]
symbol_connectivity|Check schematic connectivity against a net list|Every required pin is connected and intentionally unconnected pins are marked
reference_designators|Assign unique schematic reference designators|No duplicate references exist and all BOM items resolve to a symbol
power_flags|Check declared power-source and power-input nets|Conflicting drivers and undriven required rails are identified in fixtures
schematic_netlist|Export a deterministic schematic net list|Reopening preserves component values and net memberships
schematic_annotation|Annotate assumptions and test points on a schematic|Each critical signal/power node has an identified measurement reference
[pcb_constraints]
board_outline|Validate a closed board outline with declared dimensions|The outline is non-self-intersecting and matches the mechanical interface
clearance_rules|Check a toy layout against selected clearance rules|Planted spacing violations are found; rule values remain explicitly user-selected
placement_keepouts|Enforce connector and mounting keep-out areas|No component courtyard intersects declared protected regions
net_completion|Check whether every required PCB net is routed|Unrouted connections are enumerated and intentional exclusions are distinct
fabrication_manifest|Package a PCB review manifest without release approval|List layer stack, outputs, unresolved checks and exact schematic/layout revision
[embedded_firmware]
pin_contract|Map firmware functions to declared device pins|Duplicate incompatible pin assignments and missing capabilities are rejected
task_tick|Simulate a bounded firmware task schedule|Each task executes at its declared tick interval without exceeding modeled budget
nonblocking_io|Model a nonblocking peripheral transaction state machine|A stalled fake peripheral does not block unrelated scheduled tasks
watchdog_model|Simulate watchdog expiration and recovery states|Missed service triggers the declared reset state and retains a diagnostic category
firmware_config|Validate a versioned embedded configuration|Invalid ranges, mismatched board profile and unknown schema versions fail explicitly
[sensor_interfaces]
adc_scaling|Convert declared ADC counts into a physical estimate|Endpoints and midpoint match the declared reference/range and calibration assumptions
i2c_transaction|Model an I2C register transaction with a fake device|Address, register and length errors are detected without hardware access
spi_transaction|Model an SPI transfer contract|Mode, word width and chip-select timing assumptions are explicit in the fixture
sensor_calibration|Fit a calibration curve from synthetic standards|The fitted mapping reports residuals and extrapolation boundaries
sensor_dropout|Handle missing sensor samples explicitly|Dropped samples remain marked missing and do not silently become zero
[test_instrumentation]
virtual_scope|Render a time-domain trace with declared sample units|Axes, sampling interval and event markers match the stored fixture
frequency_analysis|Compute a spectrum of a synthetic test signal|Known tones appear at expected frequency bins within resolution limits
stimulus_plan|Specify a bounded electronic simulation stimulus|Voltage/current/time limits and expected response observables are declared
measurement_uncertainty|Combine declared instrument and calibration uncertainty|The report separates resolution, systematic assumptions and unknown terms
test_log|Record a circuit simulation test receipt|Netlist, model versions, stimulus, outputs and pass/fail criteria are retained
[component_provenance]
part_identity|Record an exact component identity and source|Manufacturer, part number and datasheet revision are distinct from reseller descriptions
datasheet_limits|Extract a component's declared operating limits|Every extracted value retains unit, condition and source page
spice_model_scope|Record the scope and license of a circuit model|Unmodeled effects and unresolved reuse terms are explicit before simulation
substitute_check|Compare a proposed component substitute against required pins and limits|A pin-incompatible or insufficient-rated candidate is rejected in the fixture
component_unknowns|List component facts still requiring verification|Every missing package, temperature or behavior fact names the affected design decision
""",
"controls": """
[plant_models]
transfer_function|Represent a small linear plant explicitly|Poles, zeros and coefficients match the supplied equation with units documented
state_space|Construct a state-space plant model|State/output dimensions and matrix products are consistent in a known fixture
plant_identification|Fit a simple plant to synthetic input/output data|Retain training/validation separation and report parameter error against the known generator
nonlinear_plant|Simulate a bounded nonlinear plant|Declared state limits and singularities are handled without hiding invalid trajectories
model_mismatch|Test a controller under a changed plant parameter|Report tracking and stability observations across the declared mismatch range
[feedback]
@controls.feedback.pid_step
proportional_control|Compare proportional feedback gains on one plant|Report steady-state error and overshoot for the same reference and disturbance
integrator_windup|Simulate integral windup and anti-windup behavior|The comparison includes actuator saturation and recovery time under identical input
derivative_filter|Compare derivative noise with and without filtering|Use the same seeded sensor noise and report control-signal variation
loop_stability|Check declared linear-loop stability indicators|Report pole locations or margins with the assumptions of the chosen linear model
[discrete_control]
sampled_controller|Convert a declared controller to a sampled implementation|The discrete recurrence matches its documented approximation and sample interval
sampling_sweep|Compare controller behavior across sampling intervals|Keep plant/input fixed and report accuracy and computational tick requirements
delay_effect|Simulate a bounded feedback delay|Delay changes are isolated and unstable or invalid runs are explicitly identified
quantized_actuation|Model finite actuator resolution|The control output is restricted to declared levels and resulting tracking error is reported
rate_limit|Enforce a simulated actuator slew-rate limit|Every output step obeys the declared rate bound
[state_estimation]
moving_average|Evaluate a moving-average state estimate|Known fixtures show the expected smoothing and phase delay
kalman_fixture|Run a Kalman filter on a declared linear synthetic system|Report estimation error against hidden ground truth and preserve noise assumptions
observer_model|Construct a state observer for an observable fixture|Estimated state converges under the declared model and unobservable cases are flagged
outlier_rejection|Reject sensor outliers using an explicit rule|Planted outliers are detected and normal-value rejection is counted
missing_measurement|Propagate an estimate through missing observations|Uncertainty grows or follows the declared model rather than pretending a measurement occurred
[kinematics]
forward_kinematics|Compute a small robot chain's forward kinematics|Known joint configurations reproduce expected end-effector transforms
inverse_kinematics|Solve a bounded inverse-kinematics target|Solutions respect joint limits and unreachable targets return an explicit failure
jacobian|Compute a manipulator Jacobian|Analytic results agree with finite-difference motion in a known fixture
coordinate_frames|Transform points across declared coordinate frames|Round-trip transforms preserve positions within tolerance and frame IDs are checked
workspace_map|Sample a manipulator's reachable workspace|Every plotted point derives from an in-limit joint configuration
[trajectory_generation]
trapezoidal_profile|Generate a bounded velocity motion profile|Position is continuous and velocity/acceleration remain within declared limits
jerk_limited_profile|Generate a smooth motion profile with jerk limits|Numerically checked derivatives obey the configured bounds
waypoint_spline|Interpolate waypoints with declared continuity|The path visits required points and reports deviations or constraint violations
time_parameterization|Assign timing to a geometric path|Every segment respects the declared speed and acceleration constraints
trajectory_replay|Reproduce a saved motion trajectory in simulation|The same timestamps and commands yield the expected reference-state sequence
[motion_planning]
grid_path|Find a path through a simulated occupancy grid|A path avoids blocked cells and explicitly reports unreachable goals
configuration_collision|Check sampled robot configurations for modeled collisions|Known colliding and clear poses are correctly distinguished in the fixture
sampling_planner|Compare a seeded sampling planner with a baseline|Report success, path length and planning time on the same maps
path_smoothing|Smooth a collision-free path without crossing obstacles|The shortened path retains clearance under the declared collision model
dynamic_replan|Replan after a modeled obstacle change|The new path avoids updated obstacles and reports planning failure honestly
[sensor_fusion]
time_alignment|Align synthetic sensor streams by declared timing|Known offsets are corrected and out-of-window samples remain unmatched
frame_alignment|Fuse measurements only after frame conversion|A rotated-sensor fixture yields the correct common-frame estimate
weighted_fusion|Combine estimates with explicitly declared weights|Weights and assumptions reproduce a hand-calculated fused result
fusion_consistency|Compare fused residuals against declared uncertainty|Overconfident inconsistent fixtures are flagged rather than hidden by averaging
sensor_ablation|Measure the contribution of one sensor in simulation|Compare identical trajectories with and without that sensor and report error changes
[behavior_coordination]
behavior_tree|Execute a small simulated behavior tree|Success, failure and running states follow the defined node semantics
task_allocation|Assign simulated tasks to agents under constraints|Each task has at most one owner and incompatible assignments are rejected
formation_control|Maintain a declared relative formation in simulation|Report spacing error and collisions under a bounded trajectory
coordination_messages|Simulate delayed coordination messages|Agents handle stale commands according to a declared policy without double assignment
fallback_behavior|Specify a safe simulated fallback on loss of input|The model transitions to the defined bounded state without issuing real actuator commands
[safety_simulation]
joint_limit_monitor|Monitor simulated joint position and velocity limits|Every planted violation is flagged at the correct sample
workspace_boundary|Detect modeled motion outside a declared workspace|An out-of-bounds trajectory is rejected before simulated execution
stop_distance|Estimate stopping distance under explicit assumptions|The result separates latency, deceleration and model uncertainty
fault_response|Inject a sensor or actuator fault into a simulated controller|The report identifies the fault response and unmodeled physical consequences
sim_to_real_gate|List evidence missing before any physical robot deployment|The checklist names calibration, hardware tests and authority gaps without granting actuation
""",
"simulation": """
[mechanics]
free_fall|Simulate ideal free fall with explicit units|Position and velocity agree with the analytic solution over the declared interval
pendulum|Compare small-angle and nonlinear pendulum models|Report divergence as initial angle changes without conflating the approximations
spring_mass|Simulate a damped spring-mass system|Energy behavior and analytic reference cases pass declared tolerances
particle_collision|Model a one-dimensional elastic collision|Momentum and kinetic energy residuals stay within tolerance
rigid_rotation|Simulate a simple rigid-body angular response|Torque/inertia assumptions and angular-momentum balance are explicit
[structures]
bar_extension|Calculate axial extension of a uniform bar model|The result matches the stated linear-elastic analytic formula and units
beam_deflection|Compare a simple beam model with an analytic reference|Boundary conditions and model limitations are retained with the error report
truss_model|Solve a small planar truss under declared loads|Joint force balance and support reactions reconcile in a known fixture
mesh_refinement|Compare structural solution changes with mesh refinement|Report convergence behavior without claiming the underlying material model is validated
buckling_estimate|Estimate idealized buckling under declared assumptions|Show sensitivity to end conditions and label the result as a model estimate
[thermal]
@simulation.thermal.lumped_heat
conduction_rod|Simulate one-dimensional heat conduction|Steady and transient benchmark cases meet declared error tolerances
thermal_network|Solve a thermal-resistance network|Node heat balance closes and unknown resistances remain explicit
radiation_term|Compare a thermal model with and without radiation|Use the same temperatures/geometry assumptions and report the modeled contribution
cooling_sensitivity|Sweep cooling assumptions for a compute concept|Report temperature estimates across declared ambient and resistance ranges without hardware claims
[fluids]
continuity_balance|Check mass continuity in a simple flow network|Inflow minus outflow equals modeled accumulation at every node
pipe_pressure|Estimate pressure loss under a declared pipe-flow model|State regime and property assumptions and reject values outside model applicability
laminar_channel|Compare a laminar channel-flow profile with an analytic solution|Velocity profile and integrated flow agree within tolerance
advection_fixture|Simulate transport of a bounded scalar profile|Report numerical diffusion and conservation error against a reference case
fluid_timestep|Check a declared flow timestep criterion|A violating timestep is flagged before execution and the criterion's scope is explicit
[waves_fields]
wave_equation|Simulate a one-dimensional wave pulse|Wave speed and boundary reflections match the declared model within tolerance
diffusion_field|Simulate diffusion from a localized initial condition|Mass and nonnegativity checks pass within declared numerical error
electrostatic_grid|Solve a toy electrostatic-potential boundary problem|Boundary values and discrete residuals meet the chosen tolerance
acoustic_modes|Estimate simple cavity modes from an idealized geometry|Reference modes match the analytic rectangular-cavity fixture
field_superposition|Compare superposed linear fields with direct evaluation|The summed field matches the linear reference and nonlinear use is explicitly excluded
[chemical_kinetics]
first_order_decay|Simulate first-order concentration decay|Numerical concentration matches the analytic exponential and remains nonnegative
reversible_reaction|Model a simple reversible reaction|Mass balance closes and the declared equilibrium limit is reproduced
reaction_network|Integrate a bounded abstract reaction network|Species balances and units are checked without interpreting it as a synthesis protocol
kinetic_parameter_sweep|Test sensitivity to uncertain reaction-rate constants|Report concentration trajectories across a declared parameter range
steady_state_solver|Find a steady state of an abstract kinetic model|Residuals pass tolerance and nonconvergence is retained explicitly
[ecology]
logistic_population|Simulate logistic population growth|The zero-growth and carrying-capacity limits match the declared toy model
predator_prey|Explore a two-population predator-prey model|State nonnegativity and timestep sensitivity are reported without ecological validation claims
habitat_patches|Simulate migration among declared habitat patches|Population accounting closes and blocked links carry no migration
resource_consumers|Model agents competing for a finite renewable resource|Consumption cannot exceed availability and regeneration follows the declared rule
pheromone_foraging|Compare a simple ant-inspired trail rule with random search|Use matched seeded maps and report path/resource outcomes as a motif experiment only
[climate_scenarios]
energy_balance|Explore a zero-dimensional energy-balance scenario|All terms have consistent units and changed assumptions remain visible
water_bucket|Simulate a simple watershed storage bucket|Precipitation minus outflow and loss equals storage change
carbon_box|Track transfers among declared carbon reservoirs|Total modeled carbon is conserved except for explicitly declared external flows
urban_shade|Estimate geometric shade coverage in a simplified scene|Sampled sun directions and surface assumptions are recorded with shaded-area fractions
environment_scenarios|Compare environmental scenarios without treating them as forecasts|Inputs and model limits remain explicit and no scenario is presented as observed future fact
[discrete_events]
queue_system|Simulate a seeded service queue|Arrival, service and waiting counts reconcile with unfinished work
inventory_events|Simulate inventory replenishment events|Stock never changes without a recorded event and unmet demand is counted
job_shop|Simulate jobs sharing bounded machine resources|No machine processes overlapping jobs and completion times match a small hand-checked case
traffic_signal|Simulate a toy signal-controlled intersection|Signal conflicts are prohibited and queue changes follow declared arrivals
event_replay|Replay a discrete-event simulation exactly|The same event order and seed reproduce the final state hash
[solver_validation]
analytic_benchmark|Test a numerical solver against an analytic problem|Report maximum and aggregate error over a fixed evaluation grid
timestep_convergence|Measure solution change as timestep is reduced|Use at least three steps and report observed convergence without assuming the method's order
grid_convergence|Measure solution change as spatial resolution increases|Separate discretization effects from changed boundary conditions
conservation_audit|Audit conserved quantities throughout a simulation|Every residual is reported with units and declared tolerance
invalid_boundary|Reject incomplete or inconsistent simulation boundary conditions|Missing units, impossible constraints and unsupported conditions fail before a result is claimed
""",
"business": """
[cash_flow]
@business.cash_flow.runway_scenario
cash_reconciliation|Reconcile synthetic cash transactions to balances|Opening balance plus recorded inflows minus outflows equals closing balance
payment_timing|Model the effect of payment delays on cash|Revenue recognition and cash receipt dates remain separate in the scenario
cash_floor|Identify months below a declared cash reserve floor|A twelve-month fixture flags exactly the modeled shortfall months
cash_sensitivity|Compare runway under explicit revenue/cost shocks|All scenarios use the same opening balance and retain uncertain assumptions
[unit_economics]
contribution_margin|Calculate synthetic contribution margin per unit|Price minus variable cost reconciles with total contribution for a known sales fixture
break_even_units|Calculate break-even volume under declared fixed costs|Values below and above the threshold yield the expected modeled loss/profit sign
acquisition_scenario|Model customer-acquisition cost from synthetic campaign data|Spend and acquired-customer denominators are explicit and zero acquisitions do not yield a fake finite cost
retention_cohort|Summarize synthetic customer retention by cohort|Each cohort's counts reconcile and incomplete observation windows are labeled
service_cost|Estimate unit service-delivery cost from declared labor/compute inputs|Separate measured inputs, assumed rates and unknown overhead
[budgets]
budget_categories|Map planned expenses into a consistent budget structure|Every synthetic expense has one category or an explicit unresolved classification
variance_report|Compare actual-like synthetic spending with a budget|Report absolute and relative variance with zero-budget cases handled explicitly
scenario_budget|Build conservative/base/expansion budget scenarios|Shared assumptions are retained and changed assumptions are listed
commitment_ledger|Track committed versus paid expenditure|A purchase commitment does not become a cash payment until its payment event
budget_gate|Check a proposed project against a declared spending envelope|Known costs, reserves and unknown costs remain separate before a recommendation
[inventory]
stock_ledger|Maintain a synthetic inventory movement ledger|Receipts minus issues reconcile to stock by item
reorder_point|Calculate a reorder point under explicit demand assumptions|Lead-time demand and safety stock are separately shown
stockout_scenario|Simulate stockouts under a seeded demand trace|Unfilled demand is counted and cannot become a completed sale
lot_trace|Trace a synthetic item lot through receipts and use|Every outgoing unit resolves to an incoming lot or an explicit discrepancy
inventory_age|Report stock aging from recorded receipt dates|Age buckets reconcile with total units and missing dates remain unknown
[procurement]
vendor_comparison|Compare vendor offers against the same requirements|Currency, quantity, lead time and included scope are normalized or flagged incomparable
landed_cost|Estimate landed cost from explicit price and fee assumptions|Item, shipping, duties-as-assumed and handling components reconcile without current-law claims
purchase_spec|Draft a procurement specification from a module contract|Every required interface and acceptance condition appears in the specification
supplier_unknowns|List unresolved supplier claims before purchase|Each unknown has a requested evidence item and affected requirement
make_buy|Compare make-versus-buy scenarios under explicit assumptions|Include labor, integration, maintenance and uncertainty rather than sticker price alone
[sales_operations]
lead_schema|Define a consent-aware synthetic lead record|Required business fields exist without inventing personal data or contact permission
pipeline_stages|Model a sales pipeline with clear exit criteria|Each stage transition satisfies its declared condition in a synthetic fixture
conversion_funnel|Calculate conversion rates with correct denominators|Every rate names entry population and observation period
quote_builder|Assemble a synthetic quote from a price and scope table|Line totals and exclusions reconcile with the quoted total
followup_plan|Prepare an unsent follow-up plan from explicit customer requests|The plan identifies authorized recipients and timing without sending messages
[service_operations]
ticket_triage|Classify synthetic support tickets by issue and urgency|Known fixtures map to stated categories and uncertain cases are escalated
service_sla|Measure synthetic service response against declared targets|Paused time and incomplete tickets are treated according to explicit rules
resolution_knowledge|Link a support resolution to its supporting evidence|The resolution retains issue context, source refs and applicability limits
capacity_schedule|Allocate bounded service capacity across requests|No worker/time slot exceeds the declared availability
service_failure_review|Write a factual review of a synthetic service failure|Separate timeline observations, inferred causes and proposed corrective actions
[project_delivery]
work_breakdown|Decompose a delivery into concrete acceptance-based tasks|Every task has output, owner role and completion criterion
critical_path|Calculate a project critical path from task dependencies|A known fixture produces the correct earliest/latest times and slack
delivery_risk|Track project risks with triggers and responses|Each risk has an observable trigger and a bounded contingency
change_request|Assess a requested scope change against the baseline|Time, cost and dependency impacts are explicit or unknown
handover_packet|Prepare a project handover with retained evidence|Deliverables, open issues, operating assumptions and source revisions are included
[reporting]
operating_dashboard|Build a small synthetic operating dashboard|Every displayed metric has definition, unit, denominator and data freshness
metric_reconciliation|Reconcile dashboard figures with source records|A selected metric reproduces exactly from its listed rows and formula
forecast_vs_actual|Compare a prior forecast with later synthetic observations|Preserve the original forecast rather than rewriting it to match outcomes
executive_brief|Summarize a business scenario without hiding uncertainty|The brief distinguishes observed fixture values, assumptions and decisions
audit_packet|Export a traceable synthetic business calculation packet|Inputs, formulas, outputs and revision IDs permit independent recomputation
[scenario_decisions]
option_table|Compare operational options under common criteria|Every option is evaluated against the same required criteria
expected_value|Calculate expected value from declared scenario probabilities|Probabilities sum to one and uncertainty in those probabilities remains explicit
downside_scenario|Stress-test a business plan under declared adverse inputs|Report breached constraints rather than only average outcomes
decision_threshold|Find a business decision's break-even condition|A parameter sweep confirms the threshold and reveals discontinuities
decision_log|Record a business decision and its revisit trigger|The record names evidence, assumptions, alternatives and a measurable recheck condition
""",
"product": """
[user_needs]
task_inventory|List the actual tasks a proposed product should support|Each task names user role, goal and success observation without invented user research
needs_assumptions|Separate observed user needs from design assumptions|Every claim is tagged with its evidence or explicitly marked hypothetical
job_story|Write a bounded situation-motivation-outcome story|The story implies a testable task rather than an unspecified feature wish
problem_priority|Rank product problems with explicit editorial criteria|Scores expose frequency/impact evidence and unknown inputs
research_script|Prepare a neutral user-research script|Questions avoid leading claims and each maps to an unresolved product assumption
[requirements]
acceptance_story|Define a feature using observable acceptance criteria|Each criterion can be checked on a bounded fixture
nonfunctional_targets|Specify product latency, accessibility and reliability targets|Every target names measurement scope and an unmeasured status until tested
scope_slice|Choose the smallest complete product slice|The slice supports one end-to-end task with explicit deferred features
requirement_conflict|Identify incompatible product requirements|A planted conflict produces a decision request rather than silent prioritization
feature_dependencies|Map prerequisites for a proposed feature|Each dependency is justified by the feature's task path
[information_architecture]
content_inventory|Inventory information needed by a product flow|Every content item has purpose, source and intended audience
navigation_map|Design a small navigation hierarchy|All key destinations are reachable within the declared depth
label_consistency|Use consistent labels for the same product concepts|A terminology audit finds planted inconsistent labels
search_filters|Define useful search/filter dimensions for a catalog|Each filter maps to actual metadata and combinations do not hide unknown states
empty_states|Specify empty, loading and unavailable data states|Each state provides a truthful status and an applicable next action
[interaction_flows]
task_flow|Map the steps of one product task|The flow includes success, cancellation and one failure branch
confirmation_boundary|Place confirmation only at the meaningful external-action boundary|The review screen shows a concrete result before the authorized final action
error_recovery_flow|Design recovery from a failed product action|The user can preserve work and retry or cancel without duplicated effects
progress_truth|Display progress based on actual completed stages|A running stage is not shown as completed and missing results remain explicit
undo_flow|Provide a bounded undo path for a reversible action|The fixture returns to its prior state and identifies actions that cannot be undone
[wireframes]
low_fidelity_screen|Sketch a screen around one primary user task|The required input, action, result and status are visible without implementation jargon
responsive_layout|Specify a layout across three viewport widths|No critical control is clipped or reordered into an unusable sequence
comparison_layout|Present options with aligned decision criteria|All compared options use the same labels and unknown values are visible
detail_disclosure|Separate overview from optional technical detail|The primary task can be completed without opening implementation details
visual_hierarchy|Establish a clear information hierarchy|A review identifies one primary action and logically grouped secondary information
[accessibility]
keyboard_flow|Check a complete task using keyboard navigation|Every required control is reachable and focus order follows the task
semantic_labels|Provide meaningful accessible names for controls|Each interactive element exposes a distinct name tied to its purpose
contrast_target|Check text/control contrast against a declared target|Measured color pairs meet the selected target or are explicitly flagged
reduced_motion|Design an alternative for motion-heavy interactions|The task remains usable with motion effects disabled
screen_reader_plan|Define a screen-reader evaluation script|The script covers headings, labels, status updates and error messages
[usability_tests]
@product.usability_tests.task_walkthrough
task_success|Measure completion on a defined usability task|Report successful, failed and incomplete attempts with the full denominator
error_locations|Record where users encounter task-blocking errors|Each observed error maps to a step and recorded consequence
time_on_task|Measure task time with explicit start/stop rules|Abandoned and interrupted attempts are not treated as successful fast completions
usability_revision|Tie a design revision to an observed task problem|The revision names the issue and the repeat test needed to show improvement
[product_metrics]
metric_definition|Define a product metric before collecting it|The definition includes numerator, denominator, time window and exclusions
instrumentation_plan|Map product events to the chosen metric|Every required event has a schema and no unnecessary private payload
activation_funnel|Measure a product task funnel from event fixtures|Stage counts are monotonic and repeated events are deduplicated
retention_window|Define a retention metric with a real observation window|Incomplete windows remain censored rather than classified as churn
metric_tradeoff|Compare quality and cost metrics for a product change|A gain in one metric does not hide regression in the declared guardrail
[roadmaps]
milestone_plan|Sequence a product roadmap by acceptance evidence|Each milestone has a reviewable artifact and a measurable exit condition
dependency_roadmap|Order features by real prerequisites|A dependent feature is never scheduled before its blocking capability
resource_gate|Gate product expansion on measured need and cost|A new dependency requires a named baseline failure and bounded trial budget
defer_record|Record why a proposed feature is deferred|The record names the missing evidence or current opportunity cost
roadmap_revision|Revise priorities when evidence changes|Changed ranks name the new evidence and preserve the previous decision snapshot
[release_readiness]
readiness_check|Check a product slice against its acceptance contract|Every required criterion is passed, failed or explicitly untested
known_limitations|Publish concise product limitations tied to actual scope|No unimplemented feature is implied by the interface copy
release_notes|Explain a product change in user-facing terms|The notes state changed behavior, reason and practical limitations
rollback_plan|Define a release rollback and data-compatibility plan|The prior artifact and state compatibility requirements are identified
feedback_intake|Prepare a structured channel for post-release feedback|Each report can include task, observed behavior and reproducible context without requiring private content
""",
}
