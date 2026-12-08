#!/usr/bin/env python3
"""0.2.2 B: keeper contact classification, grounded collection and recovery."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('play_022.gd')
s+='''
# Classify the INCOMING ball at contact. No random result, no intervention
# outside the legal reception radius; the rule engine retains authority.
static func keeper_contact(velocity: Vector2,keeper_velocity: Vector2,height: float,lateral: float) -> Dictionary:
	var speed: float=(velocity-keeper_velocity).length()
	var limit: float=14.0 if lateral<.65 and height<1.35 else 11.5
	var parry: bool=speed>limit
	var kind: String="save"
	if height<.48 and lateral<.85 and speed<9.0:
		kind="collect"
	elif lateral>.95 and speed>6.0:
		kind="dive"
	var duration: float=.64 if kind=="dive" else (.36 if kind=="collect" else .32)
	if parry: duration=maxf(duration,.46)
	return {"kind":kind,"duration":duration,"parry":parry,"speed":speed}
'''
changes['play_022.gd']=s
s=read('match_model.gd')
s=swap(s,'''	var catch_speed: float=14.0 if absf(ball.p.y-p.p.y)<.65 and ball.h<1.35 else 11.5
	if can_handle and ball.v.length()>catch_speed:''','''	var keeper_contact: Dictionary={}
	if can_handle:
		keeper_contact=Play022.keeper_contact(ball.v,p.v,ball.h,absf(ball.p.y-p.p.y))
	if can_handle and keeper_contact.parry:''')
s=swap(s,'''		p.ready=time+.46
		pending_receiver=-1
		pose(p,"dive" if absf(ball.p.y-p.p.y)>.95 and ball.v.length()>4.0 else "save",.46)''','''		p.ready=time+float(keeper_contact.duration)
		pending_receiver=-1
		pose(p,keeper_contact.kind,keeper_contact.duration)''')
s=swap(s,'''	if can_handle:
		pose(p,"save",.28)
		note("save","Encaixe do goleiro.",{"id":id})''','''	if can_handle:
		pose(p,keeper_contact.kind,keeper_contact.duration)
		note("save","Encaixe do goleiro.",{"id":id,"kind":keeper_contact.kind})''')
changes['match_model.gd']=s
s=read('pitch_view.gd')
s=swap(s,'"save","dive","throw":','"save","dive","collect","throw":')
changes['pitch_view.gd']=s
s=read('avatar_020.gd')
s=swap(s,'''	elif p.pose=="slide":
		rotation.x=-1.05*envelope''','''	elif p.pose=="collect":
		# Bend the upper body around the pelvis while the planted legs stay
		# on the turf. Unlike the old root hop, this is a grounded scoop.
		var pivot: Vector3=skeleton.get_bone_pose_position(1)
		var bend=Basis(Vector3.RIGHT,-.58*envelope)
		for i in [1,8,9,10,11,12]:
			var at: Vector3=skeleton.get_bone_pose_position(i)
			var basis=Basis(skeleton.get_bone_pose_rotation(i))
			pose_bone(i,pivot+bend*(at-pivot),bend*basis)
	elif p.pose=="slide":
		rotation.x=-1.05*envelope''')
changes['avatar_020.gd']=s
changes['tests/native_022b.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Play=preload("res://play_022.gd")
var total:=0
var failed:=0
func check(ok: bool,label: String) -> void:
	total+=1
	if not ok: failed+=1
	print(("PASS " if ok else "FAIL ")+label)
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var low: Dictionary=Play.keeper_contact(Vector2(5,0),Vector2.ZERO,.11,.25)
	check(low.kind=="collect" and not low.parry,"bola lenta e baixa é recolhida sem salto")
	var central: Dictionary=Play.keeper_contact(Vector2(11,0),Vector2.ZERO,1.1,.3)
	check(central.kind=="save" and not central.parry,"encaixe frontal sem mergulho")
	var wide: Dictionary=Play.keeper_contact(Vector2(24,0),Vector2.ZERO,1.1,1.3)
	check(wide.kind=="dive" and wide.parry and wide.duration>.6,"espalmada lateral com recuperação")
	var m=Model.new()
	m.start(3)
	var keeper: Dictionary=m.players[11]
	keeper.p=Vector2(49,0)
	keeper.v=Vector2.ZERO
	m.launch_at(Vector2(48.8,.2),Vector2(5,0),Model.RADIUS,0.0,8)
	m.receive(keeper)
	check(m.ball.hands and m.ball.owner==11 and keeper.pose=="collect","contato real recolhe bola")
	m.start(3)
	keeper=m.players[11]
	keeper.p=Vector2(49,0)
	m.launch_at(Vector2(48.8,1.25),Vector2(24,0),1.1,0.0,8)
	m.receive(keeper)
	check(m.ball.owner<0 and not m.ball.hands and keeper.pose=="dive" and keeper.ready-m.time>.6,"rebote permanece livre após defesa lateral")
	m.start(3)
	keeper=m.players[11]
	keeper.p=Vector2(49,0)
	m.launch_at(Vector2(48.8,.2),Vector2(5,0),Model.RADIUS,0.0,12)
	m.no_hands_team=1
	m.receive(keeper)
	check(not m.ball.hands,"recuo não autoriza encaixe com mãos")
	# Run two short live 11v11 sequences with actual tactical ticks, not isolated helpers.
	for scene in [1,3]:
		m.start(scene)
		m.intent=Vector2(.85,.35)
		var valid: bool=true
		for i in range(600):
			if i%120==0:
				m.intent=Vector2.RIGHT.rotated(float(i/120)*.9)
				m.sprint=i%240==0
			if m.state=="restart" and m.restart.team==0:
				m.user_action("shoot" if m.restart.kind=="Pênalti" else "pass")
			elif m.state=="play" and i%90==0 and m.ball.owner==m.user:
				m.user_action("pass" if i%180==0 else "shoot",m.intent,.60)
			m.tick(Model.STEP)
			valid=valid and m.ball.p.is_finite() and m.ball.v.is_finite() and m.ball.h>=Model.RADIUS-.001 and m.user>=0 and m.user<11
			for p in m.players: valid=valid and p.p.is_finite() and p.v.is_finite() and p.stamina>=0.0 and p.stamina<=1.0
		check(valid and m.time>8.0,"sequência 11v11 de dez segundos cena "+str(scene))
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_022.gd']","'native_022.gd','native_022b.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.2 B: keeper contact and recovery.")
