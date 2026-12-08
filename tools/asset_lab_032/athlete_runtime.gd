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
var football_enabled: bool=false
var shot_started: float=-1.0
var shot_clip: String=""
var windup_started: float=-1.0
var last_motion_time: float=-1.0
var last_action: String=""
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
	football_enabled=player.has_animation("kick_01") and player.has_animation("kick_02") and player.has_animation("kick_03") and player.has_animation("kick_05")
	if football_enabled:
		for a in ["kick_01","kick_02","kick_03","kick_05"]:
			player.get_animation(a).loop_mode=Animation.LOOP_NONE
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
func choose_kick(began: float) -> String:
	var choices: Array[String]=["kick_01","kick_02","kick_03","kick_05"]
	return choices[posmod(athlete_id+roundi(began*60.0),choices.size())]

func sync_motion(speed: float,dt: float,p: Dictionary,now: float,has_ball: bool=true) -> void:
	if not active:return
	speed_filtered=move_toward(speed_filtered,maxf(speed,0.0),maxf(dt,0.0)*24.0)
	action_kind=str(p.get("pose","")) if now<float(p.get("pose_until",0.0)) else ""
	if now<last_motion_time:
		last_action=""
		windup_started=-1.0
		shot_started=-1.0
		shot_clip=""
	last_motion_time=now
	if action_kind=="windup_shot" and not has_ball:action_kind=""
	var prior: String=last_action
	last_action=action_kind
	# Drive presentation from the existing gameplay preparation deadline.
	# The .40-second marker is the motion-source foot-speed proxy, not measured ball impact.
	if football_enabled and action_kind=="windup_shot":
		var began: float=float(p.get("pose_started",now))
		if windup_started!=began or prior!="windup_shot":
			windup_started=began
			shot_clip=choose_kick(began)
			player.play(shot_clip,0.0)
			current_clip=shot_clip
		var progress: float=clampf((now-began)/maxf(.001,float(p.get("pose_until",now))-began),0.0,1.0)
		player.speed_scale=1.0
		player.seek(.40*progress,true)
		return
	if football_enabled and action_kind=="shot":
		var began: float=float(p.get("pose_started",now))
		if shot_started!=began or prior!="shot":
			shot_started=began
			if prior!="windup_shot" or shot_clip.is_empty():
				shot_clip=choose_kick(began)
				player.play(shot_clip,0.0)
			current_clip=shot_clip
		var elapsed: float=maxf(0.0,now-began)
		var duration: float=maxf(.001,float(p.get("pose_until",now))-began)
		var length: float=player.get_animation(shot_clip).length
		player.speed_scale=1.0
		player.seek(lerpf(.40,maxf(.40,length-.001),clampf(elapsed/duration,0.0,1.0)),true)
		return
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
	if next!=current_clip:
		player.play(next,.12)
		current_clip=next
	var nominal: float={"idle":1.0,"walk":1.55,"jog":3.9,"sprint":6.5}.get(current_clip,1.0)
	player.speed_scale=1.0 if current_clip=="idle" else clampf(speed_filtered/nominal,.65,1.45)
	player.advance(maxf(dt,0.0))
