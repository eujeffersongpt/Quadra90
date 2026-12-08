#!/usr/bin/env python3
"""Original input buffer for first-touch play and kick preparation."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('context_020.gd')
s=swap(s,'if m.ball.owner<0: return ["switch","sprint"]','''if m.ball.owner<0:
		var athlete: Dictionary=m.players[m.user]
		if athlete.p.distance_to(m.ball.p)<=7.5 or m.pending_receiver==m.user:
			return ["pass","through","shoot","switch","sprint"]
		return ["switch","sprint"]''')
changes['context_020.gd']=s
s=read('main.gd')
s=swap(s,'var aim_height: float=-1.0','''var aim_height: float=-1.0
var prepared_kick: Dictionary={}
const KICK_ACTIONS=["pass","through","loft","shoot"]''')
# Reset buffered actions on pause/restart.
s=swap(s,'\taction_context=""\n\taim_point=Vector3.INF','\taction_context=""\n\tprepared_kick.clear()\n\taim_point=Vector3.INF')
s=swap(s,'''	if next!=action_context:
		touch.clear_action()
		attack_armed=false
		action_context=next''','''	if next!=action_context:
		var old: PackedStringArray=action_context.split("/")
		var received: bool=old.size()>=3 and old[0]=="play" and int(old[1])==model.user and int(old[2])<0 and model.state=="play" and model.ball.owner==model.user
		if not (received and touch.action in KICK_ACTIONS):
			touch.clear_action()
			attack_armed=false
		action_context=next''')
s=swap(s,'func queue_action(action: String, power: float) -> void:','''# Only the controlled player may execute a queued kick. An opponent's
# interception, manual switch, timeout, pause or stoppage cancels it.
func stage_kick(c: Dictionary) -> bool:
	if model.state!="play" or c.action not in KICK_ACTIONS: return false
	if model.ball.owner!=model.user and model.ball.owner>=0: return false
	var p: Dictionary=model.players[model.user]
	if model.ball.owner<0 and p.p.distance_to(model.ball.p)>7.5 and model.pending_receiver!=model.user: return false
	if not prepared_kick.is_empty(): return false
	prepared_kick=c.duplicate()
	prepared_kick["athlete"]=model.user
	prepared_kick["expires"]=model.time+(.65 if model.ball.owner<0 else .35)
	prepared_kick["contact_at"]=-1.0
	prepared_kick["first_touch"]=model.ball.owner<0
	return true

func advance_kick() -> void:
	if prepared_kick.is_empty(): return
	var c: Dictionary=prepared_kick
	if model.state!="play" or model.user!=c.athlete or model.time>c.expires or (model.ball.owner>=0 and model.ball.owner!=c.athlete):
		prepared_kick.clear()
		telemetry.canceled+=1
		return
	var p: Dictionary=model.players[c.athlete]
	# Allow a first-time strike in the same aerial eligibility range as hit_ball.
	var aerial: bool=c.action=="shoot" and model.ball.owner<0 and model.ball.h>=.85 and model.ball.h<2.28 and p.p.distance_to(model.ball.p)<1.05
	if model.ball.owner<0 and not aerial: return
	if c.contact_at<0.0:
		var delay: float=.06 if c.first_touch else (.12 if c.action=="shoot" else .075)
		c.contact_at=model.time+delay
		if not model.ball.hands and not aerial:
			model.pose(p,"windup_shot" if c.action=="shoot" else "windup_pass",delay)
		return
	if model.time+.00001<c.contact_at: return
	if model.user_action(c.action,c.aim,c.power):
		telemetry.command(c.queued_usec,true)
		prepared_kick.clear()

func queue_action(action: String, power: float) -> void:''')
s=swap(s,'\t\tif model.state=="restart": model.restart_aim_height=c.height\n\t\tvar accepted: bool=model.user_action(c.action,c.aim,c.power)','\t\tif stage_kick(c): continue\n\t\tif model.state=="restart": model.restart_aim_height=c.height\n\t\tvar accepted: bool=model.user_action(c.action,c.aim,c.power)')
s=swap(s,'\tcommand_queue.clear()\n\tmodel.tick(Model.STEP)','\tcommand_queue.clear()\n\tadvance_kick()\n\tmodel.tick(Model.STEP)')
changes['main.gd']=s
s=read('pitch_view.gd')
s=swap(s,'\t\t\tmatch p.pose:\n\t\t\t\t"shot","pass","tackle","receive","feint","pullback","dribble":','''			match p.pose:
				"windup_shot","windup_pass":
					var progress: float=smoothstep(0.0,1.0,(model.time-p.pose_started)/maxf(.001,p.pose_until-p.pose_started))
					var amplitude: float=.31 if p.pose=="windup_shot" else .17
					var back: Vector3=Vector3(.13,.10+amplitude*.35*progress,amplitude*progress)
					if contact.x<0:
						back.x=-.13
						left=left.lerp(back,progress)
					else:
						right=right.lerp(back,progress)
					piece.al.rotation.z=.30*progress
					piece.ar.rotation.z=-.30*progress
				"shot","pass","tackle","receive","feint","pullback","dribble":''')
changes['pitch_view.gd']=s
changes['tests/native_021b.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Context=preload("res://context_020.gd")
var total:=0
var failed:=0
func check(ok: bool,label: String) -> void:
	total+=1
	if not ok: failed+=1
	print(("PASS " if ok else "FAIL ")+label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.start_scene(3)
	var m=game.model
	m.possess(m.user)
	var cmd={"action":"shoot","aim":Vector2.RIGHT,"power":.6,"queued_usec":Time.get_ticks_usec(),"height":-1.0}
	check(game.stage_kick(cmd),"chute preparado")
	game.advance_kick()
	check(m.ball.owner==m.user and m.players[m.user].pose=="windup_shot","preparação precede contato")
	m.time+=.05
	game.advance_kick()
	check(m.ball.owner==m.user,"bola permanece no pé antes do contato")
	m.time+=.09
	game.advance_kick()
	check(m.ball.owner<0 and game.prepared_kick.is_empty() and m.players[m.user].pose=="shot","contato libera bola uma única vez")
	m.start(3)
	var id: int=m.user
	var at: Vector2=m.players[id].p
	m.launch_at(at+Vector2(-2,0),Vector2(7,0),Model.RADIUS,0.0,2)
	check("shoot" in Context.buttons(m) and game.stage_kick(cmd),"finalização armada antes da recepção")
	game.advance_kick()
	check(not game.prepared_kick.is_empty() and m.ball.owner<0,"comando aguarda bola sem forçar posse")
	m.possess(id)
	game.advance_kick()
	m.time+=.07
	game.advance_kick()
	check(m.ball.owner<0 and game.prepared_kick.is_empty(),"finalização de primeira após receber")
	m.start(3)
	m.possess(m.user)
	game.stage_kick(cmd)
	m.possess(12)
	game.advance_kick()
	check(game.prepared_kick.is_empty() and m.ball.owner==12,"perda de posse cancela finalização")
	m.start(3)
	m.possess(m.user)
	game.stage_kick(cmd)
	m.time+=1.0
	game.advance_kick()
	check(game.prepared_kick.is_empty() and m.ball.owner==m.user,"comando expirado não dispara chute atrasado")
	game.queue_free()
	await process_frame
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_021.gd']","'native_021.gd','native_021b.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.1 B: first-touch buffer and timed kick preparation.")
