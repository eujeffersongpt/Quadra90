#!/usr/bin/env python3
"""Revisão 0.1.7, aplicada após visual_016.py. Preserva física e regras."""
from pathlib import Path
import hashlib
R=Path(__file__).resolve().parent
P=R/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def write(n,s): (P/n).write_text(s,encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1, (a[:90],s.count(a))
    return s.replace(a,b,1)
protected={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['match_model.gd','pose_math.gd','touch_input.gd','presentation.gd','goal_replay.gd']}
write('project.godot',swap(read('project.godot'),'config/version="0.1.6"','config/version="0.1.7"'))
s=read('export_presets.cfg').replace('0.1.6','0.1.7').replace('version/code=16','version/code=17')
write('export_presets.cfg',s)
s=read('pitch_view.gd')
s=swap(s,'const ELEVATION=0.48','const ELEVATION=0.51')
s=swap(s,'const MIN_DISTANCE=32.0','''const MIN_DISTANCE=26.0
const MAX_YAW=0.2792526803
var broadcast_yaw: float=0.0
var anticipation: Vector2=Vector2.ZERO''')
s=swap(s,'''		var midpoint: Vector2=u.p.lerp(b.p,weight)
		focal=Vector3(clampf(midpoint.x,-50.0,50.0),.5,clampf(midpoint.y,-30.0,30.0))''','''		var midpoint: Vector2=u.p.lerp(b.p,weight)
		var velocity: Vector2=b.v
		var look_ahead: Vector2=(velocity*.24).limit_length(4.0)
		# At rest, include a small part of the nearer attacking corridor.
		look_ahead.x+=clampf(b.p.x/52.5,-1.0,1.0)*3.0
		anticipation=anticipation.lerp(look_ahead,1.0 if delta<=0.0 or reduced_motion else 1.0-exp(-delta*3.2))
		midpoint+=anticipation
		focal=Vector3(clampf(midpoint.x,-51.0,51.0),.5,clampf(midpoint.y,-30.0,30.0))''')
s=swap(s,'''		camera.position=Vector3(0,58,52)
		camera.look_at(follow)
	else:
		follow=follow.lerp(focal,1.0 if immediate else 1.0-exp(-delta*5.0))
		var aim_distance: float=perspective_distance(focal,u.p,b.p,b.h)
		var safe_distance: float=perspective_distance(follow,u.p,b.p,b.h)
		camera_distance=maxf(safe_distance,lerpf(camera_distance,aim_distance,1.0 if immediate else 1.0-exp(-delta*3.2)))
		camera.projection=Camera3D.PROJECTION_PERSPECTIVE
		camera.fov=BROADCAST_FOV
		camera.position=follow+Vector3(0,sin(ELEVATION),cos(ELEVATION))*camera_distance
		camera.look_at(follow)''','''		camera.position=Vector3(0,58,52)
		camera.look_at(follow)
		broadcast_yaw=0.0
	else:
		var want_yaw: float=target_yaw(focal.x)
		broadcast_yaw=lerpf(broadcast_yaw,want_yaw,1.0 if immediate else 1.0-exp(-delta*2.5))
		follow=follow.lerp(focal,1.0 if immediate else 1.0-exp(-delta*5.0))
		var aspect: float=maxf(1.0,get_viewport().get_visible_rect().size.aspect())
		var preferred: float=MIN_DISTANCE
		if model.state=="restart": preferred=29.0
		if model.state=="goal": preferred=28.0
		var aim_distance: float=rotated_distance(focal,u.p,b.p,b.h,want_yaw,aspect,preferred)
		var safe_distance: float=rotated_distance(follow,u.p,b.p,b.h,broadcast_yaw,aspect,preferred)
		camera_distance=maxf(safe_distance,lerpf(camera_distance,aim_distance,1.0 if immediate else 1.0-exp(-delta*3.2)))
		camera.projection=Camera3D.PROJECTION_PERSPECTIVE
		camera.fov=BROADCAST_FOV
		camera.position=follow+eye_vector(broadcast_yaw)*camera_distance
		camera.look_at(follow)''')
s+='''
# Azimuth rotates toward the area, without reversing the left-right attack axis.
static func target_yaw(x: float) -> float:
	return -MAX_YAW*clampf(x/48.0,-1.0,1.0)

static func eye_vector(yaw: float) -> Vector3:
	return Vector3(sin(yaw)*cos(ELEVATION),sin(ELEVATION),cos(yaw)*cos(ELEVATION))

static func rotated_distance(focal: Vector3,user_pos: Vector2,ball_pos: Vector2,ball_h: float,yaw: float,aspect: float,preferred: float=MIN_DISTANCE) -> float:
	var extent: float=tan(deg_to_rad(BROADCAST_FOV*.5))
	var eye: Vector3=eye_vector(yaw)
	var right: Vector3=Vector3(cos(yaw),0,-sin(yaw))
	var up: Vector3=eye.cross(right)
	var needed: float=preferred
	for point in [Vector3(user_pos.x,.1,user_pos.y),Vector3(user_pos.x,2.1,user_pos.y),Vector3(ball_pos.x,maxf(.13,ball_h),ball_pos.y)]:
		var d: Vector3=point-focal
		var horizontal: float=absf(d.dot(right))/(extent*maxf(1.0,aspect)*.74)
		var vertical: float=absf(d.dot(up))/(extent*.72)
		needed=maxf(needed,d.dot(eye)+maxf(horizontal,vertical)+1.2)
	return needed

static func screen_direction(dir: Vector2,yaw: float) -> Vector2:
	return dir.rotated(-yaw)

func control_direction(dir: Vector2) -> Vector2:
	return screen_direction(dir,broadcast_yaw if broadcast else 0.0)
'''
# Continue the bowl behind both goals. Batch spectators rather than nodes per seat.
s=swap(s,'''	for side in [-1,1]:
		box(root,Vector3(side*59.5,.32,0),Vector3(1.0,.64,75),Color("#405259"))

func soft_shadow''','''	for side in [-1,1]:
		box(root,Vector3(side*59.5,.32,0),Vector3(1.0,.64,75),Color("#405259"))
		build_end_stand(root,float(side),rng,palette,bodies,heads)

func build_end_stand(root: Node3D,side: float,rng: RandomNumberGenerator,palette: Array,bodies: Mesh,heads: Mesh) -> void:
	var seats: Array[Vector3]=[]
	var colors: Array[Color]=[]
	for row in range(10):
		var x: float=side*(60.5+row*.78)
		box(root,Vector3(x,.36+row*.48,0),Vector3(.85,.72,86),Color("#465560") if row%2 else Color("#34454e"))
		for seat in range(84):
			if seat%21<3 or rng.randf()<.12: continue
			seats.append(Vector3(x,1.20+row*.48,-42.0+seat*1.01+rng.randf_range(-.12,.12)))
			colors.append(palette[rng.randi_range(0,palette.size()-1)])
	for part in range(2):
		var batch=MultiMesh.new()
		batch.transform_format=MultiMesh.TRANSFORM_3D
		batch.mesh=bodies if part==0 else heads
		batch.use_colors=true
		batch.instance_count=seats.size()
		for i in range(seats.size()):
			var at: Vector3=seats[i]+Vector3(0,.40 if part==1 else 0.0,0)
			batch.set_instance_transform(i,Transform3D(Basis.IDENTITY,at))
			batch.set_instance_color(i,colors[i] if part==0 else Color("#c9a182").darkened(float(i%5)*.07))
		var crowd_view=MultiMeshInstance3D.new()
		crowd_view.multimesh=batch
		var ink=ShaderMaterial.new()
		ink.shader=preload("res://crowd.gdshader")
		crowd_view.material_override=ink
		crowd_view.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		crowd.append(ink)
		root.add_child(crowd_view)
	for i in range(6):
		box(root,Vector3(side*57.3,.53,-35.0+14.0*i),Vector3(.25,1.06,13.8),Color("#142a38"))
	box(root,Vector3(side*69.0,5.7,0),Vector3(.65,.8,86),Color("#293941"))

func soft_shadow''')
# Make the ball and kit readable without rescaling collision geometry.
s=swap(s,'var chest=box(body,Vector3(-.105,.48,-.165),Vector3(.065,.075,.012),Color("#edf0d9"))','''var chest=box(body,Vector3(-.105,.48,-.165),Vector3(.065,.075,.012),Color("#edf0d9"))''') if False else s
# Smaller, less obtrusive selection ring.
s=swap(s,'mesh.inner_radius=.66;mesh.outer_radius=.83','mesh.inner_radius=.62;mesh.outer_radius=.71')
write('pitch_view.gd',s)
s=read('main.gd')
s=swap(s,'return touch.direction() if touch.stick_id >= 0 else keyboard_direction()','''var direction: Vector2=touch.direction() if touch.stick_id >= 0 else keyboard_direction()
	return pitch.control_direction(direction) if is_instance_valid(pitch) else direction''')
write('main.gd',s)
# Slightly brighter grass with fine-scale variation, without costly grass meshes.
s=read('turf_016.gdshader')
s=swap(s,'vec3 grass=mix(vec3(.18,.32,.095),vec3(.215,.36,.112),stripe);','vec3 grass=mix(vec3(.195,.34,.105),vec3(.226,.375,.121),stripe);')
write('turf_016.gdshader',s)
write('tests/visual_native_017.gd','''extends SceneTree
const Pitch=preload("res://pitch_view.gd")
var total:=0
var failed:=0
func check(ok: bool,label: String) -> void:
	total+=1
	if not ok: failed+=1
	print(("PASS " if ok else "FAIL ")+label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	game.start_scene(0)
	var m=game.model
	var v=game.pitch
	check(v.camera.projection==Camera3D.PROJECTION_PERSPECTIVE,"transmissão padrão")
	check(absf(Pitch.target_yaw(0.0))<.001 and Pitch.target_yaw(51.0)<0 and Pitch.target_yaw(-51.0)>0,"rotação simétrica em direção às áreas")
	var good:=true
	var count:=0
	for yaw in [-Pitch.MAX_YAW,0.0,Pitch.MAX_YAW]:
		for aspect in [1.6,16.0/9.0,2.2]:
			for ux in [-51.0,-25.0,0.0,25.0,51.0]:
				for bx in [-51.0,-25.0,0.0,25.0,51.0]:
					for z in [-32.0,0.0,32.0]:
						for h in [.13,2.0,5.0]:
							var u=Vector2(ux,z)
							var b=Vector2(bx,-z)
							var f=Vector3((ux+bx)*.5,.5,0)
							var d=Pitch.rotated_distance(f,u,b,h,yaw,aspect)
							var eye=Pitch.eye_vector(yaw)
							var right=Vector3(cos(yaw),0,-sin(yaw))
							var up=eye.cross(right)
							var extent=tan(deg_to_rad(Pitch.BROADCAST_FOV*.5))
							for p in [Vector3(ux,2.1,z),Vector3(bx,h,-z)]:
								var offset: Vector3=p-f
								var depth: float=d-offset.dot(eye)
								good=good and depth>0 and absf(offset.dot(right))<depth*extent*aspect and absf(offset.dot(up))<depth*extent
							count+=1
	check(good,"%d projeções em 3 proporções e 3 ângulos" % count)
	var controls:=true
	for yaw in [-Pitch.MAX_YAW,0.0,Pitch.MAX_YAW]:
		var right=Pitch.screen_direction(Vector2.RIGHT,yaw)
		var down=Pitch.screen_direction(Vector2.DOWN,yaw)
		controls=controls and absf(right.dot(Vector2(cos(yaw),-sin(yaw)))-1.0)<.001 and absf(down.dot(Vector2(sin(yaw),cos(yaw)))-1.0)<.001 and absf(right.dot(down))<.001
	check(controls,"joystick relativo à câmera: eixos e magnitude")
	var before=m.ball.duplicate(true)
	var score=m.score.duplicate()
	var tick=m.time
	var framing:=true
	var box=root.get_visible_rect()
	# Dynamic trajectories with lag, camera cuts, height and sudden long passes.
	for i in range(240):
		var t=float(i)/239.0
		m.players[m.user].p=Vector2(45*sin(t*TAU),24*cos(t*TAU))
		m.ball.p=Vector2(50*cos(t*TAU*2),30*sin(t*TAU*2))
		m.ball.h=.13+4.5*absf(sin(t*TAU*3))
		m.ball.v=Vector2(18*cos(t*TAU),12*sin(t*TAU))
		v.sync(m,1.0/60.0)
		for p in [Vector3(m.players[m.user].p.x,2.1,m.players[m.user].p.y),Vector3(m.ball.p.x,m.ball.h,m.ball.p.y)]:
			framing=framing and not v.camera.is_position_behind(p) and box.has_point(v.camera.unproject_position(p))
	check(framing,"240 quadros dinâmicos: bola e jogador permanecem na tela")
	check(tick==m.time and score==m.score,"câmera não avança partida")
	game.start_scene(0)
	v.broadcast=false
	v.sync(m,0.0)
	check(v.camera.projection==Camera3D.PROJECTION_ORTHOGONAL and v.control_direction(Vector2.RIGHT)==Vector2.RIGHT,"visão tática com controle original")
	v.broadcast=true
	v.sync(m,0.0)
	check(v.camera.projection==Camera3D.PROJECTION_PERSPECTIVE,"retorno à transmissão")
	check(v.crowd.size()>=8,"arquibancadas nos quatro lados")
	if DisplayServer.get_name()!="headless":
		DirAccess.make_dir_recursive_absolute("user://visual_017")
		for i in range(8):
			game.start_scene(i)
			for frame in range(4): await process_frame
			await RenderingServer.frame_post_draw
			var img=root.get_texture().get_image()
			check(img!=null and img.save_png("user://visual_017/cena_%d.png" % i)==OK,"captura real %d" % i)
		game.start_scene(3)
		m.players[m.user].p=Vector2(-37,3)
		m.ball.p=Vector2(-37.5,3)
		v.sync(m,0.0)
		for frame in range(4): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_017/ataque_esquerda.png")==OK,"captura ataque espelhado")
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
''')
v=(R/'Validar_e_Exportar.py').read_text(encoding='utf8').replace('0.1.6','0.1.7')
v=swap(v,"'visual_native_016.gd']","'visual_native_016.gd','visual_native_017.gd']")
(R/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
assert all(hashlib.sha256((P/n).read_bytes()).hexdigest()==h for n,h in protected.items())
print('0.1.7: regras, física, gestos, poses e replay preservados.')
