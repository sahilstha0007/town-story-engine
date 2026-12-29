# Pokhara 2.5D program — WSL work directory

Everything for the Pokhara realism program lives here from 2026-12-29 (moved out of Windows le `.opencode\plan` and Windows temp).

```
~/town-story-engine/pokhara/
  plan/     master POKHARA_25D_REALISM_PLAN.md + S00..S16 section plans (+ archived old plan)
  notes/    mirror of the OneDrive notes folder .../pokhara-25d (MEASURE, FLOW_QUEUE, refs, blend, proofs mirror)
  tools/    reusable scripts (audit / render probe / swatch / proofs / commit gate)
  proofs/   mirror of ~/town-story-engine/proofs/realism (s00, s01, ...)
  tmp/      scratch, never a deliverable: renders/ logs/ audit/ old-scripts/ archive_pokhara/
```

Code stays in `~/town-story-engine` (git, one section = one commit). Proofs live in the repo at
`~/town-story-engine/proofs/realism/<section>/` and are mirrored to `~/town-story-engine/pokhara/proofs/`.

## Full town + walkthrough (opt-in `pokhara_town` set)

A full lakeside town set: huge Phewa lake, 210 complete instanced houses (6 templates), 220 hill houses, ghat, jetty, hand-built Tal Barahi pagoda island, bazaar, and the Machhapuchhre dusk photo backdrop. It only runs when you pick `pokhara_town`; old sets and looks are untouched.

- Layout code: `bounce/render/townplan.py` · instancing helper: `bounce/render/townkit.py`
- Set: `bounce/render/setlib/pokhara_town.py` (+ `.json`) · temple: `bounce/render/setlib/tal_barahi.py`
- Saved scene: `bounce/clips/pokhara_town/pokhara_town.blend` · QA stills: `bounce/clips/pokhara_town/out/storyboard/`
- Notes, numbers and limits: `notes/POKHARA_TOWN_LOG.md`

Build the `.blend` and one 1080×1920 still (from the repo root):

```
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/save_town_blend.py \
  -- --out bounce/clips/pokhara_town/pokhara_town.blend \
     --still bounce/clips/pokhara_town/out/storyboard/task3_check.png --view hero
```

`--view` picks the camera: `hero`, `pan` or `jetty` (add `--pitch <deg>` to tilt up/down).

Run the layout and Blender self-checks:

```
python3 -m unittest tests.test_townplan
blender -b --factory-startup --python-exit-code 1 --python tests/test_townkit.py
blender -b --factory-startup --python-exit-code 1 --python tests/test_tal_barahi.py
```

Look at the QA stills in `bounce/clips/pokhara_town/out/storyboard/` (`task3_check.png`, `task3_pan.png`, `task3_jetty.png`, `temple_close.png`, `temple_hero.png`).

To walk around: open `pokhara_town.blend` in the Blender GUI (needs a screen / WSLg), press `Shift + backtick` (key above Tab) for walk navigation, move with `WASD` + mouse.

**Coming next:** the 86 s walkthrough video (draft, stills, GitHub Actions 1080p final). See `notes/POKHARA_TOWN_LOG.md` for status and results.

## Tool index (`tools/`)

| script | what it does |
|---|---|
| `s_audit.py` (= `notes/measure_sets.py`) | build every set headlessly in Blender, measure objs/tris/area/texture share/planes → JSON |
| `s_audit_report.py` | audit JSON → `notes/MEASURE_2026-12-29.md` |
| `s01.sh`, `s00.sh` | solo render probe: 4 ambience shots (f12/f20/f48/f24), vivid grade → `tmp/renders/<tag>_g` |
| `s01_grade.sh` | grade a folder with `vivid` (pattern for any new still) |
| `s01_swatch.py` | Blender swatch wall of every material family (standalone) |
| `s01_compose.py`, `s01_ab.py`, `s00_proof.py` | build proof JPEG sheets from graded renders |
| `s01_fallback.sh` | missing-family fallback check (renames a texture, renders, restores) |
| `s01_download.py`, `s01_recomp.py`, `s01_lic.py`, `s01_meta.py` | CC0 texture download / recompress / licenses / manifest |
| `s00_commit.sh` | explicit-file commit guard (refuses if unrelated dirty files are staged) |
| `s2_diff.py`, `s2_sheet.py`, `s2_side.sh`, `run_*.sh`, `make_s1_proofs.py` | S1/S2 history scripts, kept for reference |

Typical solo render probe:

```
SEG=0 python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 \
  --frames 12-12 --quality preview --sheet-only --out ~/town-story-engine/pokhara/tmp/renders/<tag> --look dusk_real --style cinematic_real
python3 bounce/tools/grade.py ~/town-story-engine/pokhara/tmp/renders/<tag>/frames ~/town-story-engine/pokhara/tmp/renders/<tag>_g --preset vivid
```

(always one render at a time; never run two Blender jobs in parallel.)

## Section workflow (repeated per section)

1. Read `plan/POKHARA_<section>.md`; code in `~/town-story-engine/bounce/render/...` (opt-in only).
2. `blender -b --python tools/s_audit.py -- ~/town-story-engine/pokhara/tmp/audit/pokhara_audit.json` → `tools/s_audit_report.py` → `notes/MEASURE_...`.
3. Solo render proofs into `~/town-story-engine/pokhara/tmp/renders/<section>_*` → grade → compose small JPEG sheet in `~/town-story-engine/proofs/realism/<section>/` + `REPORT.md`.
4. Commit only that section's files (`s00_commit.sh` pattern), mirror `proofs/` → `~/town-story-engine/pokhara/proofs/` and notes → `~/town-story-engine/pokhara/notes/` + the Windows notes mirror.
5. Update status in `plan/POKHARA_25D_REALISM_PLAN.md` and the section plan.

## Blender installs (WSL)

| binary | version | note |
|---|---|---|
| `blender` (`~/.local/bin/blender`) | **5.3.1** | latest, installed 2026-12-29 at `~/blender-5.3.1/` |
| `/usr/bin/blender` | 4.3.2 | apt package, used for the S00/S01 baseline probes |

Old standalone 5.0.1 (`~/blender`) deleted 2026-12-29.

`blender` on PATH now resolves to 5.3.1 (tested headless EEVEE render OK; software GL, first frame slow). If a probe needs the old 4.3.2, call `/usr/bin/blender` explicitly.

## Conventions

- Plans: only `plan/`. Temp/renders: only `tmp/`. No loose files in `~`.
- Old loose experiment files from earlier sessions are in `~/archive/loose-2026-12-29/`; backups in `~/backups/pokhara-s2-2026-12-29/`.
- The Windows workspace `Documents\Default Project\videos\projects\best-place-in-town\pokhara-25d` is a readable mirror only; canonical plans are here.
