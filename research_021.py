#!/usr/bin/env python3
"""Quadra 90: gameplay feel revision after 0.2.0 physical feedback.
Independent mechanics; no competitor data or camera transform changes."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('match_model.gd')
s=swap(s,'var intercept_path: Array[Dictionary]=[]','''var intercept_path: Array[Dictionary]=[]
var manual_switch_until: float=-1.0
var automatic_selection: bool=true''')
s=swap(s,'\tlast_switch=-99.0','\tlast_switch=-99.0\n\tmanual_switch_until=-1.0')
s=swap(s,'\t\tuser=candidate\n\t\tlast_switch=time','\t\tuser=candidate\n\t\tlast_switch=time\n\t\tmanual_switch_until=time+.85')
s=swap(s,'func tick(dt: float) -> void:','''# Assistance selects the relevant player, not an unrelated actor outside the play.
# A manual switch is respected briefly; the player's own movement is never AI-directed.
func select_active() -> void:
	if not automatic_selection or state!="play" or time<manual_switch_until: return
	if ball.owner>=0 and players[ball.owner].team==0:
		if ball.owner!=user and not players[ball.owner].keeper:
			user=ball.owner
			last_switch=time
		return
	var current: Dictionary=players[user]
	if time-last_switch<.50: return
	var at: Vector2=bounded_target(ball.p+(ball.v*.23).limit_length(4.0)) if ball.owner<0 else ball.p
	var best: int=best_arrival(0,at)
	if best<0 or best==user: return
	var gap: float=current.p.distance_to(at)
	var advantage: float=arrival_cost(current,at)-arrival_cost(players[best],at)
	if (gap>14.0 and advantage>.65) or (gap>6.0 and intent.length()<.12 and advantage>1.1):
		user=best
		last_switch=time
		note("switch","Controle automático • nº "+str(players[user].number))

# Normal shooting: aiming selects a region of the opposing goal, not the
# movement vector literally. Away-facing players retain a real accuracy penalty
# via shot geometry; no guaranteed goals. Manual set pieces remain unchanged.
func shot_profile(p: Dictionary,at: Vector2,aim: Vector2,power: float) -> Dictionary:
	var side: float=attack(p.team)
	var goal=Vector2(LINE*side,0)
	var centre: Vector2=(goal-at).normalized()
	var directional: float=clampf(aim.normalized().dot(Vector2(-centre.y,centre.x)),-1.0,1.0) if aim.length()>.18 else 0.0
	var target_y: float=clampf(directional*side*2.75,-2.75,2.75)
	var d: Vector2=(Vector2(goal.x,target_y)-at).normalized()
	var distance: float=at.distance_to(Vector2(goal.x,target_y))
	var charge: float=clampf(power,0.0,1.0)
	var velocity: float=14.0+charge*14.2
	var travel: float=-log(maxf(.14,1.0-.22*distance/velocity))/.22
	var height: float=lerpf(.28,1.85,smoothstep(.18,.92,charge))
	var lift: float=clampf((height-RADIUS+.5*9.81*travel*travel)/maxf(.10,travel),.25,7.8)
	# Very short, low-power kicks can roll rather than balloon upward.
	lift*=smoothstep(.20,.54,charge)
	var body_alignment: float=clampf(p.face.dot(d),-1.0,1.0)
	var accuracy: float=clampf((1.0-body_alignment)*.05+(1.0-p.stamina)*.025,0.0,.15)
	d=d.rotated(accuracy*signf(p.face.cross(d)))
	return {"direction":d,"speed":velocity,"lift":lift,"target_y":target_y}

func tick(dt: float) -> void:''')
s=swap(s,'\tclock+=dt\n\tvar u=players[user]','\tclock+=dt\n\tselect_active()\n\tvar u=players[user]')
# Direct movement, separate sprint, steer velocity before running hard.
s=swap(s,'var speed = (7.7 if sprint else 5.65) * v.length() * (.86 if ball.owner==user else 1.0)','var speed = (7.7 if sprint else lerpf(1.7,5.45,smoothstep(.0,1.0,v.length()))) * v.length() * (.90 if ball.owner==user else 1.0)')
s=swap(s,'p.v=p.v.move_toward(direction*effective,(15.0 if speed<.04 else 10.4*(.75+.25*p.stamina))*dt)\n\tif direction.length_squared()>.05:\n\t\tvar old: Vector2=p.face\n\t\tp.face=old.rotated(clampf(old.angle_to(direction),-dt*8.0,dt*8.0)).normalized()','''var desired: Vector2=direction*effective
	var acceleration: float=17.5 if speed<.04 else 13.0*(.75+.25*p.stamina)
	if p.v.length()>.4 and direction.length_squared()>.05:
		var agreement: float=p.v.normalized().dot(direction)
		if agreement<.25: acceleration=20.0
		if agreement<-.35: desired*=.75
	p.v=p.v.move_toward(desired,acceleration*dt)
	if direction.length_squared()>.05:
		var old: Vector2=p.face
		var turn: float=lerpf(13.0,7.0,smoothstep(2.0,7.7,p.v.length()))
		p.face=old.rotated(clampf(old.angle_to(direction),-dt*turn,dt*turn)).normalized()''')
s=swap(s,'''		var d=oriented if aim.length()>.18 else (Vector2(LINE*attack(p.team),-p.p.y*.12)-at).normalized()
		launch_at(at,d*(14.0+power*14.2 if not aerial else 14.2),ball.h if aerial else RADIUS,
			1.25+power*3.1 if not aerial else 1.2,id)
		ball.spin=clampf(p.face.cross(d)*.28,-.25,.25)''','''		var profile: Dictionary=shot_profile(p,at,aim,power)
		var d: Vector2=profile.direction
		launch_at(at,d*(profile.speed if not aerial else 14.2),ball.h if aerial else RADIUS,
			profile.lift if not aerial else 1.2,id)
		ball.spin=clampf(p.face.cross(d)*.12,-.12,.12)''')
# Manual switch hold also protects reception, including interception by teammate.
s=swap(s,'if p.team==0 and pending_receiver>=0 and ball.last==user:','if p.team==0 and not p.keeper and time>=manual_switch_until and (automatic_selection or (pending_receiver>=0 and ball.last==user)):')
# Save animations depend on the actual lateral reach; keeper distribution must not cause hops.
s=swap(s,'pose(p,"dive" if absf(ball.p.y-p.p.y)>.72 else "save",.46)','pose(p,"dive" if absf(ball.p.y-p.p.y)>.95 and ball.v.length()>4.0 else "save",.46)')
s=swap(s,'pose(p,"dive" if absf(ball.p.y-p.p.y)>.72 else "save",.32)','pose(p,"save",.28)')
s=swap(s,'move_player(p,d.normalized(),minf(cap,d.length()*2.7),dt)\n\t\t\tif p.id==pressers', '''move_player(p,d.normalized(),minf(cap,d.length()*2.7),dt)
			if p.keeper and ball.owner!=p.id:
				var toward: Vector2=(ball.p-p.p).normalized()
				if toward.length_squared()>.01:
					p.face=p.face.rotated(clampf(p.face.angle_to(toward),-dt*12.0,dt*12.0)).normalized()
			if p.id==pressers''')
changes['match_model.gd']=s
s=read('main.gd')
s=swap(s,'model.sprint = touch.sprinting() or touch.action=="sprint" or Input.is_physical_key_pressed(KEY_SHIFT)','model.sprint = touch.action=="sprint" or Input.is_physical_key_pressed(KEY_SHIFT)')
# Use the actual camera basis rather than a separately stored yaw; preserve camera itself.
s=read('pitch_view.gd')
s=swap(s,'return screen_direction(dir,broadcast_yaw if broadcast else 0.0)','''if not broadcast: return dir
	var right: Vector3=camera.global_transform.basis.x
	var toward: Vector3=-camera.global_transform.basis.z
	var x_axis=Vector2(right.x,right.z).normalized()
	var y_axis=Vector2(-toward.x,-toward.z).normalized()
	return (x_axis*dir.x+y_axis*dir.y).limit_length(1.0)''')
s=swap(s,'var right: Vector3=Avatar020.gait(piece.phase,speed,1.0)','''var right: Vector3=Avatar020.gait(piece.phase,speed,1.0)
		# Foot displacement follows actual velocity, not just body orientation.
		var local_motion: Vector3=piece.node.transform.basis.inverse()*Vector3(p.v.x,0,p.v.y)
		left=Avatar020.motion_foot(left,local_motion,-1.0,p.keeper)
		right=Avatar020.motion_foot(right,local_motion,1.0,p.keeper)''')
s=swap(s,'if p.pose=="dive":\n\t\t\t\t\t\tpiece.body.rotation.z=-clampf(contact.x,-1.0,1.0)*.55*blend','if p.pose=="dive":\n\t\t\t\t\t\tpiece.body.rotation.z=0.0')
changes['pitch_view.gd']=s
s=read('main.gd')
s=swap(s,'model.sprint = touch.sprinting() or touch.action=="sprint" or Input.is_physical_key_pressed(KEY_SHIFT)','model.sprint = touch.action=="sprint" or Input.is_physical_key_pressed(KEY_SHIFT)')
changes['main.gd']=s
s=read('touch_input.gd')
s=swap(s,'var action_id := -1','var action_id := -1\nvar sprint_id: int=-1')
s=swap(s,'func clear_action() -> void:\n\taction_id=-1','func clear_action() -> void:\n\tsprint_id=-1\n\taction_id=-1')
s=swap(s,'func clear() -> void:\n\tstick_id=-1','func clear() -> void:\n\tsprint_id=-1\n\tstick_id=-1')
s=swap(s,'if id==stick_id or id==action_id:\n\t\treturn\n\tif action_id<0:','''if id==stick_id or id==action_id or id==sprint_id:
		return
	if "sprint" in allowed and area("sprint").has_point(point):
		if sprint_id<0: sprint_id=id
		return
	if action_id<0:''')
s=swap(s,'func move(id: int, point: Vector2) -> void:\n\tif stick_id==id:','''func move(id: int, point: Vector2) -> void:
	if sprint_id==id:
		if not area("sprint").grow(10.0).has_point(point): sprint_id=-1
		return
	if stick_id==id:''')
s=swap(s,'func end(id: int, point: Vector2, now: float, canceled: bool=false) -> Dictionary:\n\tif stick_id==id:','''func end(id: int, point: Vector2, now: float, canceled: bool=false) -> Dictionary:
	if sprint_id==id:
		sprint_id=-1
		return {}
	if stick_id==id:''')
changes['touch_input.gd']=s
s=changes['main.gd'].replace('touch.action=="sprint" or Input.is_physical_key_pressed(KEY_SHIFT)','touch.sprint_id>=0 or Input.is_physical_key_pressed(KEY_SHIFT)')
changes['main.gd']=s
s=read('hud.gd')
s=swap(s,'Context020.label(m,k),t.action==k)','Context020.label(m,k),t.sprint_id>=0 if k=="sprint" else t.action==k)')
changes['hud.gd']=s
s=read('avatar_020.gd')
s=swap(s,'position.y=.14*envelope','position.y=0.0')
# Use a pelvis-height pivot, so a keeper rotates toward the ground rather than vaulting around the feet.
s=swap(s,'position.x=side*.38*envelope\n\t\tposition.y=0.0','''var pivot=Vector3(0,.80,0)
		position=pivot-Basis(Vector3.BACK,rotation.z)*pivot+Vector3(side*.30*envelope,-.45*envelope,0)''')
s+='''
# Direction-aware steps. Short lateral shuffle for keeper; no vertical root hop.
static func motion_foot(foot: Vector3,velocity: Vector3,side: float,keeper: bool) -> Vector3:
	var base=Vector3(side*.13,.10,0)
	var flat=Vector3(velocity.x,0,velocity.z)
	if flat.length()<.12: return base
	var stride: float=foot.z
	var forward: Vector3=flat.normalized()
	if keeper:
		base.x=side*.17
		stride=clampf(stride,-.17,.17)
		return base-forward*stride+Vector3(0,clampf(foot.y-.10,0.0,.055),0)
	return base-forward*stride+Vector3(0,foot.y-.10,0)
'''
changes['avatar_020.gd']=s
changes['tests/native_021.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Touch=preload("res://touch_input.gd")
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
	var m=Model.new()
	m.start(3)
	m.state="play"
	m.time=5.0
	m.last_switch=-99.0
	m.user=9
	m.players[9].p=Vector2(45,25)
	m.players[6].p=Vector2(0,0)
	m.launch_at(Vector2.ZERO,Vector2(2,0),Model.RADIUS,0.0,12)
	m.select_active()
	check(m.user!=9 and m.players[m.user].p.distance_to(m.ball.p)<14.0,"seleção automática elimina atleta distante")
	m.user=9
	m.manual_switch_until=m.time+1.0
	m.select_active()
	check(m.user==9,"troca manual preservada temporariamente")
	m.manual_switch_until=-1.0
	m.possess(6)
	m.select_active()
	check(m.user==6,"controle acompanha posse do companheiro")
	for team in range(2):
		var p: Dictionary=m.players[6+team*11]
		var side: float=m.attack(team)
		p.p=Vector2(side*35.0,5.0)
		p.face=Vector2(side,0)
		var good: bool=true
		for i in range(8):
			var aim=Vector2.RIGHT.rotated(TAU*i/8.0)
			var q: Dictionary=m.shot_profile(p,p.p,aim,.55)
			good=good and q.direction.x*side>0.0 and absf(q.target_y)<=2.75
		check(good,"chute orientado à meta em oito direções equipe "+str(team))
		var soft: Dictionary=m.shot_profile(p,p.p,Vector2.ZERO,.18)
		var strong: Dictionary=m.shot_profile(p,p.p,Vector2.ZERO,.90)
		check(soft.speed<strong.speed and soft.lift<strong.lift,"potência controla velocidade e elevação equipe "+str(team))
	var p: Dictionary=m.players[6]
	p.p=Vector2.ZERO;p.v=Vector2(5,0);p.face=Vector2.RIGHT
	for i in range(30): m.move_player(p,Vector2.LEFT,5.45,Model.STEP)
	check(p.v.x<-.5 and p.face.x<-.9,"inversão de direção responsiva")
	var foot: Vector3=Avatar.motion_foot(Vector3(-.13,.24,.30),Vector3(3,0,0),-1.0,true)
	check(absf(foot.z)<.001 and foot.y<=.15501 and foot.x<-.17,"goleiro usa passo lateral curto sem salto")
	var step: Vector3=Avatar.motion_foot(Vector3(-.13,.18,.25),Vector3(3,0,0),-1.0,false)
	check(step.x<-.13 and absf(step.z)<.001,"passada acompanha mudança de direção")
	var t=Touch.new()
	t.allowed=["shoot","sprint"]
	t.begin(1,t.home_origin(),0.0)
	t.begin(2,t.area("sprint").get_center(),0.0)
	t.begin(3,t.area("shoot").get_center(),.1)
	check(t.stick_id==1 and t.sprint_id==2 and t.action=="shoot","corrida independente de direção e chute")
	t.end(3,t.area("shoot").get_center(),.3)
	check(t.sprint_id==2 and t.stick_id==1,"chute não interrompe corrida")
	t.end(2,t.area("sprint").get_center(),.4)
	check(t.sprint_id<0 and t.stick_id==1,"soltar corrida preserva direção")
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.start_scene(3)
	var view=game.pitch
	var right: Vector2=view.control_direction(Vector2.RIGHT)
	var camera_right: Vector3=view.camera.global_transform.basis.x
	check(right.dot(Vector2(camera_right.x,camera_right.z).normalized())>.999,"direção vinculada à câmera real")
	game.queue_free()
	await process_frame
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_020g.gd']","'native_020g.gd','native_021.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.1 gameplay revision; camera framing preserved.")
