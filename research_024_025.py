#!/usr/bin/env python3
"""0.2.4 A: oriented first touch; 0.2.5 A: shot planning with shared flight.
All tuning original, same logic for both teams."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
changes['play_024.gd']='''extends RefCounted

# First-touch velocity, not teleportation. A player running toward space
# may cushion a quick pass into that direction. Incoming momentum and
# opponent proximity reduce the quality of the touch.
static func first_touch(incoming: Vector2,run: Vector2,face: Vector2,pressure: float) -> Vector2:
	var speed: float=incoming.length()
	var axis: Vector2=run.normalized() if run.length()>.6 else face.normalized()
	var control: float=1.0-clampf(pressure,0.0,1.0)*.45
	var carry: Vector2=run.limit_length(5.5)*.64
	var residual: Vector2=incoming.limit_length(16.0)*lerpf(.13,.035,control)
	var guided: Vector2=axis*clampf((speed-5.0)*.07,0.0,.75)*control
	return (carry+residual+guided).limit_length(5.5)

static func pressure_at(distance: float) -> float:
	return 1.0-smoothstep(.65,2.4,distance)
'''
changes['shot_025.gd']='''extends RefCounted
const Flight=preload("res://ball_flight_020.gd")
const STEP=1.0/60.0

# Analytic integration of the same airborne velocity decay as Flight.advance,
# refined by using the discrete time step. This does not simulate opponents
# or guarantee a goal. It computes a launch height for a chosen flight path.
static func travel_time(distance: float,speed: float) -> float:
	if speed<=0.0: return INF
	var decay: float=exp(-.22*STEP)
	var reach: float=speed*STEP*decay/(1.0-decay)
	if distance>=reach: return INF
	return maxf(0.0,log(1.0-maxf(0.0,distance)/reach)/log(decay)*STEP)

static func lift_for(distance: float,speed: float,height: float) -> float:
	var t: float=travel_time(distance,speed)
	if not is_finite(t): return 7.8
	t=maxf(.10,t)
	return clampf((height-Flight.R+.5*9.81*t*(t+STEP))/t,.25,7.8)

# Deterministic error, bounded by physical approach and stamina, with no
# access to clock, score, team, randomness, inventory or difficulty.
static func strike_error(face: Vector2,direction: Vector2,stamina: float) -> float:
	var align: float=clampf(face.dot(direction),-1.0,1.0)
	var error: float=clampf((1.0-align)*.05+(1.0-clampf(stamina,0.0,1.0))*.025,0.0,.15)
	var cross: float=face.cross(direction)
	# An exactly backward body still needs an explicit off-axis correction.
	# Use a deterministic perpendicular relative to the intended direction.
	if absf(cross)<.0001 and align<-.5: return error
	return error*signf(cross)

static func aerial_profile(height: float,vertical: float,charge: float) -> Dictionary:
	var header: bool=height>=1.50
	var power: float=clampf(charge,0.0,1.0)
	return {"kind":"header" if header else "volley","speed":lerpf(11.5,18.0,power) if header else lerpf(14.2,23.0,power),"lift":clampf((1.4 if header else 2.1)*power-vertical*.08,.15,3.1)}
'''
s=read('match_model.gd')
s=swap(s,'const Play022=preload("res://play_022.gd")','''const Play022=preload("res://play_022.gd")
const Play024=preload("res://play_024.gd")
const Shot025=preload("res://shot_025.gd")''')
# Preserve reception rules, set pieces, hand handling and offside. Only
# supplement the actual swept contact of a moving outfield recipient.
s=swap(s,'\t\treceive(players[candidate])','''		var incoming: Vector2=ball.v
		var recipient: Dictionary=players[candidate]
		receive(recipient)
		if ball.owner==candidate and not ball.hands and not recipient.keeper and recipient.v.length()>.6 and incoming.length()>5.0:
			var nearest: float=INF
			for opponent in players:
				if opponent.team!=recipient.team and not opponent.out:
					nearest=minf(nearest,opponent.p.distance_to(recipient.p))
			ball.v=Play024.first_touch(incoming,recipient.v,recipient.face,Play024.pressure_at(nearest))''')
s=swap(s,'var travel: float=-log(maxf(.14,1.0-.22*distance/velocity))/.22\n\tvar height: float=lerpf(.28,1.85,smoothstep(.18,.92,charge))\n\tvar lift: float=clampf((height-RADIUS+.5*9.81*travel*travel)/maxf(.10,travel),.25,7.8)','''var height: float=lerpf(.28,1.85,smoothstep(.18,.92,charge))
	var lift: float=Shot025.lift_for(distance,velocity,height)''')
s=swap(s,'var body_alignment: float=clampf(p.face.dot(d),-1.0,1.0)\n\tvar accuracy: float=clampf((1.0-body_alignment)*.05+(1.0-p.stamina)*.025,0.0,.15)\n\td=d.rotated(accuracy*signf(p.face.cross(d)))','d=d.rotated(Shot025.strike_error(p.face,d,p.stamina))')
s=swap(s,'''		launch_at(at,d*(profile.speed if not aerial else 14.2),ball.h if aerial else RADIUS,
			profile.lift if not aerial else 1.2,id)''','''		var air: Dictionary=Shot025.aerial_profile(ball.h,ball.vy,power)
		launch_at(at,d*(profile.speed if not aerial else air.speed),ball.h if aerial else RADIUS,
			profile.lift if not aerial else air.lift,id)''')
changes['match_model.gd']=s
changes['tests/native_024.gd']='''extends SceneTree
const Play=preload("res://play_024.gd")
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
	var incoming=Vector2(12,0)
	var run_velocity=Vector2(0,4)
	var free: Vector2=Play.first_touch(incoming,run_velocity,Vector2.UP,0.0)
	var pressured: Vector2=Play.first_touch(incoming,run_velocity,Vector2.UP,1.0)
	check(free.y>free.x*2.0,"primeiro toque orientado para corrida")
	check(pressured.x>free.x,"pressão aumenta momento residual")
	check(Play.first_touch(-incoming,-run_velocity,Vector2.DOWN,0.0).distance_to(-free)<.0001,"domínio simétrico entre lados")
	check(Play.pressure_at(.5)>.99 and Play.pressure_at(3.0)<.001,"pressão depende de proximidade")
	check(Play.first_touch(Vector2(80,0),Vector2(15,0),Vector2.RIGHT,1.0).length()<=5.5001,"domínio não cria velocidade ilimitada")
	var m=Model.new()
	m.start(3)
	for p in m.players: p.out=p.id!=6
	var receiver: Dictionary=m.players[6]
	receiver.p=Vector2.ZERO
	receiver.v=Vector2(0,3)
	receiver.face=Vector2.UP
	receiver.ready=0.0
	m.launch_at(Vector2(-.30,0),Vector2(12,0),Model.RADIUS,0.0,12)
	m.progress_ball(Model.STEP)
	check(m.ball.owner==6 and m.ball.v.y>1.0,"contato varrido aplica recepção orientada real")
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
changes['tests/native_025.gd']='''extends SceneTree
const Shot=preload("res://shot_025.gd")
const Flight=preload("res://ball_flight_020.gd")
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
	var lift: float=Shot.lift_for(15.0,24.0,1.2)
	var q: Dictionary={"p":Vector2.ZERO,"v":Vector2(24,0),"h":Flight.R,"vy":lift,"spin":0.0}
	var before: Dictionary=q
	for i in range(180):
		before=q
		q=Flight.advance(q.p,q.v,q.h,q.vy,q.spin,Model.STEP)
		if q.p.x>=15.0: break
	var fraction: float=clampf((15.0-before.p.x)/maxf(.001,q.p.x-before.p.x),0.0,1.0)
	check(q.p.x>=15.0 and absf(lerpf(before.h,q.h,fraction)-1.2)<.06,"altura planejada coincide com física real")
	check(Shot.lift_for(0.0,24.0,1.2)<=7.8 and is_finite(Shot.lift_for(150.0,1.0,1.2)),"alcance impossível mantém limite físico")
	check(absf(Shot.strike_error(Vector2.LEFT,Vector2.RIGHT,1.0))>.05,"chute de costas não recebe precisão ideal")
	check(absf(Shot.strike_error(Vector2.RIGHT,Vector2.RIGHT,1.0))<.001,"chute alinhado preserva mira")
	var head: Dictionary=Shot.aerial_profile(1.8,-1.0,.8)
	var volley: Dictionary=Shot.aerial_profile(1.0,-1.0,.8)
	check(head.kind=="header" and volley.kind=="volley" and volley.speed>head.speed,"contatos aéreos têm velocidades distintas")
	check(Shot.aerial_profile(1.8,0.0,.1).speed<head.speed,"potência regula cabeceio")
	var m=Model.new()
	m.start(3)
	var p: Dictionary=m.players[6]
	var side: float=m.attack(p.team)
	p.p=Vector2(side*36.0,0)
	p.face=Vector2(side,0)
	var a: Dictionary=m.shot_profile(p,p.p,Vector2.ZERO,.9)
	check(a.direction.x*side>.99 and a.lift>0.0 and a.speed>25.0,"perfil forte integrado ao modelo")
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_023.gd']","'native_023.gd','native_024.gd','native_025.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.4 A / 0.2.5 A: oriented first touch and flight-based shot planning.")
