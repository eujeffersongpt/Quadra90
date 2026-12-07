#!/usr/bin/env python3
"""Materializa a revisão visual 0.1.6 sobre o checkpoint imutável 0.1.5.
Sem alterações no modelo de partida, replay, eventos ou controles.
"""
from pathlib import Path
import hashlib

ROOT=Path(__file__).resolve().parent
P=ROOT/'godot'
def read(n): return (P/n).read_text(encoding='utf-8')
def write(n,s): (P/n).write_text(s,encoding='utf-8')
def swap(s,a,b):
    assert s.count(a)==1, f'Base inesperada: {a[:100]} ({s.count(a)})'
    return s.replace(a,b,1)
def block(s,start,end,new):
    a=s.index(start); b=s.index(end,a)
    return s[:a]+new.rstrip()+'\n\n'+s[b:]
def digest(n): return hashlib.sha256((P/n).read_bytes()).hexdigest()
protected={n:digest(n) for n in ['match_model.gd','touch_input.gd','main.gd','goal_replay.gd','pose_math.gd','presentation.gd']}
s=read('project.godot')
assert 'config/version="0.1.5"' in s
s=swap(s,'config/version="0.1.5"','config/version="0.1.6"')
if 'textures/vram_compression/import_etc2_astc' not in s:
    s=swap(s,'[rendering]','[rendering]\ntextures/vram_compression/import_etc2_astc=true')
s=swap(s,'anti_aliasing/quality/msaa_3d=0','anti_aliasing/quality/msaa_3d=1')
write('project.godot',s)
s=read('export_presets.cfg').replace('0.1.5','0.1.6').replace('version/code=15','version/code=16')
write('export_presets.cfg',s)
s=read('pitch_view.gd')
s=swap(s,'const TINTS=[Color("#dcef83"),Color("#3b75ea")]','const TINTS=[Color("#16834c"),Color("#245ac6")]')
s=swap(s,'const DEEP=[Color("#234935"),Color("#183777")]','const DEEP=[Color("#134b35"),Color("#183777")]')
s=swap(s,'var reduced_motion := false','''var reduced_motion := false
const ELEVATION=0.48
const BROADCAST_FOV=42.0
const MIN_DISTANCE=32.0
var camera_distance: float=MIN_DISTANCE
var previous_broadcast := true
var shared_meshes: Dictionary={}
var net_parts: Array[Transform3D]=[]''')
# Reuse geometry resources; per-player poses remain separate instances.
s=swap(s,'''	var m=BoxMesh.new()
	m.size=size
	return instance(parent,m,at,color)''','''	var key="box_"+str(size)
	if not shared_meshes.has(key):
		var m=BoxMesh.new()
		m.size=size
		shared_meshes[key]=m
	return instance(parent,shared_meshes[key],at,color)''')
s=swap(s,'''	var m=CylinderMesh.new()
	m.top_radius=radius;m.bottom_radius=radius;m.height=height
	m.radial_segments=10;m.rings=0
	return instance(parent,m,at,color)''','''	var key="tube_"+str(radius)+"_"+str(height)
	if not shared_meshes.has(key):
		var m=CylinderMesh.new()
		m.top_radius=radius;m.bottom_radius=radius;m.height=height
		m.radial_segments=12;m.rings=0
		shared_meshes[key]=m
	return instance(parent,shared_meshes[key],at,color)''')
s=swap(s,'''	var m=SphereMesh.new()
	m.radius=radius;m.height=radius*2.0;m.radial_segments=10;m.rings=5
	return instance(parent,m,at,color)''','''	var key="sphere_"+str(radius)
	if not shared_meshes.has(key):
		var m=SphereMesh.new()
		m.radius=radius;m.height=radius*2.0;m.radial_segments=12;m.rings=6
		shared_meshes[key]=m
	return instance(parent,shared_meshes[key],at,color)''')
s=swap(s,'''	for i in range(14):
		var color=Color("#2e7049") if i%2==0 else Color("#2b6544")
		box(root,Vector3(-LINE+(i+.5)*7.5,-.06,0),Vector3(7.5,.11,68),color)''','''	var grass=box(root,Vector3(0,-.065,0),Vector3(119,.12,78),Color("#42763c"))
	var turf=ShaderMaterial.new()
	turf.shader=preload("res://turf_016.gdshader")
	grass.material_override=turf''')
s=swap(s,'var white=Color("#cedecc")','var white=Color("#f2f2df")')
s=swap(s,'''	env.environment.background_color=Color("#162a24")''','''	env.environment.background_color=Color("#91b3c8")''')
s=swap(s,'''	env.environment.ambient_light_color=Color("#d1eadf")
	env.environment.ambient_light_energy=.97''','''	env.environment.ambient_light_color=Color("#d6e5f3")
	env.environment.ambient_light_energy=.55''')
s=swap(s,'''	sun.rotation_degrees=Vector3(-53,-28,0)
	sun.light_energy=.85''','''	sun.rotation_degrees=Vector3(-57,-35,0)
	sun.light_color=Color("#fff0d7")
	sun.light_energy=1.14''')
s=swap(s,'''	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=64.0''','''	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	camera.fov=BROADCAST_FOV
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.size=70.0''')
s=swap(s,'''	sphere_ball=globe(root,Vector3.ZERO,.11,Color("#fffff0"))
	var seam=box(sphere_ball,Vector3(0,.109,0),Vector3(.08,.012,.06),Color("#22362e"))
	seam.rotation.y=.5
	shadow_ball=tube(root,Vector3.ZERO,.24,.008,Color("#143c29"))''','''	# A 15% readability accent, not a change to the physical ball radius.
	sphere_ball=globe(root,Vector3.ZERO,.1265,Color("#f7f7f1"))
	for axis in [Vector3.UP,Vector3.DOWN,Vector3.LEFT,Vector3.RIGHT,Vector3.FORWARD,Vector3.BACK]:
		var patch=globe(sphere_ball,axis*.118,.043,Color("#202e32"))
		patch.scale=Vector3(1,.32,1) if absf(axis.y)>.5 else (Vector3(.32,1,1) if absf(axis.x)>.5 else Vector3(1,1,.32))
	shadow_ball=soft_shadow(root,.31)''')
s=swap(s,'''	var net=Color("#799f89")''','''	var net=Color("#c6d6cd")''')
s=swap(s,'''	for i in range(10):
		var z=-3.66+7.32*i/9.0
		box(root,Vector3(rear,1.22,z),Vector3(.024,2.44,.033),net)
	for i in range(6):
		var y=i*.488+.043
		box(root,Vector3(rear,y,0),Vector3(.028,.025,7.32),net)''','''	net_parts.clear()
	for i in range(19):
		var z=-3.66+7.32*i/18.0
		net_link(Vector3(rear,.04,z),Vector3(rear,2.44,z))
		net_link(Vector3(front,2.44,z),Vector3(rear,2.44,z))
	for i in range(7):
		var y=.04+2.40*i/6.0
		net_link(Vector3(rear,y,-3.66),Vector3(rear,y,3.66))
		for z in [-3.66,3.66]:
			net_link(Vector3(front,y,z),Vector3(rear,y,z))
	for i in range(6):
		var x=lerpf(front,rear,i/5.0)
		net_link(Vector3(x,2.44,-3.66),Vector3(x,2.44,3.66))
		for z in [-3.66,3.66]:
			net_link(Vector3(x,.04,z),Vector3(x,2.44,z))
	var mm=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.mesh=BoxMesh.new()
	mm.instance_count=net_parts.size()
	for i in range(net_parts.size()):
		mm.set_instance_transform(i,net_parts[i])
	var visual=MultiMeshInstance3D.new()
	visual.multimesh=mm
	visual.material_override=mat(net)
	visual.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(visual)

func net_link(a: Vector3,b: Vector3) -> void:
	var d=b-a
	var q=Quaternion(Vector3.UP,d.normalized())
	net_parts.append(Transform3D(Basis(q).scaled_local(Vector3(.018,d.length(),.018)),(a+b)*.5))''')
s=block(s,'func build_stands(','func make_player(','''func build_stands(root: Node3D) -> void:
	var rng=RandomNumberGenerator.new()
	rng.seed=902016
	var palette=[Color("#e1e5df"),Color("#1f6e45"),Color("#1a4b87"),Color("#67707c"),Color("#bcbaaa"),Color("#553c31"),Color("#c9a158")]
	var bodies=CapsuleMesh.new()
	bodies.radius=.23;bodies.height=.62;bodies.radial_segments=6;bodies.rings=2
	var heads=SphereMesh.new()
	heads.radius=.12;heads.height=.24;heads.radial_segments=6;heads.rings=3
	for a in [1,-1]:
		box(root,Vector3(0,.10,a*37.2),Vector3(120,.20,1.8),Color("#a7aa9f"))
		box(root,Vector3(0,.55,a*38.6),Vector3(120,1.1,.40),Color("#414c51"))
		for row in range(12):
			box(root,Vector3(0,.36+row*.48,a*(40.0+row*.76)),Vector3(120,.72,.85),Color("#52616a") if row%2 else Color("#394b53"))
		var person_positions: Array[Vector3]=[]
		var colors: Array[Color]=[]
		for row in range(12):
			for seat in range(112):
				if seat%28<3 or rng.randf()<.07: continue
				person_positions.append(Vector3(-57.0+seat*1.03+rng.randf_range(-.08,.08),1.20+row*.48,a*(40.0+row*.76)))
				colors.append(palette[rng.randi_range(0,palette.size()-1)])
		for part in range(2):
			var population=MultiMesh.new()
			population.transform_format=MultiMesh.TRANSFORM_3D
			population.mesh=bodies if part==0 else heads
			population.use_colors=true
			population.instance_count=person_positions.size()
			for i in range(person_positions.size()):
				var at=person_positions[i]+Vector3(0,.40 if part==1 else 0.0,0)
				population.set_instance_transform(i,Transform3D(Basis.IDENTITY,at))
				population.set_instance_color(i,colors[i] if part==0 else Color("#c9a182").darkened(float(i%5)*.07))
			var visual=MultiMeshInstance3D.new()
			visual.multimesh=population
			var ink=ShaderMaterial.new()
			ink.shader=preload("res://crowd.gdshader")
			visual.material_override=ink
			visual.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			crowd.append(ink)
			root.add_child(visual)
		for aisle in range(4):
			var x=-56.0+float(aisle)*28.8
			for row in range(12):
				box(root,Vector3(x,.75+row*.48,a*(40.0+row*.76)),Vector3(2.0,.12,.8),Color("#b8ad93"))
		for i in range(8):
			var x=-52.5+15.0*i
			box(root,Vector3(x,.52,a*36.1),Vector3(14.8,1.04,.30),Color("#142a38"))
			box(root,Vector3(x-6.9,.55,a*35.92),Vector3(.34,.98,.04),Color("#9bd54a"))
			var brand=Label3D.new()
			brand.text="QUADRA 90";brand.pixel_size=.0105;brand.font_size=80
			brand.modulate=Color("#e8efdf");brand.outline_size=0
			brand.position=Vector3(x,.54,a*35.92)
			if a==1: brand.rotation.y=PI
			root.add_child(brand)
		box(root,Vector3(0,6.6,a*49.0),Vector3(120,.9,.6),Color("#243541"))
	for side in [-1,1]:
		box(root,Vector3(side*59.5,.32,0),Vector3(1.0,.64,75),Color("#405259"))

func soft_shadow(parent: Node3D,radius: float) -> MeshInstance3D:
	var mesh=PlaneMesh.new()
	mesh.size=Vector2(radius*2.0,radius*2.0)
	var item=instance(parent,mesh,Vector3(0,.025,0),Color.WHITE)
	var ink=ShaderMaterial.new()
	ink.shader=preload("res://shadow_016.gdshader")
	item.material_override=ink
	return item''')
s=swap(s,'''	var m=CapsuleMesh.new();m.radius=.235;m.height=.62;m.radial_segments=10;m.rings=5
	instance(body,m,Vector3(0,.38,0),shirt).scale=Vector3(1.06,1,.70)
	box(body,Vector3(0,.06,0),Vector3(.43,.25,.31),deep)
	globe(body,Vector3(0,.84,0),.146,skin)
	globe(body,Vector3(0,.913,.006),.115,Color("#29211b"))
	var left=leg_rig(p,deep,shirt)
	var right=leg_rig(p,deep,shirt)''','''	var m=CapsuleMesh.new();m.radius=.235;m.height=.63;m.radial_segments=14;m.rings=7
	instance(body,m,Vector3(0,.36,0),shirt).scale=Vector3(1.0,1.0,.67)
	var torso=CylinderMesh.new()
	torso.top_radius=.225;torso.bottom_radius=.172;torso.height=.35;torso.radial_segments=14
	instance(body,torso,Vector3(0,.33,0),shirt).scale=Vector3(1.08,1,.72)
	var hips=globe(body,Vector3(0,.055,0),.223,deep)
	hips.scale=Vector3(1,.53,.73)
	tube(body,Vector3(0,.68,0),.076,.14,skin)
	var collar=tube(body,Vector3(0,.633,0),.109,.035,Color("#e4e9e1"))
	collar.scale.z=.82
	var head=globe(body,Vector3(0,.82,-.014),.137,skin)
	head.scale=Vector3(.86,1.13,.94)
	var hair=globe(body,Vector3(0,.887,.012),.12,Color("#27251f").lightened(float(id%3)*.045))
	hair.scale=Vector3(.96,.65,1.0)
	for ear in [-1.0,1.0]:
		globe(body,Vector3(ear*.116,.82,-.012),.032,skin)
	var chest=box(body,Vector3(-.105,.48,-.165),Vector3(.065,.075,.012),Color("#edf0d9"))
	chest.rotation.x=.12
	var back=Label3D.new()
	back.text=str(id%11+1);back.font_size=48;back.pixel_size=.004
	back.modulate=Color("#f4f3e9");back.outline_size=0
	back.position=Vector3(0,.39,.167)
	body.add_child(back)
	var left=leg_rig(p,deep,shirt,skin,id)
	var right=leg_rig(p,deep,shirt,skin,id)''')
s=swap(s,'''	var base=tube(parent,Vector3(0,.028,0),.53,.014,Color("#183f2c"))
	parts.append({"node":p,"l":left,"r":right,"al":left_arm,"ar":right_arm,"phase":id*.71,"base":base,"number":number,"yaw":0.0,"body":body})''','''	var base=soft_shadow(parent,.69)
	parts.append({"node":p,"l":left,"r":right,"al":left_arm,"ar":right_arm,"phase":id*.71,"base":base,"number":number,"back":back,"yaw":0.0,"body":body})''')
s=block(s,'func leg_rig(','func align_segment(','''func leg_rig(parent: Node3D, shorts: Color, socks: Color, skin: Color,id: int) -> Dictionary:
	var upper=tube(parent,Vector3.ZERO,.099,PoseMath.THIGH,shorts)
	tube(upper,Vector3(0,-.135,0),.084,.12,skin)
	var lower=tube(parent,Vector3.ZERO,.069,PoseMath.SHIN,socks)
	tube(lower,Vector3(0,.145,0),.070,.045,skin)
	tube(lower,Vector3(0,.105,0),.071,.026,Color("#e3e8df"))
	var shoe=globe(parent,Vector3.ZERO,.145,[Color("#f0f1e7"),Color("#222d35"),Color("#d8c54b")][id%3])
	shoe.scale=Vector3(.54,.37,1.12)
	box(shoe,Vector3(0,-.13,0),Vector3(.24,.035,.25),Color("#383c37"))
	return {"upper":upper,"lower":lower,"boot":shoe}''')
s=swap(s,'''	tube(n,Vector3(0,-.12,0),.071,.24,shirt)
	tube(n,Vector3(0,-.32,0),.054,.20,skin)''','''	globe(n,Vector3(0,-.02,0),.088,shirt)
	tube(n,Vector3(0,-.105,0),.073,.21,shirt)
	tube(n,Vector3(0,-.197,0),.074,.029,Color("#e5e8dd"))
	tube(n,Vector3(0,-.315,-.024),.052,.22,skin)
	globe(n,Vector3(0,-.425,-.04),.056,skin)''')
s=swap(s,'''			piece.number.text=str(p.number)''','''			piece.number.text=str(p.number)
			piece.back.text=str(p.number)''')
# Don't change visual ball scale or the contact position in the model.
s=swap(s,'''	sphere_ball.position=Vector3(b.p.x,maxf(.11,b.h),b.p.y)''','''	sphere_ball.position=Vector3(b.p.x,maxf(.1265,b.h),b.p.y)''')
s=swap(s,'''	var framing=camera_plan(u.p,b.p,broadcast,model.state=="goal")
	var focal: Vector3=framing.focal
	var zoom: float=framing.zoom''','''	var framing=camera_plan(u.p,b.p,broadcast,model.state=="goal")
	var focal: Vector3=framing.focal
	if broadcast:
		var distance: float=u.p.distance_to(b.p)
		var weight: float=lerpf(.72,.53,clampf((distance-12.0)/35.0,0.0,1.0))
		var midpoint: Vector2=u.p.lerp(b.p,weight)
		focal=Vector3(clampf(midpoint.x,-50.0,50.0),.5,clampf(midpoint.y,-30.0,30.0))
	var zoom: float=framing.zoom''')
s=block(s,'''	follow=follow.lerp(focal,''','''# 16:9 landscape viewport''','''	var immediate: bool=delta<=0.0 or reduced_motion or broadcast!=previous_broadcast
	if not broadcast:
		follow=Vector3.ZERO
		camera.projection=Camera3D.PROJECTION_ORTHOGONAL
		camera.size=70.0
		camera.position=Vector3(0,58,52)
		camera.look_at(follow)
	else:
		follow=follow.lerp(focal,1.0 if immediate else 1.0-exp(-delta*5.0))
		var aim_distance: float=perspective_distance(focal,u.p,b.p,b.h)
		var safe_distance: float=perspective_distance(follow,u.p,b.p,b.h)
		camera_distance=maxf(safe_distance,lerpf(camera_distance,aim_distance,1.0 if immediate else 1.0-exp(-delta*3.2)))
		camera.projection=Camera3D.PROJECTION_PERSPECTIVE
		camera.fov=BROADCAST_FOV
		camera.position=follow+Vector3(0,sin(ELEVATION),cos(ELEVATION))*camera_distance
		camera.look_at(follow)
	previous_broadcast=broadcast

# Distance to the perspective camera, computed in camera-space. Fit the athlete
# and ball rather than making the entire pitch the default view.
static func perspective_distance(focal: Vector3,user_pos: Vector2,ball_pos: Vector2,ball_h: float) -> float:
	var extent: float=tan(deg_to_rad(BROADCAST_FOV*.5))
	var needed: float=MIN_DISTANCE
	for point in [Vector3(user_pos.x,.1,user_pos.y),Vector3(user_pos.x,2.1,user_pos.y),Vector3(ball_pos.x,maxf(.13,ball_h),ball_pos.y)]:
		var d: Vector3=point-focal
		var toward: float=d.y*sin(ELEVATION)+d.z*cos(ELEVATION)
		var vertical: float=d.y*cos(ELEVATION)-d.z*sin(ELEVATION)
		var horizontal: float=absf(d.x)/(extent*(16.0/9.0)*.74)
		needed=maxf(needed,toward+maxf(horizontal,absf(vertical)/(extent*.72))+1.2)
	return needed

''')
write('pitch_view.gd',s)
write('turf_016.gdshader','''shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
varying vec3 wpos;
float hash2(vec2 p) { return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float noise2(vec2 p) {
	vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
	return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x),f.y);
}
void vertex(){ wpos=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz; }
void fragment(){
	vec2 p=wpos.xz;
	float stripe=mod(floor((p.x+52.5)/7.5),2.0);
	float mottled=noise2(p*.8)*.10+noise2(p*3.0)*.08;
	vec2 fine=p*18.0;
	float detail=1.0-smoothstep(.40,1.6,max(length(dFdx(fine)),length(dFdy(fine))));
	float grain=(noise2(fine)-.5)*.16*detail;
	vec3 grass=mix(vec3(.18,.32,.095),vec3(.215,.36,.112),stripe);
	ALBEDO=grass*(.92+mottled+grain);
	ROUGHNESS=.96;
	SPECULAR=.16;
}''')
write('shadow_016.gdshader','''shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
void fragment(){
	float r=length((UV-vec2(.5))*2.0);
	ALBEDO=vec3(.035,.065,.025);
	ALPHA=.53*(1.0-smoothstep(.1,1.0,r));
}''')
# HUD: hit targets, state machine and gestures are unchanged.
s=read('hud.gd')
s=swap(s,'const BG = Color("#112920")','const BG = Color("#101e2b")')
s=swap(s,'const ACCENT = Color("#dcef83")','const ACCENT = Color("#c9ed68")')
s=block(s,'func button(','func _draw(','''func panel(rect: Rect2,color: Color,radius: int=10,border: Color=Color(1,1,1,.14)) -> void:
	var style=StyleBoxFlat.new()
	style.bg_color=color
	style.set_corner_radius_all(radius)
	style.set_border_width_all(1)
	style.border_color=border
	draw_style_box(style,rect)

func button(rect: Rect2, value: String, selected: bool=false, size: int=19) -> void:
	panel(rect,ACCENT if selected else Color(.05,.10,.15,.88),9,Color(1,1,1,.24))
	center(rect,value,size,BG if selected else INK)

func action_icon(at: Vector2,key: String,col: Color) -> void:
	match key:
		"pass","through":
			var start=at+Vector2(-12,6)
			var end=at+Vector2(12,-6)
			if key=="through":
				draw_arc(at+Vector2(-2,10),18,3.8,5.75,16,col,2.4,true)
			else:
				draw_line(start,end,col,2.8,true)
			draw_line(end,end+Vector2(-9,-1),col,2.4,true)
			draw_line(end,end+Vector2(-4,9),col,2.4,true)
		"shoot":
			draw_circle(at+Vector2(8,4),6,col,false,2.2,true)
			draw_line(at+Vector2(-15,-8),at+Vector2(-2,2),col,3,true)
			draw_line(at+Vector2(-14,0),at+Vector2(-5,7),col,2,true)
		"tackle":
			draw_polyline(PackedVector2Array([at+Vector2(0,-12),at+Vector2(11,-7),at+Vector2(9,5),at+Vector2(0,12),at+Vector2(-9,5),at+Vector2(-11,-7),at+Vector2(0,-12)]),col,2.5,true)
		"switch":
			draw_line(at+Vector2(-12,-5),at+Vector2(12,-5),col,2,true)
			draw_line(at+Vector2(12,-5),at+Vector2(6,-11),col,2,true)
			draw_line(at+Vector2(12,6),at+Vector2(-12,6),col,2,true)
			draw_line(at+Vector2(-12,6),at+Vector2(-6,12),col,2,true)

func action_button(rect: Rect2,key: String,label: String,active: bool) -> void:
	var c: Color={"pass":Color("#208ab9"),"shoot":Color("#c4463b"),"through":Color("#bd9b2e"),"tackle":Color("#319b66"),"switch":Color("#536579")}[key]
	var at=rect.get_center()
	var radius=minf(rect.size.x,rect.size.y)*.49
	draw_circle(at+Vector2(0,3),radius+2,Color(0,0,0,.34),true,-1,true)
	draw_circle(at,radius,c.darkened(.28) if not active else c.lightened(.14),true,-1,true)
	draw_circle(at,radius-2,c.lightened(.27),false,2.3,true)
	draw_circle(at,radius-6,Color(1,1,1,.19),false,1,true)
	action_icon(at+Vector2(0,-8),key,INK)
	center(Rect2(at.x-41,at.y+5,82,22),label,13,INK)''')
s=swap(s,'''	draw_rect(Rect2(16,18,334,86),Color(0.04,.12,.09,.88))
	text_at(Vector2(30,48),"VERDE %d — %d AZUL" % [m.score[0],m.score[1]],26)
	var seconds = floori(m.clock)
	text_at(Vector2(30,79),"%02d:%02d  |  %dº T  |  nº %d" % [floori(seconds/60.0),seconds%60,m.half,m.players[m.user].number],18)
	var energy: float=m.players[m.user].stamina
	draw_rect(Rect2(30,91,210,5),Color(1,1,1,.15))
	draw_rect(Rect2(30,91,210*energy,5),ACCENT if energy>.35 else Color("#e9a078"))
	text_at(Vector2(247,98),"%d%%" % roundi(energy*100),12)''','''	panel(Rect2(16,16,392,76),Color(.04,.075,.12,.94),8)
	center(Rect2(24,21,112,32),"QUADRA 90",19,ACCENT)
	panel(Rect2(139,20,64,34),Color("#146641"),4)
	center(Rect2(139,20,64,34),"VER",19)
	panel(Rect2(207,20,66,34),Color("#f2f4e9"),4)
	center(Rect2(207,20,66,34),"%d – %d" % [m.score[0],m.score[1]],21,BG)
	panel(Rect2(277,20,64,34),Color("#2554a5"),4)
	center(Rect2(277,20,64,34),"AZU",19)
	var seconds = floori(m.clock)
	text_at(Vector2(30,78),"%02d:%02d  ·  %dº T  ·  nº %d" % [floori(seconds/60.0),seconds%60,m.half,m.players[m.user].number],17)
	var energy: float=m.players[m.user].stamina
	draw_rect(Rect2(235,70,112,5),Color(1,1,1,.19))
	draw_rect(Rect2(235,70,112*energy,5),ACCENT if energy>.35 else Color("#e9a078"))
	text_at(Vector2(353,78),"%d%%" % roundi(energy*100),12)''')
s=swap(s,'center(Rect2(365,18,550,42),Model.SCENES[m.scenario],22)','center(Rect2(420,18,490,42),Model.SCENES[m.scenario],20)')
s=swap(s,'''	draw_circle(origin,Touch.RADIUS,Color(.03,.09,.07,.45))
	draw_arc(origin,Touch.RADIUS,0,TAU,40,Color(1,1,1,.55),2,true)
	draw_circle(origin+t.drag.limit_length(Touch.RADIUS),28,Color(.9,.96,.86,.65))''','''	draw_circle(origin,Touch.RADIUS,Color(.03,.09,.12,.38),true,-1,true)
	draw_circle(origin,Touch.RADIUS,Color(1,1,1,.55),false,2.4,true)
	draw_circle(origin,Touch.RADIUS-10,Color(1,1,1,.14),false,1,true)
	var knob=origin+t.drag.limit_length(Touch.RADIUS-14)
	draw_circle(knob+Vector2(0,3),29,Color(0,0,0,.32),true,-1,true)
	draw_circle(knob,28,Color(.87,.94,.91,.85),true,-1,true)
	draw_circle(knob,26,Color.WHITE,false,1.6,true)''')
s=swap(s,'button(Touch.AREAS[k],names[k],t.action==k,15)','action_button(Touch.AREAS[k],k,names[k],t.action==k)')
s=swap(s,'''	draw_rect(radar,Color(.04,.12,.08,.7))
	draw_rect(radar,Color(1,1,1,.35),false)
	draw_line(Vector2(radar.get_center().x,radar.position.y),Vector2(radar.get_center().x,radar.end.y),Color(1,1,1,.3))''','''	panel(radar.grow(6),Color(.025,.075,.09,.72),9)
	draw_rect(radar,Color(1,1,1,.38),false,1)
	draw_line(Vector2(radar.get_center().x,radar.position.y),Vector2(radar.get_center().x,radar.end.y),Color(1,1,1,.38))
	draw_circle(radar.get_center(),13.0,Color(1,1,1,.35),false,1,true)
	draw_rect(Rect2(radar.position.x,radar.position.y+24,34,64),Color(1,1,1,.35),false)
	draw_rect(Rect2(radar.end.x-34,radar.position.y+24,34,64),Color(1,1,1,.35),false)''')
write('hud.gd',s)
assert all(digest(n)==h for n,h in protected.items())
# New test runs both under headless Godot and an actual GL viewport.
write('tests/visual_native_016.gd','''extends SceneTree
const Pitch=preload("res://pitch_view.gd")
const Model=preload("res://match_model.gd")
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
	game.start_scene(0)
	var m=game.model
	var v=game.pitch
	check(v.camera.projection==Camera3D.PROJECTION_PERSPECTIVE,"câmera principal em perspectiva")
	check(v.camera.fov==Pitch.BROADCAST_FOV and v.camera.position.y<25.0,"câmera próxima e baixa no meio-campo")
	var before=m.ball.duplicate(true)
	var score=m.score.duplicate()
	var tick=m.time
	var points=[Vector2(-51,-32),Vector2(-25,-18),Vector2.ZERO,Vector2(25,18),Vector2(51,32)]
	var all_fit=true
	var cases=0
	for u in points:
		for b in points:
			for height in [.13,2.0,5.0]:
				var focal=Vector3((u.x+b.x)*.5,.5,(u.y+b.y)*.5)
				var d=Pitch.perspective_distance(focal,u,b,height)
				v.camera.position=focal+Vector3(0,sin(Pitch.ELEVATION),cos(Pitch.ELEVATION))*d
				v.camera.look_at(focal)
				var viewport_size=root.get_visible_rect().size
				for p in [Vector3(u.x,2.1,u.y),Vector3(b.x,height,b.y)]:
					var screen=v.camera.unproject_position(p)
					all_fit=all_fit and not v.camera.is_position_behind(p) and Rect2(Vector2.ZERO,viewport_size).has_point(screen)
				cases+=1
	check(all_fit,"75 combinações: atleta e bola no enquadramento")
	check(before==m.ball and score==m.score and tick==m.time,"câmera não modifica o jogo")
	v.broadcast=false;v.sync(m,0.0)
	check(v.camera.projection==Camera3D.PROJECTION_ORTHOGONAL,"visão tática preservada")
	v.broadcast=true;v.sync(m,0.0)
	check(v.camera.projection==Camera3D.PROJECTION_PERSPECTIVE,"retorno à transmissão")
	check(v.parts.size()==22,"22 rigs em campo")
	check(v.parts[0].has("back"),"numeração de uniforme")
	if DisplayServer.get_name()!="headless":
		# Capture from the actual game scene, not a concept or mockup.
		DirAccess.make_dir_recursive_absolute("user://visual_016")
		game.set_physics_process(false)
		for i in [0,1,3,5]:
			game.start_scene(i)
			for frame in range(4): await process_frame
			await RenderingServer.frame_post_draw
			var img=root.get_texture().get_image()
			var ok=img!=null and img.get_width()>0 and img.save_png("user://visual_016/cena_%d.png" % i)==OK
			check(ok,"captura real da cena %d" % i)
		v.broadcast=false;v.sync(m,0.0)
		for frame in range(3): await process_frame
		await RenderingServer.frame_post_draw
		var wide=root.get_texture().get_image()
		check(wide!=null and wide.save_png("user://visual_016/tatica.png")==OK,"captura tática")
		print("VISUAL_DIR ",ProjectSettings.globalize_path("user://visual_016"))
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
''')
validator=ROOT/'Validar_e_Exportar.py'
v=validator.read_text(encoding='utf-8').replace('0.1.5','0.1.6')
v=swap(v,"'native_015.gd']","'native_015.gd','visual_native_016.gd']")
validator.write_text(v,encoding='utf-8')
print('0.1.6 materializada; modelo, gestos, áudio, física e replay preservados por SHA-256.')
