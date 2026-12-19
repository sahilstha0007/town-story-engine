# Monster — the horror clown (final monster)

Date: 2026-12-15 · Project: Town Story Engine (`/home/sahil/town-story-engine`, WSL Debian)

The final monster is a **Joker-style horror clown** (original design in
Hollywood-horror colours, not a copy of any copyrighted character):
white face paint, huge red grin stretched to the cheeks, dark manic eye
makeup, green slicked hair, purple suit with green waistcoat and bowtie,
white gloves, oversized red shoes, and a red balloon on a string — looming
in a dark circus backdrop with string lights. Built procedurally in
Blender, rendered solo at **scale 1.5** (≈9.3 studs tall — clearly bigger
than the ~5.6-stud human characters).

Final picture: `monster.png` in the Windows Default Project folder;
repo render `bounce/out/thumbs/monster_horrorclown.png` (gitignored) via
`bounce/tools/horrorclown_render.py`.

Earlier monster directions tested and superseded per user feedback:
cute "Gumbo" (deleted), flower-head `demogorgon`, glowing `ghost`
skeleton girl, tall shadow figure, hunched silhouette, bulky `brute`,
and the dark `ghostdread` — all builders remain in `scarymonster.py` (§3).

---

## 1. Builder: `bounce/render/scarymonster.py` — `horrorclown` variant

```python
import scarymonster
objs = scarymonster.build("horrorclown", loc=(0, 0, 0), scale=1.5)
```

Faces +Y, feet at z=0. Materials via `_mat` (sRGB→linear in the module):

| Part | Shape / position (pre-scale, studs) |
|---|---|
| Legs + shoes | dark-purple suit legs; **oversized glossy red clown shoes**: flattened ellipsoid + toe ball + black sole box + heel box per foot |
| Pelvis + torso | purple suit: tapered torso cylinder + chest ellipsoid; jacket tails behind the legs |
| Waistcoat + shirt | green waistcoat panel proud of the chest front; white shirt triangle (4-sided cone, point down) over it |
| Bowtie + collar | red bowtie (knot sphere + tapered wings) at the neck front, white shirt collar torus |
| Arms | purple sleeves + white cuffs; **raised hand** (screen-left) with 5 long two-segment white fingers splayed up; lowered hand holding the balloon string, fingers hanging down; shoulder/elbow spheres smooth the joints |
| Balloon | dull red sphere (slightly deflated scale) + knot cone, string curve down to the lowered hand |
| Head | white face-paint sphere thrust slightly forward, white chin/jaw ellipsoid below |
| Hair | green slicked scalp + side locks + back mass (bald pale forehead), 3 small top spikes |
| Eyes | black eye-makeup ellipsoids (asymmetric sizes/heights) + white eyeballs + black pupils offset up-in (manic stare); heavy angled green brows |
| Nose | round glossy red ball |
| Grin | wide dark-red mouth ellipsoid + **painted smile extensions** (red boxes at the corners tilted up ~49°) + varied white teeth row + 2 corner tusks |

## 2. Solo render (dark circus stage)

Standalone Blender script `bounce/tools/horrorclown_render.py`
(run directly with the Blender binary, not via `bounce/run.py`):

```bash
/home/sahil/blender/blender -b --python bounce/tools/horrorclown_render.py -- <output.png>
```

Stage built in the script: burgundy striped back wall + angled side drapes,
circular stage floor, two sagging **string-light arcs** (emissive warm
bulbs + wire curves), fog volume (density 0.013) in the solo branch of the
scary stage code, lights = warm key point front-right (220) + cool fill +
red rim from behind-right + low front fill point (90) so the white face
reads in the dark. Camera low (z 3.4 → target z 4.6), lens 52, portrait
900×1200, Eevee. Check `WROTE` in the log before copying.

Environment fixes needed to run Blender in WSL (venv/path/libs) are in
[SAHIL.md](SAHIL.md) §2.

## 3. Other variants in the same module (kept in code)

- `demogorgon` — flower-petal head with tooth ring **and a face** (white
  eyes + angry brows above the mouth, petals behind as a mane).
- `ghost` — translucent glowing cyan skeleton girl (sari, ribs, tilak,
  wisps, ankle bells).
- `ghostdread` — scarier hunched ghost (void sockets, screaming mouth,
  hooked fingers, dark torn sari) rendered looming over Sahil + Prashna.
- `tall` — extremely tall thin shadow figure (asymmetric sockets, slanted
  grin, hooked claws reaching the floor).
- `hunch` — hunched moon-silhouette creature, fringe teeth, side profile.
- `brute` — bulky mighty brute (small sunk head, huge jaw, barrel chest,
  tiny hips, short thick legs, massive fists) — heavy-brute formula.

Re-render any with the all-variants stage script method (dark studio /
cyan ghost stage / bedroom corner / moon backlight / park).

## 4. Files

| File | What |
|---|---|
| `bounce/render/scarymonster.py` | all monster builders (horrorclown is final) |
| `bounce/tools/horrorclown_render.py` | solo clown render script (§2) |
| `monster.png` | final solo horror-clown picture (Windows Default Project folder) |

Discarded earlier monsters: cute "Gumbo" (`townmonster.py`, deleted) and
the demogorgon/ghost/tall/hunch/brute/ghostdread finals before it — their
builders (§3) remain above.

## 5. Verification (2026-12-15)

- Horror clown solo render viewed: white face paint with manic eyes and
  huge upturned red grin + teeth/tusks, green hair, purple suit with green
  waistcoat + white shirt + bowtie, raised claw-glove hand, balloon on a
  string in the lowered hand, oversized red shoes, string lights and
  striped backdrop readable in the dark.
- Folder check: our four final PNGs (`sahil.png`, `prashna.png`, `mona.png`,
  `monster.png`); unrelated files from other work in the same folder
  (e.g. `np-*.png`, `np2-*.png`) were left untouched throughout.

## 6. Known limits

- Static Blender creature for pictures — not an `anim.Scene` actor. For
  videos it needs a creatures.py-style driver or a rigged prop parent.
- Stylised blocky proportions match the human characters' toy look by
  design; facial features are primitive-built (painted-smile boxes,
  sphere eyes) rather than sculpted.
- `scale=` is uniform about `loc` (balloon/hand heights scale together).

## 8. Costume enhancement pass (2026-12-15)

Per user request the horror clown's costume was enhanced (builder
\_horrorclown\ in \scarymonster.py\): tilted purple fedora with black band,
jacket lapels + white pocket square, gold vest buttons, gold pocket-watch
chain + watch, suspenders, belt + buckle, flared coat skirt over the hips,
white wrist cuffs, three fanned playing cards (red diamond pips) in the
raised hand, tear streaks under the eyes and forehead wrinkle lines.
Vest/shirt panels were also moved proud of the torso surface so they read
properly. Render: \ounce/tools/horrorclown_render.py\ (dark circus stage,
string lights, fog) — final \monster.png\.
