# Nepali Town — research and build spec

Date: 2026-12-15 · Project: Town Story Engine (`/home/sahil/town-story-engine`, WSL Debian)

Goal: a full Nepali environment for the same story niche as the existing clips
(absurd relatable daily-life loops — "one more game", "five minutes away",
Huss Huss Town chaos), but with Nepali characters, dress, sets and props:
daily work/computer office, motorcycles, chowk/tea shops, homes, hill village.

Terminology fixes from research: **gunyu/gunyo** = women's wrap skirt only;
**pote** = glass-bead necklace; **istakot/aaskot** = waistcoat;
**Bhadgaunle topi** = plain black rigid cap (Bhaktapur), vs **Dhaka topi** =
patterned woven cap.

## 1. Nepali dress (research summary)

### Men — Daura Suruwal
- **Daura (labeda):** closed-neck, double-breasted tunic, wraps right-over-left,
  cloth ties (traditionally 8), 5 pleats (kalli); solid muted colours
  (white/off-white formal, pale blue/grey common).
- **Suruwal:** loose at hip/thigh, tapered snug at ankle, drawstring.
- **Istakot:** waistcoat over it. **Patuka:** long sash at waist.
- **Dhaka topi:** stiff brimless cap, creased top, multicolour geometric Dhaka
  cloth. **Bhadgaunle topi:** same silhouette, plain black, more formal.
- Daily reality: young urban men wear shirt+pants/tees daily; daura suruwal +
  topi is formal/festive (weddings, Dashain/Tihar, official, Topi Day 1 Jan),
  still daily for many older/rural hill men. Government/formal office =
  daura suruwal or suit + Dhaka topi; private office = business casual.

### Women
- **Gunyu Cholo:** gunyu/fariya wrap skirt + chaubandi cholo wrap blouse
  (tied at 4 places), patuka waist sash, majetro shawl. Hill-Hindu
  coming-of-age garment (~age 7); not urban daily wear now.
- **Sari + cholo:** formal/festive default; red = marriage/fortune (Teej).
- **Kurta suruwal:** everyday urban — long tunic over trousers/leggings +
  dupatta scarf. Students add jeans/sneakers.
- Jewellery/marital markers: **pote** green beads + gold **tilhari** pendant =
  married Hindu woman; sindoor in hair parting; phuli nose stud; bulaki septum
  pendant (older hill/far-west); sirbandi gold forehead ornament (festive).
- **Newari Haku Patasi:** black sari-wrap, broad red border, fitted blouse,
  white/red patuka. Men: tapalan tunic + suruwal + bhadgaule topi.
- **Tamang:** black/red blouse, blue-red striped fariya, yellow patuka.
  **Gurung/Magar:** velvet makhmali cholo, pleated fariya, ghalek diagonal
  chest sash. **Limbu/Rai:** mekhli Dhaka-cloth dress, phai yellow sash.
  **Sherpa:** bakhu/chuba wrap robe, pangden striped apron (married women).

### Instantly-readable Nepali markers
- **Dhaka pattern:** tiny stepped diamonds, zigzags, crosses, temple/elephant
  motifs; traditional black/white/red/orange (Palpali adds yellow, Purbeli
  green/blue). At blocky scale use tiny repeating diamonds/zigzags on topi,
  blouse, vest.
- Palette: crimson red + deep blue (flag), marigold orange-yellow.
- **School uniform** (school-specific, no national colour): white/sky-blue
  shirt + navy/grey pants or pleated skirt, tie+belt; girls two plaits.
- **Festive:** new clothes for Dashain/Tihar; red tika + jamara sprig behind ear.

Sources: https://nepal-tourism.com/blog/traditional-nepali-dress ·
https://imp-art.org/articles/chaubandi-and-daura ·
https://www.insidehimalayas.com/nepali-mans-traditional-dress-explained ·
https://en.wikipedia.org/wiki/Dhaka_topi ·
https://english.onlinekhabar.com/major-ethnic-costumes-of-nepal.html ·
https://globalinch.org/craft/traditional-dhaka-cloth-weaving/

Skin/hair: Nepal has 100+ ethnic groups; do not map one skin tone/face to one
ethnicity. Vary tone individually (light tan → olive → brown), independent of
costume. Hair: boys short crop, girls long/two plaits (school rules); adults
vary length/style/greying individually — no caricature features.

## 2. Character specs (buildable R6)

| # | Character | Dress (head→toe) | Build route |
|---|-----------|------------------|-------------|
| A | Young office man (computer job) | short black side-part hair, light-blue/white long-sleeve shirt, navy/grey trousers, black shoes. Festive variant: off-white daura suruwal + dark istakot + Dhaka topi | painted outfit (shirt/buttons); daura = new paint style |
| B | Young woman shopkeeper/student | centre-part long dark hair ponytail/braid, printed kurti tunic (teal/maroon/mustard), contrasting trousers, painted dupatta diagonal band, sandals, painted bangles. No sindoor/tilhari | painted outfit + dupatta band (new paint or texture-paint) |
| C | Newari older woman | bun with grey streaks, black blouse, black sari-wrap with broad red border + red-bordered diagonal pallu panel, white/red patuka, pote + tilhari painted at chest, phuli stud | dress/skirt painted + post-build texture paint (border, patuka, necklace) — Prashna method |
| D | Hill farmer man (older) | Dhaka topi (or plain Bhadgaunle), faded off-white daura, charcoal istakot vest (painted V-opening), patuka sash band, suruwal trousers, sandals | new `daura` paint style + slacks + topi accessory |

## 3. Engine mapping (audited 2026-12-15)

- Painted outfits (`rbx/outfit.py`): tops `sweater/hoodie/tee/stripes/jacket/
  shirt_tie/suit/dress/santa`, bottoms `jeans/slacks/shorts/skirt`. Post-build
  `body.png` texture painting is the established route for borders/patterns
  (Prashna polka dots, Sahil henley buttons) — rebuild order: build → deform →
  widen → paint → render (built-only edits are lost on plain rebuild).
- New paint styles needed: `daura` (closed neck, diagonal wrap line + tie
  buttons, patuka waist band, patterned hem, long sleeves), `gunyu` (blouse +
  diagonal sash band + patuka band) — or texture-paint only.
- **Topi is the hard piece:** no hat props exist; `accessories` in a spec are
  Roblox catalog ids. Options: (1) search the free-model catalog for a topi/hat
  (`tools/find_models.py`) and convert, (2) custom accessory mesh in the built
  asset, (3) Blender-primitive topi as a picture-only prop for thumb renders
  (Sahil bag/watch method, SAHIL.md §7). Paint the Dhaka diamond pattern as the
  accessory texture in options 1–2.
- No computer/motorcycle/helmet/kettle props yet (`bike` = bicycle). New props
  follow `proplib.Kit` (box/cyl/sphere/torus) + register in `BUILDERS` and
  `bounce/core/propinfo.py` (size/hand/surface metadata).
- Sets: `_brick_mat()` already parameterised (Newari red brick = colour
  change); house/gable patterns from `_driveway_set`; new sets drop in as
  `bounce/render/setlib/<name>.py` `build(rng, lk)` + `<name>.json` metadata
  (use/look/surface/stage), discovered automatically by `sets.build`/`setinfo`.

## 4. Nepali town environment (research summary)

Blocky-model rule: exaggerate silhouettes, flat colours; carved detail becomes
repeated thin boxes (ankhi jhyal = protruding dark-timber box + lattice strips).

- **Kathmandu Valley streetscape:** tall narrow 2–4-storey red-brick Newari
  houses in continuous rows, dark timber windows/doors, clay-tile roofs (tin on
  newer), central projecting **ankhi jhyal** lattice window, torana over the
  door. **Chowk** squares with tiered pagoda mandirs and white stupas (dome +
  harmika + gold spire, Eyes of Buddha). **Hiti/dhunge dhara:** stone spout
  over a sunken basin. **Prayer flags:** blue-white-red-green-yellow order.
  Pipal tree in a round brick planter, leaning electric poles, tangled wires.
- **Rural hills:** 2-storey mud-brick houses, red-ochre lower / whitewashed
  upper, stone-slate or tin roofs, terraced fields (green in monsoon, gold at
  harvest, one band flooded), water-mill by the stream, cable suspension bridge.
- **Everyday places/props:** **chiya pasal** (kettle on stove, small glasses,
  plastic chairs), **momo** steamer stacks + red chutney, **kirana pasal**
  shutter shops with packet shelves, school building, office with computer
  desks, home kitchen (**silauta** grinding stone + lohoro, **gagri** water
  pots, thali, gas stove), **aangan** courtyard (tulasi pedestal, tap, washing
  line), living room (takhat low seating, TV, photo shelf).
- **Transport:** commuter **motorcycles** (rider helmet; pillion often
  helmetless — a recognisable contrast), scooters, bicycles, **safa tempo**
  electric three-wheelers, microbuses; on foot a bamboo **doko** with **namlo**
  forehead strap; black umbrella in monsoon.
- **Signage (Devanagari):** चिया पसल, किराना पसल, मम, विद्यालय, कार्यालय.
  Rendered as PIL textures (`tools/make_np_assets.py`, Noto Sans Devanagari in
  `assets/fonts/`) — Blender text objects don't shape Devanagari reliably.
- **Details:** Dashain kites + bamboo ping swing, Tihar diyo lamps + marigold
  garlands, rooftop black water tanks + satellite dishes, load-shedding legacy
  props (candle/tuki, inverter box — ended 2018, don't present as routine).
- **Backdrop/palette:** layered ridges, snow-peak cones north on clear
  mornings; brick red `#9E3B2E`, ochre `#C07A2E`, timber `#5B3A26`, crimson
  `#A61C24`, marigold `#F39C12`, whitewash `#F2EDE4`, slate `#6B7280`, tin
  `#9AA7B4`, terrace green `#5CA653`.

Sources: UNESCO Kathmandu Valley https://whc.unesco.org/en/list/121 ·
Newar architecture https://en.wikipedia.org/wiki/Newar_architecture ·
Dhunge dhara https://en.wikipedia.org/wiki/Dhunge_dhara ·
middle-hill houses https://factsanddetails.com/south-asia/Nepal/Life_Nepal/entry-7845.html ·
tea culture https://nepalina.com/blogs/foods-restaurants/nepali-tea-culture-explained ·
momo https://www.smithsonianmag.com/travel/a-history-of-momo-the-dumpling-that-defines-nepali-cuisine-180988395 ·
silauta https://myrepublica.nagariknetwork.com/news/silauto-for-preserving-traditional-tastes ·
safa tempo https://www.cen.org.np/uploads/doc/public-transportation-in-kv-maya-factsheet-4-60b9e4406ee31.pdf ·
rooftop tanks https://kishanpipe.com.np/blog/water-tank-placement-in-nepal ·
load-shedding ends 2018 https://kathmandupost.com/national/2019/02/15/kulman-ghising-the-gave-us-light

## 5. Built (2026-12-15)

**Sets** (`bounce/render/setlib/np_*.py` + `.json`, auto-discovered):
- `np_chowk` — brick house row + ankhi jhyal, chiya pasal (sign, kettle, momo
  steamer, plastic chairs), kirana shutter shop, hiti, pipal, stupa, pagoda
  mandir, prayer flags, sagging wires, parked motorcycles, safa tempo, zebra road.
- `np_office` — cutaway office: two computer desks facing centre, office chairs,
  notice board/clock/calendar/window-bars, ceiling fan, printer, dispenser, inverter.
- `np_home` — courtyard home: cutaway interior (kitchen: silauta, gagri, tap,
  stove, spice shelf; living: takhat, TV console, photo shelf), tulsi pedestal,
  washing line, firewood, boundary wall with open gateway (front wall is a
  cutaway so interiors read from courtyard shots).
- `np_village` — hill village: stone slate-roof + mud ochre/white tin-roof houses
  with drying maize, rising terraces (one flooded), snow peaks, stream + water
  mill paddle wheel, suspension bridge with prayer flags.
- `np_basantapur` (2026-12-15 pt.2) — Durbar Square: Kasthamandap timber
  pavilion, tiered Taleju-style temple, Kumari Ghar (carved windows, sign),
  statue column, pigeon flock, fruit cart + tea stall, prayer flags.
- `np_mandir` — temple courtyard: pagoda temple on stepped platform (torana
  marigolds, diya niches), entrance torana with hanging bells, stone guardian
  lions, mini shrines, bell pavilion, lotus pond, offering stall.
- `np_himal` — base camp (look: aerial): huge close snow peaks, stone lodge
  (चिया घर sign, warm windows), white chorten with Eyes, mani wall, flag pole,
  cairns, grazing **yaks** (new `yak` prop).
- `np_pahad` — hill viewpoint: gravel platform, layered ridges falling north
  with a tiny far village, snow peaks, terraced west slope, mini pagoda shrine,
  pine slope, पहाड दृश्य sign, bench, tea cart.

**Props** (`bounce/render/proplib.py` + `bounce/core/propinfo.py`):
`computer`, `motorcycle`, `kettle`, `momo_steamer`, `plastic_chair(_red)`,
`doko`, `gagri`, `silauta`, `topi`, `helmet`, `safa_tempo`, `yak`.

**Outfits/build:** new paint styles `daura` (wrap line + tie buttons + patuka
waist) and `kurtha` (V-neck + diagonal sash + patuka) in `rbx/outfit.py`;
`topi` spec key in `build_avatar.py` (Dhaka-pattern texture
`assets/textures/dhaka_topi.png`, tintable — dark tint = plain Bhadgaunle look);
signs in `assets/signs/`.

**Cast** (specs `avatars_classic/`, built assets `assets/avatars_classic/`):
`aakash`, `aakash_topi`, `hari`, `rita`, `gita` — faces/expressions by
`tools/make_np_faces.py`, builds by `tools/build_np_characters.py` (hair
deforms + texture paints; note `body.png` is 2048×1024 — paint in actual size).
Verified 2026-12-15 with sheet renders in all four sets
(`bounce/scenes/npshow.py` / `npcast.py`, outputs in `bounce/out/np_*_cast*/`).

**Story angles (same niche, Nepali daily life):** "म नजिकै छु" (I'm nearby —
stuck at the chowk while the friend finishes tea + a momo plate); office
"one more episode" on the computer; load-shedding-era candle/inverter gag
(historical); Dashain kite + new topi; monsoon umbrella vs doko in the rain;
"last piece of sel roti" kitchen loop; tempo/bike "five minutes away" in traffic.

## 5b. Batch 2 (2026-12-15 pt.2): more places, elements, cast

Second research pass (places + props/dress) added:

**Sets:** `np_school` (assembly ground, exact double-pennant Nepal flag mesh —
crimson `#DC143C`, blue `#003893`, crescent + 12-ray sun aligned per the
constitution construction; Saraswati shrine, bicycle lean-to, tap row, ping),
`np_pokhara` (Phewa Lake, Tal Barahi island, twin-prong Machhapuchhre — built
as two cones with a notch, not a generic cone — doongas, paragliders, Lakeside
cafes), `np_bhaktapur` (Nyatapola 5 plinths + guardian pairs wrestlers →
elephants → lions → griffins → goddesses, Bhairavnath, Peacock Window lattice
fan, Pottery Square kick-wheels/drying rows/kiln, Dattatreya), `np_buspark`
(terminal counters, nose-in buses, microbus, safa tempo rank, traffic booth —
navy/white, not white-glove Indian style; porter dokos, luggage, seated
passengers), `np_lumbini` (Maya Devi temple over brick foundation grid,
Ashoka pillar, sacred pond, Bodhi tree with cloth strips + meditators,
prayer-wheel row, shoe rack, distant monastery silhouettes), `np_chitwan`
(Terai: sal forest + Siwalik ridge, Narayani river + sandbars, mustard field,
sugarcane rows, Tharu houses with painted wall panels + hand pump, safari
jeep, grazing rhino, distant elephant silhouette background-only).

**Props added:** `prayer_wheel`, `madal` (black khari circle), `sarangi`,
`khukuri`, `backpack`, `boat` (doonga, painted rim), `rickshaw`, `bus`, `jeep`,
`stethoscope`, `ping` (linge ping at true ~6 m scale, poles lashed at top),
`kite` (changa), `paraglider`, `rhino`, `sel_roti`, `thukpa_bowl`, `lattai` spool.
Madal, boat rim, and ping were refined from research after first build.

**Cast added:** `sujata` (Sherpa lodge owner — maroon bakhu, pangden apron
texture-painted in a documented-palette variant sequence black→indigo→
turquoise→white→green→yellow→red→purple, coral/turquoise bead necklace),
`kamala` (Gurung weaver — maroon makhmali cholo, black ghalek with gold-dot
texture paint, blue patuka, long fariya), `suraj`/`sita` (school students —
sky-blue shirt + navy tie/slacks or below-knee skirt, per the common
sky-blue/navy school pattern; no national uniform colour exists).
All with custom faces + 6 expressions (`tools/make_np_faces.py` now 8 characters).

**Festival reuse kit (props ready):** ping swing, changa kite + lattai, diyo
rows (mandir niches), marigold garlands (basantapur/mandir builders), Teej red
look via `rita`-style kurtha recolour specs if needed.

Sensitive-place handling (research): no cremation ghats; Tal Barahi/Maya Devi
kept exterior-only; Nyatapola action on plaza/stairs, not sanctum; wildlife
mid/background only, elephant distant silhouette with no rider/howdah.

## 6. Limits / next steps
- Portrait framing is narrow: shops/desks only enter frame when actors are
  staged near them (plan `place`/`x` offsets) or in wide/orbit shots.
- Topi is a fixed accessory: no versions without it for hari/aakash_topi
  (use hair variants if a bare-headed shot is needed).
- Signs are texture boards facing +y (default camera); side/reverse angles
  will see plain backs — add mirrored boards if a story needs them.
- Snow peaks haze out in default shots; village establishing shots may want
  `look` overrides. Home interior props (kitchen/living) read best with
  actors staged inside (front wall cutaway handles courtyard cameras).
