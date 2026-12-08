extends SceneTree
const Model=preload("res://match_model.gd")
const Play=preload("res://play_022.gd")
func _initialize() -> void:call_deferred("run")
func run() -> void:
	var m=Model.new()
	m.start(3)
	var p: Dictionary=m.players[6]
	p.p=Vector2.ZERO
	p.ready=0.0
	p.stamina=1.0
	p.v=Vector2(4,0)
	var forward: float=m.arrival_cost(p,Vector2(8,0))
	p.v=Vector2(-4,0)
	var reverse: float=m.arrival_cost(p,Vector2(8,0))
	var ok: bool=reverse>forward+.2
	var caught: int=0
	var previous: bool=false
	var switches: int=0
	for i in range(101):
		var lateral: float=.3+float(i)*.012
		var result: Dictionary=Play.keeper_contact(Vector2(13,0),Vector2.ZERO,1.0,lateral)
		if not result.parry:caught+=1
		if i>0 and previous!=result.parry:switches+=1
		previous=result.parry
	ok=ok and caught>0 and caught<101 and switches==1
	print("TACTIC_035 forward=",forward," reverse=",reverse," catch_count=",caught," threshold_transitions=",switches)
	if ok:print("TACTIC_035_PASS")
	quit(0 if ok else 1)
