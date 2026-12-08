#!/usr/bin/env python3
"""0.2.0 C: original skinned athlete, locomotion and arena shell.
No external assets. Apply after B; this is a visual prototype, not a licensed likeness.
"""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
protected={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['match_model.gd','touch_input.gd','context_020.gd','goal_replay.gd','presentation.gd','project.godot','export_presets.cfg','pose_math.gd']}
avatar='''extends Node3D
# Original mathematical geometry. All coordinates in metres; front is -Z.
# One skinned surface per athlete; separate garment shells, continuous weighted limbs.
const THIGH=.39
const SHIN=.39
const BONES=["root","body","leg_l","shin_l","foot_l","leg_r","shin_r","foot_r","arm_l","forearm_l","arm_r","forearm_r","head"]
var skeleton: Skeleton3D
var visual: MeshInstance3D
var rest_points: Array[Vector3]=[]
var tool: SurfaceTool
var body_width: float=1.0
var face_width: float=1.0

func pose_bone(id: int, at: Vector3, basis: Basis=Basis.IDENTITY) -> void:
	skeleton.set_bone_pose_position(id,at)
	skeleton.set_bone_pose_rotation(id,basis.orthonormalized().get_rotation_quaternion())

func setup(athlete_id: int, shirt: Color, shorts: Color, skin_color: Color) -> void:
	body_width=.95+float(athlete_id%5)*.025
	face_width=.94+float(athlete_id%4)*.035
	skeleton=Skeleton3D.new()
	skeleton.name="Skeleton"
	add_child(skeleton)
	rest_points=[Vector3.ZERO,Vector3(0,.80,0),
		Vector3(-.13,.80,0),Vector3(-.13,.41,0),Vector3(-.13,.02,0),
		Vector3(.13,.80,0),Vector3(.13,.41,0),Vector3(.13,.02,0),
		Vector3(-.26,1.36,0),Vector3(-.26,1.13,0),Vector3(.26,1.36,0),Vector3(.26,1.13,0),Vector3(0,1.53,0)]
	var binding=Skin.new()
	for i in range(BONES.size()):
		skeleton.add_bone(BONES[i])
		if i>0: skeleton.set_bone_parent(i,0)
		var rest=Transform3D(Basis.IDENTITY,rest_points[i])
		skeleton.set_bone_rest(i,rest)
		pose_bone(i,rest_points[i])
		binding.add_bind(i,rest.affine_inverse())
	tool=SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Profile rows: y, centre x/z, horizontal/depth radii, colour, joint A/B, B weight.
	var trim: Color=shirt.lightened(.27)
	var hair: Color=[Color("#231e1b"),Color("#392c24"),Color("#564034"),Color("#19191c")][athlete_id%4]
	var boot: Color=[Color("#e4e4dc"),Color("#202a30"),Color("#d3bd3b"),Color("#a34b36")][athlete_id%4]
	var w: float=body_width
	loft([
		[.73,0,0,.15*w,.102,shorts,1,1,0.0],[.80,0,0,.205*w,.136,shorts,1,1,0.0],
		[.94,0,0,.181*w,.126,shirt,1,1,0.0],[1.06,0,0,.174*w,.119,shirt,1,1,0.0],
		[1.19,0,0,.211*w,.134,shirt,1,1,0.0],[1.32,0,.008,.244*w,.141,shirt,1,1,0.0],
		[1.40,0,.006,.208*w,.110,shirt,1,1,0.0],[1.46,0,0,.095,.076,trim,1,1,0.0],
		[1.47,0,0,.065,.055,trim,1,1,0.0]],16)
	loft([[1.43,0,0,.067,.058,skin_color,1,12,.1],[1.50,0,0,.061,.056,skin_color,1,12,.65],[1.55,0,0,.066,.058,skin_color,12,12,0.0]],12)
	var f: float=face_width
	loft([[1.52,0,-.018,.031,.035,skin_color,12,12,0.0],
		[1.55,0,-.026,.067*f,.068,skin_color,12,12,0.0],
		[1.61,0,-.012,.089*f,.091,skin_color,12,12,0.0],
		[1.68,0,.001,.096*f,.099,skin_color,12,12,0.0],
		[1.74,0,.009,.079*f,.082,skin_color,12,12,0.0],
		[1.78,0,.010,.026,.032,skin_color,12,12,0.0]],16)
	# Hair cap and understated stylized facial silhouette; no real person's likeness.
	loft([[1.688,0,.012,.097*f,.098,hair,12,12,0.0],
		[1.745,0,.007,.088*f,.093,hair,12,12,0.0],
		[1.785+float(athlete_id%3)*.008,0,.007,.050,.060,hair,12,12,0.0],
		[1.798+float(athlete_id%3)*.008,0,.009,.005,.007,hair,12,12,0.0]],16)
	ellipsoid(Vector3(0,1.635,-.101),Vector3(.020,.033,.028),skin_color,12,10)
	for side in [-1.0,1.0]:
		ellipsoid(Vector3(side*.095*f,1.643,.008),Vector3(.016,.034,.024),skin_color,12,10)
		# Eyes are small, abstract features; no identity textures.
		ellipsoid(Vector3(side*.038,1.673,-.090),Vector3(.010,.0045,.0045),Color("#302924"),12,8)
		var leg: int=2 if side<0 else 5
		var arm: int=8 if side<0 else 10
		var x: float=side*.13
		# Weighted rings around the knee, including a continuous calf and thigh.
		loft([[.015,x,0,.040,.045,shirt,leg+2,leg+1,.25],
			[.11,x,0,.047,.053,shirt,leg+1,leg+2,.10],
			[.24,x,.012,.071,.075,shirt,leg+1,leg+1,0.0],
			[.32,x,.008,.062,.066,trim,leg+1,leg+1,0.0],
			[.36,x,0,.055,.059,skin_color,leg+1,leg,.18],
			[.41,x,-.004,.065,.067,skin_color,leg,leg+1,.50],
			[.47,x,0,.075,.080,skin_color,leg,leg+1,.15],
			[.54,x,0,.087,.087,shorts,leg,leg,0.0],
			[.64,x,.004,.104,.106,shorts,leg,leg,0.0],
			[.76,x*.82,0,.110,.109,shorts,leg,1,.2],
			[.83,x*.76,0,.084,.088,shorts,leg,1,.65]],12)
		ellipsoid(Vector3(x,-.025,-.065),Vector3(.065,.053,.145),boot,leg+2,12)
		ellipsoid(Vector3(x,-.062,-.065),Vector3(.064,.015,.137),Color("#252b2a"),leg+2,12)
		x=side*.26
		loft([[.91,x,0,.035,.034,skin_color,arm+1,arm+1,0.0],
			[1.02,x,0,.046,.048,skin_color,arm+1,arm+1,0.0],
			[1.10,x,0,.049,.052,skin_color,arm+1,arm,.25],
			[1.13,x,0,.054,.055,skin_color,arm,arm+1,.50],
			[1.18,x,0,.058,.061,skin_color,arm,arm+1,.12],
			[1.23,x,0,.070,.074,trim,arm,arm,0.0],
			[1.30,x,0,.077,.078,shirt,arm,arm,0.0],
			[1.36,x,0,.077,.077,shirt,arm,1,.20],
			[1.405,x*.91,0,.030,.041,shirt,arm,1,.70]],12)
		ellipsoid(Vector3(x,.884,-.008),Vector3(.039,.064,.031),skin_color,arm+1,10)
	# One vertex-coloured material per athlete, no copied textures.
	visual=MeshInstance3D.new()
	visual.name="DeformableMesh"
	visual.mesh=tool.commit()
	tool=null
	var material=StandardMaterial3D.new()
	material.vertex_color_use_as_albedo=true
	material.roughness=.78
	material.cull_mode=BaseMaterial3D.CULL_DISABLED
	visual.material_override=material
	visual.skin=binding
	add_child(visual)
	visual.skeleton=visual.get_path_to(skeleton)
	visual.custom_aabb=AABB(Vector3(-1.5,-.2,-1.5),Vector3(3,2.8,3))
	visual.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON

func ellipsoid(at: Vector3, radius: Vector3, color: Color, bone: int, steps: int) -> void:
	var rings: Array=[]
	for i in range(9):
		var angle: float=-PI*.5+PI*float(i)/8.0
		var r: float=maxf(.015,cos(angle))
		rings.append([at.y+radius.y*sin(angle),at.x,at.z,radius.x*r,radius.z*r,color,bone,bone,0.0])
	loft(rings,steps)

func loft(rows: Array, segments: int) -> void:
	for r in range(rows.size()-1):
		for i in range(segments):
			var a: float=TAU*float(i)/segments
			var b: float=TAU*float(i+1)/segments
			put_vertex(rows,r,a);put_vertex(rows,r,b);put_vertex(rows,r+1,b)
			put_vertex(rows,r,a);put_vertex(rows,r+1,b);put_vertex(rows,r+1,a)

func put_vertex(rows: Array, r: int, a: float) -> void:
	var q: Array=rows[r]
	var before: Array=rows[maxi(0,r-1)]
	var after: Array=rows[mini(rows.size()-1,r+1)]
	var dy: float=maxf(.001,float(after[0])-float(before[0]))
	var drx: float=(float(after[3])-float(before[3]))/dy
	var drz: float=(float(after[4])-float(before[4]))/dy
	var c: float=cos(a)
	var s: float=sin(a)
	var normal: Vector3=Vector3(c/maxf(.002,q[3]),-c*c*drx/maxf(.002,q[3])-s*s*drz/maxf(.002,q[4]),s/maxf(.002,q[4])).normalized()
	var weight: float=q[8]
	tool.set_normal(normal)
	tool.set_color(q[5])
	tool.set_bones(PackedInt32Array([int(q[6]),int(q[7]),0,0]))
	tool.set_weights(PackedFloat32Array([1.0-weight,weight,0.0,0.0]))
	tool.add_vertex(Vector3(q[1]+q[3]*c,q[0],q[2]+q[4]*s))

static func cycle_length(speed: float) -> float:
	return lerpf(1.15,2.45,smoothstep(1.2,7.7,speed))

static func gait(phase: float,speed: float,side: float) -> Vector3:
	var blend: float=smoothstep(.05,1.1,speed)
	var cycle: float=fposmod(phase/TAU+(0.5 if side>0 else 0.0),1.0)
	var stance: float=lerpf(.60,.32,smoothstep(1.6,7.7,speed))
	var travel: float=minf(.76,cycle_length(speed)*stance)*blend
	var z: float
	var h: float=.10
	if cycle<stance:
		z=lerpf(-travel*.5,travel*.5,cycle/stance)
	else:
		var t: float=(cycle-stance)/(1.0-stance)
		z=lerpf(travel*.5,-travel*.5,smoothstep(0.0,1.0,t))
		h+=sin(PI*t)*lerpf(.10,.24,clampf(speed/7.7,0.0,1.0))*blend
	return Vector3(side*.13,h,z)

func sync_pose(piece: Dictionary,speed: float) -> void:
	var body: Transform3D=piece.body.transform
	pose_bone(1,body.origin,body.basis)
	var neck: Vector3=body*Vector3(0,.73,0)
	pose_bone(12,neck,body.basis)
	for n in range(2):
		var leg: Dictionary=piece.l if n==0 else piece.r
		var index: int=2+n*3
		var upper: MeshInstance3D=leg.upper
		var lower: MeshInstance3D=leg.lower
		var d1: Vector3=upper.transform.basis.y.normalized()
		var d2: Vector3=lower.transform.basis.y.normalized()
		var hip: Vector3=upper.position-d1*THIGH*.5
		var knee: Vector3=lower.position-d2*SHIN*.5
		var ankle: Vector3=lower.position+d2*SHIN*.5
		pose_bone(index,hip,Basis(Quaternion(Vector3.DOWN,d1)))
		pose_bone(index+1,knee,Basis(Quaternion(Vector3.DOWN,d2)))
		pose_bone(index+2,ankle,Basis(Vector3.UP,leg.boot.rotation.y))
		var arm: Node3D=piece.al if n==0 else piece.ar
		var a: Transform3D=body*arm.transform
		var elbow: Vector3=a*Vector3(0,-.23,0)
		var flex: float=clampf(.18+speed*.065+absf(arm.rotation.x)*.5,.12,.95)
		pose_bone(8+n*2,a.origin,a.basis)
		pose_bone(9+n*2,elbow,a.basis*Basis(Vector3.RIGHT,flex))
'''
s=read('pitch_view.gd')
s=swap(s,'const PoseMath=preload("res://pose_math.gd")','const PoseMath=preload("res://pose_math.gd")\nconst Avatar020=preload("res://avatar_020.gd")')
s=swap(s,'\tbuild_stands(root)\n\tapply_quality(quality_tier)','\tbuild_stands(root)\n\tbuild_arena_details(root)\n\tapply_quality(quality_tier)')
s=swap(s,'\tsun.light_energy=1.14','\tsun.light_energy=1.14\n\tsun.shadow_enabled=true\n\tsun.directional_shadow_max_distance=88.0')
s=swap(s,'\tparts.append({"node":p,','''	var avatar=Avatar020.new()
	avatar.name="Athlete%02d" % id
	p.add_child(avatar)
	avatar.setup(id,shirt,deep,skin)
	for child in body.get_children():
		if child is Node3D and not child is Label3D:
			child.hide()
	for limb in [left,right]:
		for key in ["upper","lower","boot"]:
			limb[key].hide()
	parts.append({"avatar":avatar,"node":p,''')
s=swap(s,'piece.phase=fmod(piece.phase+delta*speed*2.25,TAU)','piece.phase=fmod(piece.phase+delta*speed*TAU/Avatar020.cycle_length(speed),TAU)')
s=swap(s,'PoseMath.gait(piece.phase,speed,-1.0)','Avatar020.gait(piece.phase,speed,-1.0)')
s=swap(s,'PoseMath.gait(piece.phase,speed,1.0)','Avatar020.gait(piece.phase,speed,1.0)')
s=swap(s,'\t\tapply_leg(piece.r,Vector3(.13,.80,0),right,r_heading)','\t\tapply_leg(piece.r,Vector3(.13,.80,0),right,r_heading)\n\t\tpiece.avatar.sync_pose(piece,speed)')
s=swap(s,'func soft_shadow(parent: Node3D,radius: float) -> MeshInstance3D:','''# A fictional modular arena: service concourse, roof ribs and corner entrances.
# These additions are outside the touchlines and do not change collision geometry.
func build_arena_details(root: Node3D) -> void:
	var concrete=Color("#69757a")
	var roof=Color("#344854")
	var steel=Color("#a2acac")
	for side in [-1.0,1.0]:
		box(root,Vector3(0,6.25,side*52.0),Vector3(122,1.25,2.4),concrete)
		box(root,Vector3(0,9.3,side*55.0),Vector3(122,.30,4.0),roof)
		for i in range(13):
			var x: float=-60.0+10.0*i
			box(root,Vector3(x,7.6,side*55.9),Vector3(.40,3.4,.40),steel)
			box(root,Vector3(x,9.0,side*54.0),Vector3(.25,.28,4.6),steel)
		for i in range(4):
			var x: float=-45.0+30.0*i
			box(root,Vector3(x,6.7,side*50.65),Vector3(3.1,1.7,.14),Color("#202d34"))
		box(root,Vector3(side*71.0,5.4,0),Vector3(2.0,1.25,88),concrete)
		box(root,Vector3(side*73.5,8.5,0),Vector3(4.0,.26,88),roof)
		for i in range(9):
			box(root,Vector3(side*74.3,6.9,-42.0+10.5*i),Vector3(.38,3.2,.38),steel)
	# Dugouts on the far sideline, neutral colours and original design.
	for x in [-12.0,12.0]:
		box(root,Vector3(x,.25,-36.95),Vector3(8.0,.50,1.05),Color("#46545d"))
		box(root,Vector3(x,1.75,-37.4),Vector3(8.0,.14,1.4),Color("#8295a2"))
		for j in range(7):
			box(root,Vector3(x-3.0+j,.62,-36.9),Vector3(.55,.35,.55),Color("#264753"))
		for j in [-1.0,1.0]:
			box(root,Vector3(x+j*3.95,.95,-37.45),Vector3(.10,1.7,.10),steel)

func soft_shadow(parent: Node3D,radius: float) -> MeshInstance3D:''')
# Preserve existing visual + match tests. Add explicit avatar geometry and close-up checks.
test='''extends SceneTree
const Avatar=preload("res://avatar_020.gd")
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
	game.start_scene(3)
	var view=game.pitch
	var m=game.model
	var valid: bool=view.parts.size()==22
	var geometry: bool=true
	var weights_ok: bool=true
	for piece in view.parts:
		var a=piece.avatar
		valid=valid and a.skeleton.get_bone_count()==13 and a.visual.skin.get_bind_count()==13 and not piece.l.upper.visible
		var arrays: Array=a.visual.mesh.surface_get_arrays(0)
		var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var weights: PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS]
		var bones: PackedInt32Array=arrays[Mesh.ARRAY_BONES]
		geometry=geometry and vertices.size()>1500 and vertices.size()<18000 and vertices.size()%3==0
		weights_ok=weights_ok and weights.size()==vertices.size()*4 and bones.size()==weights.size()
		for j in range(0,weights.size(),4):
			weights_ok=weights_ok and absf(weights[j]+weights[j+1]+weights[j+2]+weights[j+3]-1.0)<.001 and bones[j]>=0 and bones[j]<13
	check(valid,"22 atletas fictícios com esqueleto e pele vinculada")
	check(geometry,"geometria original dentro do orçamento provisório")
	check(weights_ok,"pesos normalizados e índices válidos")
	var first=view.parts[m.user]
	var prior: Vector3=first.avatar.skeleton.get_bone_pose_position(3)
	m.players[m.user].v=Vector2(7,0)
	view.sync(m,.16)
	check(first.avatar.skeleton.get_bone_pose_position(3).distance_to(prior)>.001,"locomoção move articulações da malha")
	var gait_ok: bool=true
	for i in range(360):
		var ph: float=TAU*i/360.0
		var p: Vector3=Avatar.gait(ph,7.7,-1.0)
		gait_ok=gait_ok and p.y>=.10 and absf(p.z)<=.39
	check(gait_ok,"passadas limitadas e apoio no solo")
	if DisplayServer.get_name()!="headless":
		DirAccess.make_dir_recursive_absolute("user://avatar_020")
		game.hud.hide()
		game.set_process(false)
		var at: Vector3=first.node.position
		view.camera.position=at+Vector3(2.8,1.4,-3.3)
		view.camera.look_at(at+Vector3(0,.93,0))
		for i in range(4): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://avatar_020/atleta.png")==OK,"captura real aproximada")
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
'''
v=(P.parent/'Validar_e_Exportar.py').read_text(encoding='utf8')
v=swap(v,"'native_020b.gd']","'native_020b.gd','native_020c.gd']")
(P/'avatar_020.gd').write_text(avatar,encoding='utf8')
(P/'pitch_view.gd').write_text(s,encoding='utf8')
(P/'tests/native_020c.gd').write_text(test,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
assert all(hashlib.sha256((P/n).read_bytes()).hexdigest()==h for n,h in protected.items())
print("0.2.0-dev C: original skinned avatar and arena shell, no APK.")
