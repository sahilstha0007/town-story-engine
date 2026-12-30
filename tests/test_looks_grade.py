"""Plain-python checks for Track D looks/presets (no Blender needed):
  - new LOOKS entries exist with the dusk_real schema, legacy looks unchanged vs HEAD
  - grade.py cine_real applies cleanly; legacy PRESETS unchanged vs HEAD
Run: python3 tests/test_looks_grade.py
"""
import ast
import importlib.util
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _eval(node, scope=None):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Dict):
        return {_eval(k): _eval(v, scope) for k, v in zip(node.keys, node.values)}
    if isinstance(node, (ast.List, ast.Tuple)):
        vals = [_eval(e, scope) for e in node.elts]
        return tuple(vals) if isinstance(node, ast.Tuple) else vals
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand, scope)
    if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "LOOKS"
            and isinstance(node.slice, ast.Constant)):
        return scope[node.slice.value]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "dict":
        out = {}
        for a in node.args:
            out.update(_eval(a, scope))
        for kw in node.keywords:
            out[kw.arg] = _eval(kw.value, scope)
        return out
    raise ValueError("unsupported AST node: " + ast.dump(node)[:80])


def _looks(src):
    tree = ast.parse(src)
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id == "LOOKS":
            out.update(_eval(node.value, out))
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Subscript):
            t = node.targets[0]
            if (isinstance(t.value, ast.Name) and t.value.id == "LOOKS"
                    and isinstance(t.slice, ast.Constant) and isinstance(t.slice.value, str)):
                out[t.slice.value] = _eval(node.value, out)
    return out


def _presets(src):
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") == "PRESETS":
            return _eval(node.value)
    raise AssertionError("PRESETS not found")


def _head(path):
    return subprocess.check_output(["git", "show", "HEAD:" + path], cwd=ROOT, text=True)


def test_looks():
    path = "bounce/render/sets.py"
    cur = _looks(open(os.path.join(ROOT, path), encoding="utf8").read())
    head = _looks(_head(path))
    for name in ("dusk_real", "cinematic_real", "day", "night", "interior", "dusk"):
        if name in head:
            assert cur.get(name) == head[name], f"legacy look mutated: {name}"
    for name in ("morning_real", "day_real", "night_real"):
        assert name in cur, f"missing look {name}"
        lk = cur[name]
        base = cur["dusk_real"]
        for key in ("name", "exposure", "sat", "contrast", "lift", "bloom", "bloom_threshold", "bloom_size",
                    "emit_gain", "haze", "dof", "sun", "ambient", "sky", "clouds", "view", "agx_look", "rt",
                    "rt_resolution", "sky_hdri", "sky_hdri_strength", "sky_hdri_rot", "sky_hdri_tint",
                    "style_patch"):
            assert key in lk, f"{name} missing {key}"
        assert set(lk) <= set(base) | {"water", "moon", "paragliders", "junkiri"}, f"{name} extra keys"
        assert isinstance(lk["name"], str) and lk["name"] in ("morning", "day", "night")
        assert isinstance(lk["haze"], dict) and all(k in lk["haze"] for k in ("color", "start", "scale", "max"))
        assert isinstance(lk["sun"], dict) and all(k in lk["sun"] for k in ("energy", "elev", "az", "color", "angle"))
        assert lk["sky"] and lk["clouds"] and isinstance(lk["sky"][0], tuple) and len(lk["sky"][0]) == 2
        assert lk["view"] == "AgX" and lk["style_patch"]["sat"] == lk["sat"]
    night = cur["night_real"]
    assert night["haze"]["max"] <= 0.14, "night haze too bright"
    assert night["paragliders"] is False
    assert night["junkiri"] is True
    assert night["name"] == "night"
    assert isinstance(night["moon"], dict) and night["moon"]["tex"].endswith("02b_moon_halo.png")
    assert night["sky"][0][1].lower() == "#0e1f39" and night["sky"][-1][1].lower() == "#040e20"
    day = cur["day_real"]
    assert day["name"] == "day"
    assert isinstance(day.get("water"), dict) and all(k in day["water"] for k in (
        "deep", "shallow", "rough_far", "rough_near", "bump", "wind", "breeze", "breeze_rough", "fine", "animate"))
    assert cur["morning_real"]["name"] == "morning"


def test_grade():
    path = "bounce/tools/grade.py"
    src = open(os.path.join(ROOT, path), encoding="utf8").read()
    cur = _presets(src)
    head = _presets(_head(path))
    for name, p in head.items():
        assert cur.get(name) == p, f"legacy preset mutated: {name}"
    assert "cine_real" in cur
    p = cur["cine_real"]
    for k in ("clarity", "clarity_sigma", "contrast", "black", "gamma", "vibrance", "sat", "warm",
              "shadow_cool", "green_damp", "green_warm"):
        assert k in p, f"cine_real missing {k}"
    assert 0 < p.get("highlight_rolloff", 0) < 1, "cine_real needs gentle highlight rolloff"
    spec = importlib.util.spec_from_file_location("grade_mod", os.path.join(ROOT, path))
    gm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gm)
    h, w = 64, 48
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rgb = np.stack([xx / w, yy / h, 1 - yy / h], -1)
    rgb[:8, :8] = 1.0     # snow / lantern highlight patch
    rgb[-8:, -8:] = 0.0
    for name, preset in gm.PRESETS.items():
        out = gm.grade(rgb.copy(), preset)
        assert out.shape == rgb.shape and np.isfinite(out).all()
        assert out.min() >= 0.0 and out.max() <= 1.0 + 1e-6, f"{name} out of range"
    # highlight shoulder: cine_real must not brighten over-range highlights beyond 1
    hot = gm.grade(np.full((16, 16, 3), 0.999, np.float32), gm.PRESETS["cine_real"])
    assert np.isfinite(hot).all() and hot.max() <= 1.0 + 1e-6


if __name__ == "__main__":
    test_looks()
    test_grade()
    print("OK test_looks_grade")
