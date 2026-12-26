#!/usr/bin/env python3
"""Quadra 90 0.1.8 — "Vida em Campo".

Applied after visual_016.py and visual_017.py on a clean 0.1.5 checkout.
Strictly preserves match rules, physics, IK math, touch gesture machine and replay buffer
(verified by SHA-256).
"""
from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parent
P = ROOT / "godot"

sys.path.insert(0, str(ROOT))
import audio_018  # noqa: E402


def read(name: str) -> str:
    return (P / name).read_text(encoding="utf-8")


def write(name: str, content: str) -> None:
    path = P / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def digest(name: str) -> str:
    return hashlib.sha256((P / name).read_bytes()).hexdigest()


def swap(s: str, old: str, new: str) -> str:
    assert s.count(old) == 1, f"Expected 1 occurrence of {old[:80]!r}, found {s.count(old)}"
    return s.replace(old, new, 1)


def main() -> None:
    assert (P / "project.godot").is_file(), "Materialize o ZIP 0.1.5 e rode visual_016.py e visual_017.py antes."
    proj = read("project.godot")
    assert 'config/version="0.1.7"' in proj, "Execute visual_018.py após visual_017.py."

    protected_names = ["match_model.gd", "pose_math.gd", "touch_input.gd", "goal_replay.gd"]
    protected = {n: digest(n) for n in protected_names}

    # 1. Version bump (0.1.7 -> 0.1.8)
    proj = swap(proj, 'config/version="0.1.7"', 'config/version="0.1.8"')
    if "renderer/rendering_method.mobile" not in proj:
        proj = proj.replace("[rendering]\n", '[rendering]\nrenderer/rendering_method.mobile="gl_compatibility"\n', 1)
    write("project.godot", proj)

    presets = read("export_presets.cfg").replace("0.1.7", "0.1.8").replace("version/code=17", "version/code=18")
    write("export_presets.cfg", presets)

    # 2. Synthesize rich procedural stadium audio (zero third-party assets)
    audio_files = audio_018.generate_all(P / "audio")
    print(f"audio_018: {len(audio_files)} arquivos gerados.")

    # 3. Shaders (all GL Compatibility friendly for Android & desktop)
    write("crowd_018.gdshader", """shader_type spatial;
render_mode diffuse_lambert;
uniform float energy = 0.16;
uniform float match_time = 0.0;
uniform float home_boost = 1.0;
uniform float away_boost = 1.0;
uniform float side_sign = 0.0;
void vertex() {
	float id = float(INSTANCE_ID);
	float phase = id * 1.618033;
	float group = fract(sin(id * 12.9898) * 43758.5453);
	// Organic breathing + staggered jumps on goals and tense moments.
	float idle_wave = sin(match_time * (1.8 + group * 1.1) + phase) * 0.025;
	float burst = pow(max(0.0, sin(match_time * (5.2 + group * 2.6) + phase)), 2.0);
	float mexican_wave = 0.5 + 0.5 * sin(match_time * 3.1 - (NODE_POSITION_WORLD.x + id * 0.05) * 0.22);
	float team_mult = mix(away_boost, home_boost, step(0.0, side_sign) * 0.8 + 0.1);
	VERTEX.y += idle_wave + burst * energy * (0.28 + 0.18 * mexican_wave) * team_mult;
}
void fragment() {
	float shade = 0.88 + 0.12 * sin(float(UV.y) * 3.14159);
	ALBEDO = COLOR.rgb * shade;
	ROUGHNESS = 0.92;
}
""")

    write("net_018.gdshader", """shader_type spatial;
render_mode diffuse_lambert, cull_disabled;
uniform vec3 base_color = vec3(0.84, 0.89, 0.86);
uniform vec3 impact_pos = vec3(54.0, 1.2, 0.0);
uniform float impact_strength = 0.0;
uniform float match_time = 0.0;
void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float dist = distance(wp, impact_pos);
	float mask = exp(-dist * 0.72) * smoothstep(0.05, 0.45, wp.y);
	float ripple = sin(match_time * 22.0 - dist * 4.5) * 0.55 + 0.45;
	float dir_x = sign(impact_pos.x);
	// Push net slightly backward (away from pitch) and ripple vertically.
	vec3 world_off = vec3(dir_x * 0.42, 0.08 * sin(match_time * 18.0 + dist * 3.0), (wp.z - impact_pos.z) * 0.04) * mask * ripple * impact_strength;
	VERTEX += (inverse(MODEL_MATRIX) * vec4(world_off, 0.0)).xyz;
}
void fragment() {
	ALBEDO = base_color;
	ROUGHNESS = 0.78;
}
""")

    write("led_018.gdshader", """shader_type spatial;
render_mode unshaded, cull_disabled;
uniform float match_time = 0.0;
uniform float goal_flash = 0.0;
uniform float glow_power = 0.85;
uniform vec3 home_col = vec3(0.09, 0.62, 0.36);
uniform vec3 away_col = vec3(0.14, 0.42, 0.88);
uniform vec3 accent_col = vec3(0.82, 0.94, 0.35);
varying vec3 wpos;
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	float along = (wpos.x + wpos.z) * 0.11;
	float scroll = along - match_time * 1.15;
	float band = smoothstep(0.15, 0.45, fract(scroll));
	float stripe = step(0.5, fract((along + match_time * 0.35) * 0.5));
	vec3 base = mix(vec3(0.05, 0.09, 0.14), mix(home_col, away_col, stripe), 0.72);
	float pulse = pow(max(0.0, sin(scroll * 3.14159)), 6.0);
	vec3 col = mix(base, accent_col, band * 0.32 + pulse * 0.25);
	// Scanline micro-texture for stadium LED feeling.
	float led = 0.90 + 0.10 * sin(UV.y * 42.0);
	float flash = goal_flash * (0.65 + 0.35 * sin(match_time * 26.0 + along * 2.0));
	col = mix(col, vec3(1.0, 0.96, 0.68), clamp(flash, 0.0, 1.0));
	ALBEDO = col * led * glow_power;
}
""")

    write("flag_018.gdshader", """shader_type spatial;
render_mode diffuse_lambert, cull_disabled;
uniform float match_time = 0.0;
uniform vec3 flag_color = vec3(0.95, 0.78, 0.28);
void vertex() {
	float t = clamp(UV.x, 0.0, 1.0);
	VERTEX.z += sin(match_time * 6.5 + t * 5.0 + NODE_POSITION_WORLD.x * 0.2) * 0.075 * t;
	VERTEX.y += cos(match_time * 4.2 + t * 3.5) * 0.02 * t;
}
void fragment() {
	ALBEDO = flag_color;
	ROUGHNESS = 0.85;
}
""")

    # 4. Richer Turf Shader (subtler micro detail, dynamic wet-sheen under floodlights)
    write("turf_016.gdshader", """shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform float dusk_tint = 0.0;
uniform float night_boost = 0.0;
varying vec3 wpos;
float hash2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise2(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x),
		mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), f.x), f.y);
}
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec2 p = wpos.xz;
	float stripe_x = mod(floor((p.x + 52.5) / 7.5), 2.0);
	float stripe_z = mod(floor((p.y + 34.0) / 8.5), 2.0);
	float cross_cut = mix(stripe_x, stripe_x * 0.72 + stripe_z * 0.28, 0.35);
	float mottled = noise2(p * 0.55) * 0.08 + noise2(p * 2.4) * 0.06;
	vec2 fine = p * 20.0;
	float detail = 1.0 - smoothstep(0.35, 1.6, max(length(dFdx(fine)), length(dFdy(fine))));
	float grain = (noise2(fine) - 0.5) * 0.14 * detail;
	// Subtle wear near goal mouths and center circle.
	float g_left = smoothstep(7.5, 1.5, distance(p, vec2(-49.5, 0.0)));
	float g_right = smoothstep(7.5, 1.5, distance(p, vec2(49.5, 0.0)));
	float wear = clamp((g_left + g_right) * 0.45, 0.0, 0.42);
	vec3 lush_a = vec3(0.145, 0.34, 0.105);
	vec3 lush_b = vec3(0.195, 0.41, 0.135);
	vec3 grass = mix(lush_a, lush_b, cross_cut);
	grass = mix(grass, vec3(0.24, 0.29, 0.13), wear * 0.52);
	// Evening warmth and crisp floodlit vibrancy.
	grass *= mix(vec3(1.0), vec3(1.07, 0.94, 0.80), dusk_tint);
	grass *= mix(vec3(1.0), vec3(0.92, 1.08, 1.06), night_boost);
	// Subtle vignette outside touchlines.
	float outside = smoothstep(0.0, 2.0, max(abs(p.x) - 52.5, abs(p.y) - 34.0));
	grass = mix(grass, grass * 0.78, outside);
	ALBEDO = grass * (0.93 + mottled + grain);
	ROUGHNESS = mix(0.93, 0.76, night_boost * 0.7);
	SPECULAR = mix(0.15, 0.30, night_boost);
}
""")

    # 5. Dynamic Presentation / Audio System
    write("presentation.gd", """extends Node
# Audio and presentation observe confirmed model events; never mutate match state.
const SOUNDS = {
	"pass": preload("res://audio/pass.wav"),
	"shoot": preload("res://audio/shoot.wav"),
	"kick": preload("res://audio/pass.wav"),
	"post": preload("res://audio/post.wav"),
	"save": preload("res://audio/save.wav"),
	"tackle": preload("res://audio/tackle.wav"),
	"net": preload("res://audio/net.wav"),
	"ooh": preload("res://audio/ooh.wav"),
	"goal": preload("res://audio/goal_018.wav"),
	"whistle": preload("res://audio/whistle.wav"),
}
const EVENT_CUE = {
	"pass": "pass",
	"kick": "pass",
	"shot": "shoot",
	"tackle": "tackle",
	"intercept": "pass",
	"post": "post",
	"save": "save",
	"goal": "goal",
	"half": "whistle",
	"full": "whistle",
	"restart": "whistle",
	"offside": "whistle",
	"card": "whistle",
}
var enabled := true
var cursor := 0
var ambience: AudioStreamPlayer
var voices: Array[AudioStreamPlayer] = []
var next_voice := 0
var pending_net := -1.0
var pending_ooh := -1.0
var rng := RandomNumberGenerator.new()

func _ready() -> void:
	rng.seed = 9018
	ambience = AudioStreamPlayer.new()
	var stream: AudioStreamWAV = preload("res://audio/crowd.wav").duplicate()
	stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	stream.loop_begin = 0
	stream.loop_end = 22050 * 6
	ambience.stream = stream
	ambience.volume_db = -21.0
	add_child(ambience)
	ambience.play()
	for _i in range(6):
		var voice := AudioStreamPlayer.new()
		voice.volume_db = -10.0
		add_child(voice)
		voices.append(voice)

func reset(model) -> void:
	cursor = model.events.size()
	pending_net = -1.0
	pending_ooh = -1.0
	for voice in voices:
		voice.stop()

func _play_cue(cue: String, vol_db: float = -10.0, pitch: float = 1.0) -> void:
	if not enabled or not SOUNDS.has(cue) or voices.is_empty():
		return
	var voice := voices[next_voice]
	next_voice = (next_voice + 1) % voices.size()
	voice.stream = SOUNDS[cue]
	voice.volume_db = vol_db
	voice.pitch_scale = pitch
	voice.play()

func compute_tension(model) -> float:
	if model.state == "goal":
		return 1.0
	var bx: float = absf(model.ball.p.x)
	var by: float = absf(model.ball.p.y)
	var near_box: float = clampf((bx - 22.0) / 30.0, 0.0, 1.0)
	var central: float = 1.0 - clampf((by - 10.0) / 24.0, 0.0, 0.65)
	var speed_boost: float = clampf(model.ball.v.length() / 28.0, 0.0, 0.35)
	return clampf(0.14 + near_box * central * 0.56 + speed_boost, 0.14, 0.92)

func sync(model, live: bool, dt: float, ambience_live: bool = true) -> void:
	ambience.stream_paused = not ambience_live or not enabled
	if not enabled:
		for voice in voices:
			voice.stop()
	var tension: float = compute_tension(model)
	var target_db: float = lerpf(-22.0, -9.5, tension) if ambience_live else -25.0
	if model.state == "goal":
		target_db = -7.5
	ambience.volume_db = move_toward(ambience.volume_db, target_db, maxf(dt, 0.001) * 32.0)
	ambience.pitch_scale = lerpf(0.96, 1.06, tension)

	if pending_net >= 0.0:
		pending_net -= dt
		if pending_net <= 0.0:
			pending_net = -1.0
			if enabled and live:
				_play_cue("net", -7.5, rng.randf_range(0.95, 1.06))
	if pending_ooh >= 0.0:
		pending_ooh -= dt
		if pending_ooh <= 0.0:
			pending_ooh = -1.0
			if enabled and live:
				_play_cue("ooh", -8.0, rng.randf_range(0.95, 1.06))

	if cursor > model.events.size():
		cursor = 0
	while cursor < model.events.size():
		var event: Dictionary = model.events[cursor]
		cursor += 1
		if not enabled or not live or not EVENT_CUE.has(event.type):
			continue
		var cue: String = EVENT_CUE[event.type]
		if event.type == "restart" and event.details.get("kind", "") == "Saída de bola":
			continue
		var vol := -10.5
		var pitch := rng.randf_range(0.94, 1.07)
		match event.type:
			"pass", "kick":
				vol = -12.0
				pitch = rng.randf_range(0.92, 1.12)
			"shot":
				var power: float = clampf(float(event.details.get("power", 0.65)), 0.25, 1.0)
				vol = lerpf(-11.0, -5.5, power)
				pitch = lerpf(1.08, 0.88, power)
			"post":
				vol = -5.5
				pitch = rng.randf_range(0.97, 1.05)
				pending_ooh = 0.08
			"save":
				vol = -7.0
				pitch = rng.randf_range(0.95, 1.08)
				pending_ooh = 0.14
			"tackle":
				vol = -9.5
				pitch = rng.randf_range(0.90, 1.08)
			"intercept":
				vol = -14.0
				pitch = rng.randf_range(1.06, 1.18)
			"goal":
				vol = -4.5
				pitch = 1.0
				pending_net = 0.04
			"half", "full", "offside", "card":
				vol = -8.5
				pitch = 1.0 if event.type != "full" else 0.94
		_play_cue(cue, vol, pitch)
	if not live:
		for voice in voices:
			voice.stop()
""")

    # 6. Living Stadium, Lighting Presets, VFX, Officials, Reactive Nets, Expressive Animations
    write("pitch_view.gd", """extends Node3D

const PoseMath = preload("res://pose_math.gd")
const LINE = 52.5
const SIDE = 34.0
const TINTS = [Color("#138950"), Color("#225bc9")]
const DEEP = [Color("#103e2d"), Color("#16326b")]
const ACCENTS = [Color("#d9f26e"), Color("#6ad4ff")]
const TEAM_NAMES = ["SERRA", "MARÉ"]
const TEAM_CODES = ["SER", "MAR"]
const WEATHER_NAMES = ["DIA", "TARDE", "NOITE"]

var materials: Dictionary = {}
var line_batches: Dictionary = {}
var parts: Array[Dictionary] = []
var sphere_ball: MeshInstance3D
var shadow_ball: MeshInstance3D
var mark: MeshInstance3D
var target_mark: MeshInstance3D
var pass_line: MeshInstance3D
var camera: Camera3D
var broadcast := true
var follow := Vector3.ZERO
var crowd: Array[ShaderMaterial] = []
var net_mats: Array[ShaderMaterial] = []
var led_mats: Array[ShaderMaterial] = []
var flag_mats: Array[ShaderMaterial] = []
var floodlight_bulbs: Array[StandardMaterial3D] = []
var flood_spots: Array[OmniLight3D] = []
var turf_mat: ShaderMaterial
var env_node: WorldEnvironment
var sun_light: DirectionalLight3D
var fill_light: DirectionalLight3D
var time_of_day := 1  # Default to golden hour ("TARDE") for cinematic warmth!
var ball_last := Vector3.ZERO
var crowd_level := 0.16
var reduced_motion := false
var goal_flash := 0.0
var home_boost := 1.0
var away_boost := 1.0
var net_impact_pos := Vector3(54.0, 1.2, 0.0)
var net_impact_strength := 0.0
var shake_trauma := 0.0
var shake_seed := 0.0
var replay_mode := false
var attract_mode := false
var attract_angle := 0.0
var visual_time := 0.0
var celebrating_team := -1
var celebration_timer := 0.0
var last_event_cursor := 0
var officials: Array[Dictionary] = []
var trail_nodes: Array[MeshInstance3D] = []
var trail_history: Array[Vector3] = []
var grass_burst: CPUParticles3D
var spark_burst: CPUParticles3D
var confetti_burst: CPUParticles3D

const ELEVATION = 0.51
const BROADCAST_FOV = 42.0
const MIN_DISTANCE = 26.0
const MAX_YAW = 0.2792526803
var broadcast_yaw: float = 0.0
var anticipation: Vector2 = Vector2.ZERO
var camera_distance: float = MIN_DISTANCE
var previous_broadcast := true
var shared_meshes: Dictionary = {}
var net_parts: Array[Transform3D] = []

func mat(color: Color, rough: float = 0.90) -> StandardMaterial3D:
	var key = str(color) + "_" + str(rough)
	if not materials.has(key):
		var m = StandardMaterial3D.new()
		m.albedo_color = color
		m.roughness = rough
		materials[key] = m
	return materials[key]

func instance(parent: Node3D, mesh: Mesh, at: Vector3, color: Color, rough: float = 0.90) -> MeshInstance3D:
	var item = MeshInstance3D.new()
	item.mesh = mesh
	item.material_override = mat(color, rough)
	item.position = at
	item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(item)
	return item

func box(parent: Node3D, at: Vector3, size: Vector3, color: Color, rough: float = 0.90) -> MeshInstance3D:
	var key = "box_" + str(size)
	if not shared_meshes.has(key):
		var m = BoxMesh.new()
		m.size = size
		shared_meshes[key] = m
	return instance(parent, shared_meshes[key], at, color, rough)

func tube(parent: Node3D, at: Vector3, radius: float, height: float, color: Color, rough: float = 0.90) -> MeshInstance3D:
	var key = "tube_" + str(radius) + "_" + str(height)
	if not shared_meshes.has(key):
		var m = CylinderMesh.new()
		m.top_radius = radius
		m.bottom_radius = radius
		m.height = height
		m.radial_segments = 12
		m.rings = 0
		shared_meshes[key] = m
	return instance(parent, shared_meshes[key], at, color, rough)

func globe(parent: Node3D, at: Vector3, radius: float, color: Color, rough: float = 0.85) -> MeshInstance3D:
	var key = "sphere_" + str(radius)
	if not shared_meshes.has(key):
		var m = SphereMesh.new()
		m.radius = radius
		m.height = radius * 2.0
		m.radial_segments = 12
		m.rings = 6
		shared_meshes[key] = m
	return instance(parent, shared_meshes[key], at, color, rough)

func line_on(parent: Node3D, a: Vector2, b: Vector2, color: Color, y: float = 0.02, wide: float = 0.12) -> void:
	var d = b - a
	var mid = (a + b) * 0.5
	var basis = Basis(Vector3.UP, -d.angle()) * Basis.from_scale(Vector3(d.length() + wide, 0.022, wide))
	if not line_batches.has(color):
		line_batches[color] = []
	line_batches[color].append(Transform3D(basis, Vector3(mid.x, y, mid.y)))

func flush_lines(parent: Node3D) -> void:
	for color in line_batches:
		var batch = MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		var mesh = BoxMesh.new()
		mesh.size = Vector3.ONE
		batch.mesh = mesh
		var transforms: Array = line_batches[color]
		batch.instance_count = transforms.size()
		for i in range(transforms.size()):
			batch.set_instance_transform(i, transforms[i])
		var visual = MultiMeshInstance3D.new()
		visual.multimesh = batch
		visual.material_override = mat(color)
		visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(visual)
	line_batches.clear()

func outline(parent: Node3D, r: Rect2, col: Color) -> void:
	var a = r.position
	var b = r.end
	line_on(parent, a, Vector2(b.x, a.y), col)
	line_on(parent, Vector2(b.x, a.y), b, col)
	line_on(parent, b, Vector2(a.x, b.y), col)
	line_on(parent, Vector2(a.x, b.y), a, col)

func circle_arc(parent: Node3D, center: Vector2, radius: float, from: float, to: float, col: Color) -> void:
	var old = center + Vector2.from_angle(from) * radius
	for i in range(1, 33):
		var current = center + Vector2.from_angle(lerpf(from, to, i / 32.0)) * radius
		line_on(parent, old, current, col)
		old = current

func build() -> void:
	var root = Node3D.new()
	root.name = "Campo"
	add_child(root)
	box(root, Vector3(0, -0.22, 0), Vector3(168, 0.36, 128), Color("#26353b"))
	var grass = box(root, Vector3(0, -0.065, 0), Vector3(120, 0.12, 79), Color("#3c7a38"))
	turf_mat = ShaderMaterial.new()
	turf_mat.shader = preload("res://turf_016.gdshader")
	grass.material_override = turf_mat
	var white = Color("#f4f5ea")
	outline(root, Rect2(-LINE, -SIDE, LINE * 2, SIDE * 2), white)
	line_on(root, Vector2(0, -SIDE), Vector2(0, SIDE), white)
	circle_arc(root, Vector2.ZERO, 9.15, 0, TAU, white)
	tube(root, Vector3(0, 0.036, 0), 0.19, 0.04, white)
	for side in [-1, 1]:
		var a = float(side)
		var x = LINE * a
		var inner = x - 16.5 * a
		var small = x - 5.5 * a
		outline(root, Rect2(minf(x, inner), -20.16, 16.5, 40.32), white)
		outline(root, Rect2(minf(x, small), -9.16, 5.5, 18.32), white)
		tube(root, Vector3(x - 11 * a, 0.033, 0), 0.16, 0.04, white)
		var penalty = Vector2(x - 11 * a, 0)
		var face = 0.0 if a < 0 else PI
		circle_arc(root, penalty, 9.15, face - 0.925, face + 0.925, white)
		for z in [-34.0, 34.0]:
			var center = Vector2(x, z)
			var dx = -a
			var dz = -signf(z)
			var from = Vector2(dx, 0).angle()
			var to = Vector2(0, dz).angle()
			var diff = wrapf(to - from, -PI, PI)
			circle_arc(root, center, 1.0, from, from + diff, white)
			tube(root, Vector3(x, 0.78, z), 0.036, 1.56, Color("#f2f0e2"))
			var f_mesh = PlaneMesh.new()
			f_mesh.size = Vector2(0.54, 0.32)
			f_mesh.subdivide_width = 4
			var flag = MeshInstance3D.new()
			flag.mesh = f_mesh
			flag.position = Vector3(x - 0.27 * a, 1.38, z)
			flag.rotation_degrees = Vector3(90, 0, 0)
			var f_mat = ShaderMaterial.new()
			f_mat.shader = preload("res://flag_018.gdshader")
			f_mat.set_shader_parameter("flag_color", Color("#f7d14b") if side < 0 else Color("#ef6f45"))
			flag.material_override = f_mat
			flag.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			flag_mats.append(f_mat)
			root.add_child(flag)
		build_goal(root, a)
	flush_lines(root)
	build_benches(root)
	build_stands(root)
	build_corners_and_floodlights(root)

	env_node = WorldEnvironment.new()
	env_node.environment = Environment.new()
	env_node.environment.background_mode = Environment.BG_COLOR
	env_node.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env_node.environment.fog_enabled = true
	env_node.environment.fog_density = 0.0022
	add_child(env_node)

	sun_light = DirectionalLight3D.new()
	sun_light.shadow_enabled = false
	add_child(sun_light)

	fill_light = DirectionalLight3D.new()
	fill_light.shadow_enabled = false
	fill_light.rotation_degrees = Vector3(-32, 145, 0)
	add_child(fill_light)

	apply_time_of_day(time_of_day)

	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.fov = BROADCAST_FOV
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.size = 70.0
	camera.far = 380.0
	add_child(camera)
	camera.current = true

	var player_root = Node3D.new()
	add_child(player_root)
	for i in range(22):
		make_player(player_root, i)
	build_officials(player_root)

	# Readable ball with crisp patches.
	sphere_ball = globe(root, Vector3.ZERO, 0.132, Color("#fafaf4"), 0.55)
	for axis in [Vector3.UP, Vector3.DOWN, Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
		var patch = globe(sphere_ball, axis * 0.122, 0.045, Color("#1b2730"), 0.5)
		patch.scale = Vector3(1, 0.32, 1) if absf(axis.y) > 0.5 else (Vector3(0.32, 1, 1) if absf(axis.x) > 0.5 else Vector3(1, 1, 0.32))
	shadow_ball = soft_shadow(root, 0.34)
	build_ball_trail(root)
	build_particles(root)

	mark = make_ring(root, Color("#f7dc64"))
	target_mark = make_ring(root, Color("#f9f2be"))
	target_mark.scale = Vector3(0.82, 1.0, 0.82)
	var pl_mesh = BoxMesh.new()
	pl_mesh.size = Vector3(1.0, 0.015, 0.12)
	pass_line = MeshInstance3D.new()
	pass_line.mesh = pl_mesh
	var pl_mat = StandardMaterial3D.new()
	pl_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pl_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pl_mat.albedo_color = Color(0.95, 0.96, 0.62, 0.38)
	pass_line.material_override = pl_mat
	pass_line.visible = false
	pass_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(pass_line)

func set_time_of_day(mode: int) -> void:
	time_of_day = posmod(mode, WEATHER_NAMES.size())
	if is_instance_valid(env_node):
		apply_time_of_day(time_of_day)

func apply_time_of_day(mode: int) -> void:
	var e := env_node.environment
	var glow := 0.85
	var dusk := 0.0
	var night := 0.0
	match mode:
		0: # DIA
			e.background_color = Color("#7ea8cc")
			e.fog_light_color = Color("#9fc0d8")
			e.fog_density = 0.0018
			e.ambient_light_color = Color("#dcebf7")
			e.ambient_light_energy = 0.62
			sun_light.rotation_degrees = Vector3(-56, -34, 0)
			sun_light.light_color = Color("#fff5df")
			sun_light.light_energy = 1.18
			fill_light.light_color = Color("#b5d5f2")
			fill_light.light_energy = 0.34
			glow = 0.72
			dusk = 0.0
			night = 0.0
		1: # TARDE (Golden Hour)
			e.background_color = Color("#d98f5c")
			e.fog_light_color = Color("#e0a672")
			e.fog_density = 0.0028
			e.ambient_light_color = Color("#f5d6b8")
			e.ambient_light_energy = 0.50
			sun_light.rotation_degrees = Vector3(-26, -58, 0)
			sun_light.light_color = Color("#ffc987")
			sun_light.light_energy = 1.38
			fill_light.light_color = Color("#7b98c9")
			fill_light.light_energy = 0.44
			glow = 0.92
			dusk = 0.85
			night = 0.10
		2: # NOITE (Floodlit Stadium)
			e.background_color = Color("#0c182c")
			e.fog_light_color = Color("#13233d")
			e.fog_density = 0.0025
			e.ambient_light_color = Color("#5f7ca8")
			e.ambient_light_energy = 0.40
			sun_light.rotation_degrees = Vector3(-68, -22, 0)
			sun_light.light_color = Color("#ddeaff")
			sun_light.light_energy = 0.96
			fill_light.light_color = Color("#8fb4e8")
			fill_light.light_energy = 0.42
			glow = 1.18
			dusk = 0.0
			night = 1.0
	if is_instance_valid(turf_mat):
		turf_mat.set_shader_parameter("dusk_tint", dusk)
		turf_mat.set_shader_parameter("night_boost", night)
	for lm in led_mats:
		lm.set_shader_parameter("glow_power", glow)
	for bm in floodlight_bulbs:
		if mode == 2:
			bm.albedo_color = Color("#fff8de")
			bm.emission_enabled = true
			bm.emission = Color("#fff1bf")
			bm.emission_energy_multiplier = 2.6
		elif mode == 1:
			bm.albedo_color = Color("#ffe8b8")
			bm.emission_enabled = true
			bm.emission = Color("#ffd594")
			bm.emission_energy_multiplier = 0.85
		else:
			bm.albedo_color = Color("#d8dde2")
			bm.emission_enabled = false
	for fl in flood_spots:
		fl.light_energy = 1.65 if mode == 2 else (0.45 if mode == 1 else 0.0)

func build_benches(root: Node3D) -> void:
	for i in range(2):
		var side_x := -10.5 if i == 0 else 10.5
		var team_col: Color = TINTS[i]
		# Dugout shell along the north touchline (opposite broadcast camera).
		box(root, Vector3(side_x, 0.25, -37.2), Vector3(8.4, 0.5, 1.5), Color("#26323a"))
		box(root, Vector3(side_x, 1.15, -37.9), Vector3(8.4, 1.9, 0.16), Color("#1e2b33"))
		box(root, Vector3(side_x, 2.08, -37.15), Vector3(8.6, 0.14, 1.75), Color("#2d3f4a"))
		box(root, Vector3(side_x, 0.92, -37.35), Vector3(7.6, 0.36, 0.65), team_col)
		for seat in range(5):
			var sx := side_x - 3.0 + float(seat) * 1.5
			globe(root, Vector3(sx, 1.25, -37.25), 0.18, team_col.darkened(0.15))

func build_corners_and_floodlights(root: Node3D) -> void:
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			# Solid corner bowl wall closing the gap visible in 0.1.7 captures.
			var cx: float = sx * 61.5
			var cz: float = sz * 40.5
			var corner_block = box(root, Vector3(cx, 3.0, cz), Vector3(11.5, 6.2, 11.5), Color("#384955"))
			corner_block.rotation.y = PI * 0.25
			var corner_cap = box(root, Vector3(cx, 6.25, cz), Vector3(12.2, 0.55, 12.2), Color("#253440"))
			corner_cap.rotation.y = PI * 0.25
			var banner = box(root, Vector3(sx * 58.2, 0.55, sz * 37.2), Vector3(6.2, 1.1, 0.35), Color("#172736"))
			banner.rotation.y = sx * sz * (-PI * 0.25)
			var accent = box(root, Vector3(sx * 58.0, 0.98, sz * 37.0), Vector3(6.2, 0.14, 0.38), ACCENTS[0 if sx < 0 else 1])
			accent.rotation.y = sx * sz * (-PI * 0.25)
			# Floodlight tower at each corner.
			var px: float = sx * 65.5
			var pz: float = sz * 44.5
			tube(root, Vector3(px, 12.5, pz), 0.42, 25.0, Color("#3a4852"), 0.6)
			box(root, Vector3(px, 24.8, pz), Vector3(5.6, 2.2, 1.2), Color("#202a32"), 0.55).look_at_from_position(Vector3(px, 24.8, pz), Vector3(0, 0, 0))
			var bulb = MeshInstance3D.new()
			var bmesh = BoxMesh.new()
			bmesh.size = Vector3(5.0, 1.65, 0.25)
			bulb.mesh = bmesh
			var bmat = StandardMaterial3D.new()
			bmat.albedo_color = Color("#f0f4f7")
			bulb.material_override = bmat
			floodlight_bulbs.append(bmat)
			bulb.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(bulb)
			bulb.look_at_from_position(Vector3(px, 24.6, pz).move_toward(Vector3(0, 0, 0), 0.72), Vector3(0, 0, 0))
			var spot = OmniLight3D.new()
			spot.position = Vector3(sx * 44.0, 22.0, sz * 28.0)
			spot.light_color = Color("#e8f1ff")
			spot.omni_range = 75.0
			spot.omni_attenuation = 1.2
			spot.light_energy = 0.0
			flood_spots.append(spot)
			root.add_child(spot)

func build_ball_trail(root: Node3D) -> void:
	var m = SphereMesh.new()
	m.radius = 0.115
	m.height = 0.23
	m.radial_segments = 8
	m.rings = 4
	for i in range(7):
		var seg = MeshInstance3D.new()
		seg.mesh = m
		var sm = StandardMaterial3D.new()
		sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		sm.albedo_color = Color(1.0, 0.96, 0.78, (1.0 - float(i) / 7.0) * 0.42)
		seg.material_override = sm
		seg.visible = false
		seg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(seg)
		trail_nodes.append(seg)

func _make_cpu_particles(root: Node3D, amount: int, life: float, scale_size: float, color: Color, vel_min: float, vel_max: float) -> CPUParticles3D:
	var p = CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 0.88
	p.emitting = false
	p.amount = amount
	p.lifetime = life
	p.direction = Vector3(0, 1, 0)
	p.spread = 65.0
	p.initial_velocity_min = vel_min
	p.initial_velocity_max = vel_max
	p.gravity = Vector3(0, -14.0, 0)
	var mesh = BoxMesh.new()
	mesh.size = Vector3.ONE * scale_size
	var m = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = color
	mesh.material = m
	p.mesh = mesh
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(p)
	return p

func build_particles(root: Node3D) -> void:
	grass_burst = _make_cpu_particles(root, 18, 0.45, 0.09, Color("#4ea03d"), 2.2, 5.2)
	spark_burst = _make_cpu_particles(root, 16, 0.34, 0.075, Color("#fff3b0"), 3.0, 7.5)
	confetti_burst = _make_cpu_particles(root, 44, 1.9, 0.11, Color("#e4f55b"), 4.8, 11.5)
	confetti_burst.gravity = Vector3(0, -5.6, 0)
	confetti_burst.spread = 48.0

func reset_vfx() -> void:
	trail_history.clear()
	for tn in trail_nodes:
		tn.visible = false
	for ps in [grass_burst, spark_burst, confetti_burst]:
		if is_instance_valid(ps):
			ps.emitting = false
			ps.visible = false
	goal_flash = 0.0
	net_impact_strength = 0.0
	shake_trauma = 0.0
	celebrating_team = -1
	celebration_timer = 0.0
	home_boost = 1.0
	away_boost = 1.0

func trigger_grass(pos: Vector3) -> void:
	if reduced_motion or not is_instance_valid(grass_burst):
		return
	grass_burst.visible = true
	grass_burst.position = Vector3(pos.x, 0.12, pos.z)
	grass_burst.restart()

func trigger_spark(pos: Vector3) -> void:
	if reduced_motion or not is_instance_valid(spark_burst):
		return
	spark_burst.visible = true
	spark_burst.position = Vector3(pos.x, maxf(0.25, pos.y), pos.z)
	spark_burst.restart()

func trigger_goal_celebration(pos: Vector3, team: int) -> void:
	celebrating_team = team
	celebration_timer = 3.2
	goal_flash = 1.0
	net_impact_pos = Vector3(pos.x, clampf(pos.y, 0.4, 2.2), clampf(pos.z, -3.4, 3.4))
	net_impact_strength = 1.0
	if team == 0:
		home_boost = 1.45
		away_boost = 0.25
	else:
		home_boost = 0.25
		away_boost = 1.45
	add_shake(0.55)
	if not reduced_motion and is_instance_valid(confetti_burst):
		confetti_burst.visible = true
		confetti_burst.position = Vector3(clampf(pos.x, -49.0, 49.0), 2.5, pos.z)
		confetti_burst.restart()

func add_shake(amount: float) -> void:
	if reduced_motion:
		return
	shake_trauma = clampf(shake_trauma + amount, 0.0, 1.0)

func observe_events(model) -> void:
	if last_event_cursor > model.events.size():
		last_event_cursor = 0
	while last_event_cursor < model.events.size():
		var ev: Dictionary = model.events[last_event_cursor]
		last_event_cursor += 1
		var bpos := Vector3(model.ball.p.x, maxf(0.2, model.ball.h), model.ball.p.y)
		match ev.type:
			"shot":
				add_shake(0.22)
				trigger_grass(bpos)
			"post":
				add_shake(0.45)
				trigger_spark(bpos)
			"save":
				add_shake(0.20)
				trigger_spark(bpos)
			"tackle":
				trigger_grass(bpos)
				add_shake(0.10)
			"goal":
				var team := 0 if model.ball.p.x > 0.0 else 1
				trigger_goal_celebration(bpos, team)

func build_officials(parent: Node3D) -> void:
	# 1 center referee + 2 assistant referees (visual-only, never touch match_model)
	for i in range(3):
		var o = Node3D.new()
		parent.add_child(o)
		var is_ref := i == 0
		var shirt := Color("#1f2429") if is_ref else Color("#f2d046")
		var shorts := Color("#181b20")
		var skin: Color = [Color("#d1a074"), Color("#8e5d40"), Color("#e0b287")][i]
		var body = Node3D.new()
		body.position = Vector3(0, 0.78, 0)
		o.add_child(body)
		var torso = CapsuleMesh.new()
		torso.radius = 0.21
		torso.height = 0.60
		instance(body, torso, Vector3(0, 0.34, 0), shirt).scale = Vector3(1.0, 1.0, 0.68)
		globe(body, Vector3(0, 0.80, 0), 0.125, skin)
		globe(body, Vector3(0, 0.87, 0.01), 0.105, Color("#24201c"))
		var l_leg = leg_rig(o, shorts, Color("#1a1f24"), skin, i)
		var r_leg = leg_rig(o, shorts, Color("#1a1f24"), skin, i)
		var l_arm = arm(body, Vector3(-0.24, 0.54, 0), shirt, skin)
		var r_arm = arm(body, Vector3(0.24, 0.54, 0), shirt, skin)
		if not is_ref:
			# Linesman flag
			var rod = tube(r_arm, Vector3(0, -0.45, -0.14), 0.014, 0.48, Color("#e8e4d4"))
			rod.rotation.x = 1.15
			box(rod, Vector3(0, 0.18, -0.11), Vector3(0.02, 0.18, 0.22), Color("#f46b3b"))
		var base = soft_shadow(parent, 0.58)
		officials.append({
			"node": o, "body": body, "l": l_leg, "r": r_leg,
			"al": l_arm, "ar": r_arm, "base": base,
			"pos": Vector2(0.0, -8.0) if is_ref else Vector2(-24.0 if i == 1 else 24.0, -35.4 if i == 1 else 35.4),
			"yaw": 0.0, "phase": float(i) * 1.4, "role": i,
		})

func make_ring(parent: Node3D, color: Color) -> MeshInstance3D:
	var mesh = TorusMesh.new()
	mesh.inner_radius = 0.62
	mesh.outer_radius = 0.72
	mesh.rings = 18
	mesh.ring_segments = 6
	var ring = instance(parent, mesh, Vector3(0, 0.065, 0), color, 0.5)
	var m := ring.material_override as StandardMaterial3D
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = 0.45
	return ring

func build_goal(root: Node3D, side: float) -> void:
	var front = LINE * side
	var rear = front + 2.05 * side
	var bright = Color("#faf6e8")
	for z in [-3.66, 3.66]:
		tube(root, Vector3(front, 1.22, z), 0.068, 2.44, bright, 0.35)
		box(root, Vector3((front + rear) / 2.0, 2.44, z), Vector3(2.05, 0.055, 0.07), Color("#dce5e0"), 0.5)
		box(root, Vector3((front + rear) / 2.0, 0.05, z), Vector3(2.05, 0.056, 0.065), Color("#dce5e0"), 0.5)
	box(root, Vector3(front, 2.44, 0), Vector3(0.135, 0.135, 7.46), bright, 0.35)
	net_parts.clear()
	for i in range(19):
		var z = -3.66 + 7.32 * i / 18.0
		net_link(Vector3(rear, 0.04, z), Vector3(rear, 2.44, z))
		net_link(Vector3(front, 2.44, z), Vector3(rear, 2.44, z))
	for i in range(7):
		var y = 0.04 + 2.40 * i / 6.0
		net_link(Vector3(rear, y, -3.66), Vector3(rear, y, 3.66))
		for z in [-3.66, 3.66]:
			net_link(Vector3(front, y, z), Vector3(rear, y, z))
	for i in range(6):
		var x = lerpf(front, rear, i / 5.0)
		net_link(Vector3(x, 2.44, -3.66), Vector3(x, 2.44, 3.66))
		for z in [-3.66, 3.66]:
			net_link(Vector3(x, 0.04, z), Vector3(x, 2.44, z))
	var mm = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = BoxMesh.new()
	mm.instance_count = net_parts.size()
	for i in range(net_parts.size()):
		mm.set_instance_transform(i, net_parts[i])
	var visual = MultiMeshInstance3D.new()
	visual.multimesh = mm
	var nmat = ShaderMaterial.new()
	nmat.shader = preload("res://net_018.gdshader")
	visual.material_override = nmat
	visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	net_mats.append(nmat)
	root.add_child(visual)

func net_link(a: Vector3, b: Vector3) -> void:
	var d = b - a
	var q = Quaternion(Vector3.UP, d.normalized())
	net_parts.append(Transform3D(Basis(q).scaled_local(Vector3(0.02, d.length(), 0.02)), (a + b) * 0.5))

func build_stands(root: Node3D) -> void:
	var rng = RandomNumberGenerator.new()
	rng.seed = 902018
	var home_palette = [Color("#18784a"), Color("#1f9458"), Color("#e8ece2"), Color("#c8ea5f"), Color("#4f5d66"), Color("#d2cbb8")]
	var away_palette = [Color("#1b4f9b"), Color("#2765bf"), Color("#eaf0f5"), Color("#6fc0ff"), Color("#56616e"), Color("#d0ccc2")]
	var bodies = CapsuleMesh.new()
	bodies.radius = 0.23; bodies.height = 0.62; bodies.radial_segments = 6; bodies.rings = 2
	var heads = SphereMesh.new()
	heads.radius = 0.12; heads.height = 0.24; heads.radial_segments = 6; heads.rings = 3
	for a in [1, -1]:
		box(root, Vector3(0, 0.10, a * 37.2), Vector3(122, 0.20, 1.8), Color("#9fa49a"))
		box(root, Vector3(0, 0.55, a * 38.6), Vector3(122, 1.1, 0.40), Color("#37444c"))
		for row in range(12):
			box(root, Vector3(0, 0.36 + row * 0.48, a * (40.0 + row * 0.76)), Vector3(122, 0.72, 0.85), Color("#465560") if row % 2 else Color("#2f3e46"))
		var person_positions: Array[Vector3] = []
		var colors: Array[Color] = []
		for row in range(12):
			for seat in range(112):
				if seat % 28 < 3 or rng.randf() < 0.08:
					continue
				var sx := -57.0 + seat * 1.03 + rng.randf_range(-0.10, 0.10)
				person_positions.append(Vector3(sx, 1.20 + row * 0.48, a * (40.0 + row * 0.76)))
				var pal = home_palette if sx < 4.0 else away_palette
				colors.append(pal[rng.randi_range(0, pal.size() - 1)])
		for part in range(2):
			var population = MultiMesh.new()
			population.transform_format = MultiMesh.TRANSFORM_3D
			population.mesh = bodies if part == 0 else heads
			population.use_colors = true
			population.instance_count = person_positions.size()
			for i in range(person_positions.size()):
				var at = person_positions[i] + Vector3(0, 0.40 if part == 1 else 0.0, 0)
				population.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
				population.set_instance_color(i, colors[i] if part == 0 else Color("#c9a182").darkened(float(i % 5) * 0.07))
			var visual = MultiMeshInstance3D.new()
			visual.multimesh = population
			var ink = ShaderMaterial.new()
			ink.shader = preload("res://crowd_018.gdshader")
			ink.set_shader_parameter("side_sign", 0.0)
			visual.material_override = ink
			visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			crowd.append(ink)
			root.add_child(visual)
		for aisle in range(4):
			var x = -56.0 + float(aisle) * 28.8
			for row in range(12):
				box(root, Vector3(x, 0.75 + row * 0.48, a * (40.0 + row * 0.76)), Vector3(2.0, 0.12, 0.8), Color("#b4a88e"))
		# Continuous animated LED advertising ribbon replacing clashing static text.
		var led = box(root, Vector3(0, 0.56, a * 36.1), Vector3(118.0, 0.96, 0.28), Color("#102432"))
		var lmat = ShaderMaterial.new()
		lmat.shader = preload("res://led_018.gdshader")
		led.material_override = lmat
		led_mats.append(lmat)
		box(root, Vector3(0, 6.7, a * 49.0), Vector3(124, 1.0, 0.8), Color("#1f2e38"))
		# Thin stadium canopy overhang adding architectural silhouette.
		box(root, Vector3(0, 9.2, a * 46.8), Vector3(124, 0.35, 6.2), Color("#263642"))
	for side in [-1, 1]:
		box(root, Vector3(side * 59.5, 0.32, 0), Vector3(1.0, 0.64, 78), Color("#384951"))
		build_end_stand(root, float(side), rng, home_palette if side < 0 else away_palette, bodies, heads)

func build_end_stand(root: Node3D, side: float, rng: RandomNumberGenerator, palette: Array, bodies: Mesh, heads: Mesh) -> void:
	var seats: Array[Vector3] = []
	var colors: Array[Color] = []
	for row in range(10):
		var x: float = side * (60.5 + row * 0.78)
		box(root, Vector3(x, 0.36 + row * 0.48, 0), Vector3(0.85, 0.72, 86), Color("#465560") if row % 2 else Color("#2f3e46"))
		for seat in range(84):
			if seat % 21 < 3 or rng.randf() < 0.12:
				continue
			seats.append(Vector3(x, 1.20 + row * 0.48, -42.0 + seat * 1.01 + rng.randf_range(-0.12, 0.12)))
			colors.append(palette[rng.randi_range(0, palette.size() - 1)])
	for part in range(2):
		var batch = MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = bodies if part == 0 else heads
		batch.use_colors = true
		batch.instance_count = seats.size()
		for i in range(seats.size()):
			var at: Vector3 = seats[i] + Vector3(0, 0.40 if part == 1 else 0.0, 0)
			batch.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
			batch.set_instance_color(i, colors[i] if part == 0 else Color("#c9a182").darkened(float(i % 5) * 0.07))
		var crowd_view = MultiMeshInstance3D.new()
		crowd_view.multimesh = batch
		var ink = ShaderMaterial.new()
		ink.shader = preload("res://crowd_018.gdshader")
		ink.set_shader_parameter("side_sign", -side)
		crowd_view.material_override = ink
		crowd_view.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		crowd.append(ink)
		root.add_child(crowd_view)
	var led = box(root, Vector3(side * 57.3, 0.56, 0), Vector3(0.28, 0.96, 80.0), Color("#102432"))
	var lmat = ShaderMaterial.new()
	lmat.shader = preload("res://led_018.gdshader")
	led.material_override = lmat
	led_mats.append(lmat)
	box(root, Vector3(side * 69.0, 5.7, 0), Vector3(0.65, 0.8, 86), Color("#202e38"))

func soft_shadow(parent: Node3D, radius: float) -> MeshInstance3D:
	var mesh = PlaneMesh.new()
	mesh.size = Vector2(radius * 2.0, radius * 2.0)
	var item = instance(parent, mesh, Vector3(0, 0.025, 0), Color.WHITE)
	var ink = ShaderMaterial.new()
	ink.shader = preload("res://shadow_016.gdshader")
	item.material_override = ink
	return item

func make_player(parent: Node3D, id: int) -> void:
	var p = Node3D.new()
	parent.add_child(p)
	var team = 0 if id < 11 else 1
	var keeper = id % 11 == 0
	var shirt = TINTS[team] if not keeper else (Color("#ea7a3d") if team == 0 else Color("#9e5ce6"))
	var deep = DEEP[team]
	var accent = ACCENTS[team]
	var skin = [Color("#c99568"), Color("#81543b"), Color("#e2aa7a"), Color("#ad7250")][id % 4]
	var body = Node3D.new()
	body.position = Vector3(0, 0.80, 0)
	p.add_child(body)
	var m = CapsuleMesh.new(); m.radius = 0.235; m.height = 0.63; m.radial_segments = 14; m.rings = 7
	instance(body, m, Vector3(0, 0.36, 0), shirt).scale = Vector3(1.0, 1.0, 0.67)
	var torso = CylinderMesh.new()
	torso.top_radius = 0.225; torso.bottom_radius = 0.172; torso.height = 0.35; torso.radial_segments = 14
	instance(body, torso, Vector3(0, 0.33, 0), shirt).scale = Vector3(1.08, 1, 0.72)
	# Club sash / accent stripe across chest for unmistakable identity.
	box(body, Vector3(0, 0.44, -0.158), Vector3(0.36, 0.055, 0.015), accent)
	var hips = globe(body, Vector3(0, 0.055, 0), 0.223, deep)
	hips.scale = Vector3(1, 0.53, 0.73)
	tube(body, Vector3(0, 0.68, 0), 0.076, 0.14, skin)
	var collar = tube(body, Vector3(0, 0.633, 0), 0.109, 0.035, accent)
	collar.scale.z = 0.82
	var head = globe(body, Vector3(0, 0.82, -0.014), 0.137, skin)
	head.scale = Vector3(0.86, 1.13, 0.94)
	var hair_col = [Color("#211d18"), Color("#4b3626"), Color("#18161a"), Color("#6e5332")][id % 4]
	var hair = globe(body, Vector3(0, 0.887, 0.012), 0.12, hair_col)
	hair.scale = Vector3(0.96, 0.65, 1.0)
	for ear in [-1.0, 1.0]:
		globe(body, Vector3(ear * 0.116, 0.82, -0.012), 0.032, skin)
	var chest = box(body, Vector3(-0.105, 0.50, -0.165), Vector3(0.068, 0.078, 0.012), Color("#f4f6e9"))
	chest.rotation.x = 0.12
	var back = Label3D.new()
	back.text = str(id % 11 + 1); back.font_size = 52; back.pixel_size = 0.0044
	back.modulate = Color("#fafaf0"); back.outline_modulate = Color("#0f1a24"); back.outline_size = 4
	back.position = Vector3(0, 0.39, 0.169)
	body.add_child(back)
	var left = leg_rig(p, deep, shirt, skin, id)
	var right = leg_rig(p, deep, shirt, skin, id)
	var left_arm = arm(body, Vector3(-0.26, 0.56, 0), shirt, skin)
	var right_arm = arm(body, Vector3(0.26, 0.56, 0), shirt, skin)
	if keeper:
		# Goalkeeper gloves for instant visual read.
		globe(left_arm, Vector3(0, -0.43, -0.04), 0.072, Color("#f2f6eb"))
		globe(right_arm, Vector3(0, -0.43, -0.04), 0.072, Color("#f2f6eb"))
	var number = Label3D.new()
	number.text = str(id % 11 + 1); number.position = Vector3(0, 2.16, 0); number.font_size = 32
	number.pixel_size = 0.0165; number.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	number.modulate = Color("#fafbe8"); number.outline_modulate = Color("#0e1a24"); number.outline_size = 5
	p.add_child(number)
	var base = soft_shadow(parent, 0.72)
	var scale_var := lerpf(0.96, 1.05, float((id * 7) % 11) / 10.0)
	if keeper:
		scale_var = 1.06
	p.scale = Vector3(scale_var, scale_var, scale_var)
	parts.append({
		"node": p, "l": left, "r": right, "al": left_arm, "ar": right_arm,
		"phase": id * 0.71, "base": base, "number": number, "back": back,
		"yaw": 0.0, "body": body, "team": team, "keeper": keeper,
	})

func leg_rig(parent: Node3D, shorts: Color, socks: Color, skin: Color, id: int) -> Dictionary:
	var upper = tube(parent, Vector3.ZERO, 0.099, PoseMath.THIGH, shorts)
	tube(upper, Vector3(0, -0.135, 0), 0.084, 0.12, skin)
	var lower = tube(parent, Vector3.ZERO, 0.069, PoseMath.SHIN, socks)
	tube(lower, Vector3(0, 0.145, 0), 0.070, 0.045, skin)
	tube(lower, Vector3(0, 0.105, 0), 0.071, 0.026, Color("#e8ece2"))
	var shoe = globe(parent, Vector3.ZERO, 0.145, [Color("#f4f5eb"), Color("#1e2730"), Color("#e8c83c"), Color("#de4d3f")][id % 4], 0.45)
	shoe.scale = Vector3(0.54, 0.37, 1.12)
	box(shoe, Vector3(0, -0.13, 0), Vector3(0.24, 0.035, 0.25), Color("#2c322e"))
	return {"upper": upper, "lower": lower, "boot": shoe}

func align_segment(mesh: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	mesh.position = (a + b) * 0.5
	mesh.quaternion = Quaternion(Vector3.UP, (b - a).normalized())

func apply_leg(rig: Dictionary, hip: Vector3, foot: Vector3, heading: Vector3) -> void:
	var joint = PoseMath.solve_leg(hip, foot)
	align_segment(rig.upper, joint.hip, joint.knee)
	align_segment(rig.lower, joint.knee, joint.ankle)
	rig.boot.position = joint.ankle + Vector3(0, -0.05, 0) + heading * 0.065
	rig.boot.rotation.y = atan2(-heading.x, -heading.z)

func arm(parent: Node3D, pos: Vector3, shirt: Color, skin: Color) -> Node3D:
	var n = Node3D.new(); n.position = pos; parent.add_child(n)
	globe(n, Vector3(0, -0.02, 0), 0.088, shirt)
	tube(n, Vector3(0, -0.105, 0), 0.073, 0.21, shirt)
	tube(n, Vector3(0, -0.197, 0), 0.074, 0.029, Color("#e8ece2"))
	tube(n, Vector3(0, -0.315, -0.024), 0.052, 0.22, skin)
	globe(n, Vector3(0, -0.425, -0.04), 0.056, skin)
	return n

func _sync_officials(model, delta: float) -> void:
	var bp: Vector2 = model.ball.p
	for o in officials:
		var target_pos: Vector2
		if o.role == 0:
			var rx := clampf(bp.x - 10.5 * (1.0 if bp.x >= 0.0 else -1.0), -34.0, 34.0)
			var ry := clampf(bp.y - 11.5, -24.0, 18.0)
			if bp.length() < 6.0:
				rx = -11.0
				ry = -10.5
			if model.state == "restart" and absf(bp.x) > 35.0:
				rx = signf(bp.x) * 32.0
				ry = -14.0
			target_pos = Vector2(rx, ry)
		elif o.role == 1:
			target_pos = Vector2(clampf(bp.x, -50.0, 0.0), -35.4)
		else:
			target_pos = Vector2(clampf(bp.x, 0.0, 50.0), 35.4)
		var prev: Vector2 = o.pos
		o.pos = prev.lerp(target_pos, 1.0 - exp(-delta * 3.8)) if delta > 0.0 else target_pos
		var vel: Vector2 = (o.pos - prev) / maxf(delta, 0.001) if delta > 0.0 else Vector2.ZERO
		var spd: float = vel.length()
		o.node.position = Vector3(o.pos.x, 0.03, o.pos.y)
		o.base.position = Vector3(o.pos.x, 0.028, o.pos.y)
		var look: Vector2 = (bp - o.pos).normalized() if bp.distance_to(o.pos) > 0.5 else Vector2.DOWN
		var yaw: float = atan2(-look.x, -look.y)
		o.yaw = lerp_angle(o.yaw, yaw, 1.0 - exp(-delta * 8.0)) if delta > 0.0 else yaw
		o.node.rotation.y = o.yaw
		o.phase = fmod(o.phase + delta * spd * 2.1, TAU)
		var step := sin(o.phase) * clampf(spd * 0.12, 0.0, 0.7)
		apply_leg(o.l, Vector3(-0.13, 0.80, 0), PoseMath.gait(o.phase, spd, -1.0), Vector3.FORWARD)
		apply_leg(o.r, Vector3(0.13, 0.80, 0), PoseMath.gait(o.phase, spd, 1.0), Vector3.FORWARD)
		o.al.rotation = Vector3(-step * 0.55, 0, 0)
		o.ar.rotation = Vector3(step * 0.55, 0, 0)

func sync(model, delta: float, target: int = -1) -> void:
	if model.players.is_empty():
		return
	visual_time += maxf(delta, 0.0)
	if not replay_mode and model.events.size() > 0:
		observe_events(model)
	goal_flash = maxf(0.0, goal_flash - delta * 0.65)
	net_impact_strength = maxf(0.0, net_impact_strength - delta * 0.85)
	shake_trauma = maxf(0.0, shake_trauma - delta * 1.45)
	shake_seed += delta * 46.0
	if celebration_timer > 0.0:
		celebration_timer = maxf(0.0, celebration_timer - delta)
		if celebration_timer == 0.0:
			celebrating_team = -1
			home_boost = 1.0
			away_boost = 1.0

	for i in range(parts.size()):
		var piece = parts[i]
		var p = model.players[i]
		piece.node.visible = not p.out
		piece.base.visible = not p.out
		if p.out:
			continue
		var speed: float = p.v.length()
		var jump_y := 0.0
		var dive_roll := 0.0
		piece.base.position = Vector3(p.p.x, 0.028, p.p.y)
		var facing: Vector2 = p.face
		var yaw = atan2(-facing.x, -facing.y)
		piece.yaw = lerp_angle(piece.yaw, yaw, 1.0 - exp(-delta * 18.0)) if delta > 0 else yaw
		piece.node.rotation.y = piece.yaw
		piece.phase = fmod(piece.phase + delta * speed * 2.25, TAU)
		var step = sin(piece.phase) * clampf(speed * 0.125, 0, 0.79)
		var left: Vector3 = PoseMath.gait(piece.phase, speed, -1.0)
		var right: Vector3 = PoseMath.gait(piece.phase, speed, 1.0)
		var l_heading = Vector3.FORWARD
		var r_heading = Vector3.FORWARD
		piece.body.rotation = Vector3(-clampf(speed * 0.028, 0, 0.22), 0, step * 0.04)
		piece.al.rotation = Vector3(-step * 0.68, 0, 0.08)
		piece.ar.rotation = Vector3(step * 0.68, 0, -0.08)

		# Goal celebration / disappointment body language.
		if model.state == "goal" and celebrating_team >= 0:
			if piece.team == celebrating_team:
				var cheer: float = sin(visual_time * 9.0 + float(i)) * 0.5 + 0.5
				jump_y = cheer * 0.22
				piece.al.rotation = Vector3(-1.35, 0, 0.82)
				piece.ar.rotation = Vector3(-1.35, 0, -0.82)
			else:
				piece.body.rotation.x = 0.24
				piece.al.rotation = Vector3(0.15, 0, 0.05)
				piece.ar.rotation = Vector3(0.15, 0, -0.05)

		var remaining: float = maxf(0, p.pose_until - model.time)
		if remaining > 0:
			var blend = PoseMath.action_weight(model.time - p.pose_started, p.pose_until - p.pose_started)
			var contact: Vector3 = piece.node.to_local(p.pose_contact)
			match p.pose:
				"shot", "pass", "tackle", "receive", "feint", "pullback":
					var foot: Vector3 = PoseMath.foot_contact(contact)
					var direction = Vector3(contact.x, 0, contact.z).normalized()
					if direction.length_squared() < 0.001:
						direction = Vector3.FORWARD
					var boot_yaw = lerp_angle(0.0, atan2(-direction.x, -direction.z), blend)
					var heading = Vector3(-sin(boot_yaw), 0, -cos(boot_yaw))
					if contact.x < 0:
						left = left.lerp(foot, blend)
						l_heading = heading
						piece.ar.rotation = Vector3(-0.45 * blend, 0, -0.58 * blend)
						piece.al.rotation = Vector3(0.32 * blend, 0, 0.38 * blend)
					else:
						right = right.lerp(foot, blend)
						r_heading = heading
						piece.al.rotation = Vector3(-0.45 * blend, 0, 0.58 * blend)
						piece.ar.rotation = Vector3(0.32 * blend, 0, -0.38 * blend)
					if p.pose == "shot":
						piece.body.rotation.x = -0.22 * blend
					elif p.pose == "tackle":
						piece.body.rotation.x = 0.35 * blend
				"save", "throw":
					var lift = clampf(atan2(-contact.z, 1.36 - contact.y), -1.9, 1.9)
					piece.al.rotation.x = -absf(lift) * blend
					piece.ar.rotation.x = -absf(lift) * blend
					piece.al.rotation.z = 0.72 * blend
					piece.ar.rotation.z = -0.72 * blend
					if p.pose == "save" and piece.keeper:
						# Dramatic keeper dive toward the ball side.
						var side_dir: float = signf(contact.x) if absf(contact.x) > 0.12 else 1.0
						dive_roll = -side_dir * 0.92 * blend
						jump_y = maxf(jump_y, 0.34 * blend)
				"header":
					piece.body.rotation.x = -0.32 * blend
					piece.al.rotation.z = 0.52 * blend
					piece.ar.rotation.z = -0.52 * blend
					jump_y = maxf(jump_y, 0.42 * blend)
		piece.node.position = Vector3(p.p.x, 0.03 + jump_y, p.p.y)
		piece.node.rotation.z = dive_roll
		apply_leg(piece.l, Vector3(-0.13, 0.80, 0), left, l_heading)
		apply_leg(piece.r, Vector3(0.13, 0.80, 0), right, r_heading)
		if piece.number.text != str(p.number):
			piece.number.text = str(p.number)
			piece.back.text = str(p.number)
		piece.number.visible = not attract_mode and (i == model.user or i == target)

	_sync_officials(model, delta)

	var b = model.ball
	sphere_ball.position = Vector3(b.p.x, maxf(0.132, b.h), b.p.y)
	var offset = sphere_ball.position - ball_last
	if delta > 0 and offset.length() < 3.0:
		if Vector2(offset.x, offset.z).length_squared() > 0.00001:
			sphere_ball.rotate(Vector3(offset.z, 0, -offset.x).normalized(), Vector2(offset.x, offset.z).length() / 0.11)
	ball_last = sphere_ball.position
	shadow_ball.position = Vector3(b.p.x, 0.032, b.p.y)
	var shadow_scale := clampf(1.0 - maxf(0.0, b.h - 0.15) * 0.08, 0.45, 1.0)
	shadow_ball.scale = Vector3(shadow_scale, 1.0, shadow_scale)

	# Ball speed trail on strong shots / long passes.
	var ball_spd: float = b.v.length()
	if delta > 0.0 and offset.length() > 1.8:
		trail_history.clear()
	if delta > 0.0 or trail_history.is_empty():
		trail_history.push_front(sphere_ball.position)
		while trail_history.size() > trail_nodes.size():
			trail_history.pop_back()
	var show_trail: bool = not reduced_motion and ball_spd > 13.5
	for ti in range(trail_nodes.size()):
		var tn := trail_nodes[ti]
		if show_trail and ti < trail_history.size():
			tn.visible = true
			tn.position = trail_history[ti]
			var s := (1.0 - float(ti) / float(trail_nodes.size())) * clampf((ball_spd - 12.0) / 14.0, 0.4, 1.0)
			tn.scale = Vector3.ONE * s
		else:
			tn.visible = false

	var u = model.players[model.user]
	mark.visible = not attract_mode and not replay_mode
	mark.position = Vector3(u.p.x, 0.043, u.p.y)
	var ring_pulse := 1.0 + 0.05 * sin(visual_time * 5.0)
	mark.scale = Vector3(ring_pulse, 1.0, ring_pulse)
	target_mark.visible = mark.visible and target >= 0 and target < model.players.size() and target != model.user
	if target_mark.visible:
		var t = model.players[target]
		target_mark.position = Vector3(t.p.x, 0.046, t.p.y)
		var a := Vector3(u.p.x, 0.045, u.p.y)
		var c := Vector3(t.p.x, 0.045, t.p.y)
		var diff := c - a
		var dist := Vector2(diff.x, diff.z).length()
		pass_line.visible = dist > 1.8 and model.ball.owner == model.user
		if pass_line.visible:
			pass_line.position = (a + c) * 0.5
			pass_line.rotation = Vector3(0, -atan2(diff.z, diff.x), 0)
			pass_line.scale = Vector3(dist - 1.2, 1.0, 1.0)
	else:
		pass_line.visible = false

	# Update reactive shaders (crowd, net, LED boards, corner flags).
	var bx: float = absf(model.ball.p.x)
	var tension: float = clampf((bx - 24.0) / 28.0, 0.0, 1.0)
	var crowd_energy := 1.0 if model.state == "goal" else lerpf(0.16, 0.55, tension)
	crowd_level = move_toward(crowd_level, crowd_energy, delta * 2.2) if delta > 0 else crowd_energy
	for ink in crowd:
		ink.set_shader_parameter("energy", 0.0 if reduced_motion else crowd_level)
		ink.set_shader_parameter("match_time", visual_time)
		ink.set_shader_parameter("home_boost", home_boost)
		ink.set_shader_parameter("away_boost", away_boost)
	for nm in net_mats:
		nm.set_shader_parameter("impact_pos", net_impact_pos)
		nm.set_shader_parameter("impact_strength", 0.0 if reduced_motion else net_impact_strength)
		nm.set_shader_parameter("match_time", visual_time)
	for lm in led_mats:
		lm.set_shader_parameter("match_time", visual_time)
		lm.set_shader_parameter("goal_flash", 0.0 if reduced_motion else goal_flash)
	for fm in flag_mats:
		fm.set_shader_parameter("match_time", visual_time)

	# Camera modes: attract (live menu panorama), replay (behind goal drama), tactical, broadcast.
	var framing = camera_plan(u.p, b.p, broadcast, model.state == "goal")
	var focal: Vector3 = framing.focal
	var immediate: bool = delta <= 0.0 or reduced_motion or broadcast != previous_broadcast
	if attract_mode:
		attract_angle += maxf(delta, 0.0) * 0.14
		var aim := Vector3(clampf(b.p.x * 0.35, -18.0, 18.0), 0.8, clampf(b.p.y * 0.35, -10.0, 10.0))
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = 44.0
		camera.position = aim + Vector3(sin(attract_angle) * 34.0, 18.0, cos(attract_angle) * 28.0 + 10.0)
		camera.look_at(aim)
		broadcast_yaw = 0.0
	elif replay_mode:
		var goal_side: float = 1.0 if b.p.x >= 0.0 else -1.0
		var r_aim := Vector3(clampf(b.p.x, -51.0, 51.0), maxf(0.8, b.h * 0.7), clampf(b.p.y, -16.0, 16.0))
		var r_pos := Vector3(goal_side * 58.0, 7.6, clampf(b.p.y + 12.5, -22.0, 22.0))
		follow = follow.lerp(r_aim, 1.0 if immediate else 1.0 - exp(-delta * 6.0))
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = 40.0
		camera.position = camera.position.lerp(r_pos, 1.0 if immediate else 1.0 - exp(-delta * 4.0))
		camera.look_at(follow)
	elif not broadcast:
		follow = Vector3.ZERO
		camera.projection = Camera3D.PROJECTION_ORTHOGONAL
		camera.size = 70.0
		camera.position = Vector3(0, 58, 52)
		camera.look_at(follow)
		broadcast_yaw = 0.0
	else:
		var distance: float = u.p.distance_to(b.p)
		var weight: float = lerpf(0.72, 0.53, clampf((distance - 12.0) / 35.0, 0.0, 1.0))
		var midpoint: Vector2 = u.p.lerp(b.p, weight)
		var velocity: Vector2 = b.v
		var look_ahead: Vector2 = (velocity * 0.24).limit_length(4.0)
		look_ahead.x += clampf(b.p.x / 52.5, -1.0, 1.0) * 3.0
		anticipation = anticipation.lerp(look_ahead, 1.0 if delta <= 0.0 or reduced_motion else 1.0 - exp(-delta * 3.2))
		midpoint += anticipation
		focal = Vector3(clampf(midpoint.x, -51.0, 51.0), 0.5, clampf(midpoint.y, -30.0, 30.0))
		var want_yaw: float = target_yaw(focal.x)
		broadcast_yaw = lerpf(broadcast_yaw, want_yaw, 1.0 if immediate else 1.0 - exp(-delta * 2.5))
		follow = follow.lerp(focal, 1.0 if immediate else 1.0 - exp(-delta * 5.0))
		var aspect: float = maxf(1.0, get_viewport().get_visible_rect().size.aspect())
		var preferred: float = MIN_DISTANCE
		if model.state == "restart":
			preferred = 29.0
		if model.state == "goal":
			preferred = 24.5
		var aim_distance: float = rotated_distance(focal, u.p, b.p, b.h, want_yaw, aspect, preferred)
		var safe_distance: float = rotated_distance(follow, u.p, b.p, b.h, broadcast_yaw, aspect, preferred)
		camera_distance = maxf(safe_distance, lerpf(camera_distance, aim_distance, 1.0 if immediate else 1.0 - exp(-delta * 3.2)))
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = BROADCAST_FOV
		camera.position = follow + eye_vector(broadcast_yaw) * camera_distance
		camera.look_at(follow)
	if shake_trauma > 0.001 and not reduced_motion:
		var amp := shake_trauma * shake_trauma * 0.42
		camera.h_offset = sin(shake_seed * 1.9) * amp
		camera.v_offset = cos(shake_seed * 2.7) * amp
	else:
		camera.h_offset = 0.0
		camera.v_offset = 0.0
	previous_broadcast = broadcast

static func perspective_distance(focal: Vector3, user_pos: Vector2, ball_pos: Vector2, ball_h: float) -> float:
	var extent: float = tan(deg_to_rad(BROADCAST_FOV * 0.5))
	var needed: float = MIN_DISTANCE
	for point in [Vector3(user_pos.x, 0.1, user_pos.y), Vector3(user_pos.x, 2.1, user_pos.y), Vector3(ball_pos.x, maxf(0.13, ball_h), ball_pos.y)]:
		var d: Vector3 = point - focal
		var toward: float = d.y * sin(ELEVATION) + d.z * cos(ELEVATION)
		var vertical: float = d.y * cos(ELEVATION) - d.z * sin(ELEVATION)
		var horizontal: float = absf(d.x) / (extent * (16.0 / 9.0) * 0.74)
		needed = maxf(needed, toward + maxf(horizontal, absf(vertical) / (extent * 0.72)) + 1.2)
	return needed

static func camera_plan(user_pos: Vector2, ball_pos: Vector2, narrow: bool, goal_state: bool) -> Dictionary:
	if not narrow:
		return {"focal": Vector3.ZERO, "zoom": 70.0}
	if goal_state:
		return {"focal": Vector3(clampf(ball_pos.x, -31, 31), 0, clampf(ball_pos.y, -9, 9)), "zoom": 46.0}
	var weight = lerpf(0.68, 0.50, clampf((user_pos.distance_to(ball_pos) - 16) / 34, 0, 1))
	var middle = user_pos.lerp(ball_pos, weight)
	middle.x = clampf(middle.x, -31, 31); middle.y = clampf(middle.y, -9, 9)
	var wide = maxf(absf(user_pos.x - middle.x), absf(ball_pos.x - middle.x)) * 2 / (16.0 / 9.0) + 8
	var deep = maxf(absf(user_pos.y - middle.y), absf(ball_pos.y - middle.y)) * 2 * 0.745 + 8
	return {"focal": Vector3(middle.x, 0, middle.y), "zoom": clampf(maxf(43, maxf(wide, deep)), 43, 80)}

static func required_zoom(focal: Vector3, user_pos: Vector2, ball_pos: Vector2, ball_h: float) -> float:
	var norm = sqrt(58.0 * 58.0 + 52.0 * 52.0)
	var vertical_user = absf(-(user_pos.y - focal.z) * 58.0 / norm + 1.7 * 52.0 / norm)
	var vertical_ball = absf(-(ball_pos.y - focal.z) * 58.0 / norm + ball_h * 52.0 / norm)
	return maxf(43.0, maxf(2.0 * maxf(absf(user_pos.x - focal.x), absf(ball_pos.x - focal.x)) / (16.0 / 9.0) + 8.0, 2.0 * maxf(vertical_user, vertical_ball) + 8.0))

static func target_yaw(x: float) -> float:
	return -MAX_YAW * clampf(x / 48.0, -1.0, 1.0)

static func eye_vector(yaw: float) -> Vector3:
	return Vector3(sin(yaw) * cos(ELEVATION), sin(ELEVATION), cos(yaw) * cos(ELEVATION))

static func rotated_distance(focal: Vector3, user_pos: Vector2, ball_pos: Vector2, ball_h: float, yaw: float, aspect: float, preferred: float = MIN_DISTANCE) -> float:
	var extent: float = tan(deg_to_rad(BROADCAST_FOV * 0.5))
	var eye: Vector3 = eye_vector(yaw)
	var right: Vector3 = Vector3(cos(yaw), 0, -sin(yaw))
	var up: Vector3 = eye.cross(right)
	var needed: float = preferred
	for point in [Vector3(user_pos.x, 0.1, user_pos.y), Vector3(user_pos.x, 2.1, user_pos.y), Vector3(ball_pos.x, maxf(0.13, ball_h), ball_pos.y)]:
		var d: Vector3 = point - focal
		var horizontal: float = absf(d.dot(right)) / (extent * maxf(1.0, aspect) * 0.74)
		var vertical: float = absf(d.dot(up)) / (extent * 0.72)
		needed = maxf(needed, d.dot(eye) + maxf(horizontal, vertical) + 1.2)
	return needed

static func screen_direction(dir: Vector2, yaw: float) -> Vector2:
	return dir.rotated(-yaw)

func control_direction(dir: Vector2) -> Vector2:
	return screen_direction(dir, broadcast_yaw if broadcast else 0.0)
""")

    # 7. Crisp Broadcast HUD, Live Menu, Animated Event Banners, Real Match Stats
    write("hud.gd", """extends Control

const Model = preload("res://match_model.gd")
const Touch = preload("res://touch_input.gd")
const Pitch = preload("res://pitch_view.gd")

const PAUSE = Rect2(1158, 16, 104, 44)
const CAMERA = Rect2(1042, 16, 108, 44)
const WEATHER = Rect2(944, 16, 90, 44)
const AUDIO = Rect2(856, 16, 80, 44)

const SUB = Rect2(230, 366, 460, 46)
const FIXED = Rect2(230, 420, 460, 46)
const WEATHER_PAUSE = Rect2(230, 474, 460, 46)
const RESUME = Rect2(230, 534, 460, 48)
const RESET = Rect2(230, 592, 224, 46)
const MENU = Rect2(466, 592, 224, 46)
const STATS_RESUME = Rect2(440, 534, 400, 48)
const STATS_MENU = Rect2(440, 594, 400, 46)
const MOTION = Rect2(720, 366, 330, 46)
const REPORT = Rect2(720, 420, 330, 46)
const REPLAY = Rect2(720, 474, 330, 46)

const REPLAY_EXIT = Rect2(1010, 20, 245, 48)
const REPLAY_AGAIN = Rect2(755, 20, 245, 48)

const BG = Color("#0c1824")
const INK = Color("#f4f7ee")
const ACCENT = Color("#d2f25b")
const HOME_COL = Color("#138950")
const AWAY_COL = Color("#225bc9")
var host

static func scene_rect(i: int) -> Rect2:
	return Rect2(260 + (i % 2) * 390, 210 + floori(i / 2.0) * 86, 370, 72)

static func weather_rect(i: int) -> Rect2:
	return Rect2(465 + i * 120, 146, 110, 38)

static func formation_rect(i: int) -> Rect2:
	return Rect2(230 + i * 156, 198, 148, 46)

static func press_rect(i: int) -> Rect2:
	return Rect2(230 + i * 156, 286, 148, 46)

func text_at(pos: Vector2, value: String, size: int = 20, color: Color = INK) -> void:
	draw_string(ThemeDB.fallback_font, pos, value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

func center(rect: Rect2, value: String, size: int = 20, color: Color = INK) -> void:
	var font = ThemeDB.fallback_font
	var width = font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	text_at(Vector2(rect.get_center().x - width * 0.5, rect.get_center().y + (font.get_ascent(size) - font.get_descent(size)) * 0.5), value, size, color)

func panel(rect: Rect2, color: Color, radius: int = 10, border: Color = Color(1, 1, 1, 0.16), border_w: int = 1) -> void:
	var style = StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(radius)
	style.set_border_width_all(border_w)
	style.border_color = border
	draw_style_box(style, rect)

func button(rect: Rect2, value: String, selected: bool = false, size: int = 18) -> void:
	var border_col := ACCENT if selected else Color(1, 1, 1, 0.24)
	panel(rect, ACCENT if selected else Color(0.05, 0.10, 0.16, 0.86), 10, border_col, 2 if selected else 1)
	center(rect, value, size, BG if selected else INK)

func pill(rect: Rect2, value: String, color: Color = ACCENT, size: int = 17, bg: Color = Color(0.03, 0.08, 0.13, 0.84)) -> void:
	panel(rect, bg, int(rect.size.y * 0.5), Color(color.r, color.g, color.b, 0.45), 1)
	center(rect, value, size, color)

func action_icon(at: Vector2, key: String, col: Color) -> void:
	match key:
		"pass", "through":
			var start = at + Vector2(-10, 5)
			var end = at + Vector2(10, -5)
			if key == "through":
				draw_arc(at + Vector2(-2, 9), 15, 3.85, 5.75, 14, col, 2.3, true)
			else:
				draw_line(start, end, col, 2.6, true)
			draw_line(end, end + Vector2(-8, -1), col, 2.2, true)
			draw_line(end, end + Vector2(-4, 8), col, 2.2, true)
		"shoot":
			draw_circle(at + Vector2(6, 3), 5.5, col, false, 2.1, true)
			draw_line(at + Vector2(-12, -6), at + Vector2(-2, 1), col, 2.6, true)
			draw_line(at + Vector2(-11, 1), at + Vector2(-4, 6), col, 1.9, true)
		"tackle":
			draw_polyline(PackedVector2Array([
				at + Vector2(0, -10), at + Vector2(9, -6), at + Vector2(7, 4),
				at + Vector2(0, 10), at + Vector2(-7, 4), at + Vector2(-9, -6), at + Vector2(0, -10)
			]), col, 2.2, true)
		"switch":
			draw_line(at + Vector2(-10, -4), at + Vector2(10, -4), col, 2.0, true)
			draw_line(at + Vector2(10, -4), at + Vector2(5, -9), col, 2.0, true)
			draw_line(at + Vector2(10, 4), at + Vector2(-10, 4), col, 2.0, true)
			draw_line(at + Vector2(-10, 4), at + Vector2(-5, 9), col, 2.0, true)

func action_button(rect: Rect2, key: String, label: String, active: bool) -> void:
	var c: Color = {
		"pass": Color("#1d88bc"),
		"shoot": Color("#d1463a"),
		"through": Color("#c99d24"),
		"tackle": Color("#249c63"),
		"switch": Color("#4d6278")
	}[key]
	var at = rect.get_center()
	var radius = minf(rect.size.x, rect.size.y) * 0.49
	draw_circle(at + Vector2(0, 3), radius + 2, Color(0, 0, 0, 0.36), true, -1, true)
	draw_circle(at, radius, c.darkened(0.24) if not active else c.lightened(0.16), true, -1, true)
	draw_circle(at, radius - 2, c.lightened(0.30), false, 2.2, true)
	draw_circle(at, radius - 5, Color(1, 1, 1, 0.16), false, 1.0, true)
	action_icon(at + Vector2(0, -9), key, INK)
	center(Rect2(at.x - 38, at.y + 4, 76, 18), label, 11, INK)

func _draw_stat_row(y: float, label: String, a_val: String, b_val: String, ratio: float) -> void:
	var bar_w := 420.0
	var bx := 640.0 - bar_w * 0.5
	text_at(Vector2(bx - 64, y + 6), a_val, 19, Color("#6ce6a3"))
	center(Rect2(640 - 140, y - 16, 280, 22), label, 14, Color(1, 1, 1, 0.80))
	text_at(Vector2(bx + bar_w + 18, y + 6), b_val, 19, Color("#73b4ff"))
	draw_rect(Rect2(bx, y + 10, bar_w, 6), Color(1, 1, 1, 0.14))
	draw_rect(Rect2(bx, y + 10, bar_w * clampf(ratio, 0.0, 1.0), 6), HOME_COL)
	draw_rect(Rect2(bx + bar_w * clampf(ratio, 0.0, 1.0), y + 10, bar_w * (1.0 - clampf(ratio, 0.0, 1.0)), 6), AWAY_COL)

func _draw_banner(value: String, accent: Color, age: float, duration: float = 2.6, big: bool = false) -> void:
	var t_in: float = clampf(age / 0.18, 0.0, 1.0)
	var t_out: float = clampf((duration - age) / 0.35, 0.0, 1.0)
	var alpha: float = t_in * t_out
	if alpha <= 0.01:
		return
	var slide: float = (1.0 - t_in) * -18.0
	var w := 420.0 if big else 380.0
	var h := 74.0 if big else 44.0
	var y := (114.0 if big else 74.0) + slide
	var rect := Rect2(640.0 - w * 0.5, y, w, h)
	panel(rect, Color(0.03, 0.07, 0.12, 0.90 * alpha), 12, Color(accent.r, accent.g, accent.b, 0.85 * alpha), 2)
	draw_rect(Rect2(rect.position.x + 12, rect.end.y - 4, w - 24, 3), Color(accent.r, accent.g, accent.b, 0.9 * alpha))
	center(rect, value, 38 if big else 20, Color(accent.r, accent.g, accent.b, alpha))

func _draw() -> void:
	if host == null:
		return
	var m = host.model
	var t = host.touch

	# ---- REPLAY OVERLAY ----
	if host.overlay == "replay":
		var exit_label := "Pular replay" if host.auto_replay else "Voltar à pausa"
		button(REPLAY_EXIT, exit_label, true, 18)
		button(REPLAY_AGAIN, "Rever o gol", false, 18)
		panel(Rect2(16, 16, 408, 72), Color(0.03, 0.07, 0.12, 0.88), 10, ACCENT, 2)
		text_at(Vector2(34, 46), "REPLAY · ÚLTIMO GOL", 22, ACCENT)
		var dur := maxf(0.1, host.goal_replay.goal_frames.back().time - host.goal_replay.goal_frames.front().time) if host.goal_replay.goal_frames.size() >= 2 else 1.0
		var pct := clampf(host.goal_replay.position / dur, 0.0, 1.0)
		text_at(Vector2(34, 72), "CÂMERA LENTA 0,75× · %.1f s" % host.goal_replay.position, 15, INK)
		draw_rect(Rect2(252, 62, 150, 7), Color(1, 1, 1, 0.20))
		draw_rect(Rect2(252, 62, 150 * pct, 7), ACCENT)
		return

	# ---- MENU / PAUSE / HALF / FULL ----
	if host.overlay != "":
		if host.overlay == "scenes":
			# Transparent gradient scrim letting live CPU x CPU match shine in background!
			draw_rect(Rect2(0, 0, 1280, 720), Color(0.02, 0.05, 0.09, 0.42))
			draw_rect(Rect2(0, 0, 1280, 196), Color(0.02, 0.05, 0.09, 0.56))
			center(Rect2(0, 26, 1280, 58), "QUADRA 90", 48, ACCENT)
			center(Rect2(0, 82, 1280, 32), "SERRA FC  ×  MARÉ FC  ·  11 × 11 AO VIVO", 18, INK)
			center(Rect2(0, 114, 1280, 26), "Escolha o clima e o modo de jogo:", 14, Color(1, 1, 1, 0.78))
			for i in range(Pitch.WEATHER_NAMES.size()):
				button(weather_rect(i), Pitch.WEATHER_NAMES[i], host.pitch.time_of_day == i, 15)
			for i in range(Model.SCENES.size()):
				var is_main: bool = (i == 0)
				var r := scene_rect(i)
				button(r, Model.SCENES[i], is_main, 21)
				if is_main:
					button(r, "", true, 21)
					center(Rect2(r.position.x, r.position.y + 8, r.size.x, 38), Model.SCENES[i], 21, BG)
					center(Rect2(r.position.x, r.position.y + 44, r.size.x, 20), "PARTIDA COMPLETA", 11, BG)
			pill(Rect2(360, 588, 560, 38), "Android: dois polegares  ·  PC: WASD + J/K/L/U/I/O  ·  T: Clima", INK, 15)
			return

		draw_rect(Rect2(0, 0, 1280, 720), Color(0.02, 0.05, 0.09, 0.86))
		center(Rect2(0, 44, 1280, 56), "QUADRA 90", 40, ACCENT)
		if host.overlay == "pause":
			center(Rect2(0, 104, 1280, 38), "Pausa tática  ·  " + Model.SCENES[m.scenario], 23, INK)
			text_at(Vector2(230, 186), "Formação", 17, ACCENT)
			for i in range(Model.FORMATIONS.size()):
				button(formation_rect(i), Model.FORMATIONS[i], host.formation == i)
			text_at(Vector2(230, 274), "Pressão", 17, ACCENT)
			for i in range(Model.PRESS_NAMES.size()):
				button(press_rect(i), Model.PRESS_NAMES[i], host.pressure == i, 15)
			button(SUB, "Substituir nº %s · %s/5 usadas" % [m.players[m.user].number, m.substitutes[0]], false, 16)
			button(FIXED, "Joystick: " + ("fixo" if t.fixed else "flutuante"), false, 16)
			button(WEATHER_PAUSE, "Clima: " + Pitch.WEATHER_NAMES[host.pitch.time_of_day] + "  (clique p/ trocar)", false, 16)
			button(MOTION, "Movimento reduzido: " + ("sim" if host.pitch.reduced_motion else "não"), false, 15)
			button(REPORT, "Salvar diagnóstico", false, 15)
			button(REPLAY, "Replay do último gol", false, 15)
			button(RESUME, "Retomar partida", true, 20)
			button(RESET, "Reiniciar cena", false, 16)
			button(MENU, "Menu inicial", false, 16)
			center(Rect2(0, 656, 1280, 32), host.status, 17, ACCENT)
		else:
			center(Rect2(0, 106, 1280, 48), "INTERVALO" if host.overlay == "half" else "FIM DE JOGO", 34, INK)
			panel(Rect2(340, 160, 600, 74), Color(0.05, 0.11, 0.18, 0.94), 12, ACCENT, 2)
			center(Rect2(340, 160, 210, 74), "SERRA", 28, Color("#6ce6a3"))
			center(Rect2(550, 160, 180, 74), "%d  —  %d" % [m.score[0], m.score[1]], 40, INK)
			center(Rect2(730, 160, 210, 74), "MARÉ", 28, Color("#73b4ff"))
			var st: Dictionary = host.match_stats
			var poss_total := maxf(1.0, float(st.poss[0] + st.poss[1]))
			var p0 := roundi(float(st.poss[0]) / poss_total * 100.0)
			var p1 := 100 - p0
			_draw_stat_row(282, "POSSE DE BOLA", "%d%%" % p0, "%d%%" % p1, float(p0) / 100.0)
			var sh_t := maxf(1.0, float(st.shots[0] + st.shots[1]))
			_draw_stat_row(330, "FINALIZAÇÕES", str(st.shots[0]), str(st.shots[1]), float(st.shots[0]) / sh_t if st.shots[0] + st.shots[1] > 0 else 0.5)
			var pa_t := maxf(1.0, float(st.passes[0] + st.passes[1]))
			_draw_stat_row(378, "PASSES TROCADOS", str(st.passes[0]), str(st.passes[1]), float(st.passes[0]) / pa_t if st.passes[0] + st.passes[1] > 0 else 0.5)
			var sv_t := maxf(1.0, float(st.saves[0] + st.saves[1]))
			_draw_stat_row(426, "DEFESAS", str(st.saves[0]), str(st.saves[1]), float(st.saves[0]) / sv_t if st.saves[0] + st.saves[1] > 0 else 0.5)
			var tk_t := maxf(1.0, float(st.tackles[0] + st.tackles[1]))
			_draw_stat_row(474, "DESARMES", str(st.tackles[0]), str(st.tackles[1]), float(st.tackles[0]) / tk_t if st.tackles[0] + st.tackles[1] > 0 else 0.5)
			button(STATS_RESUME, "Segundo tempo" if host.overlay == "half" else "Revanche", true, 20)
			button(STATS_MENU, "Menu inicial", false, 18)
		return

	# ---- LIVE BROADCAST HUD ----
	panel(Rect2(16, 14, 412, 74), Color(0.03, 0.065, 0.11, 0.92), 10, Color(1, 1, 1, 0.18), 1)
	center(Rect2(24, 18, 114, 34), "QUADRA 90", 18, ACCENT)
	panel(Rect2(142, 18, 66, 34), HOME_COL, 5)
	center(Rect2(142, 18, 66, 34), "SER", 18, INK)
	panel(Rect2(212, 18, 72, 34), Color("#f4f6ec"), 5)
	center(Rect2(212, 18, 72, 34), "%d – %d" % [m.score[0], m.score[1]], 22, BG)
	panel(Rect2(288, 18, 66, 34), AWAY_COL, 5)
	center(Rect2(288, 18, 66, 34), "MAR", 18, INK)
	var seconds = floori(m.clock)
	text_at(Vector2(30, 76), "%02d:%02d  ·  %dºT  ·  nº %d" % [floori(seconds / 60.0), seconds % 60, m.half, m.players[m.user].number], 16, INK)
	var energy: float = m.players[m.user].stamina
	draw_rect(Rect2(242, 68, 122, 6), Color(1, 1, 1, 0.18))
	draw_rect(Rect2(242, 68, 122 * energy, 6), ACCENT if energy > 0.35 else Color("#ff8a5b"))
	text_at(Vector2(372, 76), "%d%%" % roundi(energy * 100), 12, INK)

	# Scene pill centered cleanly with dark backing (no more clashing with crowd/boards!).
	pill(Rect2(510, 16, 260, 40), Model.SCENES[m.scenario], INK, 17, Color(0.03, 0.065, 0.11, 0.80))

	button(AUDIO, "Som" if host.presentation.enabled else "Mudo", host.presentation.enabled, 15)
	button(WEATHER, Pitch.WEATHER_NAMES[host.pitch.time_of_day], false, 14)
	button(CAMERA, "Câm: " + ("TV" if host.pitch.broadcast else "Tát"), false, 14)
	button(PAUSE, "Pausa", false, 16)

	# Animated contextual event banners (clearly readable on a pill card!).
	if m.state == "goal":
		var age_g: float = maxf(0.0, host.banner_age)
		_draw_banner("GOOOOL!", ACCENT, age_g, 4.0, true)
	elif m.state == "restart":
		var club := "Serra" if m.restart.team == 0 else "Maré"
		pill(Rect2(500, 62, 280, 32), m.restart.kind + " · " + club, ACCENT, 15, Color(0.03, 0.075, 0.12, 0.88))
	elif host.banner_text != "" and host.banner_age < host.banner_duration:
		_draw_banner(host.banner_text, host.banner_color, host.banner_age, host.banner_duration, host.banner_big)

	# Virtual thumbstick
	var origin = t.origin if t.stick_id >= 0 else Touch.FIXED_ORIGIN
	draw_circle(origin, Touch.RADIUS, Color(0.03, 0.08, 0.12, 0.36), true, -1, true)
	draw_circle(origin, Touch.RADIUS, Color(1, 1, 1, 0.50), false, 2.2, true)
	draw_circle(origin, Touch.RADIUS - 10, Color(1, 1, 1, 0.14), false, 1, true)
	var knob = origin + t.drag.limit_length(Touch.RADIUS - 14)
	draw_circle(knob + Vector2(0, 3), 29, Color(0, 0, 0, 0.32), true, -1, true)
	draw_circle(knob, 28, Color(0.88, 0.95, 0.91, 0.86), true, -1, true)
	draw_circle(knob, 26, Color.WHITE, false, 1.6, true)

	# Context action buttons
	var has_attack: bool = host.attack_armed if t.action == "tackle" else (m.ball.owner == m.user and not m.ball.hands)
	var names = {"pass": "PASSE", "shoot": "CHUTE", "through": "ENFIAR", "tackle": "FINTA" if has_attack else "DEFESA", "switch": "TROCA"}
	for k in Touch.AREAS:
		action_button(Touch.AREAS[k], k, names[k], t.action == k)
	if t.action in ["shoot", "through"]:
		var power = clampf(0.18 + (host.clock_now() - t.started) / 0.82, 0.18, 1.0)
		panel(Rect2(1062, 682, 200, 14), Color(0, 0, 0, 0.72), 6)
		var bar_col := ACCENT.lerp(Color("#ff5238"), clampf((power - 0.55) / 0.45, 0.0, 1.0))
		draw_rect(Rect2(1065, 685, 194 * power, 8), bar_col)

	# Tactical Radar (strictly real simulation coordinates).
	var radar = Rect2(530, 594, 220, 112)
	panel(radar.grow(6), Color(0.025, 0.065, 0.10, 0.78), 10)
	draw_rect(radar, Color(1, 1, 1, 0.38), false, 1)
	draw_line(Vector2(radar.get_center().x, radar.position.y), Vector2(radar.get_center().x, radar.end.y), Color(1, 1, 1, 0.35))
	draw_circle(radar.get_center(), 13.0, Color(1, 1, 1, 0.32), false, 1, true)
	draw_rect(Rect2(radar.position.x, radar.position.y + 24, 34, 64), Color(1, 1, 1, 0.32), false)
	draw_rect(Rect2(radar.end.x - 34, radar.position.y + 24, 34, 64), Color(1, 1, 1, 0.32), false)
	for p in m.players:
		if not p.out:
			var spot = radar.position + Vector2((p.p.x + 52.5) / 105.0, (p.p.y + 34.0) / 68.0) * radar.size
			draw_circle(spot, 4.3 if p.id == m.user else 2.6, ACCENT if p.team == 0 else Color("#6ea8ff"))
	var ball_spot = radar.position + Vector2((m.ball.p.x + 52.5) / 105.0, (m.ball.p.y + 34.0) / 68.0) * radar.size
	draw_circle(ball_spot, 3.2, Color.WHITE)
""")

    # 8. Main controller: Live Menu Demo, Auto-Replay, Animated Banners, Match Stats, Shortcuts
    write("main.gd", """extends Node3D

const Model = preload("res://match_model.gd")
const Pitch = preload("res://pitch_view.gd")
const Touch = preload("res://touch_input.gd")
const Hud = preload("res://hud.gd")
const Presentation = preload("res://presentation.gd")
const Telemetry = preload("res://telemetry.gd")
const GoalReplay = preload("res://goal_replay.gd")

var model = Model.new()
var demo_model = Model.new()
var telemetry = Telemetry.new()
var goal_replay = GoalReplay.new()
var touch = Touch.new()
var pitch
var presentation
var hud
var overlay := "scenes"
var formation := 0
var pressure := 1
var command_queue: Array[Dictionary] = []
var mouse_down := false
var attack_armed := false
var status := "Escolha um modo para jogar."

# Presentation state (never modifies match rules/physics).
var banner_text := ""
var banner_color := Color("#d2f25b")
var banner_age := 0.0
var banner_duration := 2.4
var banner_big := false
var stats_cursor := 0
var match_stats: Dictionary = {}
var auto_replay := false
var goal_replay_countdown := -1.0
var last_goal_score := 0
var demo_accum := 0.0

func _ready() -> void:
	pitch = Pitch.new()
	add_child(pitch)
	pitch.build()
	presentation = Presentation.new()
	add_child(presentation)
	var layer = CanvasLayer.new()
	add_child(layer)
	hud = Hud.new()
	hud.host = self
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(hud)
	hud.size = Vector2(1280, 720)
	_reset_stats()
	model.start(0)
	demo_model.start(0)
	presentation.reset(model)
	pitch.attract_mode = true
	pitch.sync(demo_model, 0.0)

func _reset_stats() -> void:
	match_stats = {
		"poss": [0.0, 0.0],
		"shots": [0, 0],
		"passes": [0, 0],
		"saves": [0, 0],
		"tackles": [0, 0],
		"offsides": [0, 0],
	}
	stats_cursor = 0

func clear_controls() -> void:
	touch.clear()
	attack_armed = false
	telemetry.canceled += command_queue.size()
	command_queue.clear()
	mouse_down = false
	model.intent = Vector2.ZERO
	model.sprint = false
	model.contain = false

func start_scene(index: int) -> void:
	clear_controls()
	telemetry = Telemetry.new()
	goal_replay.reset()
	_reset_stats()
	model.start(index)
	presentation.reset(model)
	pitch.last_event_cursor = model.events.size()
	pitch.replay_mode = false
	pitch.attract_mode = false
	pitch.reset_vfx()
	auto_replay = false
	goal_replay_countdown = -1.0
	last_goal_score = model.score[0] + model.score[1]
	banner_text = ""
	banner_age = 0.0
	formation = model.formations[0]
	pressure = model.pressing[0]
	overlay = ""
	status = "Cena reiniciada."
	pitch.sync(model, 0.0)

func pause_match() -> void:
	clear_controls()
	formation = model.formations[0]
	pressure = model.pressing[0]
	status = "Partida pausada."
	overlay = "pause"

func resume_match() -> void:
	if formation != model.formations[0] or pressure != model.pressing[0]:
		model.tactics(formation, pressure)
	clear_controls()
	pitch.attract_mode = false
	pitch.replay_mode = false
	overlay = ""

func cycle_weather() -> void:
	pitch.set_time_of_day(pitch.time_of_day + 1)

func clock_now() -> float:
	return Time.get_ticks_msec() / 1000.0

func keyboard_direction() -> Vector2:
	var d = Vector2(
		float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)) - float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)),
		float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)) - float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP))
	)
	return d.limit_length(1.0)

func current_direction() -> Vector2:
	var direction: Vector2 = touch.direction() if touch.stick_id >= 0 else keyboard_direction()
	return pitch.control_direction(direction) if is_instance_valid(pitch) else direction

func queue_action(action: String, power: float) -> void:
	command_queue.append({"action": action, "power": power, "aim": current_direction(), "queued_usec": Time.get_ticks_usec()})

func pointer_begin(id: int, pos: Vector2) -> void:
	if overlay != "":
		menu_press(pos)
		return
	if Hud.PAUSE.has_point(pos):
		pause_match()
	elif Hud.AUDIO.has_point(pos):
		presentation.enabled = not presentation.enabled
	elif Hud.WEATHER.has_point(pos):
		cycle_weather()
	elif Hud.CAMERA.has_point(pos):
		pitch.broadcast = not pitch.broadcast
	else:
		var before = touch.action_id
		touch.begin(id, pos, clock_now())
		if before < 0 and touch.action_id == id:
			attack_armed = model.ball.owner == model.user and not model.ball.hands

func pointer_end(id: int, pos: Vector2, canceled: bool = false) -> void:
	var was_action = touch.action_id == id
	var action = touch.end(id, pos, clock_now(), canceled)
	if overlay == "" and not action.is_empty():
		var k: String = action.type
		if k == "tackle":
			k = "feint" if attack_armed else "defend"
		if k == "hold_defense":
			k = "pullback" if attack_armed else ""
		if k != "":
			queue_action(k, action.power)
	if was_action:
		attack_armed = false

func menu_press(pos: Vector2) -> void:
	if overlay == "scenes":
		for i in range(Pitch.WEATHER_NAMES.size()):
			if Hud.weather_rect(i).has_point(pos):
				pitch.set_time_of_day(i)
				return
		for i in range(Model.SCENES.size()):
			if Hud.scene_rect(i).has_point(pos):
				start_scene(i)
				return
	elif overlay == "pause":
		for i in range(Model.FORMATIONS.size()):
			if Hud.formation_rect(i).has_point(pos):
				formation = i
		for i in range(Model.PRESS_NAMES.size()):
			if Hud.press_rect(i).has_point(pos):
				pressure = i
		if Hud.SUB.has_point(pos):
			status = "Substituição solicitada." if model.substitute_selected() else "Substituição indisponível para este atleta."
		elif Hud.MOTION.has_point(pos):
			pitch.reduced_motion = not pitch.reduced_motion
		elif Hud.WEATHER_PAUSE.has_point(pos):
			cycle_weather()
		elif Hud.REPLAY.has_point(pos):
			if goal_replay.begin():
				clear_controls()
				auto_replay = false
				pitch.replay_mode = true
				overlay = "replay"
				pitch.sync(goal_replay.current(), 0.0)
			else:
				status = "Ainda não há um gol gravado nesta partida."
		elif Hud.REPORT.has_point(pos):
			status = "Diagnóstico: " + telemetry.save_report(model)
		elif Hud.FIXED.has_point(pos):
			touch.fixed = not touch.fixed
		elif Hud.RESUME.has_point(pos):
			resume_match()
		elif Hud.RESET.has_point(pos):
			start_scene(model.scenario)
		elif Hud.MENU.has_point(pos):
			clear_controls()
			pitch.attract_mode = true
			pitch.replay_mode = false
			overlay = "scenes"
	elif overlay == "replay":
		if Hud.REPLAY_EXIT.has_point(pos):
			finish_replay()
		elif Hud.REPLAY_AGAIN.has_point(pos):
			goal_replay.begin()
			pitch.sync(goal_replay.current(), 0.0)
	elif overlay == "half" or overlay == "full":
		if Hud.STATS_RESUME.has_point(pos):
			if overlay == "half":
				model.commit_half()
				resume_match()
			else:
				start_scene(model.scenario)
		elif Hud.STATS_MENU.has_point(pos):
			pitch.attract_mode = true
			overlay = "scenes"

func finish_replay() -> void:
	goal_replay.playing = false
	pitch.replay_mode = false
	if auto_replay:
		auto_replay = false
		overlay = ""
	else:
		overlay = "pause"
	pitch.sync(model, 0.0)

func _observe_match_feedback(dt: float) -> void:
	if model.state == "play" and model.ball.owner >= 0 and model.ball.owner < model.players.size():
		var ot: int = model.players[model.ball.owner].team
		match_stats.poss[ot] += dt
	if stats_cursor > model.events.size():
		stats_cursor = 0
	while stats_cursor < model.events.size():
		var ev: Dictionary = model.events[stats_cursor]
		stats_cursor += 1
		var pid: int = int(ev.details.get("id", -1))
		var tm: int = model.players[pid].team if pid >= 0 and pid < model.players.size() else 0
		match ev.type:
			"shot":
				match_stats.shots[tm] += 1
			"pass":
				match_stats.passes[tm] += 1
			"save":
				match_stats.saves[tm] += 1
				_show_banner("DEFESAÇA!", Color("#6fd3ff"), 1.9, false)
			"post":
				_show_banner("NA TRAVE!", Color("#ff9852"), 2.1, true)
			"tackle":
				match_stats.tackles[tm] += 1
			"intercept":
				_show_banner("INTERCEPÇÃO!", Color("#9ee88c"), 1.5, false)
			"feint":
				_show_banner("BELA FINTA!", Color("#d2f25b"), 1.5, false)
			"offside":
				match_stats.offsides[tm] += 1
				_show_banner("IMPEDIMENTO", Color("#ff8a6b"), 2.2, false)
			"card":
				_show_banner("CARTÃO!", Color("#ffd84d"), 2.3, false)
			"goal":
				_show_banner("GOOOOL!", Color("#d2f25b"), 3.8, true)

func _show_banner(text: String, color: Color, duration: float, big: bool) -> void:
	banner_text = text
	banner_color = color
	banner_duration = duration
	banner_age = 0.0
	banner_big = big

func _input(event: InputEvent) -> void:
	if not is_instance_valid(hud):
		return
	if event is InputEventScreenTouch:
		if event.device == -1:
			return
		if event.pressed:
			pointer_begin(event.index, event.position)
		else:
			pointer_end(event.index, event.position, event.canceled)
	elif event is InputEventScreenDrag:
		if event.device != -1 and overlay == "":
			touch.move(event.index, event.position)
	elif event is InputEventMouseButton and event.device != -1 and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			mouse_down = true
			pointer_begin(1000, event.position)
		else:
			mouse_down = false
			pointer_end(1000, event.position)
	elif event is InputEventMouseMotion and event.device != -1 and mouse_down and overlay == "":
		touch.move(1000, event.position)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_F8:
			print("Q90 DIAGNOSTICS ", telemetry.save_report(model))
			return
		if event.physical_keycode == KEY_T:
			cycle_weather()
			return
		if event.physical_keycode == KEY_ESCAPE:
			if overlay == "":
				pause_match()
			elif overlay == "pause":
				resume_match()
			elif overlay == "replay":
				finish_replay()
			return
		if overlay == "scenes" and event.physical_keycode in [KEY_ENTER, KEY_SPACE]:
			start_scene(0)
			return
		if overlay == "":
			match event.physical_keycode:
				KEY_J: queue_action("pass", 0.43)
				KEY_K: queue_action("through", 0.43)
				KEY_L: queue_action("shoot", 0.62)
				KEY_U: queue_action("tackle", 0.43)
				KEY_Y: queue_action("hold_defense", 0.43)
				KEY_I: queue_action("switch", 0.43)
				KEY_O: queue_action("loft", 0.62)
				KEY_C: pitch.broadcast = not pitch.broadcast
				KEY_R:
					if goal_replay.begin():
						clear_controls()
						auto_replay = false
						pitch.replay_mode = true
						overlay = "replay"
						pitch.sync(goal_replay.current(), 0.0)

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED:
		if is_instance_valid(hud) and overlay == "":
			pause_match()

func _physics_process(delta: float) -> void:
	if overlay == "scenes":
		# Live background CPU x CPU showcase match (isolated from user match model).
		demo_accum += delta
		var steps := 0
		while demo_accum >= Model.STEP and steps < 2:
			demo_accum -= Model.STEP
			demo_model.intent = Vector2.ZERO
			demo_model.sprint = false
			demo_model.contain = false
			demo_model.tick(Model.STEP)
			steps += 1
		if demo_model.state in ["half", "full"]:
			demo_model.start(0)
		return
	if overlay != "":
		return
	touch.tick(delta)
	model.intent = current_direction()
	model.sprint = touch.sprinting() or Input.is_physical_key_pressed(KEY_SHIFT)
	model.contain = (touch.action == "tackle" and not attack_armed and clock_now() - touch.started >= 0.23) or Input.is_physical_key_pressed(KEY_H)
	for c in command_queue:
		var accepted: bool = model.user_action(c.action, c.aim, c.power)
		telemetry.command(c.queued_usec, accepted)
	command_queue.clear()
	model.tick(Model.STEP)
	goal_replay.observe(model)
	_observe_match_feedback(Model.STEP)
	var total_score: int = model.score[0] + model.score[1]
	if total_score > last_goal_score and not pitch.reduced_motion:
		last_goal_score = total_score
		goal_replay_countdown = 1.9
	if goal_replay_countdown >= 0.0:
		goal_replay_countdown -= Model.STEP
		if goal_replay_countdown <= 0.0:
			goal_replay_countdown = -1.0
			if model.state == "goal" and goal_replay.begin():
				clear_controls()
				auto_replay = true
				pitch.replay_mode = true
				overlay = "replay"
				pitch.sync(goal_replay.current(), 0.0)
				return
	if model.state in ["half", "full"]:
		clear_controls()
		overlay = model.state

func _process(delta: float) -> void:
	if not is_instance_valid(hud):
		return
	banner_age += delta
	var target = model.pending_receiver
	if target >= 11:
		target = -1
	if target < 0 and model.state == "play" and model.ball.owner == model.user:
		target = model.select_pass(model.user, current_direction(), touch.action == "through")
	if overlay == "scenes":
		pitch.attract_mode = true
		pitch.replay_mode = false
		pitch.sync(demo_model, delta, -1)
	elif overlay == "":
		telemetry.frame(delta)
		pitch.sync(model, delta, target)
	elif overlay == "replay":
		goal_replay.advance(delta)
		var frame = goal_replay.current()
		if frame != null:
			pitch.sync(frame, delta if goal_replay.playing else 0.0)
		if auto_replay and not goal_replay.playing:
			finish_replay()
	presentation.sync(model, overlay == "" or overlay in ["half", "full"], delta, overlay == "")
	hud.queue_redraw()
""")

    # 9. Native validation + real OpenGL capture suite for 0.1.8
    write("tests/visual_native_018.gd", """extends SceneTree
const Pitch = preload("res://pitch_view.gd")
const Hud = preload("res://hud.gd")
const Model = preload("res://match_model.gd")
var total := 0
var failed := 0

func check(ok: bool, label: String) -> void:
	total += 1
	if not ok:
		failed += 1
	print(("PASS " if ok else "FAIL ") + label)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	await process_frame
	var v = game.pitch
	var m = game.model
	var p = game.presentation

	# 1) Live menu showcase running CPU x CPU independently.
	check(game.overlay == "scenes" and v.attract_mode, "menu inicial ao vivo ativo")
	var demo_before: float = game.demo_model.time
	for _i in range(6):
		await physics_frame
	check(game.demo_model.time > demo_before and m.time == 0.0, "demo CPUxCPU evolui sem afetar partida")

	# 2) Rich procedural audio cues loaded.
	var cues_ok := true
	for k in ["pass", "shoot", "post", "save", "tackle", "net", "ooh", "goal", "whistle"]:
		cues_ok = cues_ok and p.SOUNDS.has(k) and p.SOUNDS[k] != null
	check(cues_ok, "9 efeitos de áudio contextuais carregados")
	check(p.compute_tension(m) >= 0.14, "tensão dinâmica da torcida")

	# 3) Stadium completeness: officials, benches, floodlights, LEDs, reactive nets, particles.
	check(v.officials.size() == 3, "árbitro central e 2 bandeirinhas")
	check(v.floodlight_bulbs.size() == 4, "4 torres de refletores nos cantos")
	check(v.net_mats.size() == 2, "redes reativas nos 2 gols")
	check(v.led_mats.size() >= 4, "placas LED animadas")
	check(v.flag_mats.size() == 4, "bandeirinhas de escanteio animadas")
	check(v.grass_burst != null and v.spark_burst != null and v.confetti_burst != null, "partículas grama/faísca/confete")

	# 4) Weather / time of day switching.
	v.set_time_of_day(0)
	check(v.time_of_day == 0 and v.flood_spots[0].light_energy == 0.0, "clima DIA ativo")
	v.set_time_of_day(2)
	check(v.time_of_day == 2 and v.flood_spots[0].light_energy > 1.0, "clima NOITE acende refletores")
	v.set_time_of_day(1)
	check(v.time_of_day == 1, "clima TARDE (golden hour) ativo")

	# 5) Match start disables attract mode and enables pass indicator + stats.
	game.start_scene(0)
	check(not v.attract_mode and game.overlay == "", "partida inicia limpa fora do menu")
	m.launch_at(Vector2(52.45, 0.0), Vector2(22.0, 0.0), Model.RADIUS, 0, 8)
	m.progress_ball(Model.STEP)
	game._observe_match_feedback(Model.STEP)
	v.sync(m, 0.016)
	check(m.score[0] == 1 and v.celebrating_team == 0 and v.net_impact_strength > 0.5, "gol dispara comemoração e rede reativa")
	check(game.banner_text == "GOOOOL!", "banner animado de gol")

	# 6) Real OpenGL screenshots across climates, menu, gameplay, penalty, celebration and stats.
	if DisplayServer.get_name() != "headless":
		DirAccess.make_dir_recursive_absolute("user://visual_018")
		game.set_physics_process(false)

		# Live menu showcase
		game.overlay = "scenes"
		v.attract_mode = true
		v.set_time_of_day(1)
		v.sync(game.demo_model, 0.016)
		for _f in range(4): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/menu_tarde.png") == OK, "captura menu ao vivo tarde")

		# Day midfield
		game.start_scene(0)
		v.set_time_of_day(0)
		v.sync(m, 0.016, 4)
		for _f in range(4): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/dia_meio_campo.png") == OK, "captura DIA meio-campo")

		# Golden Hour penalty (shows closed corner + floodlight + clean pill banner!)
		game.start_scene(7)
		v.set_time_of_day(1)
		v.sync(m, 0.016)
		for _f in range(4): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/tarde_penalti.png") == OK, "captura TARDE pênalti")

		# Night floodlit attack!
		game.start_scene(3)
		v.set_time_of_day(2)
		v.sync(m, 0.016, 7)
		for _f in range(4): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/noite_ataque.png") == OK, "captura NOITE ataque")

		# Night goal celebration + banner + confetti + rippling net!
		m.launch_at(Vector2(52.45, 0.2), Vector2(22.0, 0.0), Model.RADIUS, 0, 8)
		m.progress_ball(Model.STEP)
		game._observe_match_feedback(Model.STEP)
		v.set_time_of_day(2)
		v.sync(m, 0.05)
		for _f in range(5): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/noite_gol.png") == OK, "captura NOITE gol")

		# End-of-match stats screen
		game.match_stats = {"poss": [58.0, 42.0], "shots": [9, 5], "passes": [112, 84], "saves": [3, 6], "tackles": [14, 11], "offsides": [2, 1]}
		m.score.assign([3, 1])
		game.overlay = "full"
		for _f in range(3): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/fim_estatisticas.png") == OK, "captura estatísticas fim de jogo")

		# Tactical pause screen
		game.overlay = "pause"
		for _f in range(3): await process_frame
		await RenderingServer.frame_post_draw
		check(root.get_texture().get_image().save_png("user://visual_018/pausa_tatica.png") == OK, "captura pausa tática")

	print("TOTAL ", total - failed, "/", total)
	game.queue_free()
	await process_frame
	quit(0 if failed == 0 else 1)
""")

    # 10. Update Validar_e_Exportar.py to include visual_native_018.gd & version 0.1.8
    val_path = ROOT / "Validar_e_Exportar.py"
    val = val_path.read_text(encoding="utf-8")
    val = val.replace("0.1.7", "0.1.8")
    val = val.replace("'visual_native_017.gd']", "'visual_native_017.gd','visual_native_018.gd']")
    val_path.write_text(val, encoding="utf-8")

    # Verify protected simulation files are 100% untouched!
    for n, h in protected.items():
        assert digest(n) == h, f"Protected file mutated: {n}"
    print("0.1.8 materializada com sucesso! match_model, pose_math, touch_input e goal_replay intactos (SHA-256).")


if __name__ == "__main__":
    main()
