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
	var original: bool=view.broadcast
	var ok: bool=true
	var results: Array=[]
	DirAccess.make_dir_recursive_absolute("user://candidate_040")
	for tier in [0,1,2]:
		view.apply_quality(tier)
		var timing: Array[float]=[]
		var peak: float=0.0
		for i in range(240):
			m.intent=Vector2.RIGHT if i<100 else Vector2.DOWN
			m.sprint=i<100
			var began: int=Time.get_ticks_usec()
			m.tick(Model.STEP)
			view.sync(m,Model.STEP)
			await process_frame
			await RenderingServer.frame_post_draw
			var ms: float=float(Time.get_ticks_usec()-began)/1000.0
			if i>=20:timing.append(ms)
			peak=maxf(peak,float(Performance.get_monitor(Performance.MEMORY_STATIC)))
			ok=ok and m.ball.p.is_finite() and view.broadcast==original
		timing.sort()
		var primitives: float=Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
		var draws: float=Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		var density: int=0
		for batch in view.crowd_batches:density+=batch.visible_instance_count
		for piece in view.parts:ok=ok and piece.athlete032.active and piece.athlete032.bridge_indices.size()==8
		ok=ok and absf(view.get_viewport().scaling_3d_scale-[.72,.85,1.0][tier])<.01
		var entry: Dictionary={"quality":tier,"samples":timing.size(),"runner_frame_p50_ms":timing[timing.size()/2],"runner_frame_p95_ms":timing[floori((timing.size()-1)*.95)],"draw_calls":draws,"primitives":primitives,"peak_static_memory_bytes":peak,"visible_crowd_instances":density}
		results.append(entry)
		print("PROFILE_037 ",JSON.stringify(entry))
		ok=(root.get_texture().get_image().save_png("user://candidate_040/quality_%d.png"%tier)==OK) and ok
	ok=ok and results[0].visible_crowd_instances<results[2].visible_crowd_instances
	var f:=FileAccess.open("user://candidate_040/profile.json",FileAccess.WRITE)
	if f==null:quit(1);return
	f.store_string(JSON.stringify({"results":results,"limitations":"software-rendered runner, not physical Android FPS or GPU/thermal benchmark"},"\t"))
	f.close()
	game.queue_free()
	await process_frame
	await create_timer(.25).timeout
	if ok:print("CANDIDATE_040_PROFILE_PASS")
	quit(0 if ok else 1)
