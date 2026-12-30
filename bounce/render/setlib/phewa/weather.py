"""Deterministic weather curve for the Phewa Lake scene (pure Python, no bpy).

storm_at(t) in 0..1: 0 = calm golden dusk, 1 = cold grey monsoon squall with rain/lightning.
Default is a gentle breeze (calm lake, no rain); set POKHARA_STORM=0..1 to force a constant storm
(e.g. POKHARA_STORM=0.9 for full rain + lightning + whitecaps).

flash_at(t) is the shared lightning flash envelope (0..1) used by sky clouds, water and bolts so
they all flicker together.
"""
import math
import os


def env_storm():
    v = os.environ.get("POKHARA_STORM")
    if v is None or str(v).strip() == "":
        return None
    try:
        return max(0.0, min(1.0, float(v)))
    except (TypeError, ValueError):
        return None


def _bump(t, center, width):
    u = (float(t) - center) / width
    return math.exp(-u * u)


def storm_at(t):
    """Weather state at time t seconds (0 calm .. 1 storm)."""
    env = env_storm()
    if env is not None:
        return env
    t = float(t)
    # gentle breeze on the opening lake reveal and the final overlook, calm in the lanes/bazaar
    s = 0.10 + 0.16 * _bump(t, 12.0, 7.0) + 0.20 * _bump(t, 82.0, 4.0)
    return max(0.0, min(1.0, s))


# scheduled strikes: (t_start, intensity). Only active once storm > 0.55 (scaled by storm strength).
FLASH_TIMES = (
    (3.6, 1.0), (7.4, 0.8), (12.2, 1.0), (17.6, 0.75), (22.9, 1.0),
    (39.5, 0.7), (48.2, 0.85), (58.4, 0.8), (67.3, 0.75), (75.8, 0.9), (82.6, 1.0),
)
FLASH_SPAN = 0.55


def _flash_gate(storm):
    if storm <= 0.55:
        return 0.0
    u = max(0.0, min(1.0, (storm - 0.55) / 0.35))
    return u * u * (3.0 - 2.0 * u)


def flash_at(t, storm=None):
    """Lightning flash envelope 0..1 at time t (2-3 flickers inside ~0.5 s per strike)."""
    t = float(t)
    if storm is None:
        storm = storm_at(t)
    gate = _flash_gate(storm)
    if gate <= 0.0:
        return 0.0
    best = 0.0
    for t0, inten in FLASH_TIMES:
        u = t - t0
        if u < -0.05 or u > FLASH_SPAN + 0.05:
            continue
        env = 0.0
        if u >= 0.0:
            env += math.exp(-u / 0.035)
            env += 0.70 * math.exp(-((u - 0.12) / 0.020) ** 2)
            env += 0.55 * math.exp(-((u - 0.30) / 0.025) ** 2)
        else:
            env += 0.4 * math.exp(-(u / 0.03) ** 2)
        best = max(best, inten * min(1.0, env))
    return max(0.0, min(1.0, best * gate))


def storm_mix(storm, a, b):
    """Linear mix of two scalar/3-tuple values."""
    s = max(0.0, min(1.0, float(storm)))
    if isinstance(a, (int, float)):
        return a + (b - a) * s
    return tuple(a[i] + (b[i] - a[i]) * s for i in range(len(a)))
