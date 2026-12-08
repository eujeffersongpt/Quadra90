extends SceneTree
const Model=preload("res://match_model.gd")
func _initialize() -> void:call_deferred("run")
func run() -> void:
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.start_scene(3)
	var view=game.pitch
	var m=game.model
	var broadcast: bool=view.broadcast
	var ok: bool=view.parts.size()==22 and game.presentation!=null
	var team_colors: Dictionary={}
	for piece in view.parts:
		var a=piece.athlete032
		ok=ok and a.active and a.rig.get_bone_count()==163 and not piece.avatar.visual.visible
		for mesh in a.meshes:
			for j in range(mesh.mesh.get_surface_count()):
				var original: Material=mesh.mesh.surface_get_material(j)
				if original!=null and "jersey" in original.resource_name.to_lower():
					var mat: Material=mesh.get_surface_override_material(j)
					if mat is StandardMaterial3D:team_colors[str(mat.albedo_color)]=true
	ok=ok and team_colors.size()>=2
	var clip_counts: Dictionary={}
	var action_seen: Dictionary={}
	var frames: int=0
	var football_clips: Dictionary={}
	var synthetic_ok: bool=true
	for piece in view.parts:
		var a=piece.athlete032
		if not a.football_enabled:synthetic_ok=false;continue
		var began: float=100.0
		a.sync_motion(0.0,0.0,{"pose":"shot","pose_started":began,"pose_until":began+.4},began)
		synthetic_ok=synthetic_ok and a.current_clip.begins_with("kick_") and absf(a.player.current_animation_position-.40)<.01
		football_clips[a.current_clip]=true
		a.sync_motion(0.0,0.0,{"pose":"shot","pose_started":began,"pose_until":began+.4},began+.2)
		synthetic_ok=synthetic_ok and a.player.current_animation_position>.40
		a.sync_motion(0.0,.016,{"pose":"","pose_until":0.0},began+.5)
		synthetic_ok=synthetic_ok and not a.current_clip.begins_with("kick_")
	ok=ok and synthetic_ok and football_clips.size()==4
	# Exercise the real input buffer, not just controlled synthetic action dictionary.
	game.start_scene(3)
	m.possess(m.user)
	var id: int=m.user
	var cmd: Dictionary={"action":"shoot","aim":Vector2.RIGHT,"power":.6,"queued_usec":Time.get_ticks_usec(),"height":-1.0}
	var controlled=view.parts[id].athlete032
	var staged: bool=game.stage_kick(cmd)
	game.advance_kick()
	view.sync(m,Model.STEP)
	var first_clip: String=controlled.current_clip
	var first_position: float=controlled.player.current_animation_position
	var windup_ok: bool=staged and m.ball.owner==id and controlled.action_kind=="windup_shot" and first_clip.begins_with("kick_")
	m.time+=.05
	game.advance_kick()
	view.sync(m,Model.STEP)
	windup_ok=windup_ok and m.ball.owner==id and controlled.player.current_animation_position>first_position and controlled.player.current_animation_position<.40
	m.time+=.09
	game.advance_kick()
	view.sync(m,Model.STEP)
	var release_ok: bool=m.ball.owner<0 and game.prepared_kick.is_empty() and controlled.action_kind=="shot" and controlled.current_clip==first_clip and absf(controlled.player.current_animation_position-.40)<.03
	game.start_scene(3)
	m.possess(m.user)
	id=m.user
	controlled=view.parts[id].athlete032
	var cancel_ok: bool=game.stage_kick(cmd)
	game.advance_kick()
	view.sync(m,Model.STEP)
	m.possess(12)
	game.advance_kick()
	view.sync(m,Model.STEP)
	cancel_ok=cancel_ok and m.ball.owner==12 and game.prepared_kick.is_empty() and not controlled.current_clip.begins_with("kick_")
	ok=ok and windup_ok and release_ok and cancel_ok
	print("KICK_TIMELINE windup=",windup_ok," release=",release_ok," cancel=",cancel_ok)
	game.start_scene(3)
	var bridge_ok: bool=true
	var bridge_cases: int=0
	var bridge_max_error: float=0.0
	for kind in ["windup_pass","pass","receive","tackle","slide","save","collect","dive","throw","feint","pullback"]:
		id=m.user
		var p: Dictionary=m.players[id]
		m.pose(p,kind,.4)
		m.time+=.2
		view.sync(m,Model.STEP)
		controlled=view.parts[id].athlete032
		bridge_ok=bridge_ok and controlled.support_joints==8 and controlled.support_blend>.9
		for t in range(controlled.rig.get_bone_count()):
			var parent: int=controlled.rig.get_bone_parent(t)
			if parent<0:continue
			var actual: float=controlled.rig.get_bone_global_pose(t).origin.distance_to(controlled.rig.get_bone_global_pose(parent).origin)
			var expected: float=controlled.rig.get_bone_rest(t).origin.length()
			bridge_max_error=maxf(bridge_max_error,absf(actual-expected))
		bridge_cases+=1
		m.time+=.3
		view.sync(m,Model.STEP)
		bridge_ok=bridge_ok and controlled.support_joints==0
	bridge_ok=bridge_ok and bridge_max_error<.002
	ok=ok and bridge_ok
	print("SUPPORT_BRIDGE cases=",bridge_cases," ok=",bridge_ok," length_error=",bridge_max_error)
	game.start_scene(3)
	DirAccess.make_dir_recursive_absolute("user://runtime_032")
	for i in range(360):
		m.intent=Vector2.RIGHT if i<100 else (Vector2.DOWN if i<210 else (Vector2.LEFT if i<300 else Vector2.ZERO))
		m.sprint=i<100
		if i==215 and m.ball.owner==m.user:m.user_action("shoot",m.intent,.7)
		m.tick(Model.STEP)
		view.sync(m,Model.STEP)
		ok=ok and m.ball.p.is_finite() and view.broadcast==broadcast
		for piece in view.parts:
			var a=piece.athlete032
			clip_counts[a.current_clip]=int(clip_counts.get(a.current_clip,0))+1
			if not a.action_kind.is_empty():action_seen[a.action_kind]=true
		if i%45==0:
			await process_frame
			await RenderingServer.frame_post_draw
			ok=(root.get_texture().get_image().save_png("user://runtime_032/frame_%02d.png"%frames)==OK) and ok
			frames+=1
	ok=ok and clip_counts.size()>=3 and frames==8
	var real_kick: bool=false
	for label in clip_counts:
		if str(label).begins_with("kick_"):real_kick=true
	ok=ok and real_kick
	print("KICK_RUNTIME synthetic=",synthetic_ok," variants=",football_clips.size()," real_shot=",real_kick)
	print("RUNTIME_032 athletes=",view.parts.size()," ticks=360 clips=",clip_counts," jersey_colors=",team_colors.size()," observed_actions=",action_seen)
	game.queue_free()
	await process_frame
	await create_timer(.25).timeout
	if ok:print("RUNTIME_032_PASS")
	quit(0 if ok else 1)
