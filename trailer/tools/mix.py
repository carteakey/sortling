#!/usr/bin/env python3
"""Mix the trailer: the score, aligned so its hits land a frame after the picture, plus every sound effect in
build/sfx.json (written by build.mjs from the scene's own schedule), synthesised here so nothing needs licensing.

usage: python3 tools/mix.py [--music music/eleven-s22.flac] [--out build/mix.wav] [--stems]
The master's loudness is set at the mux (build.mjs --mux): -14 LUFS, true peak -1.5 dBTP.
"""
import argparse, json, os
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
import pyloudnorm as pyln

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR, TOTAL, FRAME = 48000, 34.0, 1 / 60
DROP = 8.0                                   # the score's drop, measured (tools/measure.py): picture cuts to the title here
rnd = np.random.default_rng(22)


def db(x): return 10 ** (x / 20)
def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR))
def t_(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def hp(x, f): return sosfilt(butter(2, f, "highpass", fs=SR, output="sos"), x)
def lp(x, f): return sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
def attack(x, ms=0.8):                       # 0.5-1 ms attack: the first peak stays where it is put
    n = max(1, int(ms / 1000 * SR)); x = x.copy(); x[:n] *= np.linspace(0, 1, n); return x


def tone(f, d, kind="sine", duty=0.25, glide=None):
    t = t_(d); fr = f if glide is None else f * (glide / f) ** (t / d)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(fr, t.shape)) / SR + np.pi / 2   # cosine phase: peak at sample 0
    if kind == "sine": return np.sin(ph)
    if kind == "tri": return 2 / np.pi * np.arcsin(np.sin(ph))
    return np.where((ph / (2 * np.pi)) % 1 < duty, 1.0, -1.0) * 0.6          # pulse, the NES lead


def bell(f, d=0.7, tau=0.22):
    t = t_(d); return attack((np.cos(2 * np.pi * f * t) + 0.35 * np.cos(2 * np.pi * f * 2.76 * t) * env_exp(len(t), tau * 0.4)) * env_exp(len(t), tau))


def noise(d): return rnd.standard_normal(int(d * SR))


NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)
PENT = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96]      # C major pentatonic from C5


def make(e):
    k = e["type"]
    if k == "tap":
        x = bp(noise(0.03), 1800 + rnd.random() * 2500, 6500) * env_exp(int(0.03 * SR), 0.006)
        return attack(x) * 0.22, rnd.uniform(-0.5, 0.5)
    if k == "rise":
        d = 0.3; return attack(tone(220, d, "pulse", glide=520) * np.sin(np.pi * t_(d) / d) ** 2) * 0.10, 0.3
    if k == "sparkle":
        out = np.zeros(int(1.2 * SR))
        for i, n in enumerate([84, 88, 91, 96, 100]):
            b = bell(NOTE(n), 0.8, 0.25); s = int(i * 0.028 * SR); out[s:s + len(b)] += b * 0.16
        sh = hp(noise(0.9), 6000) * np.linspace(1, 0, int(0.9 * SR)) ** 2 * 0.05
        out[:len(sh)] += sh; return out, -0.35
    if k == "levitate":
        d = 0.55; w = bp(noise(d), 500, 3000) * np.sin(np.pi * t_(d) / d) ** 1.5 * 0.08
        return w + tone(300, d, "sine", glide=900) * np.sin(np.pi * t_(d) / d) * 0.05, 0.0
    if k == "pop":
        f = NOTE(PENT[e["n"] + 2]); d = 0.09
        return attack(tone(f * 0.7, d, "pulse", 0.5, glide=f) * env_exp(int(d * SR), 0.03)) * 0.14, -0.4 + e["n"] * 0.2
    if k == "whoosh":
        d = e.get("len", 0.45); n = noise(d); env = np.sin(np.pi * t_(d) / d) ** 2
        return bp(n, 700, 4000) * env * 0.07, rnd.uniform(-0.3, 0.6)
    if k == "plink":
        f = NOTE(PENT[min(len(PENT) - 1, int(e["n"] / e["of"] * 9))]); d = 0.11
        return attack(tone(f, d, "pulse", 0.25) * env_exp(int(d * SR), 0.035)) * 0.075, -0.45 + e["f"] * 0.22
    if k == "chime":
        out = np.zeros(int(1.2 * SR))
        for i, n in enumerate([84, 88, 91, 96]):
            b = bell(NOTE(n), 0.9, 0.3); s = int(i * 0.055 * SR); out[s:s + len(b)] += b * 0.13
        return out, 0.2
    if k == "riser":
        d = e.get("len", 0.4); t = t_(d)
        x = bp(noise(d), 1500, 9000) * (t / d) ** 2 * 0.10 + tone(400, d, "pulse", 0.5, glide=1600) * (t / d) ** 2 * 0.035
        return x, 0.0
    if k == "slam":
        d = 0.45; t = t_(d); f = 70 * (40 / 70) ** (t / d)
        sub = np.cos(2 * np.pi * np.cumsum(f) / SR) * env_exp(len(t), 0.12) * 0.5
        click = lp(noise(0.012), 4000) * env_exp(int(0.012 * SR), 0.003) * 0.25
        sub[:len(click)] += click; return attack(sub), 0.0
    if k == "swish":
        d = 0.2; s = e.get("soft", 0); x = hp(noise(d), 2500) * np.sin(np.pi * t_(d) / d) ** 3
        return x * (0.035 if s else 0.05), rnd.uniform(-0.6, -0.2) if s else 0.3
    if k == "paste":
        x = bp(noise(0.04), 1500, 7000) * env_exp(int(0.04 * SR), 0.01); return attack(x) * 0.12, 0.25
    if k in ("key", "enter"):
        d = 0.035 if k == "key" else 0.06
        x = bp(noise(d), 2500 if k == "key" else 1200, 8000 if k == "key" else 5000) * env_exp(int(d * SR), 0.005 if k == "key" else 0.012)
        return attack(x) * (0.10 if k == "key" else 0.16), 0.25
    if k == "tick":
        d = 0.02; return attack(tone(1500, d, "pulse", 0.5) * env_exp(int(d * SR), 0.006)) * 0.06, 0.3
    if k == "select":
        a = tone(NOTE(88), 0.05, "pulse", 0.5) * env_exp(int(0.05 * SR), 0.03); b = tone(NOTE(93), 0.08, "pulse", 0.5) * env_exp(int(0.08 * SR), 0.04)
        return attack(np.concatenate([a, b])) * 0.08, 0.3
    if k == "react":                           # stepped notes from the C pentatonic: the score is C major, G-heavy
        m = e["mood"]
        def seq(notes, d, kind, gap=0.0, tau=0.06):
            return np.concatenate([np.concatenate([tone(NOTE(n), d, kind, 0.25) * env_exp(int(d * SR), tau), np.zeros(int(gap * SR))]) for n in notes])
        x = {"cool": lambda: seq([79, 72], 0.08, "pulse", 0.0, 0.07),
             "love": lambda: seq([91, 88], 0.11, "tri", 0.0, 0.10) * 1.4,
             "nerd": lambda: seq([93, 93], 0.05, "pulse", 0.03, 0.03),
             "searching": lambda: seq([84, 88, 91], 0.07, "tri", 0.0, 0.08) * 1.3,
             "confused": lambda: seq([88, 84, 86], 0.08, "tri", 0.0, 0.08) * 1.3,
             "surprised": lambda: seq([84, 96], 0.06, "pulse", 0.0, 0.05)}[m]()
        return attack(x) * 0.5, 0.35
    if k == "print":
        d = 0.018; return attack(bp(noise(d), 3000, 9000) * env_exp(int(d * SR), 0.004)) * 0.09, 0.3
    if k == "success":
        out = np.zeros(int(1.4 * SR)); notes = [84, 88, 91, 96] + ([100] if e.get("big") else [])
        for i, n in enumerate(notes):
            b = bell(NOTE(n + 12), 0.5, 0.15) * 0.05; b[: int(0.12 * SR)] += tone(NOTE(n), 0.12, "pulse", 0.25) * env_exp(int(0.12 * SR), 0.05) * 0.07
            s = int(i * 0.05 * SR); out[s:s + len(b)] += b
        if e.get("big"):
            sp, _ = make({"type": "sparkle"}); sp = lp(sp, 6500); out[int(0.2 * SR):int(0.2 * SR) + len(sp)] += sp[: len(out) - int(0.2 * SR)] * 0.6
        return out, 0.2 if not e.get("big") else 0.25
    if k == "card":
        f = NOTE(PENT[3 + e["n"] * 2]); d = 0.12
        thump = np.cos(2 * np.pi * np.cumsum(np.linspace(150, 70, int(d * SR))) / SR) * env_exp(int(d * SR), 0.04) * 0.25
        snap = np.zeros(int(d * SR)); sn = bp(noise(0.025), 2000, 7000) * env_exp(int(0.025 * SR), 0.005) * 0.35; snap[: len(sn)] = sn
        return attack(thump + snap + tone(f, d, "pulse", 0.5) * env_exp(int(d * SR), 0.03) * 0.06), -0.5 + e["n"] * 0.5
    if k == "shimmer":
        d = e.get("len", 3.6); out = np.zeros(int(d * SR))
        for n in (72, 79, 84, 88):
            b = bell(NOTE(n), d, 1.1); out += b[: len(out)] * 0.045
        for i in range(26):                     # pings that thin out
            at = (i / 26) ** 1.6 * (d - 0.6); b = bell(NOTE(PENT[rnd.integers(3, 11)] + 12), 0.5, 0.12) * 0.035 * (1 - at / d)
            s = int(at * SR); out[s:s + len(b)] += b[: len(out) - s]
        return out, 0.0
    if k == "snore":                           # the wake variant: breathe in, whistle out
        d1, d2 = 0.38, 0.42
        inhale = bp(noise(d1), 300, 1400) * np.sin(np.pi * t_(d1) / d1 / 2) ** 2 * 0.05
        whistle = tone(NOTE(84), d2, "sine", glide=NOTE(79)) * np.sin(np.pi * t_(d2) / d2) * 0.09
        return np.concatenate([inhale, whistle]), 0.45
    if k == "bonk":                            # a woodblock on the hat
        d = 0.16; t = t_(d); f = 1500 * (520 / 1500) ** np.minimum(1, t / 0.04)
        x = np.cos(2 * np.pi * np.cumsum(f) / SR) * env_exp(len(t), 0.035) + 0.4 * np.cos(2 * np.pi * 2.6 * np.cumsum(f) / SR) * env_exp(len(t), 0.012)
        x[: int(0.005 * SR)] += lp(noise(0.005), 6000) * 0.5
        return attack(x) * 0.35, 0.45
    if k == "wake":                            # boing: awake, and buried
        d = 0.36; t = t_(d); f = 220 * (520 / 220) ** (t / d) * (1 + 0.08 * np.sin(2 * np.pi * 22 * t))
        x = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * np.cumsum(f) / SR + np.pi / 2)) * env_exp(len(t), 0.16)
        return attack(x) * 0.22, 0.4
    if k == "flash":                           # the battle flash: a bright stab and a hiss
        d = 0.12; stab = sum(tone(NOTE(n), d, "pulse", 0.5) for n in (84, 88, 91)) / 3 * env_exp(int(d * SR), 0.05)
        hiss = hp(noise(d), 4000) * env_exp(int(d * SR), 0.03) * 0.5
        return attack(stab * 0.5 + hiss * 0.4), 0.0
    if k == "battlerun":                       # the rapid run under the striped wipe, up (in) or down (out)
        notes = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96, 98, 100]; notes = notes[::-1] if e.get("down") else notes
        step = 0.022 if not e.get("down") else 0.016; out = np.zeros(int((len(notes) * step + 0.12) * SR))
        for i, n in enumerate(notes):
            x = tone(NOTE(n), 0.06, "pulse", 0.25) * env_exp(int(0.06 * SR), 0.025); s0 = int(i * step * SR); out[s0:s0 + len(x)] += x
        return attack(out) * 0.30, 0.0
    if k == "ting":
        b_ = bell(NOTE(103), 0.6, 0.12); b_[: int(0.03 * SR)] += tone(NOTE(98), 0.03, "pulse", 0.25) * 0.4
        return b_ * 0.18, 0.2
    if k == "textblip":                        # the dialogue box's typing blip
        d = 0.028; return attack(tone(NOTE(81), d, "pulse", 0.5) * env_exp(int(d * SR), 0.012)) * 0.08, 0.0
    raise ValueError(f"unknown sound {k}")


# dB added to each kind after measuring it against the score: UI sounds sat 12-18 dB under it
GAIN = {"tick": 13, "select": 14, "enter": 14, "key": 7, "swish": 7, "print": 9, "success": 12, "riser": 6, "rise": 6, "card": 4,
        "react": 0, "paste": 4, "pop": -2, "levitate": -10, "snore": 5, "bonk": 3,
        "flash": -4, "battlerun": -4, "ting": -4}   # the battle sting peaks just under the drop at 8.0 (momentary LUFS, measured)
# per mood, measured: each reaction sits about 3 dB over the score
MOOD_TRIM = {"nerd": 1.6, "surprised": 0.6, "cool": 0.3, "searching": -2.3, "confused": -3.0, "love": -4.7}
DUCK = {"react", "select", "success", "card", "enter", "slam"}      # the score dips 3 dB under these


def reverb(x, secs=2.2, wet=0.18):
    n = int(secs * SR); ir = rnd.standard_normal((n, 2)) * np.exp(-np.arange(n) / (secs / 6.9 * SR))[:, None]
    ir = np.stack([lp(ir[:, 0], 7000), lp(ir[:, 1], 7000)], 1); ir /= np.sqrt((ir ** 2).sum(0))
    return np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], 1) * wet


def limiter(x, ceiling=db(-2.3), look=0.003, release=0.08):
    """Look-ahead limiter on the true peak: peaks are found on a 4x oversampled copy, and -2.3 dBFS leaves room for AAC's overshoot (+0.6 dB measured on cut 1)."""
    up = resample_poly(x, 4, 1, axis=0); pk = np.abs(up).reshape(-1, 4, 2).max(axis=(1, 2))[: len(x)]
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-9))
    la = int(look * SR); nb = -(-len(g) // la)
    blk = np.pad(g, (0, nb * la - len(g)), constant_values=1).reshape(nb, la).min(1)
    g = np.repeat(np.minimum(blk, np.append(blk[1:], 1)), la)[: len(x)]
    out = np.empty_like(g); a = np.exp(-1 / (release * SR)); cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else a * cur + (1 - a) * g[i]; out[i] = cur
    return x * out[:, None]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--music", default=os.path.join(HERE, "music/eleven-s22.flac"))
    ap.add_argument("--sfx", default=os.path.join(HERE, "build/sfx.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "build/mix.wav"))
    ap.add_argument("--stems", action="store_true")
    a = ap.parse_args()
    music, sr = sf.read(a.music, always_2d=True); assert sr == SR, sr
    # align: fit the 120 BPM grid's phase over every beat from the drop to the final chord (spectral flux, 5 ms hops),
    # then shift the score so each beat lands one frame after the picture's cut
    m = music.mean(1); hop, nfft = 240, 1024; win = np.hanning(nfft); pad = np.pad(m, (nfft // 2, nfft // 2))
    idx = np.arange(0, len(m) - 1, hop)
    F = np.log1p(10 * np.abs(np.fft.rfft(np.stack([pad[i:i + nfft] * win for i in idx]), axis=1)))
    flux = np.concatenate([[0], np.maximum(0, np.diff(F, axis=0)).sum(1)]); times = idx / SR
    beats = DROP + 0.5 * np.arange(45)
    offs = np.arange(-0.08, 0.12, 0.001); score = [np.interp(beats + o, times, flux).sum() for o in offs]
    phase = offs[int(np.argmax(score))]
    shift = phase - FRAME; s = int(round(shift * SR))
    music = music[s:] if s > 0 else np.concatenate([np.zeros((-s, 2)), music])
    print(f"score   beats sit {phase * 1000:+.0f} ms off the 0.5 s grid -> shifted {-shift * 1000:+.1f} ms, so they land a frame after each cut")
    n = int(TOTAL * SR); bed = np.zeros((n, 2)); bed[: min(n, len(music))] = music[:n]
    # a longer ring on the final chord (30.0): the take decays to -40 dB in 0.7 s; the end card holds 4 s
    tail = np.zeros_like(bed); i0 = int(29.95 * SR); tail[i0:i0 + int(1.2 * SR)] = bed[i0:i0 + int(1.2 * SR)]
    bed += reverb(tail, 2.6, 0.5)
    fx = np.zeros((n, 2)); events = json.load(open(a.sfx)); duck = np.ones(n)
    for e in events:
        i = int(round((e["t"] + FRAME) * SR))
        if e["type"] == "duck":                # a span where the score steps back (the battle flash)
            a0, a1 = i, min(n, i + int(e["len"] * SR)); ramp = int(0.03 * SR)
            duck[a0:a1] = np.minimum(duck[a0:a1], np.interp(np.arange(a0, a1), [a0, a0 + ramp, a1 - ramp, a1], [1, db(e["db"]), db(e["db"]), 1]))
            continue
        x, pan = make(e); x = x * db(GAIN.get(e["type"], 0) + MOOD_TRIM.get(e.get("mood"), 0) + e.get("g", 0))   # g: one event's own trim
        if e["type"] in DUCK and i < n:
            a0, a1 = max(0, i - int(0.02 * SR)), min(n, i + int(0.35 * SR))
            shape = np.interp(np.arange(a0, a1), [a0, i, i + int(0.12 * SR), a1], [1, db(-3), db(-3), 1])
            duck[a0:a1] = np.minimum(duck[a0:a1], shape)
        if i >= n: continue
        x = x[: n - i]; L, R = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        fx[i:i + len(x), 0] += x * L * 1.414; fx[i:i + len(x), 1] += x * R * 1.414
    fx += reverb(fx, 1.2, 0.12)
    bed *= duck[:, None]
    mix = bed * db(-1.5) + fx * db(1.5)
    # fades: in over 20 ms, out over the last 0.5 s
    mix[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
    fo = int(0.5 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
    # loudness here, not at the mux: -14 LUFS integrated, then the limiter holds the true peak near -1.5 dBTP
    meter = pyln.Meter(SR)
    for _ in range(3):
        L = meter.integrated_loudness(limiter(mix)); mix = mix * db(-14 - L)
    mix = limiter(mix)
    print(f"loud    {meter.integrated_loudness(mix):.1f} LUFS after the limiter")
    sf.write(a.out, mix.astype(np.float32), SR, subtype="FLOAT")
    if a.stems:
        sf.write(a.out.replace(".wav", "-score.wav"), (bed * db(-1.5)).astype(np.float32), SR, subtype="FLOAT")
        sf.write(a.out.replace(".wav", "-fx.wav"), (fx * db(1.5)).astype(np.float32), SR, subtype="FLOAT")
    print(f"mix     {len(events)} sound events -> {os.path.relpath(a.out, HERE)} ({TOTAL:.1f} s)")


if __name__ == "__main__":
    main()
