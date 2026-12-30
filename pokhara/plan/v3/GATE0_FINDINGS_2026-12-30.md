# Gate 0 findings (2026-12-30)

Verified against working tree at HEAD 925e4a1.

- CI workflow `.github/workflows/render-pokhara-town.yml` no longer has a `himalaya`/photo input; asset fetch is strict all-3D (`POKHARA_ASSETS_STRICT=1`). Inputs: engine, samples, res, look (default dusk_real), population (default 0), chunk_frames (24), frames_total (default 2065), auto_join.
- The workflow renders the whole film with ONE `look`; there is no per-beat TOD switch in the render path. Gate 2 must decide dusk-only film vs adding a multi-TOD render path.
- Local Blender 5.3.1; workflow pins 5.0.1. No Actions smoke has been run yet.
- `.github/workflows/check-pokhara-viewer.yml` exists (T25).
- `pokhara_version.py check --set pokhara_town` under Blender 5.3.1: 1029 objects, 994 meshes, 16 lights, 201 materials, 1994370 tris, elements 43/43, story beats 11/11, but live build DIFFERS from archived v2 snapshot.
- Tests this pass: `tests.test_townplan` + `tests.test_pokhara_town_cam` 17 OK; `tests.test_audio_fixes` + `tests.test_episode_join` 14 OK; `tests/test_himalaya.py` OK (762216 tris, bounds z 1320). Viewer `npm run build` OK (dist 4.26 MB JS, warning chunk > 500 kB).
- Audio `bounce/clips/pokhara_town/audio/final_audio.wav`: 86.000 s, integrated -13.9 LUFS, true peak -2.3 dBFS; `HARLEY_PASSES = []` (no moving-bike cues).
- No full 86 s draft or final video exists; `bounce/clips/pokhara_town/out/` has only `storyboard/` (9 stills) and `audio/final_audio.wav`. `walkthrough_1080p.mp4` absent.
- `townplan.harley_spots()` returns exactly one spot. Viewer public/models has 24 GLBs + manifest.json (no shanti_stupa/aarati/etc. yet).
- Uncommitted Pokhara work: `bounce/render/setlib/pokhara_props.py` (+562 lines), untracked `pokhara/pics/`, `tests/test_audio_fixes.py`, `tests/test_episode_join.py`. The viewer/export uncommitted edits mentioned in the old plan are already committed.
- Archive `pokhara/plan/archive/v2-master-2026-12-30/` holds working-tree copies of old master plan/checklist/log + patch, hash-verified.
