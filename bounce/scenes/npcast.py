"""Nepali cast verification renders: two actors (AV1/AV2 env) in one SET, rest pose.

    SET=np_chowk AV1=hari AV2=aakash_topi PX=15 PY=-2 SIZE=medium python bounce/run.py bounce/scenes/npcast.py --fps 24 --sheet-only --out bounce/out/np_tea_cast
Optional FACE1/FACE2 env (e.g. FACE1=hari_shock) applied via act.pose face=.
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
    av1 = os.environ.get("AV1", "aakash")
    av2 = os.environ.get("AV2", "rita")
    S = anim.Scene("npcast_" + name, duration=2 / 24, set_name=name)
    a1 = S.actor(av1, avatar=av1, x=px - 1.7, y=py, yaw=0)
    a2 = S.actor(av2, avatar=av2, x=px + 1.7, y=py, yaw=0)
    act.pose(a1, 0.0, "rest", face=os.environ.get("FACE1") or None)
    act.pose(a2, 0.0, "rest", face=os.environ.get("FACE2") or None)
    C.shot(S, 0, [a1, a2], size=size, height="chest", az=az, move="hold")
    return S
