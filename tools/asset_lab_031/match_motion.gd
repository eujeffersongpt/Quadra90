extends SceneTree
const Model=preload("res://match_model.gd")
func _initialize() -> void:
	call_deferred("run")
func find_player(n: Node) -> AnimationPlayer:
	if n is AnimationPlayer: return n
	for c in n.get_children():
		var p: AnimationPlayer=find_player(c)
		if p != null: return p
	return null
func find_rig(n: Node) -> Skeleton3D:
	if n is Skeleton3D: return n
	for c in n.get_children():
		var s: Skeleton3D=find_rig(c)
		if s != null: return s
	return null
func mesh_bounds(n: Node, base: Node3D, boxes: Array) -> void:
	if n is MeshInstance3D and n.mesh != null:
		boxes.append((base.global_transform.affine_inverse()*n.global_transform)*n.get_aabb())
	for c in n.get_children():
		mesh_bounds(c,base,boxes)
func capture(path: String) -> bool:
	await process_frame
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image().save_png(path)==OK
func run() -> void:
	var args: PackedStringArray=OS.get_cmdline_user_args()
	if args.size()!=1: quit(1);return
	var doc:=GLTFDocument.new()
	var state:=GLTFState.new()
	if doc.append_from_file(args[0],state)!=OK: quit(1);return
	var template: Node=doc.generate_scene(state)
	if template==null: quit(1);return
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	game.set_process(false)
	game.start_scene(3)
	if game.presentation==null or game.model==null or game.pitch==null:
		printerr("GAME_INIT_FAIL");quit(1);return
	var m=game.model
	var view=game.pitch
	var original_camera: bool=view.broadcast
	DirAccess.make_dir_recursive_absolute("user://motion_031")
	var ok: bool=await capture("user://motion_031/original.png")
	var players: Array=[]
	var rigs: Array=[]
	var states: Array=[]
	var old_pose: Array=[]
	for piece in view.parts:
		var anchor:=Node3D.new()
		piece.node.add_child(anchor)
		var instance: Node=template.duplicate()
		if not instance is Node3D: quit(1);return
		anchor.add_child(instance)
		var rig:=find_rig(instance)
		var p:=find_player(instance)
		if rig==null or p==null or rig.get_bone_count()<30: quit(1);return
		for a in ["idle","walk","jog","sprint","recover"]:
			if not p.has_animation(a): printerr("MISSING CLIP ",a);quit(1);return
			p.get_animation(a).loop_mode=Animation.LOOP_LINEAR if a!="recover" else Animation.LOOP_NONE
		var boxes: Array=[]
		mesh_bounds(instance,anchor,boxes)
		if boxes.is_empty(): quit(1);return
		var box: AABB=boxes[0]
		for b in boxes: box=box.merge(b)
		if box.size.y<=0.01: quit(1);return
		var k: float=1.78/box.size.y
		anchor.scale=Vector3.ONE*k
		anchor.position=-Vector3(box.get_center().x,box.position.y,box.get_center().z)*k
		piece.avatar.hide()
		p.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		p.play("idle")
		p.advance(0.0)
		players.append(p)
		rigs.append(rig)
		states.append("idle")
		old_pose.append(rig.get_bone_pose_rotation(3))
	template.free()
	var used: Dictionary={}
	var pose_changed: bool=false
	for i in range(240):
		m.intent=Vector2.RIGHT if i<90 else (Vector2.DOWN if i<150 else Vector2.LEFT)
		m.sprint=i<90
		m.tick(Model.STEP)
		view.sync(m,Model.STEP)
		ok=ok and view.broadcast==original_camera and m.ball.p.is_finite()
		for j in range(players.size()):
			var speed: float=m.players[j].v.length()
			var clip: String="idle" if speed<.25 else ("walk" if speed<2.3 else ("jog" if speed<5.5 else "sprint"))
			var p: AnimationPlayer=players[j]
			if clip!=states[j]:
				p.play(clip,.12)
				states[j]=clip
			p.speed_scale=clampf(speed/4.0,.75,1.35) if clip!="idle" else 1.0
			p.advance(Model.STEP)
			used[clip]=int(used.get(clip,0))+1
			var rig: Skeleton3D=rigs[j]
			pose_changed=pose_changed or not rig.get_bone_pose_rotation(3).is_equal_approx(old_pose[j])
		if i%30==0:
			ok=(await capture("user://motion_031/frame_%02d.png" % (i/30))) and ok
	ok=ok and players.size()==22 and pose_changed and used.size()>=2
	print("MATCH_MOTION_031 athletes=",players.size()," ticks=240 clips=",used," pose_changed=",pose_changed)
	game.queue_free()
	await process_frame
	await create_timer(.25).timeout
	if ok: print("MATCH_MOTION_031_PASS")
	quit(0 if ok else 1)
