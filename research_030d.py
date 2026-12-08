#!/usr/bin/env python3
"""0.3.0 D: motion footage and Android debug smoke instrumentation."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
s=(P/'main.gd').read_text(encoding='utf8')
s=swap(s,'var attack_armed := false','var attack_armed := false\nvar qa_android_ticks: int=-1')
s=swap(s,'\tmodel.start(1)\n\tpresentation.reset(model)\n\tpitch.sync(model, 0.0)','''	model.start(1)
	presentation.reset(model)
	pitch.sync(model, 0.0)
	if OS.get_name()=="Android" and OS.is_debug_build():
		print("Q90_ANDROID_READY")''')
s=swap(s,'\tmodel.start(index)\n\tpresentation.reset(model)','''	model.start(index)
	presentation.reset(model)
	qa_android_ticks=0
	if OS.get_name()=="Android" and OS.is_debug_build():
		print("Q90_ANDROID_SCENE ",index)''')
s=swap(s,'\tmodel.tick(Model.STEP)\n\trefresh_context()','''	model.tick(Model.STEP)
	if qa_android_ticks>=0 and qa_android_ticks<120:
		qa_android_ticks+=1
		if qa_android_ticks==120 and OS.get_name()=="Android" and OS.is_debug_build():
			print("Q90_ANDROID_PLAY_120")
	refresh_context()''')
(P/'main.gd').write_text(s,encoding='utf8')
(P/'tests/motion_030d.gd').write_text('''extends SceneTree
const Model=preload("res://match_model.gd")
const Hud=preload("res://hud.gd")
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	game.set_process(false)
	game.start_scene(3)
	var m=game.model
	var view=game.pitch
	var centre: Vector2=Hud.scene_rect(3).get_center()
	print("QA_TAP ",int(centre.x)," ",int(centre.y))
	var valid: bool=true
	var frames: int=0
	var original_camera: bool=view.broadcast
	DirAccess.make_dir_recursive_absolute("user://motion_030d")
	for i in range(240):
		m.intent=Vector2.RIGHT if i<90 else (Vector2.DOWN if i<150 else Vector2.LEFT)
		m.sprint=i<90
		if i==185 and m.ball.owner==m.user: m.user_action("shoot",m.intent,.75)
		m.tick(Model.STEP)
		view.sync(m,Model.STEP)
		valid=valid and m.ball.p.is_finite() and view.broadcast==original_camera
		if i%5==0:
			await process_frame
			await RenderingServer.frame_post_draw
			var frame_image: Image=root.get_texture().get_image()
			valid=valid and frame_image!=null and frame_image.save_png("user://motion_030d/frame_%03d.png" % frames)==OK
			frames+=1
	print("MOTION ticks=240 frames=",frames," simulated_seconds=",m.time)
	game.queue_free()
	await process_frame
	await create_timer(.25).timeout
	print("TOTAL ",1 if valid and frames==48 else 0,"/1")
	quit(0 if valid and frames==48 else 1)
''',encoding='utf8')
print("0.3.0 D: 48 rendered samples, debug-only Android markers.")
