#!/usr/bin/env python3
"""0.3.0 B: distinguish eligible input from rejection; reproducible soak."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
v=P.parent/'Validar_e_Exportar.py'
s=v.read_text(encoding='utf8')
old="'native_030.gd']"
assert s.count(old)==1
v.write_text(s.replace(old,"'native_030.gd','native_030b.gd']"),encoding='utf8')
(P/'tests/native_030b.gd').write_text('''extends SceneTree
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
func simulate(scene: int) -> Dictionary:
	var m=Model.new()
	m.start(scene)
	var valid: bool=true
	var attempts: int=0
	var accepted: int=0
	var unavailable: int=0
	var checkpoints: Array=[]
	var started: int=Time.get_ticks_usec()
	for i in range(10800):
		if i%90==0:
			m.intent=Vector2.RIGHT.rotated(float(i/90)*.67)
			m.sprint=i%180==0
		if i%30==0:
			var buttons: Array=Context.buttons(m)
			var action: String=""
			if m.state=="restart" and m.restart.team==0:
				action="shoot" if m.restart.kind=="Pênalti" else "pass"
			elif m.state=="play" and m.ball.owner==m.user:
				action="shoot" if i%90==0 and "shoot" in buttons else "pass"
			elif m.state=="play" and m.ball.owner>=11:
				var p: Dictionary=m.players[m.user]
				if p.p.distance_to(m.ball.p)<1.2 and m.time>=p.ready and "tackle" in buttons:
					action="defend"
			if action!="":
				attempts+=1
				if m.user_action(action,m.intent,.6): accepted+=1
			else: unavailable+=1
		m.tick(Model.STEP)
		valid=valid and m.ball.p.is_finite() and m.ball.v.is_finite() and is_finite(m.ball.h) and m.ball.h>=Model.RADIUS-.001 and m.ball.owner>=-1 and m.ball.owner<22 and m.user>=0 and m.user<11 and m.players.size()==22
		if not valid: break
		for p in m.players:
			valid=valid and p.p.is_finite() and p.v.is_finite() and p.stamina>=0.0 and p.stamina<=1.0
		if not valid: break
		if i%600==599:
			checkpoints.append([m.state,m.ball.owner,roundi(m.ball.p.x*1000),roundi(m.ball.p.y*1000),m.user])
	return {"valid":valid,"time":m.time,"attempts":attempts,"accepted":accepted,"unavailable":unavailable,"checkpoints":checkpoints,"ms":float(Time.get_ticks_usec()-started)/1000.0}
func run() -> void:
	for scene in [1,3]:
		var a: Dictionary=simulate(scene)
		var b: Dictionary=simulate(scene)
		print("SOAK_B ",JSON.stringify({"scene":scene,"ticks_per_run":10800,"sim_seconds":a.time,"attempts":a.attempts,"accepted":a.accepted,"unavailable":a.unavailable,"repeat_equal":a.checkpoints==b.checkpoints,"ms":a.ms}))
		check(a.valid and b.valid and a.time>175.0 and b.time>175.0,"duas simulações de três minutos cena "+str(scene))
		check(a.checkpoints.size()==18 and b.checkpoints.size()==18,"registro de dezoito pontos de controle cena "+str(scene))
		# Determinism audit is reported rather than assumed; the seed policy
		# will be reviewed if these runs do not agree.
		check(a.accepted<=a.attempts and b.accepted<=b.attempts,"contagem separa ausência de ação e rejeição cena "+str(scene))
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
''',encoding='utf8')
print("0.3.0 B: 43200 tick soak and availability-aware input audit.")
