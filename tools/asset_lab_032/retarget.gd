extends SceneTree
# Experimental global-rest rotation transfer. No claim of final foot locking or ball contact.
const MAP={
	"spine05":["hips","pelvis","hip"],
	"spine04":["spine","spine01","spine1","spine00"],
	"spine03":["spine1","spine02","spine2","chest"],
	"spine01":["spine2","spine03","spine3","upperchest","chest"],
	"neck01":["neck","neck01","neck1"],
	"head":["head"],
	"clavicle.L":["leftshoulder","claviclel","shoulderl","lclavicle","lshoulder"],
	"clavicle.R":["rightshoulder","clavicler","shoulderr","rclavicle","rshoulder"],
	"upperarm01.L":["leftarm","leftupperarm","upperarml","arml","lupperarm","larm"],
	"upperarm01.R":["rightarm","rightupperarm","upperarmr","armr","rupperarm","rarm"],
	"lowerarm01.L":["leftforearm","leftlowerarm","lowerarml","forearml","lforearm","llowerarm"],
	"lowerarm01.R":["rightforearm","rightlowerarm","lowerarmr","forearmr","rforearm","rlowerarm"],
	"wrist.L":["lefthand","handl","lhand","wristl","lwrist"],
	"wrist.R":["righthand","handr","rhand","wristr","rwrist"],
	"upperleg01.L":["leftupleg","leftthigh","leftupperleg","thighl","upperlegl","lupleg","lthigh"],
	"upperleg01.R":["rightupleg","rightthigh","rightupperleg","thighr","upperlegr","rupleg","rthigh"],
	"lowerleg01.L":["leftleg","leftlowerleg","leftshin","calfl","shinl","lowerlegl","lleg","lshin"],
	"lowerleg01.R":["rightleg","rightlowerleg","rightshin","calfr","shinr","lowerlegr","rleg","rshin"],
	"foot.L":["leftfoot","footl","lfoot"],
	"foot.R":["rightfoot","footr","rfoot"]
}
const REQUIRED=["head","upperarm01.L","upperarm01.R","lowerarm01.L","lowerarm01.R","upperleg01.L","upperleg01.R","lowerleg01.L","lowerleg01.R","foot.L","foot.R"]
func _initialize() -> void:
	call_deferred("run")
func find_rig(n: Node) -> Skeleton3D:
	if n is Skeleton3D: return n
	for c in n.get_children():
		var s: Skeleton3D=find_rig(c)
		if s!=null:return s
	return null
func find_player(n: Node) -> AnimationPlayer:
	if n is AnimationPlayer:return n
	for c in n.get_children():
		var p: AnimationPlayer=find_player(c)
		if p!=null:return p
	return null
func load_glb(path: String) -> Node:
	var doc:=GLTFDocument.new()
	var state:=GLTFState.new()
	if doc.append_from_file(path,state)!=OK:return null
	return doc.generate_scene(state)
func canonical(n: String) -> String:
	var s: String=n.to_lower()
	for prefix in ["mixamorig:","mixamorig","armature:","bip001","bip01","def-"]:
		s=s.trim_prefix(prefix)
	for sep in ["_","-",".",":"," "]:s=s.replace(sep,"")
	return s
func transfer(source: Skeleton3D,target: Skeleton3D,mapping: Dictionary) -> bool:
	var source_world: Basis=source.global_transform.basis.orthonormalized()
	var target_world: Basis=target.global_transform.basis.orthonormalized()
	var align: Basis=target_world.inverse()*source_world
	for t in range(target.get_bone_count()):
		target.reset_bone_pose(t)
	for t in range(target.get_bone_count()):
		if not mapping.has(t):continue
		var s: int=mapping[t]
		var rest: Basis=source.get_bone_global_rest(s).basis.orthonormalized()
		var current: Basis=source.get_bone_global_pose(s).basis.orthonormalized()
		var delta: Basis=align*current*rest.inverse()*align.inverse()
		var desired: Basis=(delta*target.get_bone_global_rest(t).basis).orthonormalized()
		var current_target: Transform3D=target.get_bone_global_pose(t)
		if not desired.is_finite() or not current_target.origin.is_finite():return false
		target.set_bone_global_pose(t,Transform3D(desired,current_target.origin))
	return true
func light_at(parent: Node3D,at: Vector3,power: float) -> void:
	var l:=OmniLight3D.new()
	parent.add_child(l)
	l.position=at
	l.light_energy=power
	l.omni_range=12.0
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=3:quit(1);return
	var stage:=Node3D.new()
	root.add_child(stage)
	var source_node:=load_glb(args[0])
	var body_node:=load_glb(args[1])
	if source_node==null or body_node==null:quit(1);return
	stage.add_child(source_node)
	stage.add_child(body_node)
	source_node.hide()
	var source:=find_rig(source_node)
	var target:=find_rig(body_node)
	var player:=find_player(source_node)
	if source==null or target==null or player==null:quit(1);return
	var lookup: Dictionary={}
	for i in range(source.get_bone_count()):
		var n: String=source.get_bone_name(i)
		print("SOURCE_BONE ",i," ",n)
		lookup[canonical(n)]=i
	var mapping: Dictionary={}
	var mapped_names: Dictionary={}
	var used: Dictionary={}
	for t in range(target.get_bone_count()):
		var name: String=target.get_bone_name(t)
		if not MAP.has(name):continue
		for a in MAP[name]:
			if lookup.has(a) and not used.has(lookup[a]):
				var s: int=lookup[a]
				mapping[t]=s
				used[s]=true
				mapped_names[name]=source.get_bone_name(s)
				break
	print("RETARGET_MAP ",mapped_names)
	for key in REQUIRED:
		if not mapped_names.has(key):
			printerr("UNMAPPED_REQUIRED ",key);quit(1);return
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color("#263847")
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color("#e0e8f5")
	env.environment.ambient_light_energy=.75
	stage.add_child(env)
	light_at(stage,Vector3(2,3,-3),3.0)
	light_at(stage,Vector3(-2,2,2),1.4)
	var camera:=Camera3D.new()
	stage.add_child(camera)
	camera.position=Vector3(2.25,1.24,-3.35)
	camera.look_at(Vector3(0,.91,0))
	camera.fov=35.0
	camera.current=true
	var floor_mesh:=MeshInstance3D.new()
	var plane:=PlaneMesh.new()
	plane.size=Vector2(8,8)
	floor_mesh.mesh=plane
	var mat:=StandardMaterial3D.new()
	mat.albedo_color=Color("#426044")
	floor_mesh.material_override=mat
	stage.add_child(floor_mesh)
	var out: String=args[2]
	DirAccess.make_dir_recursive_absolute(out)
	player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var samples: int=0
	var baked: Dictionary={}
	var moved: bool=false
	var rest_knee: Basis=target.get_bone_global_rest(target.find_bone("lowerleg01.L")).basis
	var max_length_error: float=0.0
	for clip in ["idle","walk","jog","sprint","recover"]:
		if not player.has_animation(clip):quit(1);return
		player.play(clip)
		var duration: float=player.get_animation(clip).length
		var count: int=maxi(2,ceili(duration*30.0)+1)
		var times: Array=[]
		var tracks: Dictionary={}
		for t in mapping:tracks[target.get_bone_name(t)]=[]
		for k in range(count):
			var time: float=duration*float(k)/float(count-1)
			player.seek(time,true)
			times.append(time)
			if not transfer(source,target,mapping):quit(1);return
			for t in range(target.get_bone_count()):
				var p: int=target.get_bone_parent(t)
				if p<0:continue
				var actual: float=target.get_bone_global_pose(t).origin.distance_to(target.get_bone_global_pose(p).origin)
				var expected: float=target.get_bone_rest(t).origin.length()
				max_length_error=maxf(max_length_error,absf(actual-expected))
			var knee: Basis=target.get_bone_global_pose(target.find_bone("lowerleg01.L")).basis
			moved=moved or not knee.is_equal_approx(rest_knee)
			for t in mapping:
				var q: Quaternion=target.get_bone_pose_rotation(t).normalized()
				tracks[target.get_bone_name(t)].append([q.x,q.y,q.z,q.w])
			samples+=1
			if k in [roundi(float(count-1)*.20),roundi(float(count-1)*.65)]:
				await process_frame
				await RenderingServer.frame_post_draw
				if root.get_texture().get_image().save_png(out.path_join("%s_%02d.png"%[clip,k]))!=OK:quit(1);return
		baked[clip]={"times":times,"rotations":tracks}
	var bake_file:=FileAccess.open(out.path_join("baked.json"),FileAccess.WRITE)
	if bake_file==null:quit(1);return
	bake_file.store_string(JSON.stringify(baked))
	bake_file.close()
	print("RETARGET_RESULT mapped=",mapping.size()," samples=",samples," bone_length_error=",max_length_error," moved=",moved)
	var ok: bool=samples>=60 and moved and max_length_error<.002
	stage.queue_free()
	await process_frame
	if ok:print("RETARGET_032_PASS")
	quit(0 if ok else 1)
