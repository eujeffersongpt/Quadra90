extends SceneTree
const Flight=preload("res://ball_flight_020.gd")
const Play=preload("res://play_024.gd")
const Keeper=preload("res://play_022.gd")
const Shot=preload("res://shot_025.gd")
const Model=preload("res://match_model.gd")
const Cam=preload("res://tests/camera_math_oracle.gd")
func _initialize() -> void:
	var cases: Array=[]
	for i in range(12):
		var q: Dictionary={"p":Vector2(float(i)*.17,-float(i)*.25),"v":Vector2(4.0+i*1.9,(-1.0 if i%2==0 else 1.0)*i*.7),"h":.11+float(i%3)*.35,"vy":float(i%4)*1.3,"spin":(float(i)-5.0)*.18}
		var rows: Array=[]
		var initial: Array=pack(q)
		for tick in range(600):
			q=Flight.advance(q.p,q.v,q.h,q.vy,q.spin,Model.STEP)
			rows.append(pack(q))
		cases.append({"initial":initial,"samples":rows})
	var contacts: Array=[]
	for i in range(60):
		var a:=Vector2(-2,float(i%5)*.27)
		var b:=Vector2(2,float(i%7)*.15-.3)
		var h0: float=.11+float(i%4)*.6
		var h1: float=.11+float(i%3)*.4
		var t: float=Flight.contact(a,b,h0,h1,Vector2.ZERO,.6,.91)
		contacts.append({"inputs":[a.x,a.y,b.x,b.y,h0,h1,0,0,.6,.91],"expected":t if is_finite(t) else -1.0})
	var tactics: Array=[]
	var m=Model.new()
	m.start(3)
	var p: Dictionary=m.players[6]
	p.p=Vector2.ZERO
	p.ready=.2
	p.pace=1.0
	p.stamina=.8
	for i in range(20):
		p.v=Vector2(float(i-10)*.5,0)
		var target:=Vector2(8.0,1.0)
		var run:=Vector2(0,float(i)*.25)
		var incoming:=Vector2(12.0,-2.0)
		var pressure: float=float(i)/19.0
		var touch: Vector2=Play.first_touch(incoming,run,Vector2.UP,pressure)
		tactics.append({"velocity":[p.v.x,p.v.y],"arrival":m.arrival_cost(p,target),"now":m.time,"run":[run.x,run.y],"pressure":pressure,"touch":[touch.x,touch.y],"lift":Shot.lift_for(15.0,float(i)+10.0,1.2)})
	var keeper_cases: Array=[]
	for h in [.11,.46,1.0,1.4,1.8,2.3]:
		for lateral in [.3,.7,1.1,1.7]:
			for speed in [5.0,10.0,13.0,24.0]:
				var v:=Vector2(speed,0)
				var kv:=Vector2(.4,0)
				var result: Dictionary=Keeper.keeper_contact(v,kv,h,lateral)
				keeper_cases.append({"inputs":[speed,.4,h,lateral],"kind":result.kind,"duration":result.duration,"parry":result.parry,"speed":result.speed})
	var strikes: Array=[]
	for i in range(24):
		var angle: float=TAU*float(i)/24.0
		var face:=Vector2(cos(angle),sin(angle))
		strikes.append({"face":[face.x,face.y],"stamina":float(i%5)/4.0,"error":Shot.strike_error(face,Vector2.RIGHT,float(i%5)/4.0)})
	var cameras: Array=[]
	for aspect in [1.6,16.0/9.0,2.2]:
		for yaw in [-Cam.MAX_YAW,0.0,Cam.MAX_YAW]:
			for ux in [-51.0,-25.0,0.0,25.0,51.0]:
				for bx in [-51.0,-25.0,0.0,25.0,51.0]:
					var user_pos:=Vector2(ux,-12)
					var ball_pos:=Vector2(bx,15)
					var focal:=Vector3((ux+bx)*.5,.5,1.5)
					var height: float=.13+absf(bx-ux)*.035
					var dir: Vector2=Cam.screen_direction(Vector2(.6,-.8),yaw)
					cameras.append({"inputs":[aspect,yaw,ux,bx,height],"fit":Cam.rotated_distance(focal,user_pos,ball_pos,height,yaw,aspect),"direction":[dir.x,dir.y],"yaw":Cam.target_yaw(focal.x)})
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1:quit(1);return
	var f:=FileAccess.open(args[0],FileAccess.WRITE)
	if f==null:quit(1);return
	f.store_string(JSON.stringify({"cases":cases,"contacts":contacts,"tactics":tactics,"keeper":keeper_cases,"strikes":strikes,"cameras":cameras}))
	f.close()
	print("GODOT_ORACLE_PASS trajectories=12 ticks=7200 contacts=60 tactics=20")
	quit(0)
func pack(q: Dictionary) -> Array:
	return [q.p.x,q.p.y,q.v.x,q.v.y,q.h,q.vy,q.spin]
