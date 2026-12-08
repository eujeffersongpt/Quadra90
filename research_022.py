#!/usr/bin/env python3
"""0.2.2 A: independent pass planning and world-space foot support.
No changes to camera, kits, player identities or ball-flight law."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
changes['play_022.gd']='''extends RefCounted
# Units: metres and seconds. Ground resistance is shared with ball_flight_020.
const GROUND_DECEL=3.5
const MAX_LEAD_TIME=1.6

static func travel_time(distance: float,speed: float) -> float:
	var discriminant: float=speed*speed-2.0*GROUND_DECEL*maxf(0.0,distance)
	if speed<=0.0 or discriminant<0.0: return INF
	return 2.0*maxf(0.0,distance)/maxf(.001,speed+sqrt(discriminant))

static func plan_ground(at: Vector2,target: Vector2,velocity: Vector2,forward: float,through: bool,power: float) -> Dictionary:
	# Lead is bounded, not a teleport; opponent contacts are still authoritative.
	var extra=Vector2(forward*2.4,0) if through else Vector2.ZERO
	var predicted: Vector2=target+extra
	var speed: float=0.0
	var eta: float=0.0
	var arrival_speed: float=lerpf(4.7,8.0,clampf(power,0.0,1.0))
	if through: arrival_speed+=1.0
	for i in range(5):
		var distance: float=at.distance_to(predicted)
		speed=clampf(sqrt(arrival_speed*arrival_speed+2.0*GROUND_DECEL*distance),8.0,23.5)
		eta=travel_time(distance,speed)
		if not is_finite(eta): eta=MAX_LEAD_TIME
		var lead: Vector2=(velocity*clampf(eta,0.0,MAX_LEAD_TIME)).limit_length(8.5)
		predicted=target+extra+lead
		predicted=Vector2(clampf(predicted.x,-51.3,51.3),clampf(predicted.y,-32.8,32.8))
	var d: float=at.distance_to(predicted)
	speed=clampf(sqrt(arrival_speed*arrival_speed+2.0*GROUND_DECEL*d),8.0,23.5)
	return {"target":predicted,"speed":speed,"eta":travel_time(d,speed)}

static func assisted_cost(aim: Vector2,offset: Vector2,lane: float,through: bool) -> float:
	if offset.length()<2.0 or offset.length()>44.0: return INF
	var a: float=absf(aim.angle_to(offset))
	# A wider, graded cone makes diagonal passes practical, but never sends a
	# deliberate directional command to a teammate behind the player.
	var cone: float=.90 if through else .78
	if a>cone: return INF
	return a*1.7+offset.length()*.003+maxf(0.0,1.7-lane)*.10
'''
s=read('match_model.gd')
s=swap(s,'const Flight020=preload("res://ball_flight_020.gd")','const Flight020=preload("res://ball_flight_020.gd")\nconst Play022=preload("res://play_022.gd")')
s=swap(s,'return a+dist*.0007+maxf(0.0,1.6-lane_clearance(ball.p,q.p+q.v*.22,p.team))*.022 if a<=.47 else INF','return Play022.assisted_cost(aim,v,lane_clearance(ball.p,q.p+q.v*.35,p.team),through)')
s=swap(s,'''	var d=(receiving-at).normalized()
	var release_height: float=ball.h if ball.hands else RADIUS
	launch_at(at,d*pass_speed(at.distance_to(receiving),loft),release_height,3.8+power*2.0 if loft else 0.0,id)''','''	var speed: float=pass_speed(at.distance_to(receiving),loft)
	if target>=0 and not loft and not ball.hands:
		var plan: Dictionary=Play022.plan_ground(at,players[target].p,players[target].v,attack(p.team),through,power)
		receiving=plan.target
		speed=plan.speed
	var d=(receiving-at).normalized()
	var release_height: float=ball.h if ball.hands else RADIUS
	launch_at(at,d*speed,release_height,3.8+power*2.0 if loft else 0.0,id)''')
# Maintain a shorter ball push on a cut. Actual contact/grace and loss-of-reach remain.
s=swap(s,'''				var correction: Vector2=(anchor-ball.p)*5.5
				ball.v=(p.v+correction).limit_length(10.5)
				dribble_next_touch=time+lerpf(.25,.13,clampf(speed/7.7,0.0,1.0))''','''				var turn: float=p.face.dot(ball.v.normalized()) if ball.v.length()>.35 else 1.0
				var interval: float=lerpf(.25,.13,clampf(speed/7.7,0.0,1.0))
				if turn<.35: interval=minf(interval,.10)
				var desired: Vector2=anchor+(p.v*interval*.12).limit_length(.12)
				var correction: Vector2=(desired-ball.p)*5.5
				ball.v=(p.v+correction).limit_length(10.5)
				if speed<.35: ball.v=((anchor-ball.p)*7.0).limit_length(2.4)
				dribble_next_touch=time+interval''')
changes['match_model.gd']=s
s=read('avatar_020.gd')
s=swap(s,'var detail_factor: float=1.0','''var detail_factor: float=1.0
var foot_world: Array[Vector3]=[Vector3.ZERO,Vector3.ZERO]
var planted: Array[bool]=[false,false]
var foot_previous_root: Vector3=Vector3.INF

# Foot anchors live in world coordinates through the support phase. Reset
# on scene cuts/teleports or when a contextual action owns the legs.
func reset_support() -> void:
	planted.assign([false,false])
	foot_previous_root=Vector3.INF

func support_foot(root: Transform3D,nominal: Vector3,phase: float,speed: float,side: float,keeper: bool,delta: float,action: bool) -> Vector3:
	var i: int=0 if side<0.0 else 1
	if delta<=0.0 or action or speed<.20 or (foot_previous_root.is_finite() and root.origin.distance_to(foot_previous_root)>1.2):
		planted[i]=false
		foot_previous_root=root.origin
		return nominal
	foot_previous_root=root.origin
	var cycle: float=fposmod(phase/TAU+(0.5 if side>0 else 0.0),1.0)
	var stance: float=lerpf(.60,.32,smoothstep(1.6,7.7,speed))
	if keeper: stance=.58
	if cycle>=stance:
		planted[i]=false
		return nominal
	var base=Vector3(side*(.17 if keeper else .13),.10,0)
	if not planted[i]:
		foot_world[i]=root*Vector3(nominal.x,.10,nominal.z)
		planted[i]=true
	var locked: Vector3=root.affine_inverse()*foot_world[i]
	var reach: float=.30 if keeper else .37
	if Vector2(locked.x-base.x,locked.z).length()>reach:
		planted[i]=false
		return nominal
	locked.y=.10
	return locked''')
changes['avatar_020.gd']=s
s=read('pitch_view.gd')
s=swap(s,'''		left=Avatar020.motion_foot(left,local_motion,-1.0,p.keeper)
		right=Avatar020.motion_foot(right,local_motion,1.0,p.keeper)''','''		left=Avatar020.motion_foot(left,local_motion,-1.0,p.keeper)
		right=Avatar020.motion_foot(right,local_motion,1.0,p.keeper)
		var action_owns_legs: bool=model.time<p.pose_until and p.pose not in ["","dribble"]
		if action_owns_legs: piece.avatar.reset_support()
		left=piece.avatar.support_foot(piece.node.global_transform,left,piece.phase,speed,-1.0,p.keeper,delta,action_owns_legs)
		right=piece.avatar.support_foot(piece.node.global_transform,right,piece.phase,speed,1.0,p.keeper,delta,action_owns_legs)''')
changes['pitch_view.gd']=s
changes['tests/native_022.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Play=preload("res://play_022.gd")
const Flight=preload("res://ball_flight_020.gd")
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
	var q: Dictionary=Play.plan_ground(Vector2.ZERO,Vector2(18,0),Vector2(0,4),1.0,false,.5)
	check(q.target.y>3.0 and q.target.y<=6.5 and q.eta>0.0,"passe antecipa destinatário em movimento")
	var mirror: Dictionary=Play.plan_ground(Vector2.ZERO,Vector2(-18,0),Vector2(0,-4),-1.0,false,.5)
	check(q.target.distance_to(-mirror.target)<.001 and absf(q.speed-mirror.speed)<.001,"espelhamento entre equipes")
	var through: Dictionary=Play.plan_ground(Vector2.ZERO,Vector2(18,0),Vector2(3,0),1.0,true,.6)
	check(through.target.x>21.0,"enfiada ocupa espaço adiante")
	var edge: Dictionary=Play.plan_ground(Vector2(35,18),Vector2(50,32),Vector2(5,5),1.0,true,.8)
	check(edge.target.x<=51.3 and edge.target.y<=32.8,"antecipação não ultrapassa linhas")
	check(is_inf(Play.assisted_cost(Vector2.RIGHT,Vector2(-10,0),8.0,false)) and is_finite(Play.assisted_cost(Vector2.RIGHT,Vector2(10,7),4.0,false)),"assistência diagonal sem passe para trás involuntário")
	var at=Vector2.ZERO
	var v: Vector2=q.target.normalized()*q.speed
	var samples: int=roundi(q.eta/Model.STEP)
	for i in range(samples):
		var result: Dictionary=Flight.advance(at,v,Model.RADIUS,0.0,0.0,Model.STEP)
		at=result.p;v=result.v
	check(at.distance_to(q.target)<.55,"previsão do passe coincide com integração real")
	var m=Model.new()
	m.start(3)
	for p in m.players: p.out=p.id!=m.user
	m.possess(m.user)
	m.players[m.user].face=Vector2.RIGHT
	m.players[m.user].v=Vector2(5,0)
	var controlled: bool=true
	for i in range(90):
		m.time+=Model.STEP
		m.players[m.user].p.x+=5.0*Model.STEP
		m.progress_ball(Model.STEP)
		controlled=controlled and m.ball.owner==m.user
	m.players[m.user].v=Vector2.ZERO
	for i in range(45):
		m.time+=Model.STEP
		m.progress_ball(Model.STEP)
	check(controlled and m.ball.owner==m.user and m.ball.v.length()<1.0,"condução e frenagem sem bola disparar sozinha")
	var avatar=Avatar.new()
	var a=Transform3D(Basis.IDENTITY,Vector3.ZERO)
	var first=avatar.support_foot(a,Vector3(-.13,.1,-.18),.1,3.0,-1.0,false,.016,false)
	var b=Transform3D(Basis.IDENTITY,Vector3(0,0,-.12))
	var second=avatar.support_foot(b,Vector3(-.13,.1,-.04),.5,3.0,-1.0,false,.016,false)
	check((a*first).distance_to(b*second)<.001,"pé plantado mantém posição no mundo")
	var swing=avatar.support_foot(b,Vector3(-.13,.2,.1),5.0,3.0,-1.0,false,.016,false)
	check(not avatar.planted[0] and swing.y>.1,"fase aérea libera apoio")
	avatar.support_foot(b,Vector3(-.13,.1,0),.1,3.0,-1.0,false,.016,false)
	avatar.support_foot(Transform3D(Basis.IDENTITY,Vector3(10,0,0)),Vector3(-.13,.1,0),.2,3.0,-1.0,false,.016,false)
	check(not avatar.planted[0],"teleporte de reposição limpa apoio")
	avatar.free()
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_021b.gd']","'native_021b.gd','native_022.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.2 A: predictive pass and ground support.")
