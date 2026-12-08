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
var shot_marker: float=.40
var contact_selection_us: int=0
var contact_candidate_error: float=-1.0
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
	for i in range(rig.get_bone_count()):
		var name: String=rig.get_bone_name(i)
		bone_indices[name]=i
		if BRIDGE.has(name):bridge_indices.append(i)
	if bridge_indices.size()!=8:return false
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

# Select once per action, from measured candidate toe positions. The source
# footage has no ball track; this is a game-space calibration, not mocap impact.
func select_kick(began: float,p: Dictionary) -> void:
	shot_clip=choose_kick(began)
	shot_marker=.40
	contact_candidate_error=-1.0
	contact_selection_us=0
	var ball: Vector3=p.get("pose_contact",Vector3.INF)
	if not ball.is_finite() or rig.to_local(ball).y<-.05 or rig.to_local(ball).y>.60:
		player.play(shot_clip,0.0)
		return
	var started: int=Time.get_ticks_usec()
	var preferred: String=shot_clip
	var best: float=INF
	var choices: Array[String]=["kick_01","kick_02","kick_03","kick_05"]
	for candidate in choices:
		player.play(candidate,0.0)
		for marker in [.16,.22,.28,.34,.40,.46,.52,.58,.64]:
			player.seek(marker,true)
			var toe: Vector3=bone_point("toe1-1.R")
			if not toe.is_finite():continue
			var error: float=absf(rig.to_global(toe).distance_to(ball)-CONTACT_RADIUS)
			# Prefer close phases and the deterministic variant if equally suitable.
			var score: float=error+absf(marker-.40)*.15+(0.0 if candidate==preferred else .005)
			if score<best:
				best=score
				shot_clip=candidate
				shot_marker=marker
				contact_candidate_error=error
	player.play(shot_clip,0.0)
	player.seek(0.0,true)
	contact_selection_us=Time.get_ticks_usec()-started

func sync_motion(speed: float,dt: float,p: Dictionary,now: float,has_ball: bool=true) -> void:
	if not active:return
	speed_filtered=move_toward(speed_filtered,maxf(speed,0.0),maxf(dt,0.0)*24.0)
	action_kind=str(p.get("pose","")) if now<float(p.get("pose_until",0.0)) else ""
	if now<last_motion_time:
		last_action=""
		windup_started=-1.0
		shot_started=-1.0
		shot_clip=""
		shot_marker=.40
		speed_filtered=maxf(speed,0.0)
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
			select_kick(began,p)
			current_clip=shot_clip
		var progress: float=clampf((now-began)/maxf(.001,float(p.get("pose_until",now))-began),0.0,1.0)
		player.speed_scale=1.0
		player.seek(shot_marker*progress,true)
		return
	if football_enabled and action_kind=="shot":
		var began: float=float(p.get("pose_started",now))
		if shot_started!=began or prior!="shot":
			shot_started=began
			if prior!="windup_shot" or shot_clip.is_empty():
				select_kick(began,p)
			current_clip=shot_clip
		var elapsed: float=maxf(0.0,now-began)
		var duration: float=maxf(.001,float(p.get("pose_until",now))-began)
		var length: float=player.get_animation(shot_clip).length
		player.speed_scale=1.0
		player.seek(lerpf(shot_marker,maxf(shot_marker,length-.001),clampf(elapsed/duration,0.0,1.0)),true)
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

# Interim procedural contact-pose bridge. Uses the already validated support
# rig, not additional mocap. The final animation system still needs foot IK.
const BRIDGE={
	"upperleg01.L":["leg_l","shin_l","lowerleg01.L"],
	"lowerleg01.L":["shin_l","foot_l","foot.L"],
	"upperleg01.R":["leg_r","shin_r","lowerleg01.R"],
	"lowerleg01.R":["shin_r","foot_r","foot.R"],
	"upperarm01.L":["arm_l","forearm_l","lowerarm01.L"],
	"lowerarm01.L":["forearm_l","","wrist.L"],
	"upperarm01.R":["arm_r","forearm_r","lowerarm01.R"],
	"lowerarm01.R":["forearm_r","","wrist.R"]
}
const BRIDGE_ACTIONS=["windup_pass","pass","receive","tackle","slide","save","collect","dive","throw","feint","pullback"]
var bridge_indices: Array[int]=[]
var bone_indices: Dictionary={}
var support_joints: int=0
var support_blend: float=0.0

func sync_support(support: Skeleton3D,p: Dictionary,now: float) -> void:
	support_joints=0
	support_blend=0.0
	if not active or support==null or action_kind not in BRIDGE_ACTIONS:return
	var duration: float=maxf(.001,float(p.get("pose_until",now))-float(p.get("pose_started",now)))
	var progress: float=clampf((now-float(p.get("pose_started",now)))/duration,0.0,1.0)
	support_blend=sin(PI*progress)
	if support_blend<.001:return
	var align: Basis=rig.global_transform.basis.inverse()*support.global_transform.basis
	for t in bridge_indices:
		var bone: String=rig.get_bone_name(t)
		var pair: Array=BRIDGE[bone]
		var s: int=support.find_bone(pair[0])
		var e: int=cached_bone(pair[2])
		if s<0 or e<0:continue
		var source_dir: Vector3
		if pair[1]=="":
			source_dir=support.get_bone_global_pose(s).basis*Vector3.DOWN
		else:
			var other: int=support.find_bone(pair[1])
			if other<0:continue
			source_dir=support.get_bone_global_pose(other).origin-support.get_bone_global_pose(s).origin
		var desired_dir: Vector3=(align*source_dir).normalized()
		var rest_dir: Vector3=(rig.get_bone_global_rest(e).origin-rig.get_bone_global_rest(t).origin).normalized()
		if desired_dir.length_squared()<.5 or rest_dir.length_squared()<.5:continue
		var desired: Basis=Basis(Quaternion(rest_dir,desired_dir))*rig.get_bone_global_rest(t).basis
		var pose: Transform3D=rig.get_bone_global_pose(t)
		var q: Quaternion=pose.basis.orthonormalized().get_rotation_quaternion().slerp(desired.orthonormalized().get_rotation_quaternion(),support_blend)
		rig.set_bone_global_pose(t,Transform3D(Basis(q),pose.origin))
		support_joints+=1

# Spatial correction of a low shot: toe joint is a contact proxy, not the
# actual shoe surface. All calculations stay in skeleton space.
var contact_before: float=-1.0
var contact_after: float=-1.0
var contact_applied: bool=false
const CONTACT_RADIUS: float=.1265
const MAX_CONTACT_SHIFT: float=.40

func bone_point(name: String) -> Vector3:
	var index: int=cached_bone(name)
	if index<0:return Vector3.INF
	return rig.get_bone_global_pose(index).origin

func align_segment(index: int,child: int,want: Vector3) -> bool:
	var pose: Transform3D=rig.get_bone_global_pose(index)
	var current: Vector3=rig.get_bone_global_pose(child).origin-pose.origin
	if current.length_squared()<.000001 or want.length_squared()<.000001:return false
	var rotation_delta:=Quaternion(current.normalized(),want.normalized())
	rig.set_bone_global_pose(index,Transform3D(Basis(rotation_delta)*pose.basis,pose.origin))
	return true

func correct_low_contact(ball_world: Vector3,weight: float) -> bool:
	contact_before=-1.0
	contact_after=-1.0
	contact_applied=false
	if not active or not ball_world.is_finite() or weight<=0.0:return false
	var ball: Vector3=rig.to_local(ball_world)
	if ball.y<-.05 or ball.y>.60:return false
	var hip: int=cached_bone("upperleg01.R")
	var knee: int=cached_bone("lowerleg01.R")
	var ankle: int=cached_bone("foot.R")
	var toe: int=cached_bone("toe1-1.R")
	if mini(mini(hip,knee),mini(ankle,toe))<0:return false
	var h: Vector3=rig.get_bone_global_pose(hip).origin
	var k: Vector3=rig.get_bone_global_pose(knee).origin
	var a: Vector3=rig.get_bone_global_pose(ankle).origin
	var t: Vector3=rig.get_bone_global_pose(toe).origin
	var t_world: Vector3=rig.to_global(t)
	contact_before=absf(t_world.distance_to(ball_world)-CONTACT_RADIUS)
	contact_after=contact_before
	if contact_before<.015:return false
	var towards: Vector3=(t_world-ball_world).normalized()
	if towards.length_squared()<.5:return false
	var target_toe: Vector3=rig.to_local(ball_world+towards*CONTACT_RADIUS)
	var correction: Vector3=target_toe-t
	# Avoid visual snapping: unreachable targets remain visibly unresolved.
	if correction.length()>MAX_CONTACT_SHIFT:correction=correction.normalized()*MAX_CONTACT_SHIFT
	var target_ankle: Vector3=a+correction*clampf(weight,0.0,1.0)
	var l1: float=h.distance_to(k)
	var l2: float=k.distance_to(a)
	var dvec: Vector3=target_ankle-h
	if minf(l1,l2)<.001 or dvec.length()<.001:return false
	var axis: Vector3=dvec.normalized()
	var distance: float=clampf(dvec.length(),absf(l1-l2)+.001,l1+l2-.001)
	var along: float=(l1*l1-l2*l2+distance*distance)/(2.0*distance)
	var bend: Vector3=k-h-axis*(k-h).dot(axis)
	if bend.length_squared()<.00001:bend=Vector3(0,0,-1)-axis*axis.dot(Vector3(0,0,-1))
	if bend.length_squared()<.00001:return false
	var solved_knee: Vector3=h+axis*along+bend.normalized()*sqrt(maxf(0.0,l1*l1-along*along))
	var solved_ankle: Vector3=h+axis*distance
	var old_hip: Quaternion=rig.get_bone_pose_rotation(hip)
	var old_knee: Quaternion=rig.get_bone_pose_rotation(knee)
	var old_ankle: Quaternion=rig.get_bone_pose_rotation(ankle)
	var foot_basis: Basis=rig.get_bone_global_pose(ankle).basis
	var solved: bool=align_segment(hip,knee,solved_knee-h)
	if solved:solved=align_segment(knee,ankle,solved_ankle-solved_knee)
	if solved:
		var foot_pose: Transform3D=rig.get_bone_global_pose(ankle)
		rig.set_bone_global_pose(ankle,Transform3D(foot_basis,foot_pose.origin))
		var after_point: Vector3=rig.to_global(rig.get_bone_global_pose(toe).origin)
		var new_error: float=absf(after_point.distance_to(ball_world)-CONTACT_RADIUS)
		if is_finite(new_error) and new_error+.0001<contact_before:
			contact_after=new_error
			contact_applied=true
			return true
	rig.set_bone_pose_rotation(hip,old_hip)
	rig.set_bone_pose_rotation(knee,old_knee)
	rig.set_bone_pose_rotation(ankle,old_ankle)
	return false

func sync_contact(p: Dictionary,now: float) -> void:
	contact_before=-1.0
	contact_after=-1.0
	contact_applied=false
	if action_kind=="windup_shot":
		var phase: float=clampf((now-float(p.get("pose_started",now)))/maxf(.001,float(p.get("pose_until",now))-float(p.get("pose_started",now))),0.0,1.0)
		if phase>.25:
			var held_ball: Vector3=p.get("pose_contact",Vector3.INF)
			correct_low_contact(held_ball,smoothstep(.25,1.0,phase))
		return
	if action_kind!="shot":return
	var elapsed: float=now-float(p.get("pose_started",now))
	if elapsed<0.0 or elapsed>.085:return
	var ball: Vector3=p.get("pose_contact",Vector3.INF)
	correct_low_contact(ball,1.0-smoothstep(.018,.085,elapsed))

func cached_bone(name: String) -> int:
	return int(bone_indices.get(name,-1))
