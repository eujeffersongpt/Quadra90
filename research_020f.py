#!/usr/bin/env python3
"""0.2.0 F: CC0-derived fictional heads, mesh LODs, arena, ball and render budgets."""
from pathlib import Path
import json, shutil
R=Path(__file__).resolve().parent
P=R/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
def block(s,a,b,new):
    assert s.count(a)==1 and s.count(b)==1,(a,b)
    return s[:s.index(a)]+new.rstrip()+'\n\n'+s[s.index(b,s.index(a)):]
asset=R/'assets/fictional_head_020.json'
data=json.loads(asset.read_text(encoding='utf8'))
assert data['license']=='CC0-1.0' and data['source_blob']=='d26635e9326e3cca30778fd7b9c00062b03cce09'
for level in ['high','low']:
    d=data[level]
    assert len(d['positions'])==len(d['normals']) and len(d['positions'])%3==0
    assert len(d['indices'])%3==0 and min(d['indices'])>=0 and max(d['indices'])<len(d['positions'])//3
changes={}
s=read('avatar_020.gd')
s=swap(s,'var face_width: float=1.0','''var face_width: float=1.0
var high_mesh: ArrayMesh
var low_mesh: ArrayMesh
var using_low: bool=false
var detail_factor: float=1.0
static var head_data: Dictionary={}

func update_lod(distance: float,tier: int) -> void:
	var threshold: float=[22.0,34.0,44.0][clampi(tier,0,2)]
	var want_low: bool=distance>threshold+( -2.0 if using_low else 2.0 )
	if want_low!=using_low:
		using_low=want_low
		visual.mesh=low_mesh if using_low else high_mesh
	visual.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON if tier>0 and distance<58.0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF''')
# Separate building from binding; produce indexed high and low meshes on one rig.
a=s.index('\ttool=SurfaceTool.new()\n\ttool.begin')
b=s.index('\t# One vertex-coloured material per athlete',a)
geometry=s[a:b]
# Replace only the abstract head shell, keeping the neck and original kit.
head_a=geometry.index('\tvar f: float=face_width')
head_b=geometry.index('\tfor side in [-1.0,1.0]:',head_a)
geometry=geometry[:head_a]+'\tadd_anatomical_head(skin_color,hair,athlete_id,low)\n'+geometry[head_b:]
geometry=swap(geometry,'\t\tellipsoid(Vector3(side*.095*f,1.643,.008),Vector3(.016,.034,.024),skin_color,12,10)\n\t\t# Eyes are small, abstract features; no identity textures.\n\t\tellipsoid(Vector3(side*.038,1.673,-.090),Vector3(.010,.0045,.0045),Color("#302924"),12,8)\n','')
s=s[:a]+'''	high_mesh=build_mesh(athlete_id,shirt,shorts,skin_color,false)
	low_mesh=build_mesh(athlete_id,shirt,shorts,skin_color,true)
'''+s[b:]
s=swap(s,'visual.mesh=tool.commit()\n\ttool=null','visual.mesh=high_mesh')
s=swap(s,'func ellipsoid(at: Vector3, radius: Vector3, color: Color, bone: int, steps: int) -> void:', '''func build_mesh(athlete_id: int,shirt: Color,shorts: Color,skin_color: Color,low: bool) -> ArrayMesh:
	detail_factor=.55 if low else 1.0
'''+geometry+'''	tool.index()
	var result: ArrayMesh=tool.commit()
	tool=null
	return result

# Anatomical geometry derived from MakeHuman hm08, CC0 1.0; see asset manifest.
# This is a generic sculpted base, not a scan or likeness of an athlete.
func add_anatomical_head(skin_color: Color,hair: Color,athlete_id: int,low: bool) -> void:
	if head_data.is_empty():
		var raw: Variant=JSON.parse_string(FileAccess.get_file_as_string("res://fictional_head_020.json"))
		assert(raw is Dictionary)
		head_data=raw
	var d: Dictionary=head_data.low if low else head_data.high
	var jaw: float=.95+float(athlete_id%6)*.023
	var depth: float=.96+float((athlete_id*3)%5)*.02
	for index in d.indices:
		var i: int=int(index)*3
		var p=Vector3(d.positions[i],d.positions[i+1],d.positions[i+2])
		var n=Vector3(d.normals[i],d.normals[i+1],d.normals[i+2])
		var width: float=face_width*lerpf(jaw,1.0,smoothstep(1.56,1.72,p.y))
		p.x*=width
		p.z*=depth
		n=Vector3(n.x/maxf(.1,width),n.y,n.z/maxf(.1,depth)).normalized()
		# Original hairline and complexion; all variations are synthetic.
		var threshold: float=lerpf(1.66,1.745,smoothstep(-.035,.085,-p.z))+float(athlete_id%3)*.006
		var is_hair: bool=p.y>threshold
		var col: Color=hair if is_hair else skin_color
		if is_hair: p+=n*.002
		else:
			var warmth: float=.03*maxf(0.0,-n.z)+.018*absf(n.x)
			col=col.lightened(warmth)
		tool.set_normal(n)
		tool.set_color(col)
		tool.set_bones(PackedInt32Array([12,0,0,0]))
		tool.set_weights(PackedFloat32Array([1.0,0.0,0.0,0.0]))
		tool.add_vertex(p)
	for side in [-1.0,1.0]:
		var eye=Vector3(side*.035*face_width,1.646,-.071*depth)
		ellipsoid(eye,Vector3(.014,.012,.018),Color("#e0dcd0"),12,10)
		ellipsoid(eye+Vector3(0,0,-.015),Vector3(.006,.006,.005),Color("#35312b"),12,8)

func ellipsoid(at: Vector3, radius: Vector3, color: Color, bone: int, steps: int) -> void:''')
s=swap(s,'\tfor i in range(9):\n\t\tvar angle: float=-PI*.5+PI*float(i)/8.0','\tvar ring_count: int=5 if detail_factor<.8 else 9\n\tfor i in range(ring_count):\n\t\tvar angle: float=-PI*.5+PI*float(i)/float(ring_count-1)')
s=swap(s,'func loft(rows: Array, segments: int) -> void:\n\tfor r','func loft(rows: Array, segments: int) -> void:\n\tsegments=maxi(6,roundi(float(segments)*detail_factor))\n\tfor r')
s=swap(s,'tool.set_color(q[5])','''var col: Color=q[5]
	# Subtle original jersey side panels and shading; never use real club kits.
	if int(q[6])==1 and float(q[0])>.92 and float(q[0])<1.44:
		col=col.darkened(.16*smoothstep(.62,.96,absf(c)))
	tool.set_color(col)''')
changes['avatar_020.gd']=s
# Generic black/white football: an original truncated-icosahedron construction.
changes['ball_visual_020.gd']='''extends RefCounted
const R=.1265
static func make_mesh() -> ArrayMesh:
	var phi: float=(1.0+sqrt(5.0))*.5
	var verts: Array[Vector3]=[]
	for a in [-1.0,1.0]:
		for b in [-phi,phi]:
			verts.append(Vector3(0,a,b).normalized())
			verts.append(Vector3(a,b,0).normalized())
			verts.append(Vector3(b,0,a).normalized())
	var neighbors: Array=[]
	for i in range(verts.size()):
		var list: Array[int]=[]
		for j in range(verts.size()):
			if i!=j and verts[i].distance_to(verts[j])<1.1: list.append(j)
		neighbors.append(list)
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(verts.size()):
		var points: Array[Vector3]=[]
		for j in neighbors[i]:
			points.append(verts[i].lerp(verts[j],1.0/3.0).normalized())
		add_panel(st,points,Color("#283439"))
	for i in range(verts.size()):
		for j in range(i+1,verts.size()):
			if j not in neighbors[i]: continue
			for k in range(j+1,verts.size()):
				if k not in neighbors[i] or k not in neighbors[j]: continue
				var points: Array[Vector3]=[
					verts[i].lerp(verts[j],1.0/3.0).normalized(),verts[j].lerp(verts[i],1.0/3.0).normalized(),
					verts[j].lerp(verts[k],1.0/3.0).normalized(),verts[k].lerp(verts[j],1.0/3.0).normalized(),
					verts[k].lerp(verts[i],1.0/3.0).normalized(),verts[i].lerp(verts[k],1.0/3.0).normalized()]
				add_panel(st,points,Color("#f2f0e6"))
	st.index()
	return st.commit()

static func add_panel(st: SurfaceTool,points: Array[Vector3],color: Color) -> void:
	var centre: Vector3=Vector3.ZERO
	for p in points: centre+=p
	centre=centre.normalized()
	var u: Vector3=(points[0]-centre*points[0].dot(centre)).normalized()
	var v: Vector3=centre.cross(u)
	points.sort_custom(func(a: Vector3,b: Vector3)->bool: return atan2(a.dot(v),a.dot(u))>atan2(b.dot(v),b.dot(u)))
	for i in range(points.size()):
		var a: Vector3=points[i]
		var b: Vector3=points[(i+1)%points.size()]
		var ab: Vector3=(a+b).normalized()
		var ac: Vector3=(a+centre).normalized()
		var bc: Vector3=(b+centre).normalized()
		triangle(st,centre,ac,bc,color)
		triangle(st,ac,a,ab,color)
		triangle(st,bc,ab,b,color)
		triangle(st,ac,ab,bc,color)

static func triangle(st: SurfaceTool,a: Vector3,b: Vector3,c: Vector3,color: Color) -> void:
	for p in [a,b,c]:
		st.set_normal(p)
		st.set_color(color)
		st.add_vertex(p*R)
'''
s=read('pitch_view.gd')
s=swap(s,'const Avatar020=preload("res://avatar_020.gd")','const Avatar020=preload("res://avatar_020.gd")\nconst BallVisual020=preload("res://ball_visual_020.gd")')
s=swap(s,'var quality_tier: int=2','var quality_tier: int=2\nvar sun_light: DirectionalLight3D')
s=swap(s,'var sun=DirectionalLight3D.new()\n\tsun.rotation_degrees','var sun=DirectionalLight3D.new()\n\tsun_light=sun\n\tsun.rotation_degrees')
s=swap(s,'sun.directional_shadow_max_distance=88.0','sun.directional_shadow_max_distance=72.0\n\tsun.shadow_enabled=quality_tier>0')
s=swap(s,'\tquality_tier=clampi(tier,0,2)\n\tif is_instance_valid(grass_material):','\tquality_tier=clampi(tier,0,2)\n\tif is_instance_valid(sun_light):\n\t\tsun_light.shadow_enabled=quality_tier>0\n\t\tsun_light.directional_shadow_max_distance=48.0 if quality_tier==1 else 72.0\n\tif is_instance_valid(grass_material):')
a=s.index('\tsphere_ball=globe(root,Vector3.ZERO,.1265')
b=s.index('\tshadow_ball=soft_shadow(root,.31)',a)
s=s[:a]+'''	sphere_ball=instance(root,BallVisual020.make_mesh(),Vector3.ZERO,Color.WHITE)
	var ball_material=StandardMaterial3D.new()
	ball_material.vertex_color_use_as_albedo=true
	ball_material.roughness=.62
	ball_material.cull_mode=BaseMaterial3D.CULL_DISABLED
	sphere_ball.material_override=ball_material
'''+s[b:]
s=swap(s,'mesh.inner_radius=.62;mesh.outer_radius=.71','mesh.inner_radius=.43;mesh.outer_radius=.50')
s=swap(s,'number.position=Vector3(0,2.12,0);number.font_size=30','number.position=Vector3(0,1.96,0);number.font_size=30')
s=swap(s,'number.pixel_size=.016;number.billboard','number.pixel_size=.010;number.billboard')
s=swap(s,'\tprevious_broadcast=broadcast\n','''	for piece in parts:
		if piece.node.visible:
			piece.avatar.update_lod(camera.position.distance_to(piece.node.position),quality_tier)
	previous_broadcast=broadcast
''')
s=block(s,'func build_arena_details(root: Node3D) -> void:','func soft_shadow(parent: Node3D,radius: float) -> MeshInstance3D:', '''func build_arena_details(root: Node3D) -> void:
	var concrete=Color("#73818a")
	var dark=Color("#283c4b")
	var roof=Color("#405866")
	var steel=Color("#aab5bb")
	for side in [-1.0,1.0]:
		# Original upper deck, continuous fascia and rear roof only. No real arena.
		box(root,Vector3(0,6.35,side*51.0),Vector3(122,1.15,2.2),concrete)
		box(root,Vector3(0,7.05,side*51.0),Vector3(122,.42,.18),dark)
		for r in range(7):
			box(root,Vector3(0,6.95+r*.53,side*(52.6+r*.83)),Vector3(122,.66,.87),concrete.darkened(.12 if r%2==0 else .0))
		box(root,Vector3(0,12.6,side*59.4),Vector3(122,.32,4.5),roof)
		box(root,Vector3(0,11.9,side*61.4),Vector3(122,1.0,.40),dark)
		for i in range(13):
			var x: float=-60.0+10.0*i
			box(root,Vector3(x,10.0,side*61.2),Vector3(.38,5.1,.38),steel)
			box(root,Vector3(x,12.35,side*59.4),Vector3(.28,.34,4.6),steel)
		for i in range(4):
			var x: float=-45.0+30.0*i
			box(root,Vector3(x,6.9,side*50.4),Vector3(3.0,1.45,.12),dark)
		box(root,Vector3(side*70.4,5.4,0),Vector3(1.2,1.15,88),concrete)
		for r in range(6):
			box(root,Vector3(side*(71.6+r*.83),6.0+r*.52,0),Vector3(.88,.65,88),concrete.darkened(.12 if r%2==0 else .0))
		box(root,Vector3(side*78.5,11.7,0),Vector3(4.3,.30,88),roof)
		for i in range(9):
			box(root,Vector3(side*80.3,9.2,-42.0+10.5*i),Vector3(.35,5.0,.35),steel)
		upper_crowd(root,side,false)
		upper_crowd(root,side,true)
	for x in [-12.0,12.0]:
		box(root,Vector3(x,.25,-36.95),Vector3(8.0,.50,1.05),dark)
		box(root,Vector3(x,1.75,-37.4),Vector3(8.0,.14,1.4),Color("#8295a2"))
		for j in range(7):
			box(root,Vector3(x-3.0+j,.62,-36.9),Vector3(.55,.35,.55),Color("#264753"))
		for j in [-1.0,1.0]:
			box(root,Vector3(x+j*3.95,.95,-37.45),Vector3(.10,1.7,.10),steel)

func upper_crowd(root: Node3D,side: float,endline: bool) -> void:
	var rng=RandomNumberGenerator.new()
	rng.seed=902060+int(side)*11+(37 if endline else 0)
	var seats: Array[Vector3]=[]
	var colors: Array[Color]=[]
	var palette=[Color("#e7dfd3"),Color("#225b47"),Color("#244e79"),Color("#6c7181"),Color("#b7a086"),Color("#5f4a49")]
	var count: int=76 if endline else 104
	var rows: int=6 if endline else 7
	for r in range(rows):
		for j in range(count):
			if j%26<3 or rng.randf()<.19: continue
			var across: float=(float(j)-float(count-1)*.5)*1.08
			var at: Vector3=Vector3(side*(71.6+r*.83),6.92+r*.52,across) if endline else Vector3(across,7.88+r*.53,side*(52.6+r*.83))
			seats.append(at)
			colors.append(palette[rng.randi_range(0,palette.size()-1)])
	var order: Array[int]=shuffled_seats(seats.size(),rng)
	var body=CapsuleMesh.new()
	body.radius=.22;body.height=.58;body.radial_segments=5;body.rings=2
	var head=SphereMesh.new()
	head.radius=.113;head.height=.226;head.radial_segments=5;head.rings=2
	for part in range(2):
		var batch=MultiMesh.new()
		batch.transform_format=MultiMesh.TRANSFORM_3D
		batch.mesh=body if part==0 else head
		batch.use_colors=true
		batch.instance_count=seats.size()
		for i in range(seats.size()):
			var j: int=order[i]
			batch.set_instance_transform(i,Transform3D(Basis.IDENTITY,seats[j]+Vector3(0,.37 if part==1 else 0.0,0)))
			batch.set_instance_color(i,colors[j] if part==0 else Color("#b78d72").darkened(float(j%5)*.07))
		var view=MultiMeshInstance3D.new()
		view.multimesh=batch
		view.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var ink=ShaderMaterial.new()
		ink.shader=preload("res://crowd.gdshader")
		view.material_override=ink
		crowd.append(ink)
		crowd_batches.append(batch)
		root.add_child(view)''')
changes['pitch_view.gd']=s
s=read('turf_016.gdshader')
s=swap(s,'vec3 grass=mix(vec3(.19,.33,.103),vec3(.224,.373,.121),stripe);','vec3 grass=mix(vec3(.105,.235,.064),vec3(.137,.282,.080),stripe);')
s=swap(s,'grass=mix(grass,vec3(.30,.30,.15),wear);','grass=mix(grass,vec3(.23,.25,.13),wear);')
changes['turf_016.gdshader']=s
s=read('tests/native_020b.gd')
s=swap(s,'view.crowd_batches.size()==8','view.crowd_batches.size()==16')
s=swap(s,'oito lotes de torcida reduzidos','dezesseis lotes de torcida reduzidos')
changes['tests/native_020b.gd']=s
s=read('tests/native_020c.gd')
s=swap(s,'geometry=geometry and vertices.size()>1500 and vertices.size()<18000 and vertices.size()%3==0','''var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
		geometry=geometry and vertices.size()>600 and vertices.size()<16000 and indices.size()%3==0 and indices.size()>0''')
s=swap(s,'game.hud.hide()\n\t\tgame.set_process(false)','game.hud.hide()\n\t\tfirst.number.hide()\n\t\tview.mark.hide()\n\t\tfirst.avatar.update_lod(4.0,2)\n\t\tgame.set_process(false)')
changes['tests/native_020c.gd']=s
# Export non-resource data explicitly, with no other third-party assets.
s=read('export_presets.cfg')
s=swap(s,'include_filter=""','include_filter="fictional_head_020.json"')
changes['export_presets.cfg']=s
changes['tests/native_020f.gd']='''extends SceneTree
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
	var avatar=view.parts[game.model.user].avatar
	var high: Array=avatar.high_mesh.surface_get_arrays(0)
	var low: Array=avatar.low_mesh.surface_get_arrays(0)
	check(high[Mesh.ARRAY_INDEX].size()>low[Mesh.ARRAY_INDEX].size() and low[Mesh.ARRAY_INDEX].size()>1000,"malhas indexadas em dois níveis")
	avatar.update_lod(80.0,0)
	check(avatar.using_low and avatar.visual.mesh==avatar.low_mesh,"LOD distante automático")
	avatar.update_lod(4.0,2)
	check(not avatar.using_low and avatar.visual.mesh==avatar.high_mesh,"LOD aproximado preserva anatomia")
	view.apply_quality(0)
	view.sync(game.model,0.0)
	check(not view.sun_light.shadow_enabled,"perfil baixo desativa sombras projetadas")
	view.apply_quality(2)
	check(view.sun_light.shadow_enabled and view.crowd_batches.size()==16,"sombras e dois anéis de torcida")
	var ball: Array=view.sphere_ball.mesh.surface_get_arrays(0)
	check(ball[Mesh.ARRAY_INDEX].size()>300 and ball[Mesh.ARRAY_COLOR].size()==ball[Mesh.ARRAY_VERTEX].size(),"bola de painéis com cor na malha")
	check(FileAccess.file_exists("res://fictional_head_020.json"),"asset anatômico com procedência presente")
	print("MESH_BUDGET high_triangles=",high[Mesh.ARRAY_INDEX].size()/3," low_triangles=",low[Mesh.ARRAY_INDEX].size()/3)
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_020e.gd']","'native_020e.gd','native_020f.gd']")
for n,s in changes.items(): (P/n).write_text(s,encoding='utf8')
shutil.copyfile(asset,P/'fictional_head_020.json')
(R/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.0-dev F: fictional CC0 anatomy, LOD, upper arena, original ball.")
