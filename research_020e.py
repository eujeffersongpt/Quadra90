#!/usr/bin/env python3
"""0.2.0 E: touch settings, widescreen, set-piece aiming and cinematic cameras."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('touch_input.gd')
s=swap(s,'"press":Rect2(1064,476,88,66)','"press":Rect2(1064,476,88,66),\n\t"curve":Rect2(968,385,88,62)')
s=swap(s,'var allowed: Array=AREAS.keys()','''var allowed: Array=AREAS.keys()
var left_handed: bool=false
var size_index: int=1
var opacity_index: int=2
var sensitivity_index: int=1
var extra_x: float=0.0
var extra_y: float=0.0
var safe_left: float=0.0
var safe_right: float=0.0
var safe_bottom: float=0.0
const SIZES=[.86,1.0,1.08]
const OPACITIES=[.48,.70,.92]
const SENSITIVITIES=[.82,1.0,1.18]

func area(key: String) -> Rect2:
	var rect: Rect2=AREAS[key]
	var at: Vector2=rect.get_center()
	if left_handed:
		at.x=1280.0-at.x-extra_x+safe_left
	else:
		at.x+=extra_x-safe_right
	at.y+=extra_y-safe_bottom
	var dim: Vector2=rect.size*SIZES[size_index]
	return Rect2(at-dim*.5,dim)

func radius() -> float:
	return RADIUS*SIZES[size_index]

func home_origin() -> Vector2:
	var at: Vector2=FIXED_ORIGIN
	at.x=1280.0-at.x+extra_x-safe_right if left_handed else at.x-extra_x+safe_left
	at.y+=extra_y-safe_bottom
	return at

func opacity() -> float:
	return OPACITIES[opacity_index]

func defaults() -> void:
	left_handed=false
	size_index=1
	opacity_index=2
	sensitivity_index=1
	fixed=false
	clear()

func load_settings(path: String="user://quadra90_controls.cfg") -> void:
	var f=ConfigFile.new()
	if f.load(path)!=OK: return
	left_handed=bool(f.get_value("touch","left_handed",false))
	fixed=bool(f.get_value("touch","fixed",false))
	size_index=clampi(int(f.get_value("touch","size",1)),0,2)
	opacity_index=clampi(int(f.get_value("touch","opacity",2)),0,2)
	sensitivity_index=clampi(int(f.get_value("touch","sensitivity",1)),0,2)
	clear()

func save_settings(path: String="user://quadra90_controls.cfg") -> bool:
	var f=ConfigFile.new()
	f.set_value("touch","left_handed",left_handed)
	f.set_value("touch","fixed",fixed)
	f.set_value("touch","size",size_index)
	f.set_value("touch","opacity",opacity_index)
	f.set_value("touch","sensitivity",sensitivity_index)
	return f.save(path)==OK''')
s=swap(s,'origin=FIXED_ORIGIN\n\nfunc begin','origin=home_origin()\n\nfunc begin')
s=swap(s,'if AREAS[k].has_point(point):','if area(k).has_point(point):')
s=swap(s,'if stick_id<0 and point.x<575 and point.y>300:','if stick_id<0 and (point.x>705 if left_handed else point.x<575) and point.y>300:')
s=swap(s,'point.distance_to(FIXED_ORIGIN)>RADIUS*1.55','point.distance_to(home_origin())>radius()*1.55')
s=swap(s,'origin=FIXED_ORIGIN if fixed else point','origin=home_origin() if fixed else point')
s=swap(s,'not AREAS[action].grow(6.0).has_point(point)','not area(action).grow(6.0).has_point(point)')
s=swap(s,'not AREAS[k].grow(6.0).has_point(point)','not area(k).grow(6.0).has_point(point)')
s=swap(s,'var magnitude=drag.length()/RADIUS','var magnitude: float=drag.length()/radius()*SENSITIVITIES[sensitivity_index]')
s=swap(s,'drag.length()>=RADIUS*.91','drag.length()>=radius()*.91')
changes['touch_input.gd']=s
s=read('context_020.gd')
s=swap(s,'"Escanteio","Tiro de meta": return ["pass","through"]','"Escanteio": return ["pass","through","curve"]\n\t\t\t"Tiro de meta": return ["pass","through"]\n\t\t\t"Falta": return ["pass","through","shoot","curve"]')
s=swap(s,'if k=="through": return "ALÇAR"','if k=="through": return "ALÇAR"\n\t\tif k=="curve": return "EFEITO "+["E","—","D"][clampi(m.restart_curve+1,0,2)]')
changes['context_020.gd']=s
s=read('match_model.gd')
s=swap(s,'var intercept_path: Array[Dictionary]=[]','''var intercept_path: Array[Dictionary]=[]
var restart_aim_height: float=-1.0
var restart_curve: int=0
var keeper_plan: bool=false
var keeper_plan_y: float=0.0
var keeper_manual_until: float=-1.0''')
s=swap(s,'\tintercept_path.clear()\n\tscore.assign','\tintercept_path.clear()\n\trestart_aim_height=-1.0\n\trestart_curve=0\n\tkeeper_plan=false\n\tkeeper_manual_until=-1.0\n\tscore.assign')
s=swap(s,'\tdribble_next_touch=time\n\twindow_paid=false','\tdribble_next_touch=time\n\trestart_aim_height=-1.0\n\trestart_curve=0\n\tkeeper_plan=false\n\tkeeper_manual_until=-1.0\n\twindow_paid=false')
s=swap(s,'func take_restart(action: String, dir: Vector2, power: float) -> bool:','''func plan_penalty_save(target_y: float) -> bool:
	if state!="restart" or restart.team!=1 or restart.kind!="Pênalti": return false
	keeper_plan=true
	keeper_plan_y=clampf(target_y,-GOAL+.15,GOAL-.15)
	return true

func take_restart(action: String, dir: Vector2, power: float) -> bool:''')
s=swap(s,'\t\tloft=1.55+power*2.0','''		loft=1.55+power*2.0
		if restart_aim_height>=0.0 and k in ["Pênalti","Falta"]:
			var travel: float=absf(LINE*attack(team)-spot.x)/maxf(.20,absf(angle.normalized().x))
			var flight: float=-log(maxf(.18,1.0-.22*travel/speed))/.22
			loft=clampf((clampf(restart_aim_height,RADIUS,BAR-.15)-RADIUS+.5*9.81*flight*flight)/maxf(.12,flight),.45,6.4)''')
s=swap(s,'\tlaunch_at(spot,angle.normalized()*speed,RADIUS,loft,id)\n\trestart_touch_id=id','''	launch_at(spot,angle.normalized()*speed,RADIUS,loft,id)
	if k in ["Falta","Escanteio"]:
		ball.spin=float(restart_curve)*.30
	if k=="Pênalti" and team==1 and keeper_plan:
		keeper_manual_until=time+1.1
		var keeper: Dictionary=players[0]
		pose(keeper,"dive",.45)
		keeper.pose_contact=Vector3(-LINE*attack(0),1.1,keeper_plan_y)
	restart_aim_height=-1.0
	restart_curve=0
	keeper_plan=false
	restart_touch_id=id''')
s=swap(s,'\tif p.keeper:\n\t\tif ball.owner<0 and time-ball_launched_at>=KEEPER_REACTION','''	if p.keeper:
		if p.team==0 and time<keeper_manual_until and ball.owner<0:
			var lateral: float=keeper_plan_y if time-ball_launched_at>=.10 else p.p.y
			return Vector2((-LINE+.40)*side,lateral)
		if ball.owner<0 and time-ball_launched_at>=KEEPER_REACTION''')
s=swap(s,'var cap: float=KEEPER_MOVE_SPEED if p.keeper else (6.0 if p.id==pressers[p.team] else 4.9)','var cap: float=KEEPER_MOVE_SPEED if p.keeper else (6.0 if p.id==pressers[p.team] else 4.9)\n\t\t\tif p.keeper and p.team==0 and time<keeper_manual_until: cap=4.5')
changes['match_model.gd']=s
s=read('pitch_view.gd')
s=swap(s,'var player_offscreen: bool=false','var player_offscreen: bool=false\nvar replay_view: bool=false\nvar cinematic_active: bool=false')
s=swap(s,'var immediate: bool=delta<=0.0 or reduced_motion or broadcast!=previous_broadcast','var immediate: bool=delta<=0.0 or reduced_motion or broadcast!=previous_broadcast or cinematic_active\n\tcinematic_active=false')
s=swap(s,'\tvar athlete_point=Vector3(u.p.x,1.0,u.p.y)','''	# Deliberate cuts only in stoppages and read-only replay. Regular gameplay
	# retains broadcast framing; reduced-motion mode never takes these cuts.
	if broadcast and not reduced_motion:
		if model.state=="restart" and model.restart.kind=="Pênalti":
			var side: float=model.attack(model.restart.team)
			var ball_at=Vector3(b.p.x,.1,b.p.y)
			camera.fov=48.0
			camera.position=ball_at+Vector3(-side*9.5,4.3,1.5)
			camera.look_at(ball_at+Vector3(side*5.2,1.0,0))
			broadcast_yaw=atan2(camera.global_transform.basis.z.x,camera.global_transform.basis.z.z)
			cinematic_active=true
		elif replay_view or model.state=="goal":
			var side: float=signf(b.p.x) if absf(b.p.x)>1.0 else 1.0
			var centre=Vector3(b.p.x,maxf(.55,b.h),b.p.y)
			camera.fov=50.0
			camera.position=centre+Vector3(-side*11.5,5.8,11.0)
			camera.look_at(centre)
			cinematic_active=true
	var athlete_point=Vector3(u.p.x,1.0,u.p.y)''')
s=swap(s,'static func target_yaw(x: float) -> float:','''# Project touch positions onto a goal plane or the pitch. Coordinates are
# in the expanded viewport, not the HUD's canonical local space.
func aim_world(screen: Vector2,goal_x: float,goal_only: bool) -> Vector3:
	var ray_origin: Vector3=camera.project_ray_origin(screen)
	var ray: Vector3=camera.project_ray_normal(screen)
	if absf(ray.x)>.00001:
		var t: float=(goal_x-ray_origin.x)/ray.x
		var hit: Vector3=ray_origin+ray*t
		if t>0.0 and absf(hit.z)<=3.66 and hit.y>=0.0 and hit.y<=2.44:
			return hit
	if goal_only or absf(ray.y)<.00001: return Vector3.INF
	var t: float=-ray_origin.y/ray.y
	var hit: Vector3=ray_origin+ray*t
	if t<=0.0 or absf(hit.x)>LINE or absf(hit.z)>SIDE: return Vector3.INF
	return hit

static func target_yaw(x: float) -> float:''')
s=swap(s,'static func perspective_distance(focal: Vector3,user_pos: Vector2,ball_pos: Vector2,ball_h: float) -> float:','static func perspective_distance(focal: Vector3,user_pos: Vector2,ball_pos: Vector2,ball_h: float,aspect: float=16.0/9.0) -> float:')
s=swap(s,'extent*(16.0/9.0)*.74','extent*maxf(1.0,aspect)*.74')
changes['pitch_view.gd']=s
s=read('tests/visual_native_016.gd')
s=swap(s,'var d=Pitch.perspective_distance(focal,u,b,height)','var d=Pitch.perspective_distance(focal,u,b,height,maxf(1.0,root.get_visible_rect().size.aspect()))')
s=swap(s,'var screen=v.camera.unproject_position(p)\n\t\t\t\t\tall_fit=all_fit and not v.camera.is_position_behind(p) and Rect2(Vector2.ZERO,viewport_size).has_point(screen)','''var screen=v.camera.unproject_position(p)
					var fits: bool=not v.camera.is_position_behind(p) and Rect2(Vector2.ZERO,viewport_size).has_point(screen)
					if not fits: print("FRAME_DIAGNOSTIC ",viewport_size," camera=",v.camera.get_viewport().get_visible_rect()," point=",p," screen=",screen," distance=",d)
					all_fit=all_fit and fits''')
changes['tests/visual_native_016.gd']=s
s=read('main.gd')
s=swap(s,'var action_context := ""','var action_context := ""\nvar aim_point: Vector3=Vector3.INF\nvar aim_height: float=-1.0')
s=swap(s,'\thud.size = Vector2(1280,720)\n\tmodel.start(1)','\thud.size = Vector2(1280,720)\n\ttouch.load_settings()\n\tget_viewport().size_changed.connect(sync_layout)\n\tsync_layout()\n\tmodel.start(1)')
s=swap(s,'func clear_controls() -> void:','''func sync_layout() -> void:
	var dimensions: Vector2=get_viewport().get_visible_rect().size
	hud.position=(dimensions-Vector2(1280,720))*.5
	touch.extra_x=maxf(0.0,hud.position.x)
	touch.extra_y=maxf(0.0,hud.position.y)
	touch.safe_left=0.0;touch.safe_right=0.0;touch.safe_bottom=0.0
	if OS.get_name()=="Android":
		var safe: Rect2i=DisplayServer.get_display_safe_area()
		var screen: Vector2i=DisplayServer.screen_get_size()
		if safe.size.x>0 and safe.size.y>0 and screen.x>0 and screen.y>0:
			touch.safe_left=clampf(float(safe.position.x)*dimensions.x/screen.x,0.0,120.0)
			touch.safe_right=clampf(float(screen.x-safe.end.x)*dimensions.x/screen.x,0.0,120.0)
			touch.safe_bottom=clampf(float(screen.y-safe.end.y)*dimensions.y/screen.y,0.0,60.0)
	touch.clear()

func local_pointer(pos: Vector2) -> Vector2:
	return pos-hud.position

func clear_controls() -> void:''')
s=swap(s,'\taction_context=""\n','\taction_context=""\n\taim_point=Vector3.INF\n\taim_height=-1.0\n')
s=swap(s,'\t\taction_context=next\n','\t\taction_context=next\n\t\taim_point=Vector3.INF\n\t\taim_height=-1.0\n')
s=swap(s,'func queue_action(action: String, power: float) -> void:\n\tcommand_queue.append({"action":action,"power":power,"aim":current_direction(),"queued_usec":Time.get_ticks_usec(),"context":Context020.key(model)})','''func queue_action(action: String, power: float) -> void:
	var direction: Vector2=current_direction()
	var height: float=-1.0
	if model.state=="restart" and aim_point.is_finite() and direction.length()<.18:
		direction=(Vector2(aim_point.x,aim_point.z)-model.ball.p).normalized()
		height=aim_height
	command_queue.append({"action":action,"power":power,"aim":direction,"height":height,"queued_usec":Time.get_ticks_usec(),"context":Context020.key(model)})

func aim_restart(pos: Vector2) -> bool:
	if model.state!="restart" or model.restart.kind not in ["Pênalti","Escanteio","Falta"]: return false
	var opponent: bool=model.restart.team==1
	if opponent and model.restart.kind!="Pênalti": return false
	if touch.action_id>=0: return false
	for k in touch.allowed:
		if touch.area(k).has_point(pos): return false
	# Leave the lower control bands available to the joystick and buttons.
	if pos.y>420 and model.restart.kind!="Pênalti": return false
	var side: float=model.attack(model.restart.team)
	var target: Vector3=pitch.aim_world(pos+hud.position,Model.LINE*side,model.restart.kind=="Pênalti")
	if not target.is_finite(): return false
	if opponent:
		if not model.plan_penalty_save(target.z): return false
	aim_point=target
	aim_height=target.y if absf(target.x)>=Model.LINE-.05 else -1.0
	return true''')
s=swap(s,'\t\trefresh_context()\n\t\tvar before=touch.action_id','''		refresh_context()
		if "curve" in touch.allowed and touch.area("curve").has_point(pos):
			if touch.action_id<0: model.restart_curve= -1 if model.restart_curve==1 else model.restart_curve+1
			return
		if aim_restart(pos): return
		var before=touch.action_id''')
s=swap(s,'\t\telif Hud.FIXED.has_point(pos):\n\t\t\ttouch.fixed = not touch.fixed','''		elif Hud.CONTROLS.has_point(pos):
			clear_controls()
			overlay="controls"
		elif Hud.FIXED.has_point(pos):
			touch.fixed = not touch.fixed
			touch.save_settings()''')
s=swap(s,'\telif overlay == "replay":\n\t\tif Hud.REPLAY_EXIT.has_point(pos): finish_replay()','''	elif overlay=="controls":
		if Hud.CTRL_BACK.has_point(pos):
			overlay="pause"
			return
		if Hud.CTRL_HAND.has_point(pos): touch.left_handed=not touch.left_handed
		elif Hud.CTRL_SIZE.has_point(pos): touch.size_index=(touch.size_index+1)%3
		elif Hud.CTRL_ALPHA.has_point(pos): touch.opacity_index=(touch.opacity_index+1)%3
		elif Hud.CTRL_SENS.has_point(pos): touch.sensitivity_index=(touch.sensitivity_index+1)%3
		elif Hud.CTRL_DEFAULT.has_point(pos): touch.defaults()
		else: return
		touch.clear()
		status="Controles salvos." if touch.save_settings() else "Não foi possível salvar controles."
	elif overlay == "replay":
		if Hud.REPLAY_EXIT.has_point(pos): finish_replay()''')
s=swap(s,'\tgoal_replay.playing=false\n\toverlay="pause"','\tgoal_replay.playing=false\n\tpitch.replay_view=false\n\toverlay="pause"')
s=swap(s,'\t\t\t\toverlay="replay"\n\t\t\t\tpitch.sync','\t\t\t\toverlay="replay"\n\t\t\t\tpitch.replay_view=true\n\t\t\t\tpitch.sync')
s=swap(s,'\tgoal_replay.reset()\n\tmodel.start(index)','\tgoal_replay.reset()\n\tpitch.replay_view=false\n\tmodel.start(index)')
s=swap(s,'pointer_begin(event.index,event.position)','pointer_begin(event.index,local_pointer(event.position))')
s=swap(s,'pointer_end(event.index,event.position,event.canceled)','pointer_end(event.index,local_pointer(event.position),event.canceled)')
s=swap(s,'touch.move(event.index,event.position)','touch.move(event.index,local_pointer(event.position))')
s=swap(s,'pointer_begin(1000,event.position)','pointer_begin(1000,local_pointer(event.position))')
s=swap(s,'pointer_end(1000,event.position)','pointer_end(1000,local_pointer(event.position))')
s=swap(s,'touch.move(1000,event.position)','touch.move(1000,local_pointer(event.position))')
s=swap(s,'\t\t\telif overlay == "replay":\n\t\t\t\tfinish_replay()','\t\t\telif overlay=="replay":\n\t\t\t\tfinish_replay()\n\t\t\telif overlay=="controls":\n\t\t\t\toverlay="pause"')
s=swap(s,'\t\tvar accepted: bool=model.user_action(c.action,c.aim,c.power)','\t\tif model.state=="restart": model.restart_aim_height=c.height\n\t\tvar accepted: bool=model.user_action(c.action,c.aim,c.power)')
changes['main.gd']=s
s=read('hud.gd')
s=swap(s,'const QUALITY = Rect2(920,542,330,48)','''const QUALITY = Rect2(920,542,330,48)
const CONTROLS = Rect2(30,374,330,48)
const CTRL_HAND=Rect2(405,190,470,48)
const CTRL_SIZE=Rect2(405,250,470,48)
const CTRL_ALPHA=Rect2(405,310,470,48)
const CTRL_SENS=Rect2(405,370,470,48)
const CTRL_DEFAULT=Rect2(405,430,470,48)
const CTRL_BACK=Rect2(405,520,470,48)''')
s=swap(s,'"press":Color("#68548e")}[key]','"press":Color("#68548e"),"curve":Color("#397c84")}[key]')
s=swap(s,'\t\t"sprint","press":','\t\t"curve":\n\t\t\tdraw_arc(at,13,0.0,4.5,20,col,2.2,true)\n\t\t\tdraw_line(at+Vector2(-4,-12),at+Vector2(4,-12),col,2.2,true)\n\t\t"sprint","press":')
s=swap(s,'\tvar radius=minf(rect.size.x,rect.size.y)*.49','\tvar radius=minf(rect.size.x,rect.size.y)*.49\n\tvar opacity: float=host.touch.opacity()')
s=swap(s,'draw_circle(at+Vector2(0,3),radius+2,Color(0,0,0,.34),true,-1,true)','draw_circle(at+Vector2(0,3),radius+2,Color(0,0,0,.34*opacity),true,-1,true)')
s=swap(s,'draw_circle(at,radius,c.darkened(.28) if not active else c.lightened(.14),true,-1,true)','draw_circle(at,radius,Color(c.darkened(.28) if not active else c.lightened(.14),opacity),true,-1,true)')
s=swap(s,'draw_circle(at,radius-2,c.lightened(.27),false,2.3,true)','draw_circle(at,radius-2,Color(c.lightened(.27),opacity),false,2.3,true)')
s=swap(s,'action_icon(at+Vector2(0,-8),key,INK)','action_icon(at+Vector2(0,-8),key,Color(INK,opacity))')
s=swap(s,'center(Rect2(at.x-41,at.y+5,82,22),label,13,INK)','center(Rect2(at.x-41,at.y+5,82,22),label,13,Color(INK,opacity))')
s=swap(s,'draw_rect(Rect2(0,0,1280,720),Color(0.025,0.065,0.05,.92))','draw_rect(Rect2(-position,get_viewport_rect().size),Color(0.025,0.065,0.05,.92))')
s=swap(s,'\t\t\tbutton(QUALITY,"Gráficos: "+host.quality.label(),false,16)','\t\t\tbutton(QUALITY,"Gráficos: "+host.quality.label(),false,16)\n\t\t\tbutton(CONTROLS,"Personalizar controles",false,16)')
s=swap(s,'\t\telse:\n\t\t\tcenter(Rect2(0,155,1280,80)','''		elif host.overlay=="controls":
			center(Rect2(0,125,1280,44),"Controles · personalização",25)
			button(CTRL_HAND,"Layout: "+("canhoto" if t.left_handed else "destro"))
			button(CTRL_SIZE,"Tamanho: "+["pequeno","normal","grande"][t.size_index])
			button(CTRL_ALPHA,"Opacidade: %d%%" % roundi(t.opacity()*100.0))
			button(CTRL_SENS,"Sensibilidade: "+["baixa","normal","alta"][t.sensitivity_index])
			button(CTRL_DEFAULT,"Restaurar padrão")
			button(CTRL_BACK,"Voltar à pausa",true)
		else:
			center(Rect2(0,155,1280,80)''')
s=swap(s,'var origin = t.origin if t.stick_id>=0 else Touch.FIXED_ORIGIN','var origin: Vector2=t.origin if t.stick_id>=0 else t.home_origin()\n\tvar stick_radius: float=t.radius()')
s=s.replace('Touch.RADIUS','stick_radius')
s=swap(s,'Color(.03,.09,.12,.38),true','Color(.03,.09,.12,.38*t.opacity()),true')
s=swap(s,'Color(1,1,1,.55),false,2.4','Color(1,1,1,.55*t.opacity()),false,2.4')
s=swap(s,'action_button(Touch.AREAS[k],k,Context020.label(m,k),t.action==k)','action_button(t.area(k),k,Context020.label(m,k),t.action==k)')
s=swap(s,'\tif t.action in ["shoot","through"]:','''	if m.state=="restart" and m.restart.kind in ["Pênalti","Escanteio","Falta"]:
		center(Rect2(340,115,600,32),"Toque na meta para escolher o mergulho" if m.restart.team==1 and m.restart.kind=="Pênalti" else ("Toque na meta para mirar" if m.restart.kind=="Pênalti" else "Toque no campo ou na meta para mirar"),16,INK)
		if host.aim_point.is_finite() and not host.pitch.camera.is_position_behind(host.aim_point):
			var marker: Vector2=host.pitch.camera.unproject_position(host.aim_point)-position
			draw_circle(marker,13.0,Color(.95,.85,.28,.85),false,2.5,true)
			draw_line(marker-Vector2(18,0),marker+Vector2(18,0),ACCENT,1.3,true)
			draw_line(marker-Vector2(0,18),marker+Vector2(0,18),ACCENT,1.3,true)
	if t.action in ["shoot","through"]:''')
s=swap(s,'draw_rect(Rect2(1070,652,185,10),Color(0,0,0,.65))\n\t\tdraw_rect(Rect2(1070,652,185*power,10),ACCENT)','var power_x: float=(25.0-t.extra_x+t.safe_left) if t.left_handed else (1070.0+t.extra_x-t.safe_right)\n\t\tvar power_y: float=652.0+t.extra_y-t.safe_bottom\n\t\tdraw_rect(Rect2(power_x,power_y,185,10),Color(0,0,0,.65))\n\t\tdraw_rect(Rect2(power_x,power_y,185*power,10),ACCENT)')
changes['hud.gd']=s
s=read('project.godot')
s=swap(s,'window/stretch/aspect="keep"','window/stretch/aspect="expand"')
changes['project.godot']=s
s=read('tests/native_020.gd')
s=s.replace('Touch.AREAS.shoot.get_center()','t.area("shoot").get_center()').replace('Touch.AREAS.press.get_center()','t.area("press").get_center()')
s=swap(s,'game.pointer_begin(1,Vector2(140,580))','game.pointer_begin(1,t.home_origin())')
changes['tests/native_020.gd']=s
changes['tests/native_020e.gd']='''extends SceneTree
const Touch=preload("res://touch_input.gd")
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
	var t=Touch.new()
	t.defaults()
	var normal: Rect2=t.area("shoot")
	t.left_handed=true
	check(absf(t.area("shoot").get_center().x+normal.get_center().x-1280.0)<.001,"layout espelhado")
	t.extra_x=160.0
	t.safe_left=20.0
	check(absf(t.area("shoot").get_center().x-(1280.0-normal.get_center().x-140.0))<.001,"ancoragem em tela larga e margem segura")
	t.begin(1,t.area("shoot").get_center(),0.0)
	check(t.action=="shoot","hitbox acompanha layout")
	t.clear()
	t.begin(2,t.home_origin(),0.0)
	t.move(2,t.home_origin()+Vector2(-50,0))
	check(t.direction().x<-.4,"joystick canhoto")
	t.size_index=0;t.opacity_index=1;t.sensitivity_index=2
	check(t.save_settings("user://q90_test_controls.cfg"),"configuração persistida")
	var other=Touch.new()
	other.load_settings("user://q90_test_controls.cfg")
	check(other.left_handed and other.size_index==0 and other.opacity_index==1 and other.sensitivity_index==2,"configuração restaurada")
	DirAccess.remove_absolute("user://q90_test_controls.cfg")
	var m=Model.new()
	m.start(7)
	m.restart_aim_height=1.5
	check(m.take_restart("shoot",Vector2(1,.20),.72) and m.ball.v.y>0.0 and m.ball.vy>0.0,"pênalti com mira e altura")
	m.start(5)
	m.restart_curve=-1
	check(m.take_restart("loft",Vector2(-.5,.5),.65) and m.ball.spin<0.0,"efeito configurável em escanteio")
	m.start(7)
	m.park_penalty(1,20)
	check(m.plan_penalty_save(2.7) and m.players[0].p.y==0.0,"escolha de defesa sem teleporte")
	m.take_restart("shoot",Vector2(-1,0),.70)
	m.time+=.15
	check(m.keeper_manual_until>m.time and m.ai_target(m.players[0]).y>2.0,"mergulho manual orienta o deslocamento")
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	game.start_scene(7)
	var view=game.pitch
	var goal=Vector3(Model.LINE,1.2,1.5)
	var projection: Vector2=view.camera.unproject_position(goal)
	var target: Vector3=view.aim_world(projection,Model.LINE,true)
	check(view.cinematic_active and target.is_finite() and target.distance_to(goal)<.05,"câmera de pênalti e projeção reversa da mira")
	var time_before: float=game.model.time
	var score: Array=game.model.score.duplicate()
	view.reduced_motion=true
	view.sync(game.model,0.0)
	check(not view.cinematic_active and game.model.time==time_before and score==game.model.score,"movimento reduzido sem alterar simulação")
	print("TOTAL ",total-failed,"/",total)
	game.queue_free()
	await process_frame
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_020d.gd']","'native_020d.gd','native_020e.gd']")
for n,s in changes.items(): (P/n).write_text(s,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.0-dev E: controls, widescreen, set pieces and cinematic cuts.")
