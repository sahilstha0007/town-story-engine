# 12 — Culture, Life, Character, and Sound

**Goal:** Make the place feel inhabited and alive in motion: Sahil + the one black Harley sit and pose correctly, the ghat/aarati/boats/animals/birds move, and the soundscape is timed, spatial, clean, and matches what is on screen.

**Owners:** Culture & Character Builder (geometry/props), Motion & Camera Builder (life/timing), Audio Builder (sound). **Reviewers:** Independent Motion & Sound.
**Skills:** `blender-character-rigging`, `rig-characters`, `blender-animation`, `sound-design`, `design-sound`, `video-sound`, `animation-quality-gate`, `lookdev`.
**Depends on:** World + architecture placement locked enough to attach props; camera route draft.

## Files (write)

- Culture: `bounce/render/proplib.py`, `bounce/render/setlib/pokhara_props.py`, new `setlib/pokhara_culture.py` if needed. Existing uncommitted `pokhara_props.py` changes are the starting point — keep them, don't revert.
- Motion: `bounce/clips/pokhara_town/story.py`, `bounce/render/lifelib.py`, `bounce/tools/render_town_walk.py` only for timing hooks.
- Audio: `bounce/clips/pokhara_town/make_audio.py`, generated audio under `bounce/clips/pokhara_town/audio/`, `audio/mix_report.md`.
- Tests: `tests/test_audio_fixes.py` (untracked — own it), `tests/test_episode_join.py` only if relevant; add a small new test if new logic is non-trivial.

Do not touch: `nepalikit.py`, `himalaya*.py`, viewer source, CI workflow (Pipeline owns).

## Current gaps (verify at Gate 0)

- Sahil on Harley rigid/awkward; possible leg/frame intersection; bike is parked on the bay, yet old audio had pass-bys (3 Harley pass-bys noted earlier; commits `d44b886`, `0128bbe` need listening verification).
- Ghat/promenade feels empty; uncommitted aarati/diya/willow/lotus code not wired or proven.
- Plan T36–T41 wanted: aarati pavilion/diyas, fairy lights, boats/wakes, dogs/buffalo/egrets/birds, 5 specialty shops, spatial audio.
- Very limited visible life in stills; motion quality unproven.

## Tasks and gates

### C1 — Sahil + Harley contact and pose
One full-black Harley only. Sahil's R6 avatar sits on it with hands on bars, feet on pegs/ground, no frame intersection. Simplify pose rather than add a full rig unless a pose needs it. Keep him parked at the bay consistent with camera beats.

**Gate C1:** close crop front/side/back of hands/feet/seat; no limb inside geometry; silhouette reads as seated rider; grep confirms only one Harley instance in town plan.

### C2 — Ghat life and aarati
Wire aarati pavilion, diyas, priests/people, flags, fairy lights, boats at ghats. Use low-poly people with subtle movement, not crowd simulation. Keep night/dusk lights visible in TODs where the beat occurs.

**Gate C2:** two stills (dusk aarati, daytime ghat); diya glow visible, no floating props, people grounded; object count delta recorded.

### C3 — Living motion
Add only motion that reads in a 86 s vertical walkthrough: gentle water ripples/reflections already in World; boat drift/wake; birds/egrets crossing; flags sway; leaves; paragliders only if visible from route; smoke/incense at aarati. Prefer a few clearly visible cycles over many tiny invisible ones. Keep frame-to-frame determinism for re-renders.

**Gate C3:** 3 short preview clips or 5-frame contact strips covering: water ripple, boat wake, birds, flags, aarati light. Motion is visible at 540×960 without zooming. No random simulator state that changes between chunks — CI renders in chunks, so per-frame procedural motion must depend only on frame number.

### C4 — Soundscape and sync
Make a sound plan mapped to timeline beats: lake ambience, temple bells/conch, aarati, café/market murmur, boats, birds, light wind, distant dogs. **No motorbike pass-bys** while the bike is parked. Check existing cue list for duplicates or wrong source; add soft ducking if music/narration exists (walkthrough is currently ambient). Verify loudness and true peak with ffmpeg `ebur128`/`loudnorm` analysis, and write the report.

**Gate C4:** `audio/mix_report.md` with measured integrated loudness and true peak for the final mix; `tests/test_audio_fixes.py` passes; listen check notes list each cue vs time and confirms no bike pass; no clipping; all cues within visible/implied sources.

### C5 — Decide narration (user call)
Default: ambient-only walkthrough (no voice). Offer optional 30–45 s narration script later; do not add TTS without approval.

**Gate C5:** user confirms ambient vs narration at Gate 2.

## Visual/audio proof required

- `pokhara/proofs/culture/c1_rider_{front,side,seat}.png`
- `pokhara/proofs/culture/c2_{aarati,ghat,night}.png`
- `pokhara/proofs/culture/c3_<cue>_strip.png` for each motion cue
- `bounce/clips/pokhara_town/audio/mix_report.md`
- Short preview clips rendered via `render-github-action` (section 14), not local full renders.

## Risks / limits

- Motion that depends on wall-clock or unseeded RNG breaks chunked CI rendering; test chunk boundary frames matching a continuous local probe.
- Adding many animated props increases chunk render time; keep cycles cheap and instanced.
- Audio loudness checks need ffmpeg; verify it exists locally and in CI.
