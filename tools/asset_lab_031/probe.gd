extends SceneTree
# Exercise the actual Godot glTF importer and evaluate imported animation tracks.
func _initialize() -> void:
	call_deferred("run")

func collect(n: Node, result: Array) -> void:
	result.append(n)
	for c in n.get_children():
		collect(c,result)

func run() -> void:
	var dir: String = OS.get_cmdline_user_args()[0]
	var clips: int = 0
	var rigs: int = 0
	var failed: int = 0
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".glb"): continue
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		var err := doc.append_from_file(dir.path_join(f),state)
		if err != OK:
			printerr("IMPORT_FAIL ",f," ",err)
			failed += 1
			continue
		var scene := doc.generate_scene(state)
		if scene == null:
			failed += 1
			continue
		root.add_child(scene)
		var nodes: Array = []
		collect(scene,nodes)
		for n in nodes:
			if n is Skeleton3D and n.get_bone_count() >= 30:
				rigs += 1
			if n is AnimationPlayer:
				for a in n.get_animation_list():
					if a == "RESET": continue
					var clip: Animation = n.get_animation(a)
					if clip.length <= 0 or clip.get_track_count() == 0:
						failed += 1
						continue
					n.play(a)
					n.advance(clip.length * 0.45)
					clips += 1
					print("CLIP ",f," ",a," ",clip.length,"s tracks=",clip.get_track_count())
		scene.free()
	print("GODOT_ASSET_RESULT clips=",clips," rigs=",rigs," failures=",failed)
	if failed == 0 and clips >= 30 and rigs > 0:
		print("GODOT_ASSET_IMPORT_PASS")
		quit(0)
	else:
		quit(1)
