#!/usr/bin/env python3
"""0.3.0 E: lazy ambience allocation, immediate pause, lifecycle stress test."""
from pathlib import Path
P=Path(__file__).resolve().parent/'godot'
def read(n): return (P/n).read_text(encoding='utf8')
def swap(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
s=read('presentation.gd')
s=swap(s,'''	var stream: AudioStreamWAV=preload("res://audio_original_029/crowd_loop.wav").duplicate()
	stream.loop_mode=AudioStreamWAV.LOOP_FORWARD
	stream.loop_begin=0;stream.loop_end=roundi(stream.get_length()*stream.mix_rate)
	ambience.stream=stream;ambience.volume_db=-20
	add_child(ambience)''','''	ambience.volume_db=-20
	add_child(ambience)''')
s=swap(s,'func silence() -> void:', '''# Allocate the loop only while a match needs it. No playback resource in menus.
func begin_ambience() -> void:
	if ambience.stream==null:
		var stream: AudioStreamWAV=preload("res://audio_original_029/crowd_loop.wav").duplicate()
		stream.loop_mode=AudioStreamWAV.LOOP_FORWARD
		stream.loop_begin=0
		stream.loop_end=roundi(stream.get_length()*stream.mix_rate)
		ambience.stream=stream
	if not ambience.playing: ambience.play()

func silence() -> void:''')
s=swap(s,'\t\tambience.stop()\n\tfor voice in voices:', '\t\tambience.stop()\n\t\tambience.stream=null\n\tfor voice in voices:')
s=swap(s,'''	if ambience_live and enabled:
		if not ambience.playing: ambience.play()
		ambience.stream_paused=false
	elif ambience.playing:
		ambience.stop()''','''	if ambience_live and enabled:
		begin_ambience()
		ambience.stream_paused=false
	elif ambience.stream!=null:
		ambience.stop()
		ambience.stream=null''')
(P/'presentation.gd').write_text(s,encoding='utf8')
s=read('main.gd')
s=swap(s,'func pause_match() -> void:\n\tclear_controls()','func pause_match() -> void:\n\tif is_instance_valid(presentation): presentation.silence()\n\tclear_controls()')
(P/'main.gd').write_text(s,encoding='utf8')
s=read('tests/native_030c.gd')
s=swap(s,'''	check(p.ambience.stream.loop_end>0 and p.ambience.stream.loop_end<=roundi(p.ambience.stream.get_length()*p.ambience.stream.mix_rate),"loop sonoro dentro da amostra")
	p.sync(m,true,.016,true)
	check(p.ambience.playing,"torcida inicia em jogo")''','''	p.sync(m,true,.016,true)
	check(p.ambience.stream.loop_end>0 and p.ambience.stream.loop_end<=roundi(p.ambience.stream.get_length()*p.ambience.stream.mix_rate),"loop sonoro dentro da amostra")
	check(p.ambience.playing,"torcida inicia em jogo")''')
(P/'tests/native_030c.gd').write_text(s,encoding='utf8')
(P/'tests/native_030e.gd').write_text('''extends SceneTree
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
	check(p.ambience.stream==null,"menu não aloca recurso de torcida")
	var all_stopped: bool=true
	var all_released: bool=true
	for i in range(12):
		p.sync(m,true,.016,true)
		m.note("shot","ciclo de áudio",{"power":float(i)/12.0})
		p.sync(m,true,.016,true)
		await create_timer(.04).timeout
		var resource_ref: WeakRef=weakref(p.ambience.stream)
		p.sync(m,false,.016,false)
		all_stopped=all_stopped and not p.ambience.playing and p.ambience.stream==null
		for voice in p.voices: all_stopped=all_stopped and not voice.playing and voice.stream==null
		await create_timer(.15).timeout
		all_released=all_released and resource_ref.get_ref()==null
	check(all_stopped,"12 ciclos de jogo e pausa encerram todos os sons")
	check(all_released,"12 recursos duplicados de torcida liberados após pausa")
	p.queue_free()
	await process_frame
	await create_timer(.25).timeout
	var game=load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	game.set_process(false)
	game.start_scene(3)
	game.presentation.sync(game.model,true,.016,true)
	game.pause_match()
	check(game.presentation.ambience.stream==null and not game.presentation.ambience.playing,"pausa real do aplicativo encerra áudio imediatamente")
	game.queue_free()
	await process_frame
	await create_timer(.25).timeout
	print("TOTAL ",total-failed,"/",total)
	quit(0 if failed==0 else 1)
''',encoding='utf8')
v=read('../Validar_e_Exportar.py')
v=swap(v,"'native_030c.gd']","'native_030c.gd','native_030e.gd']")
(P.parent/'Validar_e_Exportar.py').write_text(v,encoding='utf8')
print("0.3.0 E: lazy ambience and lifecycle stress test.")
