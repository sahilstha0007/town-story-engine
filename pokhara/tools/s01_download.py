import json, os, sys, urllib.request

TEX = os.path.expanduser("~/town-story-engine/assets/textures")
FAMS = [
    # kind, polyhaven id, maps  (col = Diffuse, nrm = nor_gl, rough = Rough)
    ("plaster",    "white_plaster_rough_01", ("Diffuse", "nor_gl", "Rough")),
    ("rooftile",   "roof_slates_02",          ("Diffuse", "nor_gl", "Rough")),
    ("terracotta", "clay_roof_tiles",         ("Diffuse", "nor_gl", "Rough")),
    ("woodplank",  "weathered_planks",        ("Diffuse", "nor_gl", "Rough")),
    ("tin",        "corrugated_iron",         ("Diffuse", "nor_gl", "Rough")),
    ("pebbles",    "ganges_river_pebbles",    ("Diffuse", "nor_gl", "Rough")),
    ("moss_stone", "mossy_rock",              ("Diffuse", "nor_gl", "Rough")),
]
SUFFIX = {"Diffuse": "_col.jpg", "nor_gl": "_nrm.jpg", "Rough": "_rough.jpg"}
UA = {"User-Agent": "Mozilla/5.0 (pokhara texture fetch)"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120)

meta = {}
for kind, asset, maps in FAMS:
    meta[kind] = asset
    d = json.load(get(f"https://api.polyhaven.com/files/{asset}"))
    for mp in maps:
        url = d[mp]["2k"]["jpg"]["url"]
        out = os.path.join(TEX, kind + SUFFIX[mp])
        if os.path.exists(out) and os.path.getsize(out) > 10000:
            print("skip", kind, mp)
            continue
        with get(url) as r, open(out, "wb") as f:
            f.write(r.read())
        print("got", kind, mp, os.path.getsize(out) // 1024, "KB")

json.dump(meta, open(os.path.join(TEX, "_s01_sources.json"), "w"), indent=1)
tot = sum(os.path.getsize(os.path.join(TEX, k + s)) for k, _, maps in FAMS for s in SUFFIX.values())
print("raw total MB", round(tot / 1e6, 1))
