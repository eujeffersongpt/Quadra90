extends SceneTree
const ENDPOINTS={
	"upperleg01.L":"lowerleg01.L","lowerleg01.L":"foot.L",
	"upperleg01.R":"lowerleg01.R","lowerleg01.R":"foot.R",
	"upperarm01.L":"lowerarm01.L","lowerarm01.L":"wrist.L",
	"upperarm01.R":"lowerarm01.R","lowerarm01.R":"wrist.R"
}
func _initialize() -> void:call_deferred("run")
func find_rig(n: Node) -> Skeleton3D:
	if n is Skeleton3D:return n
	for c in n.get_children():
		var r:=find_rig(c)
		if r!=null:return r
	return null
func vec(a: Array) -> Vector3:return Vector3(a[0],a[1],a[2])
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=3:quit(1);return
	var doc:=GLTFDocument.new()
	var state:=GLTFState.new()
	if doc.append_from_file(args[0],state)!=OK:quit(1);return
	var stage:=Node3D.new()
	root.add_child(stage)
	var body:=doc.generate_scene(state)
	stage.add_child(body)
	var rig:=find_rig(body)
	if rig==null:quit(1);return
	var data: Variant=JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	if not data is Dictionary:quit(1);return
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color("#263847")
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color.WHITE
	env.environment.ambient_light_energy=.85
	stage.add_child(env)
	var light:=DirectionalLight3D.new()
	light.rotation_degrees=Vector3(-42,-32,0)
	light.light_energy=1.2
	stage.add_child(light)
	var cam:=Camera3D.new()
	stage.add_child(cam)
	cam.position=Vector3(2.7,1.35,-3.4)
	cam.look_at(Vector3(0,.91,0))
	cam.fov=35
	cam.current=true
	DirAccess.make_dir_recursive_absolute(args[2])
	var baked: Dictionary={}
	var max_length_error: float=0.0
	var total: int=0
	for name in data:
		var clip: Dictionary=data[name]
		var times: Array=clip.times
		var tracks: Dictionary={}
		for b in ENDPOINTS:tracks[b]=[]
		for k in range(times.size()):
			for t in range(rig.get_bone_count()):rig.reset_bone_pose(t)
			for t in range(rig.get_bone_count()):
				var b: String=rig.get_bone_name(t)
				if not ENDPOINTS.has(b):continue
				var end: int=rig.find_bone(ENDPOINTS[b])
				if end<0:quit(1);return
				var rest: Vector3=(rig.get_bone_global_rest(end).origin-rig.get_bone_global_rest(t).origin).normalized()
				var direction: Vector3=vec(clip.directions[b][k]).normalized()
				var desired: Basis=Basis(Quaternion(rest,direction))*rig.get_bone_global_rest(t).basis
				var pose: Transform3D=rig.get_bone_global_pose(t)
				rig.set_bone_global_pose(t,Transform3D(desired.orthonormalized(),pose.origin))
				var q: Quaternion=rig.get_bone_pose_rotation(t).normalized()
				tracks[b].append([q.x,q.y,q.z,q.w])
			for t in range(rig.get_bone_count()):
				var p: int=rig.get_bone_parent(t)
				if p<0:continue
				var actual: float=rig.get_bone_global_pose(t).origin.distance_to(rig.get_bone_global_pose(p).origin)
				max_length_error=maxf(max_length_error,absf(actual-rig.get_bone_rest(t).origin.length()))
			total+=1
			if k in [0,roundi((times.size()-1)*.5),times.size()-1]:
				await process_frame
				await RenderingServer.frame_post_draw
				if root.get_texture().get_image().save_png(args[2].path_join("%s_%02d.png"%[name,k]))!=OK:quit(1);return
		baked[name]={"times":times,"rotations":tracks,"swing_peak_s":clip.swing_peak_s}
	var f:=FileAccess.open(args[2].path_join("candidate_rotations.json"),FileAccess.WRITE)
	if f==null:quit(1);return
	f.store_string(JSON.stringify(baked))
	f.close()
	print("KICK_RETARGET_RESULT clips=",baked.size()," samples=",total," length_error=",max_length_error)
	stage.queue_free()
	await process_frame
	if baked.size()==4 and total>=60 and max_length_error<.002:
		print("KICK_RETARGET_PASS")
		quit(0)
	else:quit(1)
