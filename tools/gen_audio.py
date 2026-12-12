"""Procedural lofi soundtrack + SFX for Glow Mall (numpy/scipy), encoded to OGG with ffmpeg."""
import numpy as np, os, subprocess, tempfile
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'audio')
rng = np.random.default_rng(7)

def midi(n): return 440.0 * 2 ** ((n - 69) / 12)
def env(n, a=0.005, d=0.3, s=0.6, r=0.2, total=None):
    total = total or n
    t = np.arange(total) / SR
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    rel_start = n / SR
    e = np.where(t > rel_start, e * np.exp(-(t - rel_start) / max(r, 1e-4)), e)
    return e
def lp(x, f, order=2): return sosfilt(butter(order, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, order=2): return sosfilt(butter(order, f, 'high', fs=SR, output='sos'), x)
def bp(x, f1, f2): return sosfilt(butter(2, [f1, f2], 'band', fs=SR, output='sos'), x)

def reverb(x, secs=2.2, mix=0.25, bright=4000):
    n = int(secs * SR); t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / secs)
    ir = lp(ir, bright); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(x, ir)[:len(x)] * 0.6
    return x * (1 - mix) + wet * mix

def place(buf, sig, start):
    s = int(start); e = min(len(buf), s + len(sig))
    if s < len(buf): buf[s:e] += sig[:e - s]

# ---------------- instruments
def ep(freq, dur, vel=0.5):
    n = int(dur * SR); tail = int(1.2 * SR); t = np.arange(n + tail) / SR
    mod = np.sin(2 * np.pi * freq * 2 * t) * 0.9 * np.exp(-t * 3)
    s = np.sin(2 * np.pi * freq * t + mod) + 0.25 * np.sin(2 * np.pi * freq * 3 * t) * np.exp(-t * 6)
    s *= env(n, 0.004, 0.9, 0.35, 0.5, n + tail) * (1 + 0.08 * np.sin(2 * np.pi * 4.5 * t))
    return s * vel

def bell(freq, dur=1.2, vel=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t + 1.6 * np.sin(2 * np.pi * freq * 3.5 * t) * np.exp(-t * 5))
    return s * np.exp(-t * 3.2) * vel

def pluck(freq, dur=0.35, vel=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    s = (2 * ((freq * t) % 1) - 1)
    s = lp(s, 1800 + 2500 * np.exp(-0)) * np.exp(-t * 9)
    return s * vel

def pad(freqs, dur, vel=0.12):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            s += 2 * ((f * (1 + det / 100) * t + rng.random()) % 1) - 1
    s = lp(s, 1100); e = np.minimum(1, t / 0.8) * np.minimum(1, (dur - t) / 0.8)
    return s * e * vel / len(freqs)

def bass(freq, dur, vel=0.45):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)
    return s * env(n, 0.01, 0.4, 0.5, 0.08) * vel

def kick(vel=0.8):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9) * vel

def snare(vel=0.35):
    n = int(0.25 * SR); t = np.arange(n) / SR
    s = bp(rng.standard_normal(n), 900, 5000) * np.exp(-t * 16) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    return s * vel

def hat(vel=0.12, open_=False):
    n = int((0.25 if open_ else 0.06) * SR); t = np.arange(n) / SR
    return hp(rng.standard_normal(n), 7000) * np.exp(-t * (12 if open_ else 60)) * vel

def clap(vel=0.3):
    n = int(0.2 * SR); t = np.arange(n) / SR; s = bp(rng.standard_normal(n), 1000, 4000)
    e = np.exp(-t * 30) + 0.6 * np.exp(-np.maximum(0, t - 0.012) * 30) * (t > 0.012) + 0.4 * np.exp(-np.maximum(0, t - 0.024) * 25) * (t > 0.024)
    return s * e * vel

def crackle(n, amt=0.02):
    s = lp(rng.standard_normal(n), 3000) * 0.004
    pops = (rng.random(n) < 0.00035) * rng.standard_normal(n) * amt
    return s + lp(pops, 6000)

# ---------------- songs
def song(bpm, prog, bars, style, seed):
    r = np.random.default_rng(seed)
    beat = 60 / bpm; bar = 4 * beat; total = int(bars * bar * SR)
    music = np.zeros(total + SR * 3); drums = np.zeros_like(music)
    scale = [0, 2, 4, 7, 9, 12, 14, 16]
    for b in range(bars):
        root, chord = prog[b % len(prog)]
        t0 = b * bar * SR
        if style == 'night':
            music[int(t0):int(t0) + int(bar * SR)] += pad([midi(root + 12 + c) for c in chord], bar, 0.16)
            for k, c in enumerate(chord): place(music, ep(midi(root + 12 + c), bar * 0.9, 0.12), t0 + k * 0.06 * SR)
        else:
            hits = [0, 1.5, 2.5] if style == 'day' else [0, 0.75, 1.5, 2, 2.75, 3.5]
            for h in hits:
                dur = beat * (1.2 if style == 'day' else 0.4)
                for k, c in enumerate(chord):
                    place(music, (ep if style == 'day' else pluck)(midi(root + 12 + c), dur, 0.13 if style == 'day' else 0.1), t0 + (h * beat + k * 0.012) * SR)
        bl = [(0, 1.5), (2.5, 1.5)] if style != 'studio' else [(i * 0.5, 0.45) for i in range(8)]
        for (h, d) in bl:
            place(music, bass(midi(root - 12 + (12 if style == 'studio' and int(h * 2) % 2 else 0)), d * beat, 0.32 if style != 'night' else 0.22), t0 + h * beat * SR)
        # melody
        if style != 'night' or b % 2 == 0:
            n_notes = {'day': 4, 'night': 3, 'studio': 6}[style]
            pos = sorted(r.choice(np.arange(0, 4, 0.5), n_notes, replace=False))
            for p in pos:
                note = root + 24 + scale[r.integers(0, len(scale))] - (12 if root > 60 else 0)
                place(music, bell(midi(note), 1.1, 0.07 if style != 'studio' else 0.06), t0 + p * beat * SR)
        # drums
        if style == 'day':
            swing = 0.08
            for k in range(8):
                tt = t0 + (k * 0.5 + (swing if k % 2 else 0)) * beat * SR
                place(drums, hat(0.07 + 0.03 * (k % 2 == 0)), tt)
            place(drums, kick(0.55), t0); place(drums, kick(0.4), t0 + 2.5 * beat * SR)
            place(drums, snare(0.2), t0 + beat * SR); place(drums, snare(0.2), t0 + 3 * beat * SR)
        elif style == 'studio':
            for k in range(4): place(drums, kick(0.6), t0 + k * beat * SR)
            for k in (1, 3): place(drums, clap(0.25), t0 + k * beat * SR)
            for k in range(8): place(drums, hat(0.08, open_=(k % 2 == 1)), t0 + (k * 0.5) * beat * SR)
        else:
            for k in range(4): place(drums, hat(0.035), t0 + (k + 0.5) * beat * SR)
    music = reverb(lp(music, 5200 if style != 'night' else 3000), 2.8, 0.32)
    mix_ = music + (lp(drums, 9000) if style != 'day' else lp(drums, 6500)) + crackle(len(music), 0.03 if style != 'studio' else 0.0)
    # fold tail into start for seamless loop
    tail = mix_[total:]; mix_ = mix_[:total]; mix_[:len(tail)] += tail
    st = np.stack([mix_, np.roll(mix_, int(0.011 * SR))], 1)
    return st / (np.abs(st).max() + 1e-9) * 0.8

def ambience_crowd(secs=24):
    n = secs * SR; s = np.zeros(n)
    for k in range(14):
        v = bp(rng.standard_normal(n), 250 + rng.random() * 300, 900 + rng.random() * 1400)
        am = lp((rng.random(n) < 0.0008).astype(float), 3) * 900
        s += v * np.clip(am, 0, 1) * (0.5 + rng.random())
    s += lp(rng.standard_normal(n), 400) * 0.3
    for _ in range(10):
        f = 1200 + rng.random() * 800; place(s, bell(f, 0.8, 0.08), rng.random() * (n - SR))
    s = reverb(s, 1.8, 0.5)
    fade = int(SR * 1.5); s[:fade] *= np.linspace(0, 1, fade) ** 0.5; s[-fade:] *= np.linspace(1, 0, fade) ** 0.5
    s[:fade] += s[-fade:][::-1] * 0
    return np.stack([s, np.roll(s, 300)], 1) / (np.abs(s).max() + 1e-9) * 0.5

def ambience_rain(secs=20):
    n = secs * SR
    s = lp(rng.standard_normal(n), 2500) * 0.6 + hp(rng.standard_normal(n), 3000) * 0.15
    drops = (rng.random(n) < 0.002) * rng.standard_normal(n)
    s += bp(drops, 1500, 6000) * 3
    s *= 1 + 0.2 * np.sin(np.linspace(0, 6 * np.pi, n))
    return np.stack([s, np.roll(s, 500)], 1) / (np.abs(s).max() + 1e-9) * 0.5

# ---------------- sfx
def sfx():
    S = {}
    t = lambda d: np.arange(int(d * SR)) / SR
    x = t(0.06); S['click'] = np.sin(2 * np.pi * 1300 * x) * np.exp(-x * 70) * 0.5
    x = t(0.09); S['pop'] = np.sin(2 * np.pi * (500 + 900 * x / 0.09) * x) * np.exp(-x * 40) * 0.5
    c = np.zeros(int(0.7 * SR)); place(c, bell(midi(88), 0.6, 0.45), 0); place(c, bell(midi(93), 0.6, 0.45), 0.08 * SR); S['coin'] = c
    c = np.zeros(int(1.0 * SR)); place(c, bell(midi(84), 0.9, 0.35), 0); place(c, bell(midi(91), 0.9, 0.35), 0.1 * SR); place(c, hp(rng.standard_normal(int(0.2 * SR)), 4000) * np.exp(-t(0.2) * 20) * 0.3, 0.15 * SR); S['register'] = c
    c = np.zeros(int(1.2 * SR))
    for k, n in enumerate((84, 88, 91, 96, 100)): place(c, bell(midi(n), 0.7, 0.22), k * 0.06 * SR)
    S['sparkle'] = c
    c = np.zeros(int(1.6 * SR))
    for k, n in enumerate((72, 76, 79, 84, 88, 91)): place(c, ep(midi(n), 0.25, 0.3), k * 0.09 * SR)
    S['levelup'] = reverb(c, 1.2, 0.3)
    c = np.zeros(int(0.8 * SR))
    for k in range(3): place(c, lp(rng.standard_normal(int(0.08 * SR)), 1500) * np.exp(-t(0.08) * 50) * 0.8 + np.sin(2 * np.pi * 180 * t(0.08)) * np.exp(-t(0.08) * 40) * 0.6, k * 0.2 * SR)
    S['build'] = c
    x = t(0.3); S['error'] = (np.sin(2 * np.pi * 220 * x) + 0.5 * np.sin(2 * np.pi * 233 * x)) * np.exp(-x * 9) * 0.35
    c = np.zeros(int(1.4 * SR)); place(c, bell(midi(81), 1.0, 0.35), 0); place(c, bell(midi(77), 1.2, 0.35), 0.35 * SR); S['door'] = c
    x = t(0.25); S['camera'] = hp(rng.standard_normal(len(x)), 2000) * (np.exp(-x * 40) + 0.6 * np.exp(-np.maximum(0, x - 0.08) * 50) * (x > 0.08)) * 0.5
    c = np.zeros(int(0.8 * SR)); place(c, bell(midi(86), 0.5, 0.28), 0); place(c, bell(midi(91), 0.6, 0.28), 0.12 * SR); S['notify'] = c
    c = np.zeros(int(0.6 * SR)); place(c, ep(midi(76), 0.15, 0.35), 0); place(c, ep(midi(83), 0.3, 0.35), 0.1 * SR); S['meow'] = c
    return S

def write_ogg(name, data, q=3, mono=False):
    os.makedirs(OUT, exist_ok=True)
    if data.ndim == 1: data = np.stack([data, data], 1)
    if mono: data = data.mean(1)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        wavfile.write(f.name, SR, (np.clip(data, -1, 1) * 32767).astype(np.int16))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f.name, '-c:a', 'libvorbis', '-q:a', str(q), os.path.join(OUT, name + '.ogg')], check=True)
        os.unlink(f.name)

if __name__ == '__main__':
    day_prog = [(65, [0, 4, 7, 11]), (64, [0, 3, 7, 10]), (62, [0, 3, 7, 10]), (67, [0, 4, 7, 10]),
                (65, [0, 4, 7, 11]), (69, [0, 3, 7, 10]), (62, [0, 3, 7, 10, 14]), (67, [0, 5, 7, 10])]
    night_prog = [(57, [0, 3, 7, 10, 14]), (53, [0, 4, 7, 11, 14]), (55, [0, 4, 7, 10, 14]), (52, [0, 3, 7, 10])]
    studio_prog = [(60, [0, 4, 7, 11]), (57, [0, 3, 7, 10]), (65, [0, 4, 7, 11]), (67, [0, 4, 7, 10])]
    write_ogg('music_day', song(84, day_prog, 16, 'day', 1), q=3)
    write_ogg('music_night', song(68, night_prog, 12, 'night', 2), q=3)
    write_ogg('music_studio', song(112, studio_prog, 16, 'studio', 3), q=3)
    write_ogg('amb_crowd', ambience_crowd(), q=1, mono=True)
    write_ogg('amb_rain', ambience_rain(), q=1, mono=True)
    for k, v in sfx().items(): write_ogg('sfx_' + k, v / (np.abs(v).max() + 1e-9) * 0.8, q=3, mono=True)
    print(sorted(os.listdir(OUT)))
