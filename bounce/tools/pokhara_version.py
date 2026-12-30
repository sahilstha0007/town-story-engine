"""Version manifests + story-element coverage for Pokhara sets.

A version manifest is an immutable JSON snapshot of what a set really contains when built:
scene inventory (object groups, materials, images, builder calls), a content sha256, the
code sha256, every catalog element found (with evidence) and story-beat coverage. Old
versions stay archived; `current.json` points at the newest one.

Inside Blender (headless) to build a set and probe it:
    flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 \
        --python bounce/tools/pokhara_version.py -- snapshot --set pokhara_town --label "round 2"
    ... -- check --set pokhara_town          # every story element present? exit 1 if missing
    ... -- verify --set pokhara_town         # does the live build still match current.json?

Pure Python (reads archived JSON only, no Blender):
    python3 bounce/tools/pokhara_version.py list
    python3 bounce/tools/pokhara_version.py show --set pokhara_town [--version 1]
    python3 bounce/tools/pokhara_version.py diff --set pokhara_town --from 1 --to 2

Data: pokhara/versions/catalog.json (elements + probes), pokhara/versions/story_<set>.json
(beats -> element ids), pokhara/versions/<set>/v<N>.json + current.json.
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VERSIONS = os.path.join(ROOT, "pokhara", "versions")
RENDER = os.path.join(ROOT, "bounce", "render")


def _argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]


def _jload(path, default=None):
    try:
        with open(path, encoding="utf8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def _jwrite(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def _vdir(set_name):
    return os.path.join(VERSIONS, set_name)


def _versions(set_name):
    d = _vdir(set_name)
    out = []
    if os.path.isdir(d):
        for fn in os.listdir(d):
            m = re.fullmatch(r"v(\d+)\.json", fn)
            if m:
                out.append(int(m.group(1)))
    return sorted(out)


def _load_version(set_name, ver):
    return _jload(os.path.join(_vdir(set_name), "v%d.json" % int(ver)))


def _current(set_name):
    cur = _jload(os.path.join(_vdir(set_name), "current.json"))
    if cur:
        return cur["version"], _load_version(set_name, cur["version"])
    vs = _versions(set_name)
    return (vs[-1], _load_version(set_name, vs[-1])) if vs else (None, None)


def _catalog(set_name):
    return (_jload(os.path.join(VERSIONS, "catalog.json"), {}).get(set_name) or {})


def _story(set_name):
    cat = _catalog(set_name)
    return _jload(os.path.join(VERSIONS, cat["story"])) if cat.get("story") else None


# ---------------------------------------------------------------- Blender scan

def _scan(set_name):
    """Build the set headless and return its inventory (requires bpy + bounce/render on sys.path)."""
    if not sys.path or RENDER not in sys.path:
        sys.path.insert(0, RENDER)
    setlib = os.path.join(RENDER, "setlib")
    if setlib not in sys.path:
        sys.path.insert(0, setlib)
    import bpy
    import sets

    bpy.ops.wm.read_factory_settings(use_empty=True)
    rec = {}

    def wrap(mod, attr, label_fn=None):
        orig = getattr(mod, attr)

        def wrapped(*a, **k):
            lab = label_fn(*a, **k) if label_fn else attr
            rec[lab] = rec.get(lab, 0) + 1
            return orig(*a, **k)

        setattr(mod, attr, wrapped)
        return mod, attr, orig

    undo = []
    try:
        import proplib
        undo.append(wrap(proplib, "build", lambda name=None, *a, **k: "prop:%s" % name))
        import pokhara_props
        for nm, fn in list(vars(pokhara_props).items()):
            if not nm.startswith("_") and callable(fn) and getattr(fn, "__module__", "") == "pokhara_props":
                undo.append(wrap(pokhara_props, nm, lambda *a, _n=nm, **k: "pokhara_props." + _n))
        import nepalikit
        undo.append(wrap(nepalikit, "ghar", lambda *a, **k: "nepalikit.ghar:" + str(k.get("kind", "newari"))))
        undo.append(wrap(nepalikit, "far_house", lambda *a, **k: "nepalikit.far_house"))
        import tal_barahi
        undo.append(wrap(tal_barahi, "build", lambda *a, **k: "tal_barahi.build"))
        import himalaya
        undo.append(wrap(himalaya, "build", lambda *a, **k: "himalaya.build"))
        undo.append(wrap(himalaya, "build_sky", lambda *a, **k: "himalaya.build_sky"))
        lk = sets.look_for(set_name)
        sets.build(set_name, bpy.context.scene, lk)
    finally:
        for mod, attr, orig in reversed(undo):
            setattr(mod, attr, orig)

    objects = {}
    tris = 0
    n_mesh = 0
    for ob in bpy.data.objects:
        nm = re.sub(r"\d+$", "", re.sub(r"\.\d+$", "", ob.name))
        objects[nm] = objects.get(nm, 0) + 1
        if ob.type == "MESH" and ob.data:
            n_mesh += 1
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
    inv = {
        "set": set_name,
        "look": lk.get("name"),
        "n_objects": len(bpy.data.objects),
        "n_meshes": n_mesh,
        "n_lights": sum(1 for o in bpy.data.objects if o.type == "LIGHT"),
        "n_materials": len(bpy.data.materials),
        "tris": tris,
        "objects": dict(sorted(objects.items())),
        "materials": sorted(m.name for m in bpy.data.materials),
        "images": sorted(i.name for i in bpy.data.images),
        "builders": dict(sorted(rec.items())),
    }
    return inv


def _scene_hash(inv):
    core = {k: inv[k] for k in ("set", "n_objects", "n_lights", "tris", "objects", "materials", "images", "builders")}
    blob = json.dumps(core, sort_keys=True, separators=(",", ":")).encode("utf8")
    return hashlib.sha256(blob).hexdigest()


def _code_hash():
    h = hashlib.sha256()
    for base in (RENDER, os.path.join(ROOT, "bounce", "tools")):
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for fn in sorted(filenames):
                if not fn.endswith((".py", ".json")):
                    continue
                if base.endswith("tools") and fn != "pokhara_version.py":
                    continue
                p = os.path.join(dirpath, fn)
                rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
                h.update(rel.encode("utf8") + b"\0")
                with open(p, "rb") as f:
                    h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def _git_head():
    try:
        return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return ""


# ---------------------------------------------------------------- element probes

def _pool(inv, kind):
    if kind == "object":
        return inv["objects"]
    if kind == "builder":
        return inv["builders"]
    if kind == "image":
        return {n: 1 for n in inv["images"]}
    if kind == "material":
        return {n: 1 for n in inv["materials"]}
    return {}


def _eval_elements(inv, elements):
    out = {}
    for eid, spec in elements.items():
        need_min = int(spec.get("min", 1))
        ev = {}
        for kind in ("object", "builder", "image", "material"):
            pats = spec.get(kind) or []
            pool = _pool(inv, kind)
            hits = {n: c for n, c in pool.items() if c >= need_min and any(fnmatch.fnmatchcase(n, p) for p in pats)}
            if hits:
                ev[kind] = hits
        if "lights_min" in spec and inv["n_lights"] >= int(spec["lights_min"]):
            ev["lights"] = {"count": inv["n_lights"]}
        out[eid] = {"present": bool(ev), "evidence": ev}
    return out


def _eval_story(elements, story):
    if not story:
        return None
    beats = []
    for b in story.get("beats", []):
        missing = [n for n in b.get("needs", []) if not elements.get(n, {}).get("present")]
        beats.append({"id": b["id"], "label": b.get("label", ""), "t": b.get("t"), "needs": b.get("needs", []),
                      "satisfied": not missing, "missing": missing})
    return {"title": story.get("title", ""), "beats": beats,
            "satisfied": sum(1 for b in beats if b["satisfied"]), "total": len(beats)}


def _report(inv, elements, story, out=sys.stdout):
    p = lambda s="": print(s, file=out)
    p("%s build: %d objects, %d meshes, %d lights, %d materials, %d tris (look=%s)" % (
        inv["set"], inv["n_objects"], inv["n_meshes"], inv["n_lights"], inv["n_materials"], inv["tris"], inv["look"]))
    p("scene sha256: %s" % _scene_hash(inv))
    if elements is not None:
        present = [k for k, v in elements.items() if v["present"]]
        missing = [k for k, v in elements.items() if not v["present"]]
        p("elements: %d/%d present" % (len(present), len(elements)))
        for k in missing:
            p("  MISS %s" % k)
        if story:
            p("story beats: %d/%d satisfied" % (story["satisfied"], story["total"]))
            for b in story["beats"]:
                if not b["satisfied"]:
                    p("  MISS %-18s missing: %s" % (b["id"], ", ".join(b["missing"])))


# ---------------------------------------------------------------- commands (Blender)

def _make_manifest(set_name, inv, label):
    cat = _catalog(set_name)
    elements = _eval_elements(inv, cat.get("elements", {}))
    story = _eval_story(elements, _story(set_name))
    return {
        "set": set_name,
        "label": label or "",
        "created": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "look": inv["look"],
        "content_sha256": _scene_hash(inv),
        "code_sha256": _code_hash(),
        "git_head": _git_head(),
        "stats": {k: inv[k] for k in ("n_objects", "n_meshes", "n_lights", "n_materials", "tris")},
        "inventory": {k: inv[k] for k in ("objects", "builders", "materials", "images")},
        "elements": elements,
        "missing_elements": sorted(k for k, v in elements.items() if not v["present"]),
        "story": story,
    }


def cmd_snapshot(args):
    inv = _scan(args.set)
    man = _make_manifest(args.set, inv, args.label)
    _report(inv, man["elements"], man["story"])
    cur_ver, cur = _current(args.set)
    if cur is not None and not args.force:
        same = (cur.get("content_sha256") == man["content_sha256"] and cur.get("elements") == man["elements"]
                and cur.get("story") == man["story"] and cur.get("code_sha256") == man["code_sha256"])
        if same:
            print("identical to current v%d — no new version written (use --force to archive anyway)" % cur_ver)
            return 0
    ver = (max(_versions(args.set)) if _versions(args.set) else 0) + 1
    man["version"] = ver
    _jwrite(os.path.join(_vdir(args.set), "v%d.json" % ver), man)
    _jwrite(os.path.join(_vdir(args.set), "current.json"), {"version": ver, "manifest": "v%d.json" % ver})
    print("archived %s v%d -> pokhara/versions/%s/v%d.json (%d/%d elements, %d/%d story beats)" % (
        args.set, ver, args.set, ver,
        sum(1 for v in man["elements"].values() if v["present"]), len(man["elements"]),
        man["story"]["satisfied"] if man["story"] else 0, man["story"]["total"] if man["story"] else 0))
    return 0


def cmd_check(args):
    inv = _scan(args.set)
    cat = _catalog(args.set)
    elements = _eval_elements(inv, cat.get("elements", {}))
    story = _eval_story(elements, _story(args.set))
    _report(inv, elements, story)
    cur_ver, cur = _current(args.set)
    if cur is not None and cur.get("content_sha256") != _scene_hash(inv):
        print("note: live build differs from archived v%d (run snapshot to archive the new state)" % cur_ver)
    return 1 if any(not v["present"] for v in elements.values()) else 0


def cmd_verify(args):
    ver = args.version
    if ver is None:
        ver, man = _current(args.set)
    else:
        man = _load_version(args.set, ver)
    if man is None:
        print("no archived version for %s yet — run snapshot first" % args.set)
        return 2
    inv = _scan(args.set)
    got = _scene_hash(inv)
    ok = got == man["content_sha256"]
    print("%s v%d: %s" % (args.set, ver, "PASS — live build matches archived manifest" if ok else "DRIFT — live build differs"))
    if not ok:
        print("  archived: %s" % man["content_sha256"])
        print("  live    : %s" % got)
        for k in ("n_objects", "n_meshes", "n_lights", "n_materials", "tris"):
            if inv[k] != man["stats"].get(k):
                print("  %-12s archived=%s live=%s" % (k, man["stats"].get(k), inv[k]))
    return 0 if ok else 1


# ---------------------------------------------------------------- commands (pure Python)

def cmd_list(args):
    for set_name in sorted(os.listdir(VERSIONS)) if not args.set else [args.set]:
        d = os.path.join(VERSIONS, set_name)
        if not os.path.isdir(d):
            continue
        cur_ver, _ = _current(set_name)
        for v in _versions(set_name):
            m = _load_version(set_name, v)
            n_ok = sum(1 for x in m["elements"].values() if x["present"])
            st = m["story"]
            st_txt = ("%d/%d beats" % (st["satisfied"], st["total"])) if st else ""
            print("%-18s v%d %s %-10s elements=%d/%d %s  %s" % (
                set_name, v, "*" if v == cur_ver else " ", m["content_sha256"][:10],
                n_ok, len(m["elements"]), st_txt, m.get("label", "")))
    return 0


def cmd_show(args):
    ver = args.version
    if ver is None:
        ver, m = _current(args.set)
    else:
        m = _load_version(args.set, ver)
    if m is None:
        print("no manifest for %s v%s" % (args.set, ver))
        return 1
    print("%s v%d  %s" % (args.set, ver, m.get("label", "")))
    print("  created %s  git %s  look %s" % (m.get("created"), m.get("git_head"), m.get("look")))
    print("  content %s  code %s" % (m["content_sha256"][:16], m["code_sha256"][:16]))
    print("  stats %s" % m["stats"])
    present = [k for k, v in m["elements"].items() if v["present"]]
    print("  elements %d/%d: %s" % (len(present), len(m["elements"]), " ".join(present)))
    if m["missing_elements"]:
        print("  missing : %s" % " ".join(m["missing_elements"]))
    if m.get("story"):
        s = m["story"]
        print("  story (%s): %d/%d beats" % (s["title"], s["satisfied"], s["total"]))
        for b in s["beats"]:
            print("    [%s] %-18s %s" % ("x" if b["satisfied"] else " ", b["id"],
                                        "" if b["satisfied"] else "missing: " + ", ".join(b["missing"])))
    return 0


def cmd_diff(args):
    a = _load_version(args.set, args.from_v)
    b = _load_version(args.set, args.to_v if args.to_v else _current(args.set)[0])
    if a is None or b is None:
        print("need two archived versions (--from N [--to M])")
        return 1
    print("%s v%d -> v%d" % (args.set, a["version"], b["version"]))
    print("  content %s -> %s %s" % (a["content_sha256"][:12], b["content_sha256"][:12],
                                     "(same)" if a["content_sha256"] == b["content_sha256"] else "(changed)"))
    print("  code    %s -> %s" % (a["code_sha256"][:12], b["code_sha256"][:12]))
    for k in ("n_objects", "n_lights", "n_materials", "tris"):
        if a["stats"].get(k) != b["stats"].get(k):
            print("  %-11s %s -> %s" % (k, a["stats"].get(k), b["stats"].get(k)))
    pa = {k for k, v in a["elements"].items() if v["present"]}
    pb = {k for k, v in b["elements"].items() if v["present"]}
    print("  elements added  : %s" % (" ".join(sorted(pb - pa)) or "-"))
    print("  elements removed: %s" % (" ".join(sorted(pa - pb)) or "-"))
    if a.get("story") and b.get("story"):
        print("  story beats %d/%d -> %d/%d" % (a["story"]["satisfied"], a["story"]["total"],
                                                b["story"]["satisfied"], b["story"]["total"]))
    return 0


def main():
    ap = argparse.ArgumentParser(prog="pokhara_version.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("snapshot", "verify", "check"):
        p = sub.add_parser(name)
        p.add_argument("--set", default="pokhara_town")
        if name == "snapshot":
            p.add_argument("--label", default="")
            p.add_argument("--force", action="store_true")
        if name == "verify":
            p.add_argument("--version", type=int)
    p = sub.add_parser("list")
    p.add_argument("--set")
    p = sub.add_parser("show")
    p.add_argument("--set", required=True)
    p.add_argument("--version", type=int)
    p = sub.add_parser("diff")
    p.add_argument("--set", required=True)
    p.add_argument("--from", dest="from_v", type=int, required=True)
    p.add_argument("--to", dest="to_v", type=int)
    args = ap.parse_args(_argv())
    fn = {"snapshot": cmd_snapshot, "verify": cmd_verify, "check": cmd_check,
          "list": cmd_list, "show": cmd_show, "diff": cmd_diff}[args.cmd]
    return fn(args)


if __name__ == "__main__":
    sys.exit(main())
