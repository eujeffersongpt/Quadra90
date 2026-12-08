#!/usr/bin/env python3
"""Quadra 90 0.2.0-dev A: original gameplay/UI/camera improvements.
Apply once after visual_016.py and visual_017.py, on a disposable working tree.
No proprietary assets, Android export or external game files required.
"""
from pathlib import Path
import hashlib
import re

P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1, (a[:120],s.count(a))
    return s.replace(a,b,1)
def block(s,a,b,new):
    assert s.count(a)==1 and s.count(b)==1
    return s[:s.index(a)]+new.rstrip()+'\n\n'+s[s.index(b,s.index(a)):]
assert 'config/version="0.1.7"' in read('project.godot')
protected={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['pose_math.gd','goal_replay.gd','presentation.gd','project.godot','export_presets.cfg']}
changes={}
changes['context_020.gd']='''extends RefCounted
# A context owns every pending touch. Never reinterpret a released finger.
static func key(m) -> String:
	var restart_key: String=""
	if m.state=="restart":
		restart_key="%s/%s/%s" % [m.restart.get("kind",""),m.restart.get("team",-1),m.restart.get("taker",-1)]
	return "%s/%s/%s/%s/%s" % [m.state,m.user,m.ball.get("owner",-1),m.ball.get("hands",false),restart_key]

static func buttons(m) -> Array:
	if m.state=="restart":
		if m.restart.team!=0: return []
		match m.restart.kind:
			"Pênalti": return ["shoot"]
			"Lateral","Saída de bola","Impedimento","Dois toques","Recuo irregular": return ["pass"]
			"Escanteio","Tiro de meta": return ["pass","through"]
			_: return ["pass","through","shoot"]
	if m.state!="play": return []
	if m.ball.owner==m.user:
		return ["pass","through"] if m.ball.hands else ["pass","through","shoot","tackle","sprint"]
	if m.ball.owner<0: return ["switch","sprint"]
	if m.players[m.ball.owner].team==0: return ["switch","sprint"]
	return ["switch","tackle","press","sprint"]

static func label(m,k: String) -> String:
	if m.state=="restart":
		if k=="pass" and m.restart.kind=="Lateral": return "LATERAL"
		if k=="through": return "ALÇAR"
	match k:
		"pass": return "PASSE"
		"through": return "ENFIAR"
		"shoot": return "CHUTE"
		"tackle": return "FINTA" if m.ball.owner==m.user else "DESARME"
		"switch": return "TROCA"
		"sprint": return "CORRER"
		"press": return "APOIO"
	return ""
'''
s=read('touch_input.gd')
s=swap(s,'"switch":Rect2(1170,385,87,62)','"switch":Rect2(1170,385,87,62),\n\t"sprint":Rect2(968,560,88,74),\n\t"press":Rect2(1064,476,88,66)')
s=swap(s,'var fixed := false','var fixed := false\nvar allowed: Array=AREAS.keys()\n\nfunc clear_action() -> void:\n\taction_id=-1\n\taction=""\n\tstarted=0.0')
s=swap(s,'for k in AREAS:\n\t\t\tif AREAS[k].has_point(point):','for k in allowed:\n\t\t\tif AREAS[k].has_point(point):')
s=swap(s,'if canceled or not AREAS[k].grow(6.0).has_point(point):','if canceled or k not in allowed or k in ["sprint","press"] or not AREAS[k].grow(6.0).has_point(point):')
s=swap(s,'if stick_id==id:\n\t\tdrag=point-origin','if stick_id==id:\n\t\tdrag=point-origin\n\telif action_id==id and action in ["sprint","press"] and not AREAS[action].grow(6.0).has_point(point):\n\t\tclear_action()')
changes['touch_input.gd']=s
s=read('main.gd')
s=swap(s,'const Model = preload("res://match_model.gd")','const Model = preload("res://match_model.gd")\nconst Context020 = preload("res://context_020.gd")')
s=swap(s,'var attack_armed := false','var attack_armed := false\nvar action_context := ""')
s=swap(s,'func queue_action(action: String, power: float) -> void:\n\tcommand_queue.append({"action":action,"power":power,"aim":current_direction(),"queued_usec":Time.get_ticks_usec()})','''func refresh_context() -> void:
	var next: String=Context020.key(model)
	if next!=action_context:
		touch.clear_action()
		attack_armed=false
		action_context=next
	touch.allowed=Context020.buttons(model)

func queue_action(action: String, power: float) -> void:
	command_queue.append({"action":action,"power":power,"aim":current_direction(),"queued_usec":Time.get_ticks_usec(),"context":Context020.key(model)})''')
s=swap(s,'\t\tvar before=touch.action_id\n\t\ttouch.begin','\t\trefresh_context()\n\t\tvar before=touch.action_id\n\t\ttouch.begin')
s=swap(s,'\tvar was_action=touch.action_id==id','\trefresh_context()\n\tvar was_action=touch.action_id==id')
s=swap(s,'\t\tif k!="": queue_action(k,action.power)','\t\tif k=="through" and model.state=="restart": k="loft"\n\t\tif k!="": queue_action(k,action.power)')
s=swap(s,'\tmodel.contain = false\n','\tmodel.contain = false\n\tmodel.second_press = false\n\taction_context=""\n')
s=swap(s,'\ttouch.tick(delta)','\trefresh_context()\n\ttouch.tick(delta)')
s=swap(s,'model.sprint = touch.sprinting() or Input.is_physical_key_pressed(KEY_SHIFT)','model.sprint = touch.sprinting() or touch.action=="sprint" or Input.is_physical_key_pressed(KEY_SHIFT)')
s=swap(s,'\tfor c in command_queue:\n\t\tvar accepted: bool=model.user_action(c.action,c.aim,c.power)','''	model.second_press = touch.action=="press" or (("press" in touch.allowed) and Input.is_physical_key_pressed(KEY_G))
	for c in command_queue:
		if c.context!=Context020.key(model):
			telemetry.canceled+=1
			continue
		var accepted: bool=model.user_action(c.action,c.aim,c.power)''')
s=swap(s,'\tmodel.tick(Model.STEP)\n\tgoal_replay.observe(model)','\tmodel.tick(Model.STEP)\n\trefresh_context()\n\tgoal_replay.observe(model)')
changes['main.gd']=s
s=read('hud.gd')
s=swap(s,'const Touch = preload("res://touch_input.gd")','const Touch = preload("res://touch_input.gd")\nconst Context020 = preload("res://context_020.gd")')
s=swap(s,'"switch":Color("#536579")}[key]','"switch":Color("#536579"),"sprint":Color("#397c84"),"press":Color("#68548e")}[key]')
s=swap(s,'\t\t"switch":\n\t\t\tdraw_line','''		"sprint","press":
			draw_line(at+Vector2(-11,8),at+Vector2(3,-8),col,2.5,true)
			draw_line(at+Vector2(3,-8),at+Vector2(3,2),col,2.5,true)
			draw_line(at+Vector2(3,-8),at+Vector2(-7,-8),col,2.5,true)
			if key=="press": draw_circle(at+Vector2(10,8),4,col)
		"switch":
			draw_line''')
s=block(s,'\tvar has_attack: bool=','\tif t.action in ["shoot","through"]:', '''	for k in Context020.buttons(m):
		action_button(Touch.AREAS[k],k,Context020.label(m,k),t.action==k)
	if host.pitch.player_offscreen:
		center(Rect2(455,545,370,32),"ATLETA FORA · consulte o radar",16,ACCENT)
''')
changes['hud.gd']=s
s=read('match_model.gd')
s=swap(s,'var contain := false','var contain := false\nvar second_press := false')
# Anticipation uses forward speed, acceleration, readiness and stamina; no guaranteed recovery.
s=swap(s,'func choose_pressers() -> void:','''func arrival_cost(p: Dictionary, point: Vector2, nominal_speed: float=6.0) -> float:
	var offset: Vector2=point-p.p
	var d: float=maxf(0.0,offset.length()-.42)
	var top: float=nominal_speed*p.pace*(.72+.28*p.stamina)
	var accel: float=10.4*(.75+.25*p.stamina)
	var initial: float=clampf(p.v.dot(offset.normalized()),0.0,top)
	var ramp: float=(top-initial)/accel
	var ramp_distance: float=initial*ramp+.5*accel*ramp*ramp
	var travel: float=0.0
	if d<=ramp_distance:
		travel=(sqrt(initial*initial+2.0*accel*d)-initial)/accel
	else:
		travel=ramp+(d-ramp_distance)/maxf(top,.1)
	return maxf(0.0,p.ready-time)+travel+.12

func best_arrival(team: int, point: Vector2, exclude: int=-1) -> int:
	var candidate: int=-1
	var best: float=INF
	for p in players:
		if p.team!=team or p.out or p.keeper or p.id==exclude: continue
		var cost: float=arrival_cost(p,point)
		if cost<best:
			best=cost
			candidate=p.id
	return candidate

func choose_pressers() -> void:''')
s=swap(s,'var best=nearest(team,ball.p,exclude,true)','var predicted: Vector2=bounded_target(ball.p+(ball.v*.25).limit_length(5.0)) if ball.owner<0 else ball.p\n\t\tvar best=best_arrival(team,predicted,exclude)')
s=swap(s,'players[old].p.distance_to(ball.p)<players[best].p.distance_to(ball.p)+1.25','arrival_cost(players[old],predicted)<arrival_cost(players[best],predicted)+.20')
s=swap(s,'var cost: float=q.p.distance_to(spot)+(3.0 if role(q) in ["W","ST"] else 0.0)','var cost: float=arrival_cost(q,spot)+(.45 if role(q) in ["W","ST"] else 0.0)')
s=swap(s,'var candidate=nearest(0,ball.p+ball.v*.16,user,true)','var candidate=best_arrival(0,bounded_target(ball.p+(ball.v*.25).limit_length(5.0)),user)')
s=swap(s,'var cap: float=KEEPER_MOVE_SPEED if p.keeper else (6.0 if p.id==pressers[p.team] else 4.9)','var cap: float=KEEPER_MOVE_SPEED if p.keeper else (6.0 if p.id==pressers[p.team] else 4.9)\n\t\t\tif second_press and p.team==0 and p.id==pressers[0] and ball.owner>=0 and players[ball.owner].team==1:\n\t\t\t\tcap=7.0')
s=swap(s,'if best>=0 and ball.owner>=0 and players[best].p.distance_to(ball.p)>15.0+5.0*pressing[team]: best=-1','if best>=0 and ball.owner>=0 and players[best].p.distance_to(ball.p)>15.0+5.0*pressing[team]+(4.0 if team==0 and second_press else 0.0): best=-1')
changes['match_model.gd']=s
s=read('pitch_view.gd')
s=swap(s,'const MAX_YAW=0.2792526803','const MAX_YAW=0.2792526803\nconst MAX_PLAY_DISTANCE=38.0\nvar player_offscreen: bool=false')
s=swap(s,'var midpoint: Vector2=u.p.lerp(b.p,weight)','var midpoint: Vector2=u.p.lerp(b.p,weight).lerp(b.p,smoothstep(12.0,28.0,distance))')
s=swap(s,'camera_distance=maxf(safe_distance,lerpf(camera_distance,aim_distance,1.0 if immediate else 1.0-exp(-delta*3.2)))','''		# Ball visibility wins over forcing two widely separated subjects into frame.
		var ball_fit: float=rotated_distance(follow,b.p,b.p,b.h,broadcast_yaw,aspect,preferred)
		if ball_fit>MAX_PLAY_DISTANCE:
			follow=Vector3(b.p.x,maxf(.5,b.h),b.p.y)
			ball_fit=rotated_distance(follow,b.p,b.p,b.h,broadcast_yaw,aspect,preferred)
			safe_distance=rotated_distance(follow,u.p,b.p,b.h,broadcast_yaw,aspect,preferred)
		camera_distance=clampf(maxf(ball_fit,minf(safe_distance,MAX_PLAY_DISTANCE),lerpf(camera_distance,minf(aim_distance,MAX_PLAY_DISTANCE),1.0 if immediate else 1.0-exp(-delta*3.2))),preferred,MAX_PLAY_DISTANCE)'''.lstrip('\t'))
# maxf accepts two arguments, so nest three terms explicitly.
s=swap(s,'maxf(ball_fit,minf(safe_distance,MAX_PLAY_DISTANCE),lerpf(camera_distance,minf(aim_distance,MAX_PLAY_DISTANCE),1.0 if immediate else 1.0-exp(-delta*3.2)))','maxf(ball_fit,maxf(minf(safe_distance,MAX_PLAY_DISTANCE),lerpf(camera_distance,minf(aim_distance,MAX_PLAY_DISTANCE),1.0 if immediate else 1.0-exp(-delta*3.2))))')
s=swap(s,'\tprevious_broadcast=broadcast','''	var athlete_point=Vector3(u.p.x,1.0,u.p.y)
	player_offscreen=camera.is_position_behind(athlete_point) or not get_viewport().get_visible_rect().has_point(camera.unproject_position(athlete_point))
	previous_broadcast=broadcast''')
changes['pitch_view.gd']=s
# Original crowd reaction, no additional individual nodes or proprietary textures.
s=read('crowd.gdshader')
s=swap(s,'VERTEX.y += max(0.0, sin(match_time * 7.0 + phase)) * energy * 0.22;','''float pace = 4.0 + fract(float(INSTANCE_ID) * 0.173) * 3.0;
    float response = 0.55 + fract(float(INSTANCE_ID) * 0.317) * 0.45;
    VERTEX.y += max(0.0, sin(match_time * pace + phase)) * energy * response * 0.20;''')
changes['crowd.gdshader']=s
# New visual policy supersedes the old requirement to keep a far-away athlete visible at any zoom.
s=read('tests/visual_native_017.gd')
s=swap(s,'for p in [Vector3(m.players[m.user].p.x,2.1,m.players[m.user].p.y),Vector3(m.ball.p.x,m.ball.h,m.ball.p.y)]:','for p in [Vector3(m.ball.p.x,m.ball.h,m.ball.p.y)]:')
s=swap(s,'check(framing,"240 quadros dinâmicos: bola e jogador permanecem na tela")','check(framing and v.camera_distance<=Pitch.MAX_PLAY_DISTANCE,"240 quadros dinâmicos: bola visível com zoom limitado")')
changes['tests/visual_native_017.gd']=s
changes['tests/native_020.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Context=preload("res://context_020.gd")
const Touch=preload("res://touch_input.gd")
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
	game.set_physics_process(false)
	game.start_scene(3)
	var m=game.model
	m.possess(m.user)
	game.refresh_context()
	check("shoot" in game.touch.allowed and "press" not in game.touch.allowed,"HUD ataque")
	var t=game.touch
	game.pointer_begin(1,Vector2(140,580))
	game.pointer_begin(2,Touch.AREAS.shoot.get_center())
	m.possess(12)
	game.pointer_end(2,Touch.AREAS.shoot.get_center())
	check(game.command_queue.is_empty() and t.stick_id==1 and t.action_id<0,"perda de posse cancela chute, conserva joystick")
	check("press" in t.allowed and "shoot" not in t.allowed,"HUD defesa")
	game.pointer_begin(2,Touch.AREAS.press.get_center())
	check(t.action=="press","apoio contextual")
	t.move(2,Vector2(800,300))
	check(t.action=="","arrastar para fora cancela apoio")
	m.launch_at(Vector2.ZERO,Vector2(10,0),Model.RADIUS,0,12)
	game.refresh_context()
	check("switch" in t.allowed and "tackle" not in t.allowed,"HUD bola livre")
	m.begin_restart("Pênalti",0,Vector2(41.5,0))
	game.refresh_context()
	check(t.allowed==["shoot"],"HUD pênalti")
	m.begin_restart("Lateral",0,Vector2(0,34))
	game.refresh_context()
	check(t.allowed==["pass"],"HUD lateral")
	game.start_scene(3)
	m=game.model
	var a: Dictionary=m.players[1].duplicate(true)
	var b: Dictionary=a.duplicate(true)
	a.p=Vector2(-5,0);b.p=Vector2(-5,0)
	a.v=Vector2(4,0);b.v=Vector2.ZERO
	check(m.arrival_cost(a,Vector2.ZERO)<m.arrival_cost(b,Vector2.ZERO),"velocidade inicial reduz chegada")
	a.stamina=.1;b.stamina=1.0;a.v=Vector2.ZERO
	check(m.arrival_cost(a,Vector2(15,0))>m.arrival_cost(b,Vector2(15,0)),"fadiga influencia seleção")
	m.players[m.user].p=Vector2(-50,-30)
	m.ball.p=Vector2(50,30);m.ball.h=.13
	game.pitch.sync(m,0.0)
	var screen: Vector2=game.pitch.camera.unproject_position(Vector3(50,.13,30))
	check(game.pitch.camera_distance<=38.0 and root.get_visible_rect().has_point(screen) and game.pitch.player_offscreen,"bola legível, atleta distante indicado")
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
'''
# Validate all anchors before changing any source. Keep old version/export identity deliberately.
for n,s in changes.items(): (P/n).write_text(s,encoding='utf8')
assert all(hashlib.sha256((P/n).read_bytes()).hexdigest()==h for n,h in protected.items())
validator=P.parent/'Validar_e_Exportar.py'
v=validator.read_text(encoding='utf8')
validator.write_text(swap(v,"'visual_native_017.gd']","'visual_native_017.gd','native_020.gd']"),encoding='utf8')
print("0.2.0-dev A: applied; no APK exported.")
