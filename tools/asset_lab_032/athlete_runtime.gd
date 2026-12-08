extends Node3D
# 0.3.2 D: opt-in anatomical renderer. The match engine remains authoritative.
const ATHLETE=preload("res://athlete_032/athlete_motion.glb")
var rig: Skeleton3D
var player: AnimationPlayer
var meshes: Array[MeshInstance3D]=[]
var current_clip: String="idle"
var speed_filtered: float=0.0
var active: bool=false
var action_kind: String=""
var athlete_id: int=-1
func inspect(n: Node) -> void:
	if n is Skeleton3D:rig=n
	if n is AnimationPlayer:player=n
	if n is MeshInstance3D:meshes.append(n)
	for child in n.get_children():inspect(child)
func setup(id: int,shirt: Color,shorts: Color,skin: Color) -> bool:
	athlete_id=id
	var instance: Node=ATHLETE.instantiate()
	add_child(instance)
	inspect(instance)
	if rig==null or player==null or meshes.is_empty():return false
	for a in ["idle","walk","jog","sprint","recover"]:
		if not player.has_animation(a):return false
		player.get_animation(a).loop_mode=Animation.LOOP_LINEAR if a!="recover" else Animation.LOOP_NONE
	for mesh in meshes:
		for i in range(mesh.mesh.get_surface_count()):
			var original: Material=mesh.mesh.surface_get_material(i)
			if not original is StandardMaterial3D:continue
			var mat: StandardMaterial3D=original.duplicate()
			var name_lower: String=original.resource_name.to_lower()
			if "jersey" in name_lower or "socks" in name_lower:mat.albedo_color=shirt
			elif "shorts" in name_lower:mat.albedo_color=shorts
			elif "skin" in name_lower:mat.albedo_color=skin
			elif "boots" in name_lower:mat.albedo_color=[Color("#282a2c"),Color("#dddddb"),Color("#b68826")][id%3]
			mesh.set_surface_override_material(i,mat)
	# Restrained fictional proportions; no real athlete likeness.
	scale=Vector3(.96+float(id%5)*.02,.975+float(id%7)*.008,.97+float(id%4)*.018)
	player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.play("idle")
	player.advance(0.0)
	active=true
	return true
func sync_motion(speed: float,dt: float,p: Dictionary,now: float) -> void:
	if not active:return
	speed_filtered=move_toward(speed_filtered,maxf(speed,0.0),maxf(dt,0.0)*24.0)
	var next: String=current_clip
	match current_clip:
		"idle":
			if speed_filtered>.40:next="walk"
		"walk":
			if speed_filtered<.18:next="idle"
			elif speed_filtered>2.6:next="jog"
		"jog":
			if speed_filtered<2.1:next="walk"
			elif speed_filtered>5.75:next="sprint"
		"sprint":
			if speed_filtered<5.1:next="jog"
		_:next="idle"
	action_kind=str(p.get("pose","")) if now<float(p.get("pose_until",0.0)) else ""
	if next!=current_clip:
		player.play(next,.12)
		current_clip=next
	var nominal: float={"idle":1.0,"walk":1.55,"jog":3.9,"sprint":6.5}.get(current_clip,1.0)
	player.speed_scale=1.0 if current_clip=="idle" else clampf(speed_filtered/nominal,.65,1.45)
	player.advance(maxf(dt,0.0))
