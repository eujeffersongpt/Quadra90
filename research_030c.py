#!/usr/bin/env python3
"""0.3.0 C: event audio lifecycle and velocity-aware upper-body animation."""
from pathlib import Path
import wave,struct,math
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
changes={}
# Layer two original synthetic textures, with a crossfade at the seam.
def samples(path):
    with wave.open(str(path),'rb') as w:
        assert w.getframerate()==22050 and w.getnchannels()==1 and w.getsampwidth()==2
        return list(struct.unpack('<'+'h'*w.getnframes(),w.readframes(w.getnframes())))
old=samples(P/'audio/crowd.wav')
new=samples(P/'audio_original_029/crowd_texture.wav')
n=min(len(old),len(new)); overlap=2205
mix=[round(.72*old[i]+.55*new[i]) for i in range(n)]
seam=[round(mix[n-overlap+i]*(1-i/(overlap-1))+mix[i]*i/(overlap-1)) for i in range(overlap)]
loop=seam+mix[overlap:n-overlap]
with wave.open(str(P/'audio_original_029/crowd_loop.wav'),'wb') as w:
    w.setparams((1,2,22050,0,'NONE','not compressed'))
    w.writeframes(struct.pack('<'+'h'*len(loop),*loop))
s=read('presentation.gd')
s=swap(s,'preload("res://audio/kick.wav")','preload("res://audio_original_029/kick.wav")')
s=swap(s,'preload("res://audio/crowd.wav").duplicate()','preload("res://audio_original_029/crowd_loop.wav").duplicate()')
s=swap(s,'stream.loop_begin=0;stream.loop_end=88200','stream.loop_begin=0;stream.loop_end=roundi(stream.get_length()*stream.mix_rate)')
s=swap(s,'add_child(ambience);ambience.play()','add_child(ambience)')
s=swap(s,'func reset(model) -> void:\n\tcursor=model.events.size()\n\tfor voice in voices: voice.stop()','''func silence() -> void:
	if is_instance_valid(ambience):
		ambience.stream_paused=false
		ambience.stop()
	for voice in voices:
		if is_instance_valid(voice):
			voice.stream_paused=false
			voice.stop()
			voice.stream=null

func _exit_tree() -> void:
	silence()
	if is_instance_valid(ambience): ambience.stream=null

func reset(model) -> void:
	cursor=model.events.size()
	silence()
	next_voice=0''')
s=swap(s,'\tambience.stream_paused=not ambience_live or not enabled\n\tif not enabled:\n\t\tfor voice in voices: voice.stop()','''	if ambience_live and enabled:
		if not ambience.playing: ambience.play()
		ambience.stream_paused=false
	elif ambience.playing:
		ambience.stop()
	if not enabled or not live:
		for voice in voices:
			if voice.playing: voice.stop()
			voice.stream=null''')
s=swap(s,'\t\tvoice.stream=SOUNDS[cue];voice.play()\n\tif not live:\n\t\tfor voice in voices: voice.stop()','''		voice.stop()
		voice.stream=SOUNDS[cue]
		var strength: float=clampf(float(event.details.get("power",.45)),0.0,1.0)
		voice.pitch_scale=lerpf(.93,1.06,strength) if cue=="kick" else 1.0
		voice.volume_db=lerpf(-19.0,-10.0,strength) if cue=="kick" else -12.0
		voice.play()''')
changes['presentation.gd']=s
s=read('pitch_view.gd')
s=swap(s,'var step=sin(piece.phase)*clampf(speed*.125,0,.79)','var step: float=sin(piece.phase)*clampf(piece.avatar.gait_speed*.125,0,.79)')
s=swap(s,'piece.body.rotation=Vector3(-clampf(speed*.022,0,.16),0,step*.035)','''# Lean relative to actual motion; lateral cuts shift the torso rather
		# than tilting every athlete forward independently of direction.
		var motion_local: Vector3=piece.node.transform.basis.inverse()*Vector3(p.v.x,0,p.v.y)
		var lean_forward: float=clampf(motion_local.z*.022,-.16,.07)
		var lean_side: float=clampf(-motion_local.x*.022,-.12,.12)
		piece.body.rotation=Vector3(lean_forward,0,lean_side+step*.035)''')
changes['pitch_view.gd']=s
changes['tests/native_030c.gd']='''extends SceneTree
const Model=preload("res://match_model.gd")
const Presentation=preload("res://presentation.gd")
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
	var p=Presentation.new()
	root.add_child(p)
	p.reset(m)
	check(not p.ambience.playing,"menu não inicia reprodução de torcida")
	check(p.ambience.stream.loop_end>0 and p.ambience.stream.loop_end<=roundi(p.ambience.stream.get_length()*p.ambience.stream.mix_rate),"loop sonoro dentro da amostra")
	p.sync(m,true,.016,true)
	check(p.ambience.playing,"torcida inicia em jogo")
	m.note("shot","teste",{"power":.8})
	p.sync(m,true,.016,true)
	check(p.voices[0].playing and p.voices[0].stream==p.SOUNDS["kick"],"efeito de chute segue evento confirmado")
	var cursor: int=p.cursor
	var next: int=p.next_voice
	p.sync(m,true,.016,true)
	check(p.cursor==cursor and p.next_voice==next,"evento não reproduz duas vezes")
	p.sync(m,false,.016,false)
	check(not p.ambience.playing and not p.voices[0].playing and p.voices[0].stream==null,"pausa encerra vozes e torcida")
	p.enabled=false
	m.note("goal","teste",{})
	p.sync(m,true,.016,true)
	check(not p.ambience.playing and p.cursor==m.events.size(),"mudo consome eventos sem reproduzir")
	p.enabled=true
	p.sync(m,true,.016,true)
	p.reset(m)
	check(not p.ambience.playing and p.next_voice==0,"reinício limpa estado de áudio")
	p.queue_free()
	await process_frame
	await create_timer(.25).timeout
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
'''
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_030b.gd']","'native_030b.gd','native_030c.gd']")
for n,t in changes.items(): (P/n).write_text(t,encoding='utf8')
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.3.0 C: event-driven sound, audio cleanup and motion-aware torso.")
