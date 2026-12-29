import json, urllib.request

ids = ["white_plaster_rough_01", "painted_plaster_wall", "roof_slates_02", "red_slate_roof_tiles_01",
       "clay_roof_tiles", "weathered_planks", "wood_planks", "dark_wooden_planks",
       "corrugated_iron", "rusty_corrugated_iron", "ganges_river_pebbles", "pebbles",
       "mossy_rock", "mossy_stone_wall"]
for a in ids:
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(
            f"https://api.polyhaven.com/files/{a}", headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
    except Exception as e:
        print(a, "ERR", e); continue
    out = []
    for mp in ("Diffuse", "nor_gl", "Rough", "arm", "AO"):
        if mp in d and "2k" in d[mp]:
            fmt = "jpg" if "jpg" in d[mp]["2k"] else list(d[mp]["2k"])[0]
            url = d[mp]["2k"][fmt]["url"]
            out.append(f"{mp}:{fmt}:{d[mp]['2k'][fmt].get('size', '?')//1024}KB")
    print(a, "|", ", ".join(out))
