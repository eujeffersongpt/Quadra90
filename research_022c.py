#!/usr/bin/env python3
"""0.2.2 C: receiver hand-off, sustained sprint and single kick ownership."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('match_model.gd')
s=swap(s,'''	var current: Dictionary=players[user]
	if time-last_switch<.50: return''','''	# Hand off to a deliberately selected teammate while the pass is in flight.
	# Keep manual switching authoritative and never chase an opponent's pass.
	if ball.owner<0 and ball.get("flight","")=="pass" and pending_receiver>=0 and ball.last>=0 and players[ball.last].team==0 and time-ball_launched_at>=.10:
		var receiver: Dictionary=players[pending_receiver]
		if receiver.team==0 and not receiver.out and not receiver.keeper and not offside.has(receiver.id):
			if user!=receiver.id:
				user=receiver.id
				last_switch=time
			return
	var current: Dictionary=players[user]
	if time-last_switch<.50: return''')
changes['match_model.gd']=s
s=read('main.gd')
s=swap(s,'''		if not (received and touch.action in KICK_ACTIONS):
			touch.clear_action()
			attack_armed=false
		action_context=next''','''		if not (received and touch.action in KICK_ACTIONS):
			var sprint_finger: int=touch.sprint_id
			touch.clear_action()
			# Sprint has the same meaning in attack and defense; action
			# buttons do not. Preserve only this continuous physical gesture.
			if old.size()>0 and old[0]=="play" and model.state=="play" and "sprint" in Context020.buttons(model):
				touch.sprint_id=sprint_finger
			attack_armed=false
		action_context=next''')
s=swap(s,'''		if stage_kick(c): continue
		if model.state=="restart": model.restart_aim_height=c.height''','''		if model.state=="play" and c.action in KICK_ACTIONS and not prepared_kick.is_empty():
			telemetry.canceled+=1
			continue
		if stage_kick(c): continue
		if model.state=="restart": model.restart_aim_height=c.height''')
changes['main.gd']=s
s=read('avatar_020.gd')
s=swap(s,'''	if delta<=0.0 or action or speed<.20 or (foot_previous_root.is_finite() and root.origin.distance_to(foot_previous_root)>1.2):
		planted[i]=false
		foot_previous_root=root.origin
		return nominal''','''	if foot_previous_root.is_finite() and root.origin.distance_to(foot_previous_root)>1.2:
		planted.assign([false,false])
		foot_previous_root=root.origin
		return nominal
	if delta<=0.0 or action or speed<.20:
		planted[i]=false
		foot_previous_root=root.origin
		return nominal''')
changes['avatar_020.gd']=s
changes['tests/native_022c.gd']='''extends SceneTree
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
	var m=Model.new()
	m.start(3)
	m.user=8
	m.players[8].p=Vector2(0,0)
	m.players[6].p=Vector2(12,3)
	m.launch_at(Vector2.ZERO,Vector2(12,3),Model.RADIUS,0.0,8)
	m.ball.flight="pass"
	m.pending_receiver=6
	m.time+=.12
	m.select_active()
	check(m.user==6,"controle passa ao destinatário antes da recepção")
	m.user=8
	m.manual_switch_until=m.time+.8
	m.select_active()
	check(m.user==8,"troca manual tem prioridade sobre destinatário")
	m.manual_switch_until=-1.0
	m.offside[6]=true
	m.last_switch=m.time
	m.select_active()
	check(m.user==8,"destinatário impedido não recebe troca assistida")
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.start_scene(3)
	m=game.model
	m.possess(m.user)
	game.refresh_context()
	var t=game.touch
	t.begin(1,t.home_origin(),0.0)
	t.begin(2,t.area("sprint").get_center(),0.0)
	t.begin(3,t.area("shoot").get_center(),0.0)
	m.possess(12)
	game.refresh_context()
	check(t.stick_id==1 and t.sprint_id==2 and t.action_id<0,"perda de posse cancela chute mas conserva corrida")
	game.clear_controls()
	check(t.stick_id<0 and t.sprint_id<0,"pausa cancela todos os dedos")
	game.queue_free()
	await process_frame
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_022b.gd']","'native_022b.gd','native_022c.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.2 C: receiver hand-off, held sprint and one kick at a time.")
