"""Turn the Blender audit JSON into the workspace measurement report."""
import json

SRC = "/home/sahil/town-story-engine/pokhara/tmp/audit/pokhara_audit.json"
DST = "/home/sahil/town-story-engine/pokhara/notes/MEASURE_2026-12-29.md"
JSON_DST = "/home/sahil/town-story-engine/pokhara/notes/measure_2026-12-29.json"
d = json.load(open(SRC))
order = ["pokhara_ambience", "pokhara_bench", "pokhara_city", "pokhara_lakeside", "pokhara_maidan",
         "pokhara_pagoda", "pokhara_rooftop", "pokhara_sarangkot", "pokhara_seti", "pokhara_stall",
         "pokhara_village"]
S = {n: n.replace("pokhara_", "") for n in order}
KIND = dict(textured="PBR texture", shader="procedural shader", flat="flat colour")
L = []
A = L.append

A("# Pokhara 2.5D place — measured baseline (2026-12-29)\n")
A("Measured by building every set headlessly in Blender 4.3 (`measure_sets.py` → `measure_2026-12-29.json`),")
A("before any redesign: geometry counts, world bounding box, per-material world-space surface area, and the")
A("share of visible surface that is an image texture / a procedural shader / a flat colour. No renders")
A("involved, so the numbers are exact for the current code (S00 + S01 working tree; each set's own look).\n")

A("## 1. Sets at a glance\n")
A("| set | look | objects | tris | bbox x E-W (m) | bbox y N-S (m) | height z (m) | surface m² | PBR texture m² (%) | procedural m² | flat colour m² (%) |")
A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
tot = dict(o=0, t=0, a=0, x=0, s=0, f=0)
for n in order:
    r = d[n]
    if "error" in r:
        A(f"| {S[n]} | ERROR {r['error']} |")
        continue
    b = r["bbox"]
    tot["o"] += r["objects"]; tot["t"] += r["tris"]; tot["a"] += r["total_area"]
    tot["x"] += r["textured_area"]; tot["s"] += r["shader_area"]; tot["f"] += r["flat_area"]
    A(f"| {S[n]} | {r['look']} | {r['objects']:,} | {r['tris']:,} | {b['size'][0]} | {b['size'][1]} | {b['size'][2]} | "
      f"{r['total_area']:,.0f} | {r['textured_area']:,.0f} ({r['textured_pct']:.0f} %) | {r['shader_area']:,.0f} | "
      f"{r['flat_area']:,.0f} ({100 * r['flat_area'] / r['total_area']:.0f} %) |")
A(f"| **total** | | **{tot['o']:,}** | **{tot['t']:,}** | | | | **{tot['a']:,.0f}** | **{tot['x']:,.0f} ({100 * tot['x'] / tot['a']:.0f} %)** | "
  f"**{tot['s']:,.0f}** | **{tot['f']:,.0f} ({100 * tot['f'] / tot['a']:.0f} %)** |\n")

A("## 2. Water bodies (horizontal water planes found)\n")
A("| set | water material | area m² | x span (m) | y span (m) | size x × y (m) | material |")
A("|---|---|---:|---|---|---|---|")
for n in order:
    r = d[n]
    if "error" in r:
        continue
    for p in r["planes"]:
        mat = p["material"].lower()
        if "lake" in mat or "river" in mat:
            x0, x1 = p["x"]; y0, y1 = p["y"]
            k = r["materials"][p["material"]]["kind"]
            A(f"| {S[n]} | {p['material']} | {p['area']:,.0f} | {x0} … {x1} | {y0} … {y1} | {x1 - x0:.1f} × {y1 - y0:.1f} | {KIND[k]} |")
A("")

A("## 3. What is still flat colour, per set (top 6 flat materials by area)\n")
A("| set | flat m² | top flat-colour surfaces (m²) |")
A("|---|---:|---|")
for n in order:
    r = d[n]
    if "error" in r:
        continue
    flats = [(k, v["area"]) for k, v in r["materials"].items() if v["kind"] == "flat"]
    flats.sort(key=lambda kv: -kv[1])
    top = ", ".join(f"`{k}` {a:,.0f}" for k, a in flats[:6])
    A(f"| {S[n]} | {r['flat_area']:,.0f} | {top} |")
A("")

A("## 4. Biggest flat-colour families across the whole place (m², summed over sets)\n")
agg = {}
for n in order:
    r = d[n]
    if "error" in r:
        continue
    for k, v in r["materials"].items():
        if v["kind"] == "flat":
            agg[k] = agg.get(k, 0.0) + v["area"]
A("| material | area m² |")
A("|---|---:|")
for k, a in sorted(agg.items(), key=lambda kv: -kv[1])[:24]:
    A(f"| `{k}` | {a:,.0f} |")
A("")

A("## 5. Read-out\n")
A("- 11 sets, ~480k triangles; geometry is cheap everywhere except `bench` (200k tris), so realism costs")
A("  materials, light and a few hero meshes rather than polycount.")
A("- Image-textured share: `sarangkot` 85 %, `city` 76 %, `ambience` 74 %, `seti` 72 %, `pagoda` 55 %, `maidan` 53 %,")
A("  `bench` 46 %, `lakeside` 39 %, `rooftop` 38 %, `village` 37 %, `stall` 32 %. The S00 box-projected PBR")
A("  families lifted the block-material sets; the low ones are low because their visible area is flat-coloured")
A("  foliage, terraces, skyline cards and props (see tables 3–4).")
A("- All water planes except `amb_lake` are still the old flat `lake` material (no depth gradient, no roughness")
A("  breakup); `city` and `sarangkot` have no lake plane at all; `rooftop`'s lake is only 140 × 34 m (4,760 m²).")
A("- Next step: build the upgrades in Blender (bpy) in section order — S01 textures, S03/S04 lake + water, S05 Bullet,")
A("  S06 houses, S07 grass, S08 boats, S09 ground, S11 props, S15 set-specific props — re-running `measure_sets.py`")
A("  after each section to watch texture share rise and flat area fall.\n")

open(DST, "w", encoding="utf8").write("\n".join(L) + "\n")
json.dump(d, open(JSON_DST, "w"), indent=1)
print("wrote", DST, len(L), "lines")
print("\n".join(L[:42]))
