# SPDX-License-Identifier: MIT
extends SceneTree

var errors: Array[String] = []
var report: Dictionary = {
    "schema": "merlin-avatar-godot-import/1",
    "scope": "Headless GLB import and explicit animation sampling only; no gameplay, collision physics, rendering or player-controller qualification."
}

func _initialize() -> void:
    call_deferred("run_check")

func nodes_below(node: Node) -> Array[Node]:
    var result: Array[Node] = [node]
    for child in node.get_children():
        result.append_array(nodes_below(child))
    return result

func finish() -> void:
    report["engine"] = Engine.get_version_info()
    report["errors"] = errors
    report["checks_passed"] = errors.is_empty()
    var output := ProjectSettings.globalize_path("res://").path_join("../godot_import_check.json").simplify_path()
    var file := FileAccess.open(output, FileAccess.WRITE)
    if file == null:
        push_error("Cannot write import evidence")
        quit(2)
        return
    file.store_string(JSON.stringify(report, "  ") + "\n")
    print("MERLIN_AVATAR_IMPORT " + JSON.stringify(report))
    quit(0 if errors.is_empty() else 1)

func run_check() -> void:
    report["glb_sha256"] = FileAccess.get_sha256("res://Merlin_Avatar.glb")
    report["probe_script_sha256"] = FileAccess.get_sha256("res://verify_import.gd")
    var packed := load("res://Merlin_Avatar.glb") as PackedScene
    if packed == null:
        errors.append("GLB did not import as a PackedScene")
        finish()
        return
    var instance := packed.instantiate()
    root.add_child(instance)
    var all_nodes := nodes_below(instance)
    var meshes := 0
    var player: AnimationPlayer = null
    var pivot_nodes: Dictionary = {}
    var rig_root: Node3D = null
    var pivot_names := ["Pelvis", "Torso", "Head", "UpperArm_L", "LowerArm_L", "Hand_L", "Thigh_L", "Shin_L", "Foot_L", "UpperArm_R", "LowerArm_R", "Hand_R", "Thigh_R", "Shin_R", "Foot_R"]
    for node in all_nodes:
        if node is MeshInstance3D:
            meshes += 1
        if node is AnimationPlayer:
            player = node
        if node.name == "MerlinAvatar" and node is Node3D:
            rig_root = node
        if node.name in pivot_names and node is Node3D:
            pivot_nodes[String(node.name)] = node
        if String(node.name).begins_with("Studio_"):
            errors.append("Studio object leaked into imported avatar")
    report["mesh_instances"] = meshes
    report["imported_pivot_names"] = pivot_nodes.keys()
    if meshes != 63:
        errors.append("Unexpected mesh-instance count")
    if pivot_nodes.size() != pivot_names.size():
        errors.append("Missing named rigid pivot")
    if rig_root == null or not rig_root.position.is_zero_approx():
        errors.append("Missing or displaced foot-origin root")
    if player == null:
        errors.append("No AnimationPlayer imported")
        finish()
        return
    report["animation_player_path"] = String(instance.get_path_to(player))
    report["imported_animations"] = Array(player.get_animation_list())
    var clips: Dictionary = {}
    for clip in ["Walk", "Wave"]:
        if not player.has_animation(clip):
            errors.append("Missing imported clip " + clip)
            continue
        var animation := player.get_animation(clip)
        var expected_length := 1.0 if clip == "Walk" else 2.0
        if not is_equal_approx(animation.length, expected_length):
            errors.append("Incorrect clip duration " + clip)
        player.play(clip)
        player.seek(0.0, true)
        player.advance(0.0)
        var before: Dictionary = {}
        for name in pivot_nodes:
            before[name] = pivot_nodes[name].transform
        player.seek(0.25 if clip == "Walk" else 0.85, true)
        player.advance(0.0)
        var changed: Array[String] = []
        for name in pivot_nodes:
            if not pivot_nodes[name].transform.is_equal_approx(before[name]):
                changed.append(name)
        if changed.size() < 5:
            errors.append("Clip did not move enough expected pivots " + clip)
        if rig_root != null and not rig_root.position.is_zero_approx():
            errors.append("Unexpected root motion " + clip)
        clips[clip] = {"duration_seconds": animation.length, "sampled_at_seconds": 0.25 if clip == "Walk" else 0.85, "comparison": "Each clip sampled at time zero, then at the stated time", "changed_pivots": changed, "imported_track_count": animation.get_track_count()}
    report["sampled_clips"] = clips
    report["physics_solver_tested"] = false
    report["controller_tested"] = false
    finish()
