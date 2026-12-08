from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('match_model.gd')
s=swap(s,'func tackle(id: int) -> bool:','func tackle(id: int, slide: bool=false) -> bool:')
s=swap(s,'from.length()>1.65 or facing<.18','from.length()>(1.95 if slide else 1.65) or facing<.18')
s=swap(s,'p.ready=time+.45\n\tpose(p,"tackle",.28)','p.ready=time+(.76 if slide else .45)\n\tpose(p,"slide" if slide else "tackle",.64 if slide else .28)')
s=swap(s,'behind<-.64 and from.length()<1.4 and p.v.length()>3.4','behind<(-.45 if slide else -.64) and from.length()<(1.65 if slide else 1.4) and (slide or p.v.length()>3.4)')
s=swap(s,'ball.p.distance_to(p.p)<1.24*p.defense','ball.p.distance_to(p.p)<(1.52 if slide else 1.24)*p.defense')
s=swap(s,'launch_at(ball.p,d*3.8,RADIUS,0.0,id)','launch_at(ball.p,d*(5.2 if slide else 3.8),RADIUS,0.0,id)')
s=swap(s,'if action=="defend":\n\t\treturn tackle(user)','if action=="slide":\n\t\treturn tackle(user,true)\n\tif action=="defend":\n\t\treturn tackle(user)')
s=swap(s,'move_player(u,v.normalized(),speed,dt)','if u.pose=="slide" and time<u.ready:\n\t\tspeed=0.0\n\tmove_player(u,v.normalized(),speed,dt)')
s=swap(s,'if r in ["W","ST","AM"]: x=minf(x,safe_line(p.team)-1.0)\n\t\treturn bounded_target(Vector2(x*side,y*side))','''if r in ["W","ST","AM"]: x=minf(x,safe_line(p.team)-1.0)
		var spot: Vector2=bounded_target(Vector2(x*side,y*side))
		if r in ["W","ST","AM","CM"] and p.id!=ball.owner:
			spot=support_space(p,spot)
		return spot''')
s=swap(s,'func ai_target(p: Dictionary) -> Vector2:','''func support_space(p: Dictionary, anchor: Vector2) -> Vector2:
	# Seek a usable passing lane without abandoning the formation or entering offside.
	var side: float=attack(p.team)
	var best: Vector2=anchor
	var score_best: float=-INF
	for offset in [Vector2.ZERO,Vector2(3,-5),Vector2(3,5),Vector2(-3,-4),Vector2(-3,4),Vector2(5,0)]:
		var at: Vector2=anchor+offset*side
		at.x=minf(at.x*side,safe_line(p.team)-1.0)*side
		at=bounded_target(at)
		var opponent_gap: float=9.0
		var teammate_gap: float=8.0
		for q in players:
			if q.out or q.id==p.id: continue
			if q.team==p.team:
				teammate_gap=minf(teammate_gap,at.distance_to(q.p))
			else:
				opponent_gap=minf(opponent_gap,at.distance_to(q.p))
		var merit: float=opponent_gap*.7+lane_clearance(ball.p,at,p.team)*.9+teammate_gap*.35-at.distance_to(anchor)*.25-at.distance_to(p.p)*.08
		if merit>score_best:
			score_best=merit
			best=at
	return best

func ai_target(p: Dictionary) -> Vector2:''')
changes['match_model.gd']=s
s=read('context_020.gd')
s=swap(s,'return ["switch","tackle","press","sprint"]','return ["switch","tackle","slide","press","sprint"]')
s=swap(s,'"sprint": return "CORRER"','"slide": return "CARRINHO"\n\t\t"sprint": return "CORRER"')
changes['context_020.gd']=s
s=read('touch_input.gd')
s=swap(s,'"shoot":Rect2(1173,555,91,85),','"shoot":Rect2(1173,555,91,85),\n\t"slide":Rect2(1173,555,91,85),')
changes['touch_input.gd']=s
s=read('hud.gd')
s=swap(s,'"switch":Color("#536579")','"slide":Color("#a45c3f"),"switch":Color("#536579")')
s=swap(s,'\t\t"tackle":','\t\t"tackle","slide":')
changes['hud.gd']=s
s=read('pitch_view.gd')
s=swap(s,'\t\tpiece.avatar.sync_pose(piece,speed)','''		piece.avatar.sync_pose(piece,speed)
		piece.avatar.action_pose(p,model.time,piece.node.to_local(p.pose_contact))''')
changes['pitch_view.gd']=s
s=read('avatar_020.gd')
s+='''
# Transform the visible rig only: simulation contact and reach remain authoritative.
func action_pose(p: Dictionary,now: float,contact: Vector3) -> void:
	rotation=Vector3.ZERO
	position=Vector3.ZERO
	if now>=p.pose_until: return
	var phase: float=clampf((now-p.pose_started)/maxf(.001,p.pose_until-p.pose_started),0.0,1.0)
	var envelope: float=sin(PI*phase)
	if p.pose=="dive":
		var side: float=signf(contact.x)
		if absf(side)<.1: side=1.0
		rotation.z=-side*1.19*envelope
		position.x=side*.38*envelope
		position.y=.14*envelope
	elif p.pose=="slide":
		rotation.x=-1.05*envelope
		position.z=-.24*envelope
		position.y=.11*envelope
	elif p.pose in ["shot","pass"]:
		rotation.y=clampf(contact.x*.2,-.28,.28)*envelope
		rotation.x=-.08*envelope
'''
changes['avatar_020.gd']=s
s=read('pitch_view.gd') if 'pitch_view.gd' not in changes else changes['pitch_view.gd']
s=swap(s,'\tquality_tier=clampi(tier,0,2)\n','\tquality_tier=clampi(tier,0,2)\n\tget_viewport().scaling_3d_scale=[.72,.85,1.0][quality_tier]\n')
changes['pitch_view.gd']=s
s=read('telemetry.gd')
s=swap(s,'var play_seconds:=0.0','''var play_seconds:=0.0
var render_clock:=0.0
var render_samples: Array[Dictionary]=[]

func sample_render(delta: float,quality_tier: int,scale: float) -> void:
	render_clock+=delta
	if render_clock<1.0: return
	render_clock=0.0
	if render_samples.size()>=1800: return
	render_samples.append({"elapsed_s":play_seconds,"fps":Performance.get_monitor(Performance.TIME_FPS),"process_ms":Performance.get_monitor(Performance.TIME_PROCESS)*1000.0,"physics_ms":Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)*1000.0,"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"static_ram_bytes":Performance.get_monitor(Performance.MEMORY_STATIC),"quality":quality_tier,"resolution_scale":scale})''')
s=swap(s,'"version":"0.1.5"','"version":"0.2.0"')
s=swap(s,'"limits":"CPU frame intervals and action queue only; no touch-to-photon, GPU or thermal data"','"render_samples":render_samples,"limits":"Frame intervals, engine CPU monitors and render counters; no touch-to-photon, direct GPU timing or thermal data"')
changes['telemetry.gd']=s
s=read('main.gd')
s=swap(s,'\t\ttelemetry.frame(delta)\n','\t\ttelemetry.frame(delta)\n\t\ttelemetry.sample_render(delta,quality.tier,pitch.get_viewport().scaling_3d_scale)\n')
changes['main.gd']=s
changes['tests/native_020g.gd']='''extends SceneTree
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
	game.set_physics_process(false)
	game.set_process(false)
	game.start_scene(3)
	var m=game.model
	var p=m.players[m.user]
	var rival=m.players[12]
	m.state="play"
	m.ball.owner=12
	m.ball.hands=false
	p.p=Vector2.ZERO
	p.face=Vector2.RIGHT
	p.ready=0.0
	p.v=Vector2.ZERO
	rival.p=Vector2(1.2,0)
	rival.face=Vector2.LEFT
	m.ball.p=rival.p
	m.ball.h=.11
	check(m.user_action("slide") and p.pose=="slide" and m.ball.owner<0,"carrinho com desarme e recuperação")
	var recovery: float=p.ready-m.time
	check(recovery>.6,"recuperação do carrinho")
	var avatar=game.pitch.parts[m.user].avatar
	avatar.action_pose(p,p.pose_started+.32,Vector3(0,0,-1))
	check(absf(avatar.rotation.x)>.9,"animação corporal do carrinho")
	avatar.action_pose(p,p.pose_until+.1,Vector3.ZERO)
	check(avatar.rotation==Vector3.ZERO and avatar.position==Vector3.ZERO,"retorno à postura normal")
	p.pose="dive";p.pose_started=m.time;p.pose_until=m.time+.5
	avatar.action_pose(p,m.time+.25,Vector3(1,0,0))
	check(absf(avatar.rotation.z)>1.0,"mergulho lateral visível")
	var anchor=Vector2(10,4)
	var at: Vector2=m.support_space(p,anchor)
	check(at.x*m.attack(p.team)<=m.safe_line(p.team)-.99 and at.distance_to(anchor)<9.0,"apoio procura espaço respeitando linha")
	game.pitch.apply_quality(0)
	check(absf(root.scaling_3d_scale-.72)<.001,"resolução 3D econômica")
	game.pitch.apply_quality(2)
	check(absf(root.scaling_3d_scale-1.0)<.001,"resolução 3D integral")
	game.telemetry.sample_render(1.01,2,1.0)
	check(game.telemetry.render_samples.size()==1 and game.telemetry.render_samples[0].has("draw_calls"),"diagnóstico de renderização")
	game.queue_free()
	await process_frame
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_020f.gd']","'native_020f.gd','native_020g.gd']")
for n,s in changes.items(): (P/n).write_text(s,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.0-dev G: slide, body action, support spaces, adaptive resolution and diagnostics.")
