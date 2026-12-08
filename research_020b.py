#!/usr/bin/env python3
"""Quadra 90 0.2.0-dev B: keeper prediction, original turf and quality profiles.
Apply after research_020.py; no Android export, external assets or licensed identities.
"""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def block(s,a,b,new):
    assert s.count(a)==1 and s.count(b)==1
    return s[:s.index(a)]+new.rstrip()+'\n\n'+s[s.index(b,s.index(a)):]
assert 'MAX_PLAY_DISTANCE=38.0' in read('pitch_view.gd')
protected={n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ['touch_input.gd','context_020.gd','pose_math.gd','goal_replay.gd','presentation.gd','project.godot','export_presets.cfg']}
changes={}
s=read('match_model.gd')
s=swap(s,'func ai_target(p: Dictionary) -> Vector2:','''# Preview the same free-flight integration as progress_ball without changing it.
# Stops at the keeper plane; no prediction of future contacts or post rebounds.
func keeper_crossing(team: int, horizon: float=2.1) -> Dictionary:
	if ball.owner>=0: return {}
	var side: float=attack(team)
	var plane: float=(-LINE+KEEPER_TRACK_DEPTH)*side
	var at: Vector2=ball.p
	var velocity: Vector2=ball.v
	var h: float=ball.h
	var vy: float=ball.vy
	var elapsed: float=0.0
	if velocity.x*side>=-0.01 or (at.x-plane)*side<=0.0: return {}
	for i in range(ceili(horizon/STEP)):
		var old: Vector2=at
		var old_h: float=h
		if h>RADIUS+.01 or vy>.04:
			vy-=9.81*STEP
			h+=vy*STEP
			velocity=velocity.rotated(ball.spin*STEP)*exp(-.22*STEP)
			if h<RADIUS:
				h=RADIUS
				vy=-vy*.48 if absf(vy)>1.18 else 0.0
				velocity*=.79
		else:
			velocity=velocity.move_toward(Vector2.ZERO,3.5*STEP)
		at+=velocity*STEP
		if (old.x-plane)*side>0.0 and (at.x-plane)*side<=0.0:
			var f: float=clampf((plane-old.x)/(at.x-old.x),0.0,1.0)
			return {"p":old.lerp(at,f),"h":lerpf(old_h,h,f),"eta":elapsed+STEP*f}
		elapsed+=STEP
		if absf(at.y)>SIDE or velocity.length_squared()<.001: break
	return {}

func ai_target(p: Dictionary) -> Vector2:''')
s=block(s,'\tif p.keeper:\n\t\t# Predict crossing','\tif ball.owner<0 and p.id==pending_receiver','''	if p.keeper:
		if ball.owner<0 and time-ball_launched_at>=KEEPER_REACTION and ball.v.x*side<-5.0:
			var crossing: Dictionary=keeper_crossing(p.team)
			if not crossing.is_empty() and absf(crossing.p.y)<GOAL+2.0 and crossing.h<=BAR+.65:
				return Vector2(crossing.p.x,clampf(crossing.p.y,-KEEPER_TRACK_LIMIT,KEEPER_TRACK_LIMIT))
		var depth: float=maxf(0.5,LINE+bp.x*side)
		var close: float=clampf(depth*.12,1.9,9.0)
		if bp.x*side>0.0: close=8.5
		# Intersect the angle between ball and goal centre, bounded by goal width.
		var lateral: float=bp.y*clampf(close/depth,.12,.52)
		return Vector2((-LINE+close)*side,clampf(lateral,-3.2,3.2))
''')
s=swap(s,'reach=KEEPER_FAST_REACH if ball.v.length()>11.5 and time-ball_launched_at>=KEEPER_REACTION else KEEPER_SLOW_REACH\n\t\theight=2.47','''var fast: bool=ball.v.length()>11.5
		var reacted: bool=time-ball_launched_at>=KEEPER_REACTION
		reach=(KEEPER_FAST_REACH if reacted else .92) if fast else KEEPER_SLOW_REACH
		height=2.47 if reacted or not fast else 1.65''')
s=swap(s,'pose(p,"save",.46)','pose(p,"dive" if absf(ball.p.y-p.p.y)>.72 else "save",.46)')
s=swap(s,'pose(p,"save",.32)','pose(p,"dive" if absf(ball.p.y-p.p.y)>.72 else "save",.32)')
changes['match_model.gd']=s
changes['quality_020.gd']='''extends RefCounted
# Graphics only. Frame-time windows in seconds, not individual frames.
# No claim of thermal measurement; actual Android profiling remains necessary.
const LABELS=["Baixa","Média","Alta"]
var tier: int=2
var mode: int=-1 # -1 auto, otherwise fixed
var ema: float=1.0/30.0
var bad: float=0.0
var good: float=0.0

func reset_window() -> void:
	ema=1.0/30.0
	bad=0.0
	good=0.0

func cycle() -> void:
	mode=mode+1 if mode<2 else -1
	if mode>=0: tier=mode
	reset_window()

func label() -> String:
	return ("Auto · " if mode<0 else "")+LABELS[tier]

func sample(delta: float) -> bool:
	if mode>=0 or delta<=0.0: return false
	var span: float=minf(delta,.25)
	ema=lerpf(ema,minf(delta,.25),1.0-exp(-span*2.0))
	bad=bad+span if ema>.040 else 0.0
	good=good+span if ema<.027 else 0.0
	var previous: int=tier
	if bad>=2.0 and tier>0:
		tier-=1
		bad=0.0
		good=0.0
	elif good>=8.0 and tier<2:
		tier+=1
		bad=0.0
		good=0.0
	return previous!=tier
'''
s=read('pitch_view.gd')
s=swap(s,'var player_offscreen: bool=false','''var player_offscreen: bool=false
var grass_material: ShaderMaterial
var crowd_batches: Array[MultiMesh]=[]
var quality_tier: int=2''')
s=swap(s,'grass.material_override=turf','grass.material_override=turf\n\tgrass_material=turf')
s=swap(s,'\tbuild_stands(root)\n','\tbuild_stands(root)\n\tapply_quality(quality_tier)\n')
s=swap(s,'func build_stands(root: Node3D) -> void:','''# Keep head/body batches in the same deterministic order. Density reduction
# removes a distributed subset instead of emptying whole rows.
func shuffled_seats(count: int,rng: RandomNumberGenerator) -> Array[int]:
	var order: Array[int]=[]
	for i in range(count): order.append(i)
	for i in range(count-1,0,-1):
		var j: int=rng.randi_range(0,i)
		var t: int=order[i]
		order[i]=order[j]
		order[j]=t
	return order

func apply_quality(tier: int) -> void:
	quality_tier=clampi(tier,0,2)
	if is_instance_valid(grass_material):
		grass_material.set_shader_parameter("detail_level",[0.0,.55,1.0][quality_tier])
	var density: float=[.52,.78,1.0][quality_tier]
	for batch in crowd_batches:
		batch.visible_instance_count=roundi(float(batch.instance_count)*density)
	for ink in crowd:
		ink.set_shader_parameter("animation_quality",[0.0,.7,1.0][quality_tier])

func build_stands(root: Node3D) -> void:''')
s=swap(s,'\t\tfor part in range(2):\n\t\t\tvar population=MultiMesh.new()','\t\tvar order: Array[int]=shuffled_seats(person_positions.size(),rng)\n\t\tfor part in range(2):\n\t\t\tvar population=MultiMesh.new()')
s=swap(s,'var at=person_positions[i]+Vector3(0,.40 if part==1 else 0.0,0)','var j: int=order[i]\n\t\t\t\tvar at=person_positions[j]+Vector3(0,.40 if part==1 else 0.0,0)')
s=swap(s,'population.set_instance_color(i,colors[i] if part==0 else Color("#c9a182").darkened(float(i%5)*.07))','population.set_instance_color(i,colors[j] if part==0 else Color("#c9a182").darkened(float(j%5)*.07))')
s=swap(s,'visual.multimesh=population','visual.multimesh=population\n\t\t\tcrowd_batches.append(population)')
s=swap(s,'\tfor part in range(2):\n\t\tvar batch=MultiMesh.new()','\tvar order: Array[int]=shuffled_seats(seats.size(),rng)\n\tfor part in range(2):\n\t\tvar batch=MultiMesh.new()')
s=swap(s,'var at: Vector3=seats[i]+Vector3(0,.40 if part==1 else 0.0,0)','var j: int=order[i]\n\t\t\tvar at: Vector3=seats[j]+Vector3(0,.40 if part==1 else 0.0,0)')
s=swap(s,'batch.set_instance_color(i,colors[i] if part==0 else Color("#c9a182").darkened(float(i%5)*.07))','batch.set_instance_color(i,colors[j] if part==0 else Color("#c9a182").darkened(float(j%5)*.07))')
s=swap(s,'crowd_view.multimesh=batch','crowd_view.multimesh=batch\n\t\tcrowd_batches.append(batch)')
s=swap(s,'var crowd_energy=1.0 if model.state=="goal" else .13','var danger: float=smoothstep(30.0,49.0,absf(b.p.x))*(1.0-smoothstep(12.0,26.0,absf(b.p.y))) if model.state=="play" else 0.0\n\tvar crowd_energy: float=1.0 if model.state=="goal" else .13+.30*danger')
s=swap(s,'"save","throw":\n\t\t\t\t\t# Keep arms bounded','"save","dive","throw":\n\t\t\t\t\tif p.pose=="dive":\n\t\t\t\t\t\tpiece.body.rotation.z=-clampf(contact.x,-1.0,1.0)*.55*blend\n\t\t\t\t\t# Keep arms bounded')
changes['pitch_view.gd']=s
# Original macro/micro turf shader: derivative-based suppression and quality branch.
changes['turf_016.gdshader']='''shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform float detail_level : hint_range(0.0,1.0)=1.0;
varying vec3 wpos;
float hash2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise2(vec2 p){
	vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);
	return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x),f.y);
}
void vertex(){wpos=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
void fragment(){
	vec2 p=wpos.xz;
	float band=sin((p.x+52.5)*3.14159265/7.5);
	float stripe=smoothstep(-.08,.08,band);
	float large=noise2(p*.35);
	float mottled=large*.13;
	float grain=0.0;
	vec2 fine=p*18.0;
	float footprint=max(length(dFdx(fine)),length(dFdy(fine)));
	float fade=1.0-smoothstep(.35,1.5,footprint);
	if(detail_level>.1){
		mottled+=noise2(p*2.8)*.055*detail_level;
		grain=(noise2(fine)-.5)*.13*fade*detail_level;
	}
	// Worn centre and goalmouths. No physical pitch effects are implied.
	float centre=1.0-smoothstep(2.0,10.0,length(p));
	float goalmouth=(1.0-smoothstep(2.0,8.0,abs(p.y)))*smoothstep(42.0,52.5,abs(p.x));
	float wear=max(centre*.20,goalmouth*.25);
	vec3 grass=mix(vec3(.19,.33,.103),vec3(.224,.373,.121),stripe);
	grass=mix(grass,vec3(.30,.30,.15),wear);
	ALBEDO=grass*(.94+mottled+grain);
	ROUGHNESS=clamp(.93+grain,.8,1.0);
	SPECULAR=.14;
}
'''
s=read('crowd.gdshader')
s=swap(s,'uniform float match_time = 0.0;','uniform float match_time = 0.0;\nuniform float animation_quality = 1.0;')
s=swap(s,'    float phase = float(INSTANCE_ID) * 1.618;','    if (animation_quality > 0.01) {\n    float phase = float(INSTANCE_ID) * 1.618;')
s=swap(s,'energy * response * 0.20;','energy * response * 0.20 * animation_quality;\n    }')
changes['crowd.gdshader']=s
s=read('main.gd')
s=swap(s,'const Context020 = preload("res://context_020.gd")','const Context020 = preload("res://context_020.gd")\nconst Quality020 = preload("res://quality_020.gd")')
s=swap(s,'var touch = Touch.new()','var touch = Touch.new()\nvar quality = Quality020.new()')
s=swap(s,'func pause_match() -> void:\n\tclear_controls()','func pause_match() -> void:\n\tclear_controls()\n\tquality.reset_window()')
s=swap(s,'\t\telif Hud.FIXED.has_point(pos):','\t\telif Hud.QUALITY.has_point(pos):\n\t\t\tquality.cycle()\n\t\t\tpitch.apply_quality(quality.tier)\n\t\telif Hud.FIXED.has_point(pos):')
s=swap(s,'\t\ttelemetry.frame(delta)\n\t\tpitch.sync','\t\ttelemetry.frame(delta)\n\t\tif DisplayServer.get_name()!="headless" and quality.sample(delta):\n\t\t\tpitch.apply_quality(quality.tier)\n\t\tpitch.sync')
changes['main.gd']=s
s=read('hud.gd')
s=swap(s,'const REPLAY = Rect2(920,486,330,48)','const REPLAY = Rect2(920,486,330,48)\nconst QUALITY = Rect2(920,542,330,48)')
s=swap(s,'\t\t\tbutton(REPLAY,"Replay do último gol",false,16)','\t\t\tbutton(REPLAY,"Replay do último gol",false,16)\n\t\t\tbutton(QUALITY,"Gráficos: "+host.quality.label(),false,16)')
changes['hud.gd']=s
changes['tests/native_020b.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Quality=preload("res://quality_020.gd")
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
	m.launch_at(Vector2(40,0),Vector2(22,5),.13,2.0,8)
	var snapshot: Dictionary=m.ball.duplicate(true)
	var projected: Dictionary=m.keeper_crossing(1)
	check(not projected.is_empty() and projected.p.y>1.0 and projected.eta>0.0 and projected.eta<2.1,"previsão de cruzamento no plano")
	check(m.ball==snapshot,"previsão não altera bola")
	m.ball.spin=.45
	var curved: Dictionary=m.keeper_crossing(1)
	check(not curved.is_empty() and curved.p.y>projected.p.y,"efeito lateral muda previsão")
	m.launch_at(Vector2(-40,0),Vector2(-22,5),.13,2.0,19)
	var mirrored: Dictionary=m.keeper_crossing(0)
	check(not mirrored.is_empty() and absf(mirrored.p.x+projected.p.x)<.001 and absf(mirrored.p.y-projected.p.y)<.001,"simetria dos goleiros")
	m.start(3)
	var keeper: Dictionary=m.players[11]
	m.launch_at(keeper.p+Vector2(-1.4,0),Vector2(20,0),.13,0.0,8)
	check(not m.in_reception_range(keeper),"sem alcance máximo antes da reação")
	m.time+=Model.KEEPER_REACTION+.01
	check(m.in_reception_range(keeper),"alcance após tempo de reação")
	var q=Quality.new()
	for i in range(20): q.sample(.05)
	check(q.tier==2,"pico breve não reduz qualidade")
	for i in range(120): q.sample(.05)
	check(q.tier==0,"redução sustentada em dois degraus")
	for i in range(1200): q.sample(.02)
	check(q.tier==2,"recuperação com janela longa")
	q.cycle()
	check(q.mode==0 and q.tier==0,"perfil fixo baixo")
	for i in range(1200): q.sample(.01)
	check(q.tier==0,"perfil fixo não oscila")
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	game.start_scene(3)
	var view=game.pitch
	view.apply_quality(0)
	var density_ok: bool=view.crowd_batches.size()==8
	for batch in view.crowd_batches:
		density_ok=density_ok and batch.visible_instance_count<batch.instance_count and batch.visible_instance_count>0
	check(density_ok,"oito lotes de torcida reduzidos")
	var same_order: bool=true
	for i in range(0,view.crowd_batches.size(),2):
		var body: MultiMesh=view.crowd_batches[i]
		var head: MultiMesh=view.crowd_batches[i+1]
		same_order=same_order and body.visible_instance_count==head.visible_instance_count
		for j in range(mini(body.visible_instance_count,10)):
			var a: Vector3=body.get_instance_transform(j).origin
			var b: Vector3=head.get_instance_transform(j).origin
			same_order=same_order and absf(a.x-b.x)<.001 and absf(a.z-b.z)<.001
	check(same_order,"cabeça e corpo mantêm o mesmo assento")
	view.apply_quality(2)
	var restored: bool=true
	for batch in view.crowd_batches: restored=restored and batch.visible_instance_count==batch.instance_count
	check(restored and view.grass_material.get_shader_parameter("detail_level")==1.0,"restauração da qualidade alta")
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_020.gd']","'native_020.gd','native_020b.gd']")
for n,s in changes.items(): (P/n).write_text(s,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
assert all(hashlib.sha256((P/n).read_bytes()).hexdigest()==h for n,h in protected.items())
print("0.2.0-dev B: keeper, turf and quality profiles; no APK exported.")
