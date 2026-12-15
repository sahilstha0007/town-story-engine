"""Turn an avatar spec (avatars/<name>.json) into render-ready files:

    assets/avatars/<name>/avatar.json   geometry + joints + attachments (Roblox space, studs)
    assets/avatars/<name>/body.png      composited R6 clothing atlas
    assets/avatars/<name>/face.png      face decal
    assets/avatars/<name>/acc_<id>.png  accessory textures

Everything comes from real Roblox data: the R6 body/head meshes and compositing
meshes from the local Roblox install, and catalog items from asset delivery.

usage: python build_avatar.py avatars/red.json
       python build_avatar.py --user SomeRobloxName [short_name]    copy what that account wears
"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

from rbx import composite, fetch, rbxm
from rbx.mesh import parse_mesh

ROOT = os.path.dirname(os.path.abspath(__file__))

# R6 rig: part centre, and the joint pivot it rotates around (both relative to Torso centre, studs)
R6 = {
    "Torso":     dict(mesh="torso",    center=(0, 0, 0),      pivot=(0, 0, 0),      parent=None),
    "Head":      dict(mesh=None,       center=(0, 1.5, 0),    pivot=(0, 1, 0),      parent="Torso"),
    "Left Arm":  dict(mesh="leftarm",  center=(-1.5, 0, 0),   pivot=(-1, 0.5, 0),   parent="Torso"),
    "Right Arm": dict(mesh="rightarm", center=(1.5, 0, 0),    pivot=(1, 0.5, 0),    parent="Torso"),
    "Left Leg":  dict(mesh="leftleg",  center=(-0.5, -2, 0),  pivot=(-0.5, -1, 0),  parent="Torso"),
    "Right Leg": dict(mesh="rightleg", center=(0.5, -2, 0),   pivot=(0.5, -1, 0),   parent="Torso"),
}

# accessory attachment points: name -> (part, position in that part's local space)
ATTACH = {
    "HatAttachment": ("Head", (0, 0.6, 0)), "HairAttachment": ("Head", (0, 0.6, 0)),
    "FaceFrontAttachment": ("Head", (0, 0, -0.6)), "FaceCenterAttachment": ("Head", (0, 0, 0)),
    "NeckAttachment": ("Torso", (0, 1, 0)), "BodyFrontAttachment": ("Torso", (0, 0, -0.5)),
    "BodyBackAttachment": ("Torso", (0, 0, 0.5)), "LeftCollarAttachment": ("Torso", (-1, 1, 0)),
    "RightCollarAttachment": ("Torso", (1, 1, 0)), "WaistFrontAttachment": ("Torso", (0, -1, -0.5)),
    "WaistCenterAttachment": ("Torso", (0, -1, 0)), "WaistBackAttachment": ("Torso", (0, -1, 0.5)),
    "LeftShoulderAttachment": ("Left Arm", (0, 1, 0)), "RightShoulderAttachment": ("Right Arm", (0, 1, 0)),
    "LeftGripAttachment": ("Left Arm", (0, -1, 0)), "RightGripAttachment": ("Right Arm", (0, -1, 0)),
}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def geo(m, scale=(1, 1, 1), offset=(0, 0, 0), rot=None, shift=(0, 0, 0)):
    V = np.array(m["verts"], dtype=np.float64) * np.array(scale) + np.array(offset)
    N = np.array(m["normals"], dtype=np.float64)
    if rot is not None:
        Rm = np.array(rot).reshape(3, 3)
        V = V @ Rm.T
        N = N @ Rm.T
    V = V + np.array(shift)
    return dict(verts=np.round(V, 5).tolist(), normals=np.round(N, 4).tolist(),
                uvs=np.round(np.array(m["uvs"]), 5).tolist(), faces=[list(f) for f in m["faces"]])


def save_image(data, path):
    Image.open(io.BytesIO(data) if isinstance(data, bytes) else data).convert("RGBA").save(path)


def _topi_accessory(tint):
    """Dhaka topi mesh in Head part space (x lateral, y up, front -z; head is +/-0.6).
    Spec key: "topi": {"tint": [r, g, b]} (texture assets/textures/dhaka_topi.png).
    Built-only accessory regenerated on every build, so a plain rebuild keeps the topi."""
    import math as _m
    seg = 16
    exp = 2.0 / 3.2

    def ring_pt(t, w):
        c, s = _m.cos(t), _m.sin(t)
        return (w * (abs(c) ** exp) * (1 if c >= 0 else -1), w * (abs(s) ** exp) * (1 if s >= 0 else -1))

    rings = [(0.30, 0.700), (0.40, 0.690), (0.58, 0.662), (0.76, 0.615)]      # (y, half-width)
    verts, uvs = [], []
    for ri, (y, w) in enumerate(rings):
        for i in range(seg + 1):
            t = 2 * _m.pi * i / seg
            x, z = ring_pt(t, w)
            verts.append([round(x, 5), y, round(z, 5)])
            uvs.append([round(i / seg * 2.0, 5), round(ri / (len(rings) - 1) * 0.45, 5)])
    faces = []
    stride = seg + 1
    for r in range(len(rings) - 1):
        for i in range(seg):
            b, t = r * stride + i, (r + 1) * stride + i
            faces.append([b, t, t + 1])
            faces.append([b, t + 1, b + 1])
    top_c = len(verts)
    verts.append([0.0, 0.845, 0.02])
    uvs.append([1.0, 0.45])
    top0 = (len(rings) - 1) * stride
    for i in range(seg):
        faces.append([top_c, top0 + i + 1, top0 + i])
    # smooth normals from faces
    nrm = np.zeros((len(verts), 3))
    V = np.array(verts, dtype=float)
    for f in faces:
        fn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        for vi in f:
            nrm[vi] += fn
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    ln[ln == 0] = 1.0
    return dict(id=0, name="Dhaka topi", part="Head", texture="acc_dhaka_topi.png",
                tint=list(tint), verts=verts, normals=np.round(nrm / ln, 4).tolist(),
                uvs=uvs, faces=faces)


def build(spec_path, out_root=None):
    spec = json.load(open(spec_path))
    out = os.path.join(out_root or os.path.join(ROOT, "assets", "avatars"), spec["name"])
    os.makedirs(out, exist_ok=True)
    content = composite.roblox_content_dir()
    colors = {k: hex_rgb(v) for k, v in spec["body_colors"].items()}

    def template(asset, key):
        if not asset:
            return None
        if isinstance(asset, str) and os.path.exists(asset):      # your own template picture (.png)
            return open(asset, "rb").read()
        root = rbxm.load(fetch.fetch(asset))[0]
        return fetch.fetch(root.props[key])

    if spec.get("outfit"):        # clean painted clothes in the house style (see rbx/outfit.py)
        from rbx import outfit
        atlas = outfit.paint_atlas(dict(spec["outfit"], skin=spec["body_colors"]["head"]), scale=2)
    else:                          # real catalog shirt and pants
        atlas = composite.build_atlas(colors, template(spec.get("shirt"), "ShirtTemplate"),
                                      template(spec.get("pants"), "PantsTemplate"), scale=2)
    atlas.save(os.path.join(out, "body.png"))

    face = spec.get("face")
    if isinstance(face, str) and os.path.exists(os.path.join(ROOT, face)):          # local image file
        save_image(os.path.join(ROOT, face), os.path.join(out, "face.png"))
    elif isinstance(face, str):
        save_image(os.path.join(ROOT, "assets", "generated", "faces", "neutral.png"), os.path.join(out, "face.png"))
    elif face:
        root = rbxm.load(fetch.fetch(face))[0]
        decal = root if root.class_name == "Decal" else root.find("Decal")
        save_image(fetch.fetch(decal.props["Texture"]), os.path.join(out, "face.png"))
    else:
        save_image(os.path.join(content, "textures", "face.png"), os.path.join(out, "face.png"))

    parts = {}
    for name, d in R6.items():
        if d["mesh"]:
            m = parse_mesh(open(os.path.join(content, "avatar", "meshes", d["mesh"] + ".mesh"), "rb").read())
            tex = "body.png"
        else:
            m = parse_mesh(open(os.path.join(content, "avatar", "heads", "head.mesh"), "rb").read())
            tex = "face.png"
        parts[name] = dict(center=d["center"], pivot=d["pivot"], parent=d["parent"], texture=tex, **geo(m))
    parts["Head"]["color"] = colors["head"]

    accessories = []
    for aid in spec.get("accessories", []):
        root = rbxm.load(fetch.fetch(aid))[0]
        handle = root.find(name="Handle")
        att = next((c for c in handle.children if c.class_name == "Attachment"), None)
        if att is None or att.name not in ATTACH:
            print("  ! accessory %s: unsupported attachment %s, skipped" % (aid, att and att.name))
            continue
        part, anchor = ATTACH[att.name]
        apos, arot = att.props.get("CFrame", ((0, 0, 0), rbxm.IDENT))
        sm = handle.find("SpecialMesh")
        if sm is not None:
            mesh_ref, tex_ref = sm.props["MeshId"], sm.props.get("TextureId")
            scale, offset = sm.props.get("Scale", (1, 1, 1)), sm.props.get("Offset", (0, 0, 0))
            tint = sm.props.get("VertexColor", (1, 1, 1))
        else:  # MeshPart handle
            mesh_ref, tex_ref = handle.props["MeshId"], handle.props.get("TextureID")
            size, init = handle.props.get("size") or handle.props.get("Size"), handle.props.get("InitialSize")
            scale = tuple(s / i for s, i in zip(size, init)) if size and init else (1, 1, 1)
            offset, tint = (0, 0, 0), (1, 1, 1)
        try:
            m = parse_mesh(fetch.fetch(mesh_ref))
        except Exception as e:
            print("  ! accessory %s (%s): %s, skipped" % (aid, root.name, str(e)[:80]))
            continue
        # handle frame = partFrame * anchor * inverse(attachment frame)
        Rinv = np.array(arot).reshape(3, 3).T
        shift = np.array(anchor) - Rinv @ np.array(apos)
        g = geo(m, scale=scale, offset=offset, rot=Rinv.reshape(9), shift=shift)
        tex = None
        if tex_ref:
            tex = "acc_%d.png" % aid
            save_image(fetch.fetch(tex_ref), os.path.join(out, tex))
        accessories.append(dict(id=aid, name=root.name, part=part, texture=tex, tint=list(tint), **g))
        print("  accessory %-28s -> %s  (%d verts, mesh v%s)" % (root.name, part, len(m["verts"]), m["version"]))

    if spec.get("topi"):                                       # Nepali dhaka topi (see NEPALI_TOWN.md)
        topi = spec["topi"] if isinstance(spec["topi"], dict) else {}
        accessories.append(_topi_accessory(topi.get("tint", [1.0, 1.0, 1.0])))
        save_image(os.path.join(ROOT, topi.get("texture", "assets/textures/dhaka_topi.png")),
                   os.path.join(out, "acc_dhaka_topi.png"))
        print("  accessory Dhaka topi -> Head")

    with open(os.path.join(out, "avatar.json"), "w") as f:
        json.dump(dict(name=spec["name"], rig="R6", height=spec.get("height", 1.0), parts=parts, accessories=accessories), f)
    print("built avatar '%s' -> %s" % (spec["name"], out))


ACCESSORY_TYPES = {8, 41, 42, 43, 44, 45, 46, 47}     # hat, hair, face, neck, shoulder, front, back, waist


def from_user(username, name=None):
    """Write avatars/<name>.json from what a Roblox account is currently wearing (public data), then build it.
    Body shape is always the classic R6 blocks; bundle body parts and animated heads are ignored."""
    import urllib.request

    def call(url, body=None):
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        return json.loads(urllib.request.urlopen(req, timeout=30).read())

    hit = call("https://users.roblox.com/v1/usernames/users", {"usernames": [username], "excludeBannedUsers": False})["data"]
    if not hit:
        sys.exit("No Roblox user named %r" % username)
    uid = hit[0]["id"]
    av = call("https://avatar.roblox.com/v2/avatar/users/%d/avatar" % uid)
    c3 = av.get("bodyColor3s") or {}
    col = lambda k: "#" + (c3.get(k) or "F5CDB0").lstrip("#")
    spec = dict(name=(name or username).lower(), source_user=hit[0]["name"],
                body_colors=dict(head=col("headColor3"), torso=col("torsoColor3"), left_arm=col("leftArmColor3"),
                                 right_arm=col("rightArmColor3"), left_leg=col("leftLegColor3"), right_leg=col("rightLegColor3")),
                shirt=None, pants=None, face="assets/generated/face_cartoon.png", accessories=[])
    skipped = []
    for a in av.get("assets", []):
        t = a["assetType"]["id"]
        if t == 11:
            spec["shirt"] = a["id"]
        elif t == 12:
            spec["pants"] = a["id"]
        elif t in ACCESSORY_TYPES:
            spec["accessories"].append(a["id"])
        elif t not in (48, 50, 51, 52, 53, 54, 55, 56, 61, 78):      # animations and emotes are not relevant
            skipped.append(a["assetType"]["name"])
    path = os.path.join(ROOT, "avatars", spec["name"] + ".json")
    json.dump(spec, open(path, "w"), indent=2)
    print("wrote %s (%d accessories; not used: %s)" % (path, len(spec["accessories"]), ", ".join(sorted(set(skipped))) or "nothing"))
    build(path)


if __name__ == "__main__":
    if sys.argv[1] == "--user":
        from_user(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        build(sys.argv[1])
