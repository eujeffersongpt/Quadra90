#!/usr/bin/env python3
"""0.2.9 A / 0.3.0 A: anti-aliasing of turf detail, telemetry and soak tests.
No claim of production graphics or full-match/device performance."""
from pathlib import Path
import math,random,struct,wave
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
changes={}
s=read('turf_016.gdshader')
s=swap(s,'mottled+=noise2(p*2.8)*.055*detail_level;','''vec2 mid=p*2.8;
		float mid_footprint=max(length(dFdx(mid)),length(dFdy(mid)));
		float mid_fade=1.0-smoothstep(.45,1.6,mid_footprint);
		mottled+=(noise2(mid)-.5)*.055*detail_level*mid_fade+.0275*detail_level;''')
changes['turf_016.gdshader']=s
# Make the sound source reproducible, original and independently auditionable.
# Not connected to live play yet: existing audio routing must be audited
# before adding layers, volume settings and pause handling.
def synth(path,seconds,seed,kind):
    rate=22050
    rng=random.Random(seed)
    low=0.0
    frames=bytearray()
    for i in range(int(rate*seconds)):
        t=i/rate
        n=rng.uniform(-1,1)
        low=.85*low+.15*n
        if kind=="kick":
            value=.40*math.sin(2*math.pi*(85*t-95*t*t))*math.exp(-36*t)+.28*n*math.exp(-92*t)
            value*=min(1,t/.002)
        else:
            value=.38*low*math.sin(math.pi*t/seconds)**2*(.85+.15*math.sin(2*math.pi*3.1*t))
        frames+=struct.pack("<h",round(max(-.9,min(.9,value))*32767))
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(frames)
audio=P/'audio_original_029'
audio.mkdir(exist_ok=True)
synth(audio/'kick.wav',.18,9029,"kick")
synth(audio/'crowd_texture.wav',3.0,9030,"crowd")
for path in audio.glob('*.wav'):
    with wave.open(str(path),'rb') as w:
        assert w.getnchannels()==1 and w.getframerate()==22050 and w.getnframes()>0
# Preserve sub-second remainder rather than drifting one frame every sample.
s=read('telemetry.gd')
s=swap(s,'\tif render_clock<1.0: return\n\trender_clock=0.0','\tif render_clock<1.0: return\n\trender_clock=fposmod(render_clock,1.0)')
changes['telemetry.gd']=s
changes['tests/native_030.gd']='''extends SceneTree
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
	for scene in [1,3]:
		var m=Model.new()
		m.start(scene)
		var valid: bool=true
		var transitions: int=0
		var attempts: int=0
		var accepted: int=0
		var previous: String=m.state
		var started: int=Time.get_ticks_usec()
		for i in range(3600):
			if i%120==0:
				m.intent=Vector2.RIGHT.rotated(float(i/120)*.71)
				m.sprint=i%240==0
			if m.state=="restart" and m.restart.team==0:
				attempts+=1
				if m.user_action("shoot" if m.restart.kind=="Pênalti" else "pass"): accepted+=1
			elif m.state=="play" and i%75==0:
				if m.ball.owner==m.user:
					attempts+=1
					if m.user_action("pass" if i%150==0 else "shoot",m.intent,.6): accepted+=1
				elif m.ball.owner>=11:
					attempts+=1
					if m.user_action("defend"): accepted+=1
			m.tick(Model.STEP)
			if previous!=m.state:
				transitions+=1
				previous=m.state
			valid=valid and m.ball.p.is_finite() and m.ball.v.is_finite() and is_finite(m.ball.h) and m.ball.h>=Model.RADIUS-.001 and m.ball.owner>=-1 and m.ball.owner<22 and m.players.size()==22 and m.user>=0 and m.user<11
			if not valid: break
			for p in m.players:
				valid=valid and p.p.is_finite() and p.v.is_finite() and p.stamina>=0.0 and p.stamina<=1.0
			if not valid: break
		print("SOAK ",JSON.stringify({"scene":scene,"requested_ticks":3600,"sim_time":m.time,"elapsed_ms":float(Time.get_ticks_usec()-started)/1000.0,"state_transitions":transitions,"attempts":attempts,"accepted":accepted,"valid":valid}))
		check(valid and m.time>55.0,"sessenta segundos de simulação 11v11 cena "+str(scene))
	var kick=load("res://audio_original_029/kick.wav")
	var crowd=load("res://audio_original_029/crowd_texture.wav")
	check(kick is AudioStreamWAV and crowd is AudioStreamWAV,"fontes sonoras próprias importadas no motor")
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_026_028.gd']","'native_026_028.gd','native_030.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.2.9/0.3.0 A: turf filtering, original audio sources and 7200-tick soak.")
