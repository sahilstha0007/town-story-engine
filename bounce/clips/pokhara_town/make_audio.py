"""Dusk Phewa lake ambience for pokhara_town: 86.0 s stereo 48 kHz, ~-14 LUFS.

Layers (all numpy, fixed seed 42, deterministic): gentle lake swells and small
laps, light breeze, sparse birds from assets/sfx, occasional soft temple bell
and distant chimes, faint bazaar murmur (grows as the walk enters the bazaar),
and a distant boat oar now and then. Writes audio/final_audio.wav.
Run standalone from any cwd: python3 bounce/clips/pokhara_town/make_audio.py
"""
import json
import os
import re
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SFX = os.path.join(ENGINE, "assets", "sfx")
SR = 48000
DUR = 86.0
TARGET_LUFS = -14.0
FADE_IN = 0.5
FADE_OUT = 1.5
OUT = os.path.join(HERE, "audio", "final_audio.wav")


def _smooth(x, n):
    """Box-filter x with a window of n samples in O(len(x))."""
    n = max(1, int(n))
    if n == 1:
        return x
    pad = n // 2
    xp = np.concatenate([np.full(pad, x[0]), x, np.full(n - pad - 1, x[-1])])
    c = np.concatenate([[0.0], np.cumsum(xp)])
    return (c[n:n + len(x)] - c[:len(x)]) / n


def _load_wav(path):
    w = wave.open(path)
    sr, ch = w.getframerate(), w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    w.close()
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    if sr != SR:
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


def _bell(f0, dur, gain, decay=1.5):
    tt = np.arange(int(dur * SR)) / SR
    parts = [(1.0, 1.0, 1.5), (2.02, 0.5, 2.2), (2.76, 0.34, 3.0), (4.10, 0.20, 4.2), (5.43, 0.12, 5.5)]
    x = sum(a * np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * d * decay) for r, a, d in parts)
    x *= (1 - np.exp(-tt * 500))
    return x / (np.abs(x).max() + 1e-9) * gain


def _splash(n, rs, decay=7.0):
    x = rs.randn(n)
    x = _smooth(x, 35) - _smooth(x, 420)
    x /= (np.abs(x).max() + 1e-9)
    tt = np.arange(n) / SR
    return x * np.exp(-tt * decay) * (1 - np.exp(-tt * 50))


def build(out=OUT):
    N = int(DUR * SR)
    rs = np.random.RandomState(42)
    t = np.arange(N) / SR
    buf = np.zeros((2, N), dtype=np.float32)

    def place(x, t0, gain=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= N or i < 0:
            return
        m = min(len(x), N - i)
        l = np.sqrt(0.5 * (1 - pan))
        r = np.sqrt(0.5 * (1 + pan))
        buf[0, i:i + m] += x[:m] * gain * l
        buf[1, i:i + m] += x[:m] * gain * r

    # ---------------- lake water: slow swells + many small laps
    for ch in range(2):
        brown = np.cumsum(rs.randn(N)).astype(np.float32)
        brown -= _smooth(brown, int(0.12 * SR))
        brown = _smooth(brown, 60)
        brown /= (np.abs(brown).max() + 1e-9)
        swell = 0.55 + 0.45 * np.sin(2 * np.pi * (0.11 * t + 0.17 * ch) + rs.uniform(0, 6.28))
        buf[ch] += brown * swell * 0.13
    for _ in range(170):
        tc = rs.uniform(0.0, DUR - 0.7)
        d = rs.uniform(0.25, 0.6)
        x = _splash(int(d * SR), rs, 5.5)
        place(x * 0.085, tc, 1.0, rs.uniform(-0.8, 0.8))

    # ---------------- light breeze, slow gusts
    for ch in range(2):
        w = rs.randn(N)
        w = _smooth(w, 220) - _smooth(w, 900)
        w /= (np.abs(w).max() + 1e-9)
        gust = 0.45 + 0.35 * np.sin(2 * np.pi * 0.07 * t + ch * 1.7) + 0.20 * np.sin(2 * np.pi * 0.19 * t + 0.6 * ch)
        buf[ch] += w * gust * 0.05

    # ---------------- sparse birds (real sfx clips when present)
    birds = []
    for k in range(4):
        p = os.path.join(SFX, "bird_%d.wav" % k)
        if os.path.exists(p):
            birds.append(_load_wav(p))
    if birds:
        tb = 2.4
        while tb < DUR - 4.0:
            b = birds[int(rs.randint(0, len(birds)))].copy()
            place(b, tb, rs.uniform(0.045, 0.095), rs.uniform(-0.75, 0.75))
            tb += rs.uniform(5.5, 13.0)

    # ---------------- soft temple bell (twice) + distant chimes
    for tb, gain, pan in [(7.8, 0.20, -0.35), (52.0, 0.16, 0.30)]:
        place(_bell(523.25, 4.2, gain), tb, 1.0, pan)
    chime_notes = [784.0, 880.0, 1046.5, 1174.7, 1318.5, 1568.0]
    tc = 15.0
    while tc < DUR - 5.0:
        for j in range(int(rs.randint(2, 5))):
            f = chime_notes[int(rs.randint(0, len(chime_notes)))]
            place(_bell(f, rs.uniform(1.1, 1.8), rs.uniform(0.014, 0.032), decay=3.2),
                  tc + j * rs.uniform(0.35, 0.7), 1.0, rs.uniform(-0.7, 0.7))
        tc += rs.uniform(9.0, 17.0)

    # ---------------- faint bazaar murmur: grows as the walk turns into the bazaar (~50 s)
    bazaar_env = np.clip((t - 40.0) / 16.0, 0.0, 1.0)
    for ch in range(2):
        m = _smooth(rs.randn(N), 70) - _smooth(rs.randn(N), 520)
        m /= (np.abs(m).max() + 1e-9)
        flutter = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t + rs.uniform(0, 6.28))
        buf[ch] += m * flutter * (0.012 + 0.032 * bazaar_env)

    # ---------------- distant boat oar splashes
    to = 9.0
    while to < DUR - 3.0:
        place(_splash(int(0.55 * SR), rs, 6.5) * 0.075, to, 1.0, rs.uniform(-0.5, 0.5))
        to += rs.uniform(6.5, 12.0)

    # ---------------- master: peak normalise, then ffmpeg loudnorm + fades
    buf /= (np.abs(buf).max() + 1e-9)
    buf = (np.tanh(buf * 1.3) / np.tanh(1.3) * 0.9).astype(np.float32)

    odir = os.path.dirname(out)
    os.makedirs(odir, exist_ok=True)
    raw = os.path.join(odir, "amb_raw.wav")
    pcm = (np.clip(buf.T, -1, 1) * 32767).astype(np.int16)
    w = wave.open(raw, "w")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
    w.close()

    fade_out_st = DUR - FADE_OUT
    chain = (f"highpass=f=30,loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11,"
             f"afade=t=in:st=0:d={FADE_IN},afade=t=out:st={fade_out_st}:d={FADE_OUT}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain,
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", out], check=True)
    os.remove(raw)

    # verify loudness; one corrective linear gain if single-pass loudnorm is off by > 0.5 LU
    lufs = measure_loudness(out)
    if abs(lufs - TARGET_LUFS) > 0.5:
        diff = TARGET_LUFS - lufs
        tmp = out + ".tmp.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af",
                        f"volume={diff:.2f}dB,alimiter=limit=0.84:level=disabled",
                        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", tmp], check=True)
        os.replace(tmp, out)
        lufs = measure_loudness(out)
    print(f"audio -> {out} ({DUR:.1f}s {SR}Hz stereo, {lufs:.1f} LUFS)")
    return out


def measure_loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        raise RuntimeError("could not parse loudness from ffmpeg:\n" + r.stderr[-600:])
    return float(json.loads(m.group(0))["input_i"])


if __name__ == "__main__":
    build()
