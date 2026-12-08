#!/usr/bin/env python3
"""0.2.0 D: original shared ball flight, swept contact, touch cadence and interception."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def block(s,a,b,new):
    assert s.count(a)==1 and s.count(b)==1,(a,b)
    return s[:s.index(a)]+new.rstrip()+'\n\n'+s[s.index(b,s.index(a)):]
ball='''extends RefCounted
# Shared, deterministic free-ball step. Parameters are original game tuning.
const R=.11
static func advance(at: Vector2,velocity: Vector2,h: float,vy: float,spin: float,dt: float) -> Dictionary:
	if h>R+.01 or vy>.04:
		vy-=9.81*dt
		h+=vy*dt
		velocity=velocity.rotated(spin*dt)*exp(-.22*dt)
		spin*=exp(-.18*dt)
		if h<R:
			h=R
			vy=-vy*.48 if absf(vy)>1.18 else 0.0
			velocity*=.79
			spin*=.72
	else:
		velocity=velocity.rotated(spin*.08*dt).move_toward(Vector2.ZERO,3.5*dt)
		spin*=exp(-2.0*dt)
	return {"p":at+velocity*dt,"v":velocity,"h":h,"vy":vy,"spin":spin}

# Earliest intersection of a swept segment with a horizontal contact disc and
# a maximum contact height. Returns INF if there is no feasible contact.
static func contact(a: Vector2,b: Vector2,h0: float,h1: float,center: Vector2,reach: float,max_height: float) -> float:
	var q: Vector2=a-center
	var d: Vector2=b-a
	var aa: float=d.length_squared()
	var lo: float=0.0
	var hi: float=1.0
	if aa<.00000001:
		if q.length_squared()>reach*reach: return INF
	else:
		var bb: float=q.dot(d)
		var cc: float=q.length_squared()-reach*reach
		var discriminant: float=bb*bb-aa*cc
		if discriminant<0.0: return INF
		var rt: float=sqrt(discriminant)
		lo=maxf(lo,(-bb-rt)/aa)
		hi=minf(hi,(-bb+rt)/aa)
	var dh: float=h1-h0
	if absf(dh)<.000001:
		if h0>max_height: return INF
	elif dh>0.0:
		hi=minf(hi,(max_height-h0)/dh)
	else:
		lo=maxf(lo,(max_height-h0)/dh)
	return lo if lo<=hi and lo<=1.0 and hi>=0.0 else INF
'''
s=read('match_model.gd')
s=swap(s,'extends RefCounted','extends RefCounted\nconst Flight020=preload("res://ball_flight_020.gd")')
s=swap(s,'var ball_launched_at := -99.0','var ball_launched_at := -99.0\nvar dribble_next_touch: float=0.0\nvar intercept_path: Array[Dictionary]=[]')
s=swap(s,'\tplayers.clear()\n\tevents.clear()','\tplayers.clear()\n\tevents.clear()\n\tdribble_next_touch=0.0\n\tintercept_path.clear()')
s=swap(s,'func possess(id: int, with_hands: bool=false) -> void:\n\tsettling=false','func possess(id: int, with_hands: bool=false) -> void:\n\tsettling=false\n\tdribble_next_touch=time\n\tintercept_path.clear()')
s=swap(s,'func launch_at(at: Vector2, velocity: Vector2, height: float, vertical: float, kicker: int) -> void:\n\tball_launched_at=time','func launch_at(at: Vector2, velocity: Vector2, height: float, vertical: float, kicker: int) -> void:\n\tintercept_path.clear()\n\tball_launched_at=time')
s=swap(s,'func begin_restart(kind: String, team: int, spot: Vector2, designated: int=-1) -> void:\n\twindow_paid=false','func begin_restart(kind: String, team: int, spot: Vector2, designated: int=-1) -> void:\n\tintercept_path.clear()\n\tdribble_next_touch=time\n\twindow_paid=false')
s=swap(s,'\t\telse:\n\t\t\tball.p=ball.p.move_toward(anchor,(TOUCH_SETTLE_SPEED+p.v.length()+2.0)*dt)\n\t\t\tball.h=.95 if ball.hands else RADIUS','''		elif ball.hands:
			ball.p=ball.p.move_toward(anchor,(TOUCH_SETTLE_SPEED+p.v.length()+2.0)*dt)
			ball.h=.95
			ball.v=Vector2.ZERO
		else:
			# Individual foot pushes, with inertia between them. The owner is
			# an eligibility reservation, not a rigid attachment to the foot.
			var speed: float=p.v.length()
			var gap: float=p.p.distance_to(ball.p)
			if gap>1.50:
				launch_at(ball.p,ball.v,RADIUS,0.0,p.id)
				note("bad_touch","Bola escapou na condução.",{"id":p.id})
				check_lines(prior,prior_h)
				return
			if time>=dribble_next_touch or ball.p.distance_to(anchor)>.47:
				var correction: Vector2=(anchor-ball.p)*5.5
				ball.v=(p.v+correction).limit_length(10.5)
				dribble_next_touch=time+lerpf(.25,.13,clampf(speed/7.7,0.0,1.0))
				if speed>1.0 and time>=p.pose_until:
					pose(p,"dribble",.12)
			ball.v=ball.v.move_toward(Vector2.ZERO,2.2*dt)
			ball.p+=ball.v*dt
			ball.h=RADIUS''')
s=swap(s,'if settling and owner==id and (players[id].p.distance_to(ball.p)>1.12 or (not ball.hands and ball.h>.48)):','if owner==id and not ball.hands and (players[id].p.distance_to(ball.p)>1.25 or (settling and ball.h>.48)):')
# Single flight law, used by simulation, keeper and tactical forecasts.
s=swap(s,'''	var airborne: bool=ball.h>RADIUS+.01 or ball.vy>0.04
	if airborne:
		ball.vy-=9.81*dt
		ball.h+=ball.vy*dt
		ball.v=ball.v.rotated(ball.spin*dt)*exp(-.22*dt)
		if ball.h<RADIUS:
			ball.h=RADIUS
			ball.vy=-ball.vy*.48 if absf(ball.vy)>1.18 else 0.0
			ball.v*=.79
	else:
		ball.v=ball.v.move_toward(Vector2.ZERO,3.5*dt)
	ball.p+=ball.v*dt''','''	var step: Dictionary=Flight020.advance(ball.p,ball.v,ball.h,ball.vy,ball.spin,dt)
	for k in ["p","v","h","vy","spin"]: ball[k]=step[k]''')
s=swap(s,'''	var candidate=-1
	var dist=INF
	for p in players:
		if in_reception_range(p):
			var d: float=p.p.distance_squared_to(ball.p)
			if d<dist:
				dist=d
				candidate=p.id
	if candidate>=0:
		receive(players[candidate])''','''	var candidate: int=-1
	var first: float=INF
	var dist: float=INF
	for p in players:
		var limits: Vector2=reception_limits(p)
		if limits.x<=0.0: continue
		var t: float=Flight020.contact(previous,ball.p,previous_h,ball.h,p.p,limits.x,limits.y)
		var d: float=p.p.distance_squared_to(previous.lerp(ball.p,t)) if is_finite(t) else INF
		if t<first-.00001 or (is_finite(t) and absf(t-first)<.00001 and d<dist):
			first=t
			dist=d
			candidate=p.id
	if candidate>=0:
		ball.p=previous.lerp(ball.p,first)
		ball.h=lerpf(previous_h,ball.h,first)
		receive(players[candidate])''')
s=swap(s,'func in_reception_range(p: Dictionary) -> bool:\n\tif p.out or time<p.ready or (p.id==ball.locked and time<ball.lock_until):\n\t\treturn false','func reception_limits(p: Dictionary) -> Vector2:\n\tif p.out or time<p.ready or (p.id==ball.locked and time<ball.lock_until):\n\t\treturn Vector2.ZERO')
s=swap(s,'\treturn p.p.distance_squared_to(ball.p)<=reach*reach and ball.h<=height','''	return Vector2(reach,height)

func in_reception_range(p: Dictionary) -> bool:
	var limits: Vector2=reception_limits(p)
	return limits.x>0.0 and p.p.distance_squared_to(ball.p)<=limits.x*limits.x and ball.h<=limits.y''')
s=swap(s,'''		if h>RADIUS+.01 or vy>.04:
			vy-=9.81*STEP
			h+=vy*STEP
			velocity=velocity.rotated(ball.spin*STEP)*exp(-.22*STEP)
			if h<RADIUS:
				h=RADIUS
				vy=-vy*.48 if absf(vy)>1.18 else 0.0
				velocity*=.79
		else:
			velocity=velocity.move_toward(Vector2.ZERO,3.5*STEP)
		at+=velocity*STEP''','''		var step: Dictionary=Flight020.advance(at,velocity,h,vy,spin,STEP)
		at=step.p;velocity=step.v;h=step.h;vy=step.vy;spin=step.spin''')
s=swap(s,'\tvar elapsed: float=0.0\n\tif velocity.x*side','\tvar elapsed: float=0.0\n\tvar spin: float=ball.spin\n\tif velocity.x*side')
s=swap(s,'func choose_pressers() -> void:\n\tfor team in range(2):','''# Sample a single shared trajectory per tactical update (not per athlete).
func forecast_ball(horizon: float=2.0) -> Array[Dictionary]:
	var path: Array[Dictionary]=[]
	if ball.owner>=0: return path
	var step: Dictionary=ball.duplicate(true)
	for i in range(1,ceili(horizon/STEP)+1):
		step=Flight020.advance(step.p,step.v,step.h,step.vy,step.spin,STEP)
		if absf(step.p.x)>LINE+RADIUS or absf(step.p.y)>SIDE+RADIUS: break
		if i%6==0:
			path.append({"p":step.p,"h":step.h,"eta":i*STEP})
	return path

func intercept_solution(p: Dictionary,path: Array[Dictionary]) -> Dictionary:
	if p.out or p.keeper: return {}
	for sample in path:
		if sample.h<=.91 and arrival_cost(p,sample.p)<=sample.eta:
			return sample
	return {}

func best_intercept(team: int,path: Array[Dictionary],exclude: int=-1) -> int:
	var best: int=-1
	var eta: float=INF
	var cost: float=INF
	for p in players:
		if p.team!=team or p.id==exclude: continue
		var solution: Dictionary=intercept_solution(p,path)
		if solution.is_empty(): continue
		var c: float=arrival_cost(p,solution.p)
		if solution.eta<eta or (solution.eta==eta and c<cost):
			eta=solution.eta
			cost=c
			best=p.id
	return best

func choose_pressers() -> void:
	intercept_path.clear()
	if ball.owner<0: intercept_path=forecast_ball()
	for team in range(2):''')
s=swap(s,'var best=best_arrival(team,predicted,exclude)','var best=best_intercept(team,intercept_path,exclude) if ball.owner<0 else -1\n\t\tif best<0: best=best_arrival(team,predicted,exclude)')
s=swap(s,'var candidate=best_arrival(0,bounded_target(ball.p+(ball.v*.25).limit_length(5.0)),user)','var candidate=best_intercept(0,forecast_ball(),user) if ball.owner<0 else -1\n\t\tif candidate<0: candidate=best_arrival(0,bounded_target(ball.p+(ball.v*.25).limit_length(5.0)),user)')
s=swap(s,'\tif ball.owner<0 and p.id==pending_receiver and ball.v.length_squared()>.1:\n\t\t# Move to the projected reception point, not away from a pass in flight.','\tif ball.owner<0 and p.id==pending_receiver and ball.v.length_squared()>.1:\n\t\tvar solution: Dictionary=intercept_solution(p,intercept_path)\n\t\tif not solution.is_empty(): return bounded_target(solution.p)\n\t\t# Move to the projected reception point, not away from a pass in flight.')
s=swap(s,'\tif p.id==pressers[p.team] and not own:\n\t\treturn bounded_target(bp+ball.v*.12)','\tif p.id==pressers[p.team] and not own:\n\t\tif ball.owner<0:\n\t\t\tvar solution: Dictionary=intercept_solution(p,intercept_path)\n\t\t\tif not solution.is_empty(): return bounded_target(solution.p)\n\t\treturn bounded_target(bp+ball.v*.12)')
s=swap(s,'return a+dist*.0007 if a<=.47 else INF','return a+dist*.0007+maxf(0.0,1.6-lane_clearance(ball.p,q.p+q.v*.22,p.team))*.022 if a<=.47 else INF')
s=swap(s,'ball.spin=.05*d.y','ball.spin=clampf(p.face.cross(d)*.28,-.25,.25)') 
# Keep the established game speed/height; only the original curve control differs.
v=read('pitch_view.gd')
v=swap(v,'"shot","pass","tackle","receive","feint","pullback":','"shot","pass","tackle","receive","feint","pullback","dribble":')
test='''extends SceneTree
const Model=preload("res://match_model.gd")
const Flight=preload("res://ball_flight_020.gd")
var total:=0
var failed:=0
func check(ok: bool,label: String) -> void:
	total+=1
	if not ok: failed+=1
	print(("PASS " if ok else "FAIL ")+label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var t: float=Flight.contact(Vector2(-2,0),Vector2(2,0),.11,.11,Vector2.ZERO,.6,.91)
	check(absf(t-.35)<.001,"contato varrido detecta bola entre quadros")
	check(not is_finite(Flight.contact(Vector2(-2,1),Vector2(2,1),.11,.11,Vector2.ZERO,.6,.91)),"sem contato fora do raio")
	check(not is_finite(Flight.contact(Vector2(-2,0),Vector2(2,0),2.0,2.0,Vector2.ZERO,.6,.91)),"bola alta não capturada por jogador de linha")
	check(is_finite(Flight.contact(Vector2(-2,0),Vector2(2,0),1.8,.2,Vector2.ZERO,.6,.91)),"altura interpolada no contato")
	var a: Dictionary=Flight.advance(Vector2.ZERO,Vector2(15,0),.11,3.0,.2,Model.STEP)
	check(a.p.y>0.0 and a.h>.11 and a.spin<.2,"curva e decaimento do efeito")
	var m=Model.new()
	m.start(3)
	for p in m.players:
		p.out=p.id!=m.user
	m.possess(m.user)
	m.players[m.user].face=Vector2.RIGHT
	m.players[m.user].v=Vector2(5,0)
	var gap_ok: bool=true
	var free_speed: bool=false
	for i in range(100):
		m.time+=Model.STEP
		m.players[m.user].p.x+=5.0*Model.STEP
		m.progress_ball(Model.STEP)
		gap_ok=gap_ok and m.ball.owner==m.user and m.ball.p.distance_to(m.players[m.user].p)<1.5
		free_speed=free_speed or absf(m.ball.v.length()-5.0)>.02
	check(gap_ok and free_speed,"condução com impulso periódico mantém alcance")
	m.players[m.user].p+=Vector2(0,4)
	m.time+=Model.STEP
	m.progress_ball(Model.STEP)
	check(m.ball.owner<0,"perda de alcance não teleporta bola")
	m.start(3)
	m.launch_at(Vector2(0,0),Vector2(16,0),.11,0.0,8)
	var snapshot: Dictionary=m.ball.duplicate(true)
	var path: Array[Dictionary]=m.forecast_ball()
	check(path.size()>10 and m.ball==snapshot,"previsão compartilhada não modifica estado")
	var p: Dictionary=m.players[6]
	p.p=Vector2(9,.3)
	p.v=Vector2.ZERO
	p.ready=0.0
	var solution: Dictionary=m.intercept_solution(p,path)
	check(not solution.is_empty() and solution.p.x>5.0,"interceptação seleciona posição futura")
	var first: Dictionary=path[0]
	for i in range(6): m.progress_ball(Model.STEP)
	check(m.ball.owner<0 and m.ball.p.distance_to(first.p)<.0001,"previsão e física de voo coincidem")
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
validator=(P.parent/'Validar_e_Exportar.py').read_text(encoding='utf8')
validator=swap(validator,"'native_020c.gd']","'native_020c.gd','native_020d.gd']")
(P/'ball_flight_020.gd').write_text(ball,encoding='utf8')
(P/'match_model.gd').write_text(s,encoding='utf8')
(P/'pitch_view.gd').write_text(v,encoding='utf8')
(P/'tests/native_020d.gd').write_text(test,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(validator,encoding='utf8')
print("0.2.0-dev D: shared flight, swept contact, dribble cadence and trajectory interception.")
