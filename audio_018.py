#!/usr/bin/env python3
"""Procedural, royalty-free stadium audio synthesizer for Quadra 90 0.1.8.

Generates crisp, layered mono 16-bit PCM WAV cues with zero third-party samples.
"""
from pathlib import Path
import math
import random
import struct
import wave

SAMPLE_RATE = 22050


def _clamp(v: float) -> float:
    return max(-0.96, min(0.96, v))


def _write_wav(path: Path, samples: list[float]) -> None:
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.90 / peak if peak > 0.90 else 1.0
    pcm = [round(_clamp(s * scale) * 32767) for s in samples]
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        f.writeframes(struct.pack("<" + "h" * len(pcm), *pcm))


def _lowpass(buf: list[float], alpha: float) -> list[float]:
    out = [0.0] * len(buf)
    y = 0.0
    for i, x in enumerate(buf):
        y = y + alpha * (x - y)
        out[i] = y
    return out


def _bandpass(buf: list[float], low_alpha: float, high_alpha: float) -> list[float]:
    lp = _lowpass(buf, high_alpha)
    hp_base = _lowpass(lp, low_alpha)
    return [a - b for a, b in zip(lp, hp_base)]


def generate_all(audio_dir: Path) -> list[str]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(90180)
    created: list[str] = []

    def emit(name: str, samples: list[float]) -> None:
        _write_wav(audio_dir / f"{name}.wav", samples)
        created.append(f"{name}.wav")

    # 1) Rich looping stadium crowd bed (6 seconds, seamless crossfade)
    n_crowd = SAMPLE_RATE * 6
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n_crowd)]
    murmur = _bandpass(raw, 0.015, 0.16)
    chatter = _bandpass([rng.uniform(-1.0, 1.0) for _ in range(n_crowd)], 0.04, 0.28)
    crowd_out = []
    for i in range(n_crowd):
        t = i / SAMPLE_RATE
        # Subtle breathing / chants using harmonic swell aligned to 6s loop
        swell = 0.85 + 0.15 * math.sin(2.0 * math.pi * t / 6.0)
        chant = 0.032 * math.sin(2.0 * math.pi * 1.5 * t) * (
            math.sin(2.0 * math.pi * 124.0 * t) * 0.55 + math.sin(2.0 * math.pi * 186.0 * t) * 0.45
        )
        crowd_out.append((murmur[i] * 0.72 + chatter[i] * 0.22 + chant) * swell)
    fade = int(SAMPLE_RATE * 0.25)
    for i in range(fade):
        w = i / fade
        crowd_out[i] = crowd_out[i] * w + crowd_out[n_crowd - fade + i] * (1.0 - w)
    emit("crowd", crowd_out)

    # 2) Soft leather pass thump
    n_pass = round(SAMPLE_RATE * 0.14)
    p_noise = _lowpass([rng.uniform(-1.0, 1.0) for _ in range(n_pass)], 0.32)
    pass_out = []
    for i in range(n_pass):
        t = i / SAMPLE_RATE
        body = math.exp(-t * 42.0) * math.sin(2.0 * math.pi * (175.0 * t - 260.0 * t * t))
        slap = math.exp(-t * 68.0) * p_noise[i] * 0.65
        pass_out.append(0.62 * body + slap)
    emit("pass", pass_out)

    # 3) Heavy shot boom with leather snap
    n_shot = round(SAMPLE_RATE * 0.24)
    s_noise = _lowpass([rng.uniform(-1.0, 1.0) for _ in range(n_shot)], 0.45)
    shot_out = []
    for i in range(n_shot):
        t = i / SAMPLE_RATE
        sub = math.exp(-t * 21.0) * math.sin(2.0 * math.pi * (142.0 * t - 190.0 * t * t))
        punch = math.exp(-t * 36.0) * math.sin(2.0 * math.pi * (290.0 * t - 420.0 * t * t))
        snap = math.exp(-t * 58.0) * s_noise[i] * 0.85
        shot_out.append(0.68 * sub + 0.28 * punch + snap)
    emit("shoot", shot_out)

    # 4) Metallic goalpost clang (inharmonic partials)
    n_post = round(SAMPLE_RATE * 0.72)
    post_out = []
    partials = [(318.0, 0.48, 7.5), (612.0, 0.36, 9.2), (985.0, 0.24, 12.0), (1490.0, 0.14, 16.0)]
    for i in range(n_post):
        t = i / SAMPLE_RATE
        val = 0.0
        for freq, amp, decay in partials:
            val += amp * math.exp(-t * decay) * math.sin(2.0 * math.pi * freq * t)
        thud = 0.35 * math.exp(-t * 48.0) * math.sin(2.0 * math.pi * 110.0 * t)
        post_out.append(val + thud)
    emit("post", post_out)

    # 5) Goalkeeper glove save (dense muted smack + brief leather crunch)
    n_save = round(SAMPLE_RATE * 0.20)
    sv_noise = _bandpass([rng.uniform(-1.0, 1.0) for _ in range(n_save)], 0.06, 0.48)
    save_out = []
    for i in range(n_save):
        t = i / SAMPLE_RATE
        smack = math.exp(-t * 30.0) * sv_noise[i] * 1.15
        thump = 0.55 * math.exp(-t * 35.0) * math.sin(2.0 * math.pi * (128.0 * t - 120.0 * t * t))
        save_out.append(smack + thump)
    emit("save", save_out)

    # 6) Grass slide / tackle rustle + contact
    n_tackle = round(SAMPLE_RATE * 0.28)
    tk_noise = _bandpass([rng.uniform(-1.0, 1.0) for _ in range(n_tackle)], 0.08, 0.52)
    tackle_out = []
    for i in range(n_tackle):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.025) * math.exp(-t * 9.5)
        knock = 0.38 * math.exp(-t * 44.0) * math.sin(2.0 * math.pi * 102.0 * t)
        tackle_out.append(env * tk_noise[i] * 0.95 + knock)
    emit("tackle", tackle_out)

    # 7) Ball rippling the goal net
    n_net = round(SAMPLE_RATE * 0.36)
    nt_noise = _bandpass([rng.uniform(-1.0, 1.0) for _ in range(n_net)], 0.14, 0.58)
    net_out = []
    for i in range(n_net):
        t = i / SAMPLE_RATE
        flutter = 0.65 + 0.35 * math.sin(2.0 * math.pi * 18.0 * t)
        env = min(1.0, t / 0.02) * math.exp(-t * 6.8)
        net_out.append(env * flutter * nt_noise[i] * 1.25)
    emit("net", net_out)

    # 8) Near-miss crowd gasp ("ooh!")
    n_ooh = round(SAMPLE_RATE * 1.15)
    oh_noise = _bandpass([rng.uniform(-1.0, 1.0) for _ in range(n_ooh)], 0.04, 0.22)
    ooh_out = []
    for i in range(n_ooh):
        t = i / SAMPLE_RATE
        env = min(1.0, t / 0.10) * math.exp(-max(0.0, t - 0.18) * 2.6)
        vowel = (
            0.22 * math.sin(2.0 * math.pi * (240.0 - 48.0 * t) * t)
            + 0.14 * math.sin(2.0 * math.pi * (358.0 - 70.0 * t) * t)
        )
        ooh_out.append((oh_noise[i] * 0.85 + vowel) * env)
    emit("ooh", ooh_out)

    # 9) Full stadium goal roar (layered roar + cheering wave + subtle horn chord)
    n_goal = round(SAMPLE_RATE * 2.6)
    g_raw = [rng.uniform(-1.0, 1.0) for _ in range(n_goal)]
    roar = _bandpass(g_raw, 0.02, 0.25)
    bright = _bandpass([rng.uniform(-1.0, 1.0) for _ in range(n_goal)], 0.09, 0.45)
    goal_out = []
    for i in range(n_goal):
        t = i / SAMPLE_RATE
        attack = min(1.0, t / 0.08)
        tail = min(1.0, max(0.0, (2.6 - t) / 0.85))
        pulse = 0.84 + 0.16 * math.sin(2.0 * math.pi * 2.4 * t)
        # Warm brassy stadium swell (original major chord, subtle underneath roar)
        horn = (
            0.10 * math.sin(2.0 * math.pi * 196.0 * t)
            + 0.08 * math.sin(2.0 * math.pi * 246.94 * t)
            + 0.07 * math.sin(2.0 * math.pi * 293.66 * t)
        ) * math.exp(-max(0.0, t - 0.15) * 1.15)
        goal_out.append((roar[i] * 0.88 + bright[i] * 0.28 + horn) * attack * tail * pulse)
    emit("goal_018", goal_out)

    # 10) Sharper referee whistle (double pea-trill)
    n_whistle = round(SAMPLE_RATE * 0.48)
    w_out = []
    for i in range(n_whistle):
        t = i / SAMPLE_RATE
        trill = math.sin(2.0 * math.pi * 32.0 * t)
        env = min(1.0, t / 0.014, max(0.0, (0.48 - t) / 0.06))
        freq = 2780.0 + 115.0 * trill
        val = (
            0.46 * math.sin(2.0 * math.pi * freq * t)
            + 0.12 * math.sin(2.0 * math.pi * freq * 1.035 * t)
        )
        w_out.append(val * env * (0.80 + 0.20 * trill))
    emit("whistle", w_out)

    return created


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "godot" / "audio"
    files = generate_all(target)
    print(f"audio_018: gerados {len(files)} efeitos em {target}: {', '.join(files)}")
