"""Nepali set showcase: Sahil + Prashna wide shot in one SET (SET=<name>), for verifying np_* sets.

    SET=np_chowk python bounce/run.py bounce/scenes/npshow.py --fps 24 --sheet-only --out bounce/out/nptest_chowk_wide
"""
import os, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim, shots as C  # noqa
import act  # noqa


def build():
    name = os.environ.get("SET", "np_chowk")
    px = float(os.environ.get("PX", "0"))
    py = float(os.environ.get("PY", "0"))
    az = float(os.environ.get("AZ", "0"))
    size = os.environ.get("SIZE", "medium")
    S = anim.Scene("npshow_" + name, duration=2 / 24, set_name=name)
    sahil = S.actor("sahil", avatar="sahil", x=px - 1.7, y=py, yaw=0)
    prashna = S.actor("prashna", avatar="prashna", x=px + 1.7, y=py, yaw=0)
    act.pose(sahil, 0.0, "rest")
    act.pose(prashna, 0.0, "rest")
    C.shot(S, 0, [sahil, prashna], size=size, height="chest", az=az, move="hold")
    return S
