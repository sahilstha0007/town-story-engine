"""Ambience score for pokhara_ambience: 12 s stereo 48 kHz, no voice, no music.

Layers (all numpy): lake water lapping, a few birds from assets/sfx, a temple
bell, oar splashes under the gliding boats, soft wind + street hum.
No engine pass-bys: RIDERS is empty (the only Harley is parked in the town).
Writes audio/final_audio.wav (loudness-normalised to -16 LUFS).
"""
import os
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SFX = os.path.join(ENGINE, "assets", "sfx")
SR = 48000
DUR = 12.0
N = int(DUR * SR)
rs = np.random.RandomState(42)
t = np.arange(N) / SR


def smooth(x, n):
    return np.convolve(x, np.ones(n) / n, "same")


def load_wav(path):
    w = wave.open(path)
    sr = w.getframerate()
    ch = w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    w.close()
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


def place(buf, x, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N:
        return
    m = min(len(x), N - i)
    l = np.sqrt(0.5 * (1 - pan))
    r = np.sqrt(0.5 * (1 + pan))
    buf[0, i:i + m] += x[:m] * gain * l
    buf[1, i:i + m] += x[:m] * gain * r


out = np.zeros((2, N))

# ---------------- lake water: slow swells + small laps
for ch in range(2):
    brown = np.cumsum(rs.randn(N))
    brown -= smooth(brown, int(0.12 * SR))
    brown = smooth(brown, 60)
    brown /= (np.abs(brown).max() + 1e-9)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * (0.16 * t + 0.13 * ch) + rs.uniform(0, 6.28))
    out[ch] += brown * swell * 0.16
for k in range(28):
    tc = rs.uniform(0.0, DUR - 0.6)
    d = rs.uniform(0.25, 0.55)
    n = int(d * SR)
    x = rs.randn(n) * np.hanning(n)
    x = smooth(x, 40) - smooth(x, 600)
    x /= (np.abs(x).max() + 1e-9)
    tt = np.arange(n) / SR
    x *= np.exp(-tt * 5.5) * (1 - np.exp(-tt * 70))
    place(out, x * 0.16, tc, 1.0, rs.uniform(-0.7, 0.7))

# ---------------- soft wind
for ch in range(2):
    w = rs.randn(N)
    w = smooth(w, 220) - smooth(w, 900)
    w /= (np.abs(w).max() + 1e-9)
    out[ch] += w * (0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * t + ch * 1.7)) * 0.05

# ---------------- birds
birds = []
for k in range(4):
    p = os.path.join(SFX, "bird_%d.wav" % k)
    if os.path.exists(p):
        birds.append(load_wav(p))
for k, (tc, gain, pan) in enumerate([(0.7, 0.10, -0.5), (2.6, 0.08, 0.4), (5.2, 0.10, -0.3),
                                     (7.6, 0.09, 0.55), (9.9, 0.11, -0.45), (11.0, 0.06, 0.3)]):
    if birds:
        b = birds[k % len(birds)].copy()
        place(out, b, tc, gain, pan)


# ---------------- temple bell
def bell(f0=523.25, dur=3.4, gain=0.34):
    tt = np.arange(int(dur * SR)) / SR
    parts = [(1.0, 1.0, 1.5), (2.02, 0.5, 2.2), (2.76, 0.34, 3.0), (4.10, 0.20, 4.2), (5.43, 0.12, 5.5)]
    x = sum(a * np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * d) for r, a, d in parts)
    x *= (1 - np.exp(-tt * 500))
    return x / (np.abs(x).max() + 1e-9) * gain


place(out, bell(523.25, 3.4, 0.30), 3.15, 1.0, -0.3)
place(out, bell(523.25, 3.0, 0.12), 4.35, 1.0, -0.3)

# ---------------- oar splashes under the gliding boats
for tc, gain, pan in [(5.35, 0.11, -0.35), (6.45, 0.10, -0.2), (7.85, 0.10, 0.1), (9.2, 0.09, 0.3),
                      (10.5, 0.08, 0.45)]:
    d = 0.5
    n = int(d * SR)
    x = rs.randn(n)
    x = smooth(x, 35) - smooth(x, 420)
    x /= (np.abs(x).max() + 1e-9)
    tt = np.arange(n) / SR
    x *= np.exp(-tt * 7) * (1 - np.exp(-tt * 50))
    place(out, x * gain, tc, 1.0, pan)


# ---------------- street hum (distant traffic)
for ch in range(2):
    h = smooth(rs.randn(N), 240)
    h /= (np.abs(h).max() + 1e-9)
    out[ch] += h * 0.08

# ---------------- master: fades, gentle soft-clip, normalise
out[0] *= np.clip(t / 0.45, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1)
out[1] *= np.clip(t / 0.45, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1)
out /= (np.abs(out).max() + 1e-9)
out = np.tanh(out * 1.4) / np.tanh(1.4) * 0.8

odir = os.path.join(HERE, "audio")
os.makedirs(odir, exist_ok=True)
raw = os.path.join(odir, "amb_raw.wav")
final = os.path.join(odir, "final_audio.wav")
pcm = (np.clip(out.T, -1, 1) * 32767).astype(np.int16)
w = wave.open(raw, "w")
w.setnchannels(2)
w.setsampwidth(2)
w.setframerate(SR)
w.writeframes(pcm.tobytes())
w.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                "highpass=f=30,loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2", final], check=True)
os.remove(raw)
print("audio ->", final)
