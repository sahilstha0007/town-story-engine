import json, os

TEX = os.path.expanduser("~/town-story-engine/assets/textures")
FAMS = [
    ("plaster", "white_plaster_rough_01"),
    ("rooftile", "roof_slates_02"),
    ("terracotta", "clay_roof_tiles"),
    ("woodplank", "weathered_planks"),
    ("tin", "corrugated_iron"),
    ("pebbles", "ganges_river_pebbles"),
    ("moss_stone", "mossy_rock"),
]
src = {}
for kind, asset in FAMS:
    files = [kind + s + ".jpg" for s in ("_col", "_nrm", "_rough")]
    src[kind] = dict(asset=asset, source=f"https://polyhaven.com/a/{asset}",
                     license="CC0 1.0", resolution="2K (2048x2048)", files=files)
json.dump(src, open(os.path.join(TEX, "_s01_sources.json"), "w"), indent=1)

p = os.path.join(TEX, "LICENSES.md")
cur = open(p, encoding="utf8").read()
marker = "## PBR families (S01"
if marker not in cur:
    lines = [cur.rstrip(), "", "## PBR families (S01, 2026-12-29) — Poly Haven, CC0 1.0 (https://polyhaven.com/license)",
             "2K JPEG (2048x2048); maps `_col` (Diffuse), `_nrm` (nor_gl), `_rough` (Rough); recompressed q88/q84 to 18.6 MB total.",
             "Source URLs: https://polyhaven.com/a/<asset> (manifest in `_s01_sources.json`).", ""]
    tot = 0
    for kind, asset in FAMS:
        sz = sum(os.path.getsize(os.path.join(TEX, kind + s + ".jpg")) for s in ("_col", "_nrm", "_rough"))
        tot += sz
        lines.append(f"- `{kind}_*` — {asset} — https://polyhaven.com/a/{asset} — CC0 1.0 — {sz/1e6:.1f} MB")
    lines.append(f"- total new: {tot/1e6:.1f} MB")
    open(p, "w", encoding="utf8").write("\n".join(lines) + "\n")
print(open(p, encoding="utf8").read())
