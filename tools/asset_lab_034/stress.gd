extends SceneTree
const Model=preload("res://match_model.gd")
const TICKS=5400
var errors: Array[String]=[]
func _initialize() -> void:call_deferred("run")

func fail_once(message: String) -> void:
	if errors.size()<30 and message not in errors:
		errors.append(message)
		printerr("STRESS_FAIL ",message)

func run() -> void:
	var reports: Array=[]
	var total_ticks: int=0
	var actions_accepted: int=0
	var started: int=Time.get_ticks_msec()
	for session in range(4):
		var m=Model.new()
		m.start(3)
		var counts: Dictionary={}
		var states: Dictionary={}
		var peak_ball: float=0.0
		var peak_player: float=0.0
		var max_tick_us: int=0
		var prev_time: float=m.time
		var active_ticks: int=0
		var attempts: int=0
		for i in range(TICKS):
			var phase: int=posmod(i/90+session,8)
			var directions: Array[Vector2]=[Vector2.RIGHT,Vector2(1,1).normalized(),Vector2.DOWN,Vector2.LEFT,Vector2.ZERO,Vector2.UP,Vector2(-1,-1).normalized(),Vector2.RIGHT]
			m.intent=directions[phase]
			m.sprint=phase in [0,1,3,6]
			if m.state=="play" and i%19==0 and m.user>=0 and m.user<m.players.size():
				var act: String=""
				if m.ball.owner==m.user:
					act="pass" if m.ball.hands else ["pass","through","shoot","loft"][posmod(i/19+session,4)]
				elif m.ball.owner>=0:
					act="slide" if i%57==0 else "defend"
				if not act.is_empty():
					attempts+=1
					var direction: Vector2=directions[phase] if directions[phase]!=Vector2.ZERO else Vector2.RIGHT
					var accepted: bool=m.user_action(act,direction,.35+float(posmod(i,61))/100.0)
					if accepted:
						counts[act]=int(counts.get(act,0))+1
						actions_accepted+=1
			elif m.state=="restart" and i%30==0:
				attempts+=1
				if m.user_action("pass",Vector2.RIGHT,.45):counts["restart"]=int(counts.get("restart",0))+1
			var t0: int=Time.get_ticks_usec()
			m.tick(Model.STEP)
			max_tick_us=maxi(max_tick_us,Time.get_ticks_usec()-t0)
			total_ticks+=1
			states[m.state]=int(states.get(m.state,0))+1
			if m.state=="play":active_ticks+=1
			if not is_finite(m.time) or m.time+.001<prev_time:fail_once("session %d time regression"%session)
			prev_time=m.time
			if not m.ball.p.is_finite() or not m.ball.v.is_finite() or not is_finite(float(m.ball.h)) or not is_finite(float(m.ball.vy)):
				fail_once("session %d nonfinite ball tick %d"%[session,i]);break
			peak_ball=maxf(peak_ball,m.ball.v.length())
			if m.players.size()!=22:fail_once("session %d invalid roster"%session);break
			var owner: int=int(m.ball.owner)
			if owner< -1 or owner>=m.players.size():
				fail_once("session %d invalid ball owner %d"%[session,owner]);break
			if owner>=0 and m.state=="play":
				if m.players[owner].out:fail_once("session %d possession by unavailable player"%session)
				if m.ball.hands and not m.players[owner].keeper:fail_once("session %d hands by outfield player"%session)
			for p in m.players:
				if not p.p.is_finite() or not p.v.is_finite() or not p.face.is_finite() or not is_finite(float(p.stamina)):
					fail_once("session %d nonfinite player %d"%[session,p.id]);break
				if p.stamina<-.001 or p.stamina>1.001:fail_once("session %d stamina outside normalized range"%session)
				peak_player=maxf(peak_player,p.v.length())
			if i%1800==1799:
				print("STRESS_PROGRESS session=",session," ticks=",i+1," states=",states)
		if active_ticks<600:fail_once("session %d insufficient active play"%session)
		var report: Dictionary={"session":session,"active_ticks":active_ticks,"attempts":attempts,"accepted":counts,"states":states,"peak_ball_m_s":peak_ball,"peak_player_m_s":peak_player,"max_model_tick_us":max_tick_us}
		reports.append(report)
		print("STRESS_SESSION ",JSON.stringify(report))
	if total_ticks!=4*TICKS:fail_once("not all planned ticks executed")
	if actions_accepted<4:fail_once("insufficient accepted gameplay actions")
	var result: Dictionary={"ticks":total_ticks,"planned_ticks":4*TICKS,"accepted_actions":actions_accepted,"elapsed_runner_ms":Time.get_ticks_msec()-started,"sessions":reports,"errors":errors,"limitations":"headless model only; not device FPS, graphics, thermal or human control quality"}
	print("STRESS_RESULT ",JSON.stringify(result))
	var args: PackedStringArray=OS.get_cmdline_user_args()
	if args.size()==1:
		var f:=FileAccess.open(args[0],FileAccess.WRITE)
		if f!=null:f.store_string(JSON.stringify(result,"\t"));f.close()
	if errors.is_empty():print("STRESS_034_PASS")
	quit(0 if errors.is_empty() else 1)
