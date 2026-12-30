# Supporting Himalayas around Machhapuchhre — as seen from Pokhara (Phewa Lakeside)

Research note, 2026-12-30. Applies to the 3D 3D-Machhapuchhre backdrop in `bounce/render/setlib/himalaya.py` (`_RANGE_PTS`, `him_range`).

## What the real skyline contains

Viewer assumed at Phewa Lakeside (28.210 N, 83.956 E, lake ~750 m). Bearings are from true north, distances and
apparent elevation angles are straight-line approximations from published summit coordinates and heights;
treat them as ±1-2° / ±2 km, not survey data.

| Peak | Height | Bearing | Dist | Apparent elevation | Side of Machhapuchhre | Shape from Pokhara |
|---|---|---|---|---|---|---|
| Dhaulagiri I | 8167 m | 320° | ~71 km | 6.0° | far left, detached | distant white pyramid, outside a 32° portrait frame around Machhapuchhre |
| Annapurna South | 7219 m | 337° | ~37 km | 9.8° | 5° left | broad snow-and-rock wall, pink-orange at sunrise/sunset |
| Hiunchuli | 6441 m | 338° | ~34 km | 9.6° | 3.4° left | lower dark/rocky shoulder with snow gullies, crouches between Annapurna South and Machhapuchhre |
| Machhapuchhre | 6993 m | 342° | ~34 km | 10.6° | centre | nearest, sharpest, darkest/most detailed twin "fishtail" summit |
| Annapurna I | 8091 m | 343° | ~45 km | 9.3° | directly behind Machhapuchhre | hidden behind the Hiunchuli/Machhapuchhre front wall from Pokhara (only peeks out) |
| Annapurna III | 7555 m | 358° | ~42 km | 9.2° | 16° right | long snowy ridge with a sharp summit; main right-hand skyline feature |
| Gangapurna | 7454 m | 1° | ~44 km | 8.6° | 19° right | rounded snow dome/glacier flank next to Annapurna III |
| Annapurna IV | 7525 m | 19° | ~39 km | 10.0° | 37° right | part of the Annapurna II massif |
| Annapurna II | 7937 m | 25° | ~40 km | 10.2° | 43° right | big snow massif, highest-looking peak on the right |
| Lamjung Himal | 6983 m | 36° | ~41 km | 8.7° | 54° right | lower snowy pyramid beyond Annapurna II |
| Manaslu | 8163 m | 57° | ~70 km | 6.0° | 75° right | far-right distant giant, only in a wide panorama |
| Himalchuli | 7893 m | 69° | ~72 km | 5.7° | 87° right | far right, wide panorama only |

Left-to-right order: Dhaulagiri → Annapurna South → Hiunchuli → Machhapuchhre (Annapurna I hidden behind) →
Annapurna III → Gangapurna → Annapurna IV → Annapurna II → Lamjung Himal → Manaslu → Himalchuli.

## Key facts for the 3D backdrop

1. The supporting peaks are NOT low jagged teeth. From Pokhara every main peak (except the far Dhaulagiri/Manaslu
   skyline) subtends 8.6-10.2° above the horizon, against Machhapuchhre's 10.6°. Apparent-height ratio to
   Machhapuchhre: Annapurna South 0.93, Hiunchuli 0.91, Annapurna III 0.87, Gangapurna 0.82, Annapurna II 0.97,
   Annapurna IV 0.94, Lamjung 0.82.
2. Left of Machhapuchhre the skyline is a continuous high snowy wall (Annapurna South + Hiunchuli), not a gap.
3. Right of Machhapuchhre the main feature is Annapurna III / Gangapurna at +16° to +19° (within the hero portrait
   frame's right edge), a large snow ridge roughly 80-87% of Machhapuchhre's apparent height; Annapurna II/IV and
   Lamjung only enter the wider pan.
4. Because the Annapurnas sit farther back than Machhapuchhre (38-45 km vs 34 km) but at similar or greater true
   height, they look hazier, paler blue-pink, and slightly softer-edged than Machhapuchhre, which stays the crisp
   dark/white foreground massif. Early light hits Annapurna South and Machhapuchhre first (warm pink-gold).
5. Dhaulagiri (320°) and Manaslu (57°) are outside the ~32° horizontal FOV of the portrait hero shot; Dhaulagiri
   could only clip the far left of a wider pan.

## What the 3D set currently does (pass 6)

- World frame: hero camera at (0, -9, 3.6) looking toward (-40, -95, 22); Machhapuchhre summit (-360, 820) at
  world bearing about -41° and apparent elevation about 56°. Hero horizontal half-FOV is about 16.3°, so the frame
  spans roughly bearing -41° (Machhapuchhre at the left edge) to -9° (32° to the right of Machhapuchhre).
- `him_range` is a single procedural ridge at y = -1480, crests z = 256-462 m, x = -1560..+980
  (`_RANGE_PTS`). In the hero frame its visible slice sits at apparent elevation 14-17°, i.e. about 0.25-0.30 of
  Machhapuchhre's apparent height. Real supporting peaks in that same slice should be about 0.8-0.9 of Machhapuchhre's
  apparent height (and separated by name: Annapurna South/Hiunchuli left, Annapurna III/Gangapurna right).
- Bearing alignment is roughly right (the ridge spans the correct right-hand skyline), but the scale, layering and
  named silhouettes are not: it reads as distant small peaks instead of the high Annapurna wall around the peak.

## Sources

- Nepal Tourism Board, Pokhara / mountain views: https://ntb.gov.np/pokhara , https://ntb.gov.np/mountain-views
- Himalayan Masters, Annapurna mountain view from Pokhara: https://himalayan-masters.com/annapurna-mountain-view-from-pokhara
- Pokhara Guide, mountains visible from Pokhara: https://pokharaguide.com/guides/mountains-visible-from-pokhara/
- Pokhara Paragliding, Annapurna range peak by peak: https://www.pokhara-paragliding.com/blog/which-himalayan-peaks-you-see-from-a-pokhara-flight/
- Annapurna I hidden behind Hiunchuli from Pokhara: http://amazing-world-in-pictures.com/free-annapurna-pictures-2.html
- Machhapuchhre location/visibility: https://pokharalakeside.com/machapuchare-fishtail-mountain , https://magicalnepal.com/blog/machhapuchhre
- Trekking Nepal Pokhara, Annapurna III / panorama list: https://treksnepalpokhara.com/tour/world-peace-pagoda-hike
