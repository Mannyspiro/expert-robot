"""Original capability boundaries; target 20 domains x 10 clusters x 5 leaves.

The taxonomy describes potential capability outcomes, not installed tools.
"""

DOMAIN_ROWS = [
    ("systems", "Modular systems and interface contracts", "Requirements, interfaces, compatibility, component boundaries and trade studies.", "Implementation belongs to the relevant software, CAD, electronics or network domain.",
     "requirements,interfaces,compatibility,configuration,architecture,trade_studies,resource_contracts,failure_domains,design_provenance,design_reviews"),
    ("execution", "Durable orchestration and bounded experiments", "Request identity, staged execution, checkpoints, leases and experiment run control.", "Scientific methods belong to research/math; runtime security policy belongs to governance.",
     "identity,stage_contracts,dependency_graphs,leases,deadlines,checkpoints,retries,cancellation,experiment_runs,result_promotion"),
    ("storage", "Exact memory, storage and archives", "Canonical bytes, versions, independent frames, retrieval by identity, transfer and restoration.", "Content interpretation/search belongs to data; hardware topology belongs to networks/systems.",
     "canonical_artifacts,episode_memory,frame_packing,deduplication,archive_formats,drive_transfers,capacity_accounting,integrity_restore,retention,tiered_cache"),
    ("data", "Data intake, retrieval and knowledge", "Parsing, normalization, indexing, query ranking and structured knowledge records.", "Exact storage is storage; assessing scientific claims is research.",
     "file_intake,document_extraction,tabular_normalization,api_ingestion,text_segmentation,lexical_retrieval,semantic_retrieval,knowledge_graphs,query_planning,source_linking"),
    ("networks", "Networks and distributed communication", "Transport paths, services, messaging, topology, synchronization and network simulation.", "Local durable job ownership belongs to execution; purchasing and security policy belong to governance.",
     "topology,transport_limits,service_contracts,message_delivery,time_sync,replication_protocols,traffic_analysis,network_simulation,edge_links,interoperability"),
    ("models", "Open models, inference and compute fit", "Model artifact selection, inference configuration, context/memory and task routing.", "Quality benchmarks belong to software/research; model cards do not establish local qualification.",
     "model_selection,artifact_provenance,quantization,inference_runtime,context_management,structured_generation,model_routing,multimodal_adapters,adaptation,compute_fit"),
    ("software", "Software engineering and verification", "Source changes, program contracts, debugging, builds, tests and deterministic checks.", "Long-run orchestration is execution; production security permission is governance.",
     "repository_inspection,api_contracts,implementation,refactoring,unit_verification,integration_tests,debugging,static_checks,reproducible_builds,quality_evaluation"),
    ("research", "Research, evidence and scientific critique", "Question formulation, primary-source capture, claim/method review and supported synthesis.", "Numerical estimators belong to math; dispatching experiment runs belongs to execution.",
     "questions,search_plans,source_triage,evidence_capture,claim_ledgers,method_audits,comparative_reviews,citations,uncertainty,research_updates"),
    ("math", "Mathematics, statistics and decisions", "Exact calculations, numerical analysis, statistical inference and uncertainty propagation.", "Domain physics models belong to simulation; financial operations belong to business.",
     "arithmetic_units,algebra,calculus,linear_algebra,optimization,probability,inference,time_series,causal_design,sensitivity"),
    ("cad", "Mechanical CAD and manufacturing planning", "Dimensioned solids, mechanisms, fit, drawings, fabrication files and manufacturability.", "Artistic terrain/meshes belong to geometry; structural/thermal solving belongs to simulation.",
     "parametric_parts,assemblies,fit_tolerance,mechanisms,enclosures,technical_drawings,additive_planning,subtractive_planning,materials_selection,bom_manufacturability"),
    ("electronics", "Electronics, embedded design and instrumentation", "Low-voltage circuit models, schematics, PCB checks, firmware contracts and sensor readout.", "Control laws belong to controls; this roadmap provides no real-world safety certification.",
     "circuit_basics,analog_models,digital_logic,power_budgets,schematics,pcb_constraints,embedded_firmware,sensor_interfaces,test_instrumentation,component_provenance"),
    ("controls", "Controls, robotics and motion planning", "Simulated plant control, kinematics, estimation, navigation and bounded robot behavior.", "World-game rules belong to worlds; hardware actuation requires separate later qualification.",
     "plant_models,feedback,discrete_control,state_estimation,kinematics,trajectory_generation,motion_planning,sensor_fusion,behavior_coordination,safety_simulation"),
    ("simulation", "Scientific and environmental simulation", "Explicit mathematical models of mechanics, fields, fluids, energy, ecology and populations.", "Aesthetic noise is geometry; a simulation is not empirical or engineering validation.",
     "mechanics,structures,thermal,fluids,waves_fields,chemical_kinetics,ecology,climate_scenarios,discrete_events,solver_validation"),
    ("business", "Business operations and financial scenarios", "Synthetic operational records, cash-flow models, inventory, services and decision scenarios.", "Marketing/product discovery belongs to product; no legal, tax or investment certification is implied.",
     "cash_flow,unit_economics,budgets,inventory,procurement,sales_operations,service_operations,project_delivery,reporting,scenario_decisions"),
    ("product", "Product design, usability and accessibility", "User needs, product flows, information design, accessibility and measured product decisions.", "Rendering/media assets belong to media; implementation belongs to software.",
     "user_needs,requirements,information_architecture,interaction_flows,wireframes,accessibility,usability_tests,product_metrics,roadmaps,release_readiness"),
    ("geometry", "Terrain, procedural geometry and world assets", "Seeded artistic geometry, foliage, scattering, PBR assets and scene interchange.", "Physical models are simulation; gameplay rules are worlds; dimensioned engineering parts are CAD.",
     "heightfields,construction,mesh_cleanup,foliage,scattering,materials,interchange,architecture,world_layout,asset_optimization"),
    ("worlds", "World behavior, game systems and agents", "Spatial world state, interactions, navigation, economies, quests and simulated agents.", "Lore/narrative content is narrative; general robotics is controls; visual assets are geometry.",
     "entity_state,spatial_rules,navigation,interaction,agent_behavior,world_economy,quests,simulation_time,multiplayer_state,playtesting"),
    ("narrative", "Narrative, language and world lore", "Creative briefs, story structure, characters, cultures, dialogue and continuity.", "These are authored creative artifacts; empirical cultural/scientific claims belong to research.",
     "world_briefs,lore_rules,characters,story_structure,dialogue,fictional_cultures,fictional_languages,interactive_narrative,continuity,editorial_revision"),
    ("media", "Rendering, audio and media production", "Cameras, lighting, image/audio sequences, editing, captions and export verification.", "Asset modeling is geometry; narrative content is narrative; no tool is activated by this catalog.",
     "camera,lighting,rendering,animation,audio_synthesis,audio_editing,music_design,video_editing,captions,delivery_quality"),
    ("governance", "Security, reliability and resource governance", "Content gates, permissions, privacy, operational observability, budgets and adoption evidence.", "This is a control layer; it does not replace qualified security providers or professional safety review.",
     "content_scope,permissions,secrets,network_boundaries,audit,observability,resource_measurement,reliability,licensing,adoption_gates"),
]


def domains():
    return [{"id": ident, "title": title, "owns": owns, "excludes": excludes,
             "target_capabilities": 50,
             "clusters": [{"id": cluster, "target_capabilities": 5} for cluster in clusters.split(",")]}
            for ident, title, owns, excludes, clusters in DOMAIN_ROWS]
