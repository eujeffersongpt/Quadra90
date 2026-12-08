#!/usr/bin/env python3
"""0.2.3 A: continuous gait transitions and directional foot support.
Original procedural keyframes; no claim of motion-capture quality."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('avatar_020.gd')
s=swap(s,'var foot_previous_root: Vector3=Vector3.INF','''var foot_previous_root: Vector3=Vector3.INF
var gait_speed: float=0.0
var gait_root: Vector3=Vector3.INF

# Distance drives cadence; filtered speed drives pose amplitude. Thus stopping
# does not snap the legs to idle, nor does it continue moving the athlete.
func advance_gait(phase: float,speed: float,delta: float,at: Vector3) -> float:
	if delta<=0.0: return phase
	if not gait_root.is_finite() or gait_root.distance_to(at)>1.2:
		gait_speed=speed
		gait_root=at
		reset_support()
		return phase
	gait_root=at
	gait_speed=move_toward(gait_speed,maxf(0.0,speed),delta*(24.0 if speed<gait_speed else 18.0))
	if speed<.05 and gait_speed<.05:
		gait_speed=0.0
		return phase
	var cadence_speed: float=maxf(speed,gait_speed*.35)
	return fposmod(phase+delta*cadence_speed*TAU/cycle_length(cadence_speed),TAU)''')
s=swap(s,'h+=sin(PI*t)*lerpf(.10,.24,clampf(speed/7.7,0.0,1.0))*blend','''# Smooth touchdown and liftoff, with maximum clearance in early swing.
		var lift: float=smoothstep(0.0,.38,t)*(1.0-smoothstep(.38,1.0,t))
		h+=lift*lerpf(.10,.24,clampf(speed/7.7,0.0,1.0))*blend''')
# Preserve the previous world's support across both feet until the normal
# stance end; a direction reversal never mirrors a planted foot.
changes['avatar_020.gd']=s
s=read('pitch_view.gd')
s=swap(s,'piece.phase=fmod(piece.phase+delta*speed*TAU/Avatar020.cycle_length(speed),TAU)','piece.phase=piece.avatar.advance_gait(piece.phase,speed,delta,piece.node.global_position)')
s=swap(s,'Avatar020.gait(piece.phase,speed,-1.0)','Avatar020.gait(piece.phase,piece.avatar.gait_speed,-1.0)')
s=swap(s,'Avatar020.gait(piece.phase,speed,1.0)','Avatar020.gait(piece.phase,piece.avatar.gait_speed,1.0)')
# Keep real velocity orientation for normal movement. During the very short
# deceleration tail use the facing axis only to finish an airborne step.
s=swap(s,'var local_motion: Vector3=piece.node.transform.basis.inverse()*Vector3(p.v.x,0,p.v.y)','''var visual_velocity: Vector2=p.v
		if visual_velocity.length()<.12 and piece.avatar.gait_speed>.20:
			visual_velocity=p.face*piece.avatar.gait_speed
		var local_motion: Vector3=piece.node.transform.basis.inverse()*Vector3(visual_velocity.x,0,visual_velocity.y)''')
changes['pitch_view.gd']=s
changes['tests/native_023.gd']='''extends SceneTree
const Avatar=preload("res://avatar_020.gd")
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
	var a=Avatar.new()
	var phase: float=a.advance_gait(0.0,0.0,Model.STEP,Vector3.ZERO)
	check(a.gait_speed==0.0 and phase==0.0,"atleta parado não acumula passada")
	phase=a.advance_gait(phase,7.0,Model.STEP,Vector3(.1,0,0))
	check(a.gait_speed>0.0 and a.gait_speed<1.0 and phase>0.0,"arranque sem salto de amplitude")
	for i in range(30):
		phase=a.advance_gait(phase,7.0,Model.STEP,Vector3(.2+float(i)*.1,0,0))
	check(absf(a.gait_speed-7.0)<.001,"amplitude converge durante corrida")
	phase=a.advance_gait(phase,0.0,Model.STEP,Vector3(3.1,0,0))
	check(a.gait_speed>0.0 and a.gait_speed<7.0,"frenagem suaviza pose")
	for i in range(30):
		phase=a.advance_gait(phase,0.0,Model.STEP,Vector3(3.1,0,0))
	check(a.gait_speed==0.0,"frenagem termina em repouso")
	var idle: Vector3=Avatar.gait(phase,a.gait_speed,-1.0)
	check(idle.distance_to(Vector3(-.13,.10,0))<.001,"pose de repouso sem pé suspenso")
	a.planted.assign([true,true])
	phase=a.advance_gait(phase,0.0,Model.STEP,Vector3(30,0,0))
	check(not a.planted[0] and not a.planted[1] and a.gait_speed==0.0,"reposição limpa ambos os apoios")
	var continuous: bool=true
	var mirrored: bool=true
	var grounded: bool=true
	for speed in [1.0,3.0,5.0,7.7]:
		for i in range(120):
			var p: float=TAU*float(i)/120.0
			var left: Vector3=Avatar.gait(p,speed,-1.0)
			var right: Vector3=Avatar.gait(p+PI,speed,1.0)
			mirrored=mirrored and absf(left.y-right.y)<.001 and absf(left.z-right.z)<.001
			grounded=grounded and left.y>=.0999 and left.y<=.341
			var next: Vector3=Avatar.gait(p+TAU/120.0,speed,-1.0)
			continuous=continuous and left.distance_to(next)<.05
	check(continuous,"curva de passada contínua em quatro velocidades")
	check(mirrored,"passadas alternadas simétricas")
	check(grounded,"altura de passada limitada")
	a.free()
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_022c.gd']","'native_022c.gd','native_023.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.3 A: continuous gait amplitude and original swing profile.")
