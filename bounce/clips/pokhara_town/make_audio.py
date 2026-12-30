"""Dusk Phewa lake / Pokhara town ambience: 86.0 s stereo 48 kHz, ~-14 LUFS.

Layers (numpy synth + real assets/sfx beds, fixed seed 42, deterministic):
lake swells/laps, light breeze, real street/park/bazaar beds when present
(amb_street, amb_park, amb_basantapur), sparse birds (bird_0..3), soft temple
bell + chimes, bus_pass pass-bys, subtle footsteps, bazaar swell peaking
~46-66 s, plus low-level location cues fitted to story.py beats (ghat
aarati bell + laps, jetty oar dips + boat creaks, bazaar singing-bowl
resonance, hill dusk crickets + distant frog + wind-chime shimmer).
The town has one parked Harley with Sahil seated on it, so there
are no moving-engine cues (HARLEY_PASSES is empty).
Writes audio/final_audio.wav. Run from any cwd:
    python3 bounce/clips/pokhara_town/make_audio.py
"""
import json
import os
import re
import subprocess
import sys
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

# No engine pass-by cues: the only Harley in the town is parked (Sahil seated on it).
HARLEY_PASSES = []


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


def _load_sfx(name):
    """Load assets/sfx/<name>, or None when the file is absent/unreadable."""
    p = os.path.join(SFX, name)
    if not os.path.exists(p):
        return None
    try:
        return _load_wav(p)
    except Exception:
        return None


def _bed(n, x, xf=0.6):
    """Tile mono loop x to n samples with equal-power crossfades (deterministic)."""
    x = np.asarray(x, dtype=np.float32)
    if len(x) == 0:
        return np.zeros(n, dtype=np.float32)
    if len(x) >= n:
        return x[:n].copy()
    xf_n = min(int(xf * SR), len(x) // 4)
    out = np.zeros(n + len(x), dtype=np.float32)
    pos = 0
    idx = 0
    while pos < n:
        seg = x.copy()
        if idx > 0 and xf_n:
            ramp = np.linspace(0.0, 1.0, xf_n, dtype=np.float32)
            seg[:xf_n] *= np.sqrt(ramp)
            out[pos:pos + xf_n] *= np.sqrt(1.0 - ramp)
        out[pos:pos + len(seg)] += seg
        pos += len(x) - xf_n
        idx += 1
    return out[:n]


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


def _creak(dur=0.45, f0=170.0, f1=235.0, seed=0):
    """Gentle wooden boat creak: grainy pitch-rising low harmonics, normalised."""
    n = max(int(dur * SR), 1)
    tt = np.arange(n) / SR
    u = tt / dur
    rs = np.random.RandomState(700 + int(seed))
    f = f0 + (f1 - f0) * u + 18.0 * np.sin(2 * np.pi * 11.0 * tt)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)
    grain = 0.55 + 0.45 * np.sin(2 * np.pi * 27.0 * tt + rs.uniform(0, 6.28))
    x = _smooth(x * grain * np.sin(np.pi * u) ** 1.5, 12)
    return x / (np.abs(x).max() + 1e-9)


def _croak(f0=145.0, dur=0.30, pulses=3, seed=0):
    """Distant frog croak: a few soft low pulses with a little grit."""
    n = max(int(dur * SR), 1)
    rs = np.random.RandomState(900 + int(seed))
    x = np.zeros(n)
    for p in range(pulses):
        i = int(p * dur / pulses * SR)
        m = min(int(0.075 * SR), n - i)
        if m <= 0:
            continue
        tp = np.arange(m) / SR
        f = f0 * (1.0 - 0.25 * tp / 0.075)
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.35 * np.sin(4 * np.pi * np.cumsum(f) / SR)
        grit = _smooth(rs.randn(m), 4) * 0.5
        x[i:i + m] += (tone + grit) * np.sin(np.pi * np.arange(m) / m) ** 0.7
    x = _smooth(x, 30)
    return x / (np.abs(x).max() + 1e-9)


def _smoothstep(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def harley_pass(dur=3.4, f0=19.0, gain=0.42, pan_from=-0.65, pan_to=0.65,
                distant=False, peak=0.45, doppler=0.14, seed=0):
    """Harley-Davidson 45-degree V-twin pass-by, stereo float32 (2, n) at SR.

    Crank phase advances at f0 (avg firing Hz, 16-22 Hz lope) with a Doppler
    sweep. Firings sit at 0 and 315 deg of each 720 deg cycle (0.875 and 1.125
    crank revs apart -> uneven 'potato-potato' rhythm). Each firing is a short
    exhaust burst (sub thump + harmonic grit), panned equal-power from pan_from
    to pan_to. Deterministic, fades cleanly to zero at both ends.
    """
    n = max(int(dur * SR), 1)
    tt = np.arange(n, dtype=np.float64) / SR
    u = tt / dur
    rs = np.random.RandomState(1000 + int(seed))
    pk = float(np.clip(peak, 0.15, 0.85))

    # Doppler: higher firing rate approaching, lower after the pass.
    fdop = f0 * (1.0 + doppler * np.tanh((pk - u) * 4.5))
    rev = np.cumsum(fdop) / SR  # crank revolutions; 2 revs = one 720 deg cycle
    total_revs = rev[-1] + 0.2
    burst_n = max(int(0.11 * SR), 1)
    tb = np.arange(burst_n, dtype=np.float64) / SR
    atk = 1.0 - np.exp(-tb / 0.0016)
    body_env = atk * np.exp(-tb / 0.026)
    grit_env = atk * np.exp(-tb / 0.013)
    buf = np.zeros(n, dtype=np.float64)

    cyc = 0
    while cyc * 2.0 < total_revs:
        for off, cyl in ((0.0, 0), (0.875, 1)):
            r = cyc * 2.0 + off
            i = int(np.searchsorted(rev, r))
            if i >= n:
                continue
            fscale = float(fdop[i]) / f0
            # Exhaust body: low resonance, slightly different per cylinder.
            fb = 3.4 * f0 * fscale * (1.0 if cyl == 0 else 1.03)
            thump = np.zeros(burst_n, dtype=np.float64)
            for k in range(1, 11):
                thump += np.sin(2 * np.pi * k * fb * tb + rs.uniform(0, 2 * np.pi)) / (k ** 0.65)
            thump += 0.55 * np.sin(2 * np.pi * 0.5 * fb * tb)
            thump *= body_env
            # Exhaust pipe grit: band-limited noise burst.
            grit = _smooth(rs.randn(burst_n), 8) - _smooth(rs.randn(burst_n), 80)
            grit /= (np.abs(grit).max() + 1e-9)
            burst = thump / (np.abs(thump).max() + 1e-9) + 0.42 * grit * grit_env
            burst *= atk
            burst *= 1.0 if cyl == 0 else 0.93  # front/rear cylinder mismatch
            m = min(burst_n, n - i)
            buf[i:i + m] += burst[:m]
        cyc += 1

    buf = np.tanh(buf * 1.35) / np.tanh(1.35)  # exhaust growl / soft clip
    if distant:
        buf = _smooth(_smooth(buf, 22), 9)  # air absorption / muffle
    # Pass-by amplitude envelope: fade in, peak at pk, exponential fall, clean tail.
    env = np.where(u < pk,
                   np.sin(0.5 * np.pi * np.clip(u / pk, 0.0, 1.0)) ** 1.4,
                   np.exp(-(u - pk) * 2.8))
    tail_n = min(int(0.12 * SR), n)
    env[-tail_n:] *= np.linspace(1.0, 0.0, tail_n) ** 2
    head_n = min(int(0.008 * SR), n)
    env[:head_n] *= np.linspace(0.0, 1.0, head_n)
    x = buf * env
    x /= (np.abs(x).max() + 1e-9)

    pan = pan_from + (pan_to - pan_from) * u
    l = np.sqrt(0.5 * (1.0 - pan))
    r = np.sqrt(0.5 * (1.0 + pan))
    out = np.zeros((2, n), dtype=np.float32)
    out[0] = (x * l * gain).astype(np.float32)
    out[1] = (x * r * gain).astype(np.float32)
    return out


# Legacy name used by older Pokhara clips.
bullet_pass = harley_pass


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
        swell = (0.50 + 0.30 * np.sin(2 * np.pi * (0.11 * t + 0.17 * ch) + rs.uniform(0, 6.28))
                 + 0.20 * np.sin(2 * np.pi * (0.043 * t + 0.31 * ch) + rs.uniform(0, 6.28)))
        buf[ch] += brown * swell * 0.14
        # broad open-lake ripple: wide decorrelated mid-band texture for the big Tal
        rip = _smooth(rs.randn(N), 24) - _smooth(rs.randn(N), 160)
        rip /= (np.abs(rip).max() + 1e-9)
        ripple = 0.5 + 0.5 * np.sin(2 * np.pi * 0.19 * t + rs.uniform(0, 6.28))
        buf[ch] += rip * ripple * 0.022
    for _ in range(150):
        tc = rs.uniform(0.0, DUR - 0.7)
        d = rs.uniform(0.25, 0.6)
        x = _splash(int(d * SR), rs, 5.5)
        place(x * 0.075, tc, 1.0, rs.uniform(-0.8, 0.8))

    # ---------------- light breeze, slow gusts
    for ch in range(2):
        w = rs.randn(N)
        w = _smooth(w, 220) - _smooth(w, 900)
        w /= (np.abs(w).max() + 1e-9)
        gust = 0.45 + 0.35 * np.sin(2 * np.pi * 0.07 * t + ch * 1.7) + 0.20 * np.sin(2 * np.pi * 0.19 * t + 0.6 * ch)
        buf[ch] += w * gust * 0.05

    # ---------------- real street/park beds (looped, stereo-decorrelated)
    street = _load_sfx("amb_street.wav")
    if street is not None:
        # busier near the road/bazaar, quieter up the hill lane
        lvl = 0.11 + 0.05 * (1.0 - _smoothstep((t - 66.0) / 12.0))
        buf[0] += _bed(N, street) * lvl
        buf[1] += _bed(N, np.roll(street, int(0.011 * SR))) * lvl
    park = _load_sfx("amb_park.wav")
    if park is not None:
        # lakeside greenery at the start, fades out as the walk leaves the shore
        lvl = 0.055 * (1.0 - _smoothstep((t - 24.0) / 16.0))
        for ch in range(2):
            x = np.roll(park, int((0.007 + 0.009 * ch) * SR))
            buf[ch] += _bed(N, x) * lvl

    # ---------------- sparse birds (real sfx clips when present)
    birds = [b for b in (_load_sfx("bird_%d.wav" % k) for k in range(4)) if b is not None]
    if birds:
        tb = 2.4
        while tb < DUR - 4.0:
            b = birds[int(rs.randint(0, len(birds)))].copy()
            place(b, tb, rs.uniform(0.040, 0.085), rs.uniform(-0.75, 0.75))
            tb += rs.uniform(5.5, 13.0)

    # ---------------- soft temple bell (twice) + distant chimes
    for tb, gain, pan in [(7.8, 0.20, -0.35), (52.0, 0.14, 0.30)]:
        place(_bell(523.25, 4.2, gain), tb, 1.0, pan)
    chime_notes = [784.0, 880.0, 1046.5, 1174.7, 1318.5, 1568.0]
    tc = 15.0
    while tc < DUR - 5.0:
        for j in range(int(rs.randint(2, 5))):
            f = chime_notes[int(rs.randint(0, len(chime_notes)))]
            place(_bell(f, rs.uniform(1.1, 1.8), rs.uniform(0.012, 0.028), decay=3.2),
                  tc + j * rs.uniform(0.35, 0.7), 1.0, rs.uniform(-0.7, 0.7))
        tc += rs.uniform(9.0, 17.0)

    # ---------------- bazaar swell: peaks ~46-66 s (ramp 38-46, fall 66-76)
    bazaar_env = _smoothstep((t - 38.0) / 8.0) * (1.0 - _smoothstep((t - 66.0) / 10.0))
    for ch in range(2):
        m = _smooth(rs.randn(N), 70) - _smooth(rs.randn(N), 520)
        m /= (np.abs(m).max() + 1e-9)
        flutter = 0.55 + 0.45 * np.sin(2 * np.pi * 0.23 * t + rs.uniform(0, 6.28))
        buf[ch] += m * flutter * (0.010 + 0.030 * bazaar_env)
    crowd = _load_sfx("amb_basantapur.wav")
    if crowd is not None:
        for ch in range(2):
            c = _bed(N, np.roll(crowd, int((0.0 + 0.13 * ch) * SR)), xf=0.4)
            buf[ch] += c * (0.14 + 0.24 * bazaar_env)

    # ---------------- bus pass-bys (real clip, distant)
    bus = _load_sfx("bus_pass.wav")
    if bus is not None:
        place(_smooth(bus, 8), 29.2, 0.15, -0.45)
        place(_smooth(bus, 20), 67.5, 0.075, 0.5)

    # ---------------- subtle footsteps along the walk
    step_files = [("step_tile_0.wav", 0.0, 30.0), ("footstep_asphalt.wav", 28.0, 64.0),
                  ("footstep_brick.wav", 60.0, DUR + 1.0)]
    steps = [(n, a, b, _load_sfx(n)) for n, a, b in step_files]
    steps = [s for s in steps if s[3] is not None]
    if steps:
        tf, k = 0.35, 0
        while tf < DUR - 2.0:
            cand = [s[3] for s in steps if s[1] <= tf < s[2]] or [s[3] for s in steps]
            x = cand[k % len(cand)]
            place(x, tf, rs.uniform(0.038, 0.055), 0.10 if k % 2 else -0.10)
            k += 1
            tf += 0.53 + rs.uniform(-0.025, 0.035)

    # ---------------- distant boat oar splashes
    to = 9.0
    while to < DUR - 3.0:
        place(_splash(int(0.55 * SR), rs, 6.5) * 0.075, to, 1.0, rs.uniform(-0.5, 0.5))
        to += rs.uniform(6.5, 12.0)

    # ---------------- location-cued whispers fitted to story.py beats (very low level)
    rc = np.random.RandomState(420)  # own RNG so the beds above stay bit-identical

    # 0-18 s ghat: rhythmic distant aarati brass bell + soft water laps
    for k, tb in enumerate((1.3, 3.2, 5.1, 7.0, 9.6, 11.5, 13.4, 15.3, 17.0)):
        place(_bell(659.25, 2.8, 0.050 - 0.003 * k, decay=1.25), tb, 1.0, -0.30 + 0.08 * (k % 3))
    for j in range(9):
        tc = 0.6 + j * 1.95 + rc.uniform(-0.25, 0.25)
        place(_splash(int(rc.uniform(0.3, 0.5) * SR), rc, 6.0) * 0.045, tc, 1.0, rc.uniform(-0.65, 0.65))

    # 18-32 s lakeside/jetty: slow oar dips + gentle wooden boat creaks
    for tb, pan in ((20.4, 0.25), (23.1, -0.15), (25.8, 0.35), (28.4, -0.20), (30.9, 0.15)):
        place(_splash(int(0.42 * SR), rc, 6.5) * 0.040, tb, 1.0, pan)
    for k, tb in enumerate((19.6, 22.3, 24.9, 27.4, 29.8)):
        place(_creak(0.42 + 0.05 * (k % 2), 165.0 + 8 * (k % 3), 225.0 + 6 * (k % 2), seed=k) * 0.020,
              tb, 1.0, 0.20 if k % 2 else -0.18)

    # 45-62 s bazaar: soft singing-bowl resonance under the swell
    for tb, f, pan in ((48.6, 440.0, 0.20), (53.8, 523.25, -0.25), (58.0, 587.33, 0.15)):
        place(_bell(f, 5.0, 0.045, decay=0.45), tb, 1.0, pan)

    # 65-86 s hill climb: dusk crickets, occasional distant frog, wind-chime shimmer
    climb = _smoothstep((t - 64.5) / 10.0)
    for ch, (fc, fp, g) in enumerate(((4100.0, 27.0, 0.010), (4550.0, 31.0, 0.008))):
        band = _smooth(rc.randn(N), 3) - _smooth(rc.randn(N), 16)
        band /= (np.abs(band).max() + 1e-9)
        gate = (0.5 + 0.5 * np.sin(2 * np.pi * fp * t + ch * 1.3)) ** 4
        swellc = 0.55 + 0.45 * np.sin(2 * np.pi * (0.09 + 0.02 * ch) * t + ch)
        chirp = np.sin(2 * np.pi * fc * t + 0.08 * np.sin(2 * np.pi * fp * t))
        buf[ch] += ((band * 0.65 + chirp * 0.35) * gate * swellc * climb * g).astype(np.float32)
    place(_croak(145.0, 0.32, 3, 0) * 0.045, 70.4, 1.0, -0.40)
    place(_croak(165.0, 0.28, 2, 1) * 0.032, 79.2, 1.0, 0.45)
    for tb, f, g, pan in ((66.5, 1568.0, 0.010, -0.4), (68.9, 2093.0, 0.008, 0.35),
                          (71.6, 1318.5, 0.012, 0.15), (74.2, 1760.0, 0.009, -0.25),
                          (76.8, 2093.0, 0.008, 0.4), (79.5, 1568.0, 0.010, -0.3),
                          (82.0, 1760.0, 0.008, 0.25)):
        place(_bell(f, 1.6, g, decay=3.0), tb, 1.0, pan)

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
    mid = out + ".loudnorm.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain,
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", mid], check=True)
    os.remove(raw)
    # separate pass at final 48 kHz so the limiter catches inter-sample peaks (<= -1.5 dBTP)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mid, "-af",
                    "alimiter=limit=0.78:level=disabled",
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", out], check=True)
    os.remove(mid)

    # verify loudness; one corrective linear gain if single-pass loudnorm is off by > 0.15 LU
    lufs = measure_loudness(out)
    if abs(lufs - TARGET_LUFS) > 0.15:
        diff = TARGET_LUFS - lufs
        tmp = out + ".tmp.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af",
                        f"volume={diff:.2f}dB,alimiter=limit=0.78:level=disabled",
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
    build(sys.argv[1] if len(sys.argv) > 1 else OUT)
