#!/usr/bin/env python3
"""0.2.6 A / 0.2.7 A / 0.2.8 A: keeper, tackle fairness, intercept availability."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('play_022.gd')
s=swap(s,'var parry: bool=speed>limit','''# High balls cannot be gripped as securely as chest-height balls.
	if height>1.55: limit-=lerpf(1.0,3.0,smoothstep(1.55,2.47,height))
	var parry: bool=speed>limit''')
s=swap(s,'var duration: float=.64 if kind=="dive" else (.36 if kind=="collect" else .32)','''var duration: float=.64 if kind=="dive" else (.36 if kind=="collect" else .32)
	if kind=="save" and height>1.55: duration=.44
	if kind=="dive": duration+=.12*smoothstep(.95,1.75,lateral)''')
changes['play_022.gd']=s
s=read('avatar_020.gd')
s=swap(s,'rotation.z=-side*1.19*envelope','''# Contact is already resolved by the model. Hold the reached pose
		# briefly, then recover smoothly without a second artificial jump.
		var reach_envelope: float=smoothstep(0.0,.32,phase)*(1.0-smoothstep(.49,1.0,phase))
		envelope=reach_envelope
		rotation.z=-side*1.19*envelope''')
changes['avatar_020.gd']=s
s=read('match_model.gd')
# A player recovering from a previous action cannot promise an intercept
# before that recovery ends. Do not modify the shared flight trajectory.
s=swap(s,'if sample.h<=.91 and arrival_cost(p,sample.p)<=sample.eta:','if sample.h<=.91 and maxf(maxf(0.0,p.ready-time),arrival_cost(p,sample.p))<=sample.eta:')
# Prevent body-only tackles from obtaining extra range through an attribute.
# Existing distance, angle and foul rules are maintained.
s=swap(s,'ball.p.distance_to(p.p)<(1.52 if slide else 1.24)*p.defense','ball.p.distance_to(p.p)<minf((1.52 if slide else 1.24)*p.defense,1.60 if slide else 1.32)')
changes['match_model.gd']=s
changes['tests/native_026_028.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Play=preload("res://play_022.gd")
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
	var chest: Dictionary=Play.keeper_contact(Vector2(10,0),Vector2.ZERO,1.1,.4)
	var high: Dictionary=Play.keeper_contact(Vector2(10,0),Vector2.ZERO,2.3,.4)
	check(not chest.parry and high.parry,"bola alta forte não tem mesmo encaixe que bola no peito")
	var narrow: Dictionary=Play.keeper_contact(Vector2(20,0),Vector2.ZERO,1.1,1.0)
	var wide: Dictionary=Play.keeper_contact(Vector2(20,0),Vector2.ZERO,1.1,1.7)
	check(wide.duration>narrow.duration,"mergulho amplo requer mais recuperação")
	var a=Avatar.new()
	var pose: Dictionary={"pose":"dive","pose_started":0.0,"pose_until":1.0}
	a.action_pose(pose,.4,Vector3(1,1,0))
	var maximum: float=absf(a.rotation.z)
	a.action_pose(pose,.8,Vector3(1,1,0))
	check(maximum>1.0 and absf(a.rotation.z)<maximum,"mergulho atinge extensão e recupera")
	a.action_pose(pose,1.01,Vector3.ZERO)
	check(a.position==Vector3.ZERO and a.rotation==Vector3.ZERO,"recuperação final sem deslocamento residual")
	a.free()
	var m=Model.new()
	m.start(3)
	var p: Dictionary=m.players[6]
	p.p=Vector2.ZERO
	p.v=Vector2.ZERO
	p.ready=m.time+1.0
	var path: Array[Dictionary]=[{"p":Vector2.ZERO,"h":.11,"eta":.2},{"p":Vector2.ZERO,"h":.11,"eta":1.8}]
	print("RECOVERY ready=",p.ready-m.time," arrival=",m.arrival_cost(p,Vector2.ZERO))
	var intercept: Dictionary=m.intercept_solution(p,path)
	check(not intercept.is_empty() and is_equal_approx(float(intercept.eta),1.8),"interceptação respeita recuperação")
	p.ready=0.0
	intercept=m.intercept_solution(p,path)
	check(not intercept.is_empty() and is_equal_approx(float(intercept.eta),.2),"atleta pronto reage à primeira janela")
	m.start(3)
	p=m.players[m.user]
	var rival: Dictionary=m.players[12]
	m.state="play"
	m.ball.owner=12
	m.ball.hands=false
	p.p=Vector2.ZERO
	p.face=Vector2.RIGHT
	p.ready=0.0
	p.v=Vector2.ZERO
	rival.p=Vector2(4,0)
	rival.face=Vector2.LEFT
	m.ball.p=rival.p
	m.ball.h=.11
	m.user_action("slide")
	check(m.ball.owner==12,"carrinho distante não rouba bola")
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_025.gd']","'native_025.gd','native_026_028.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.6–0.2.8 A: recovery, reach limits and available interceptors.")
