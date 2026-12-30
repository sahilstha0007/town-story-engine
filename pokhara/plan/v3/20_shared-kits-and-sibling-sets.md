# 20 — Shared Kits and the Other 11 Sets

**Goal:** Let proven improvements reach sibling sets where they are free wins, without breaking snapshots or turning one hero film into a 12-set rebuild.

**Owner:** World Builder (shared kit changes), Orchestrator (propagation decisions). **Reviewers:** Independent World & Materials.
**Skills:** `blender-scene-setup`, `blender-pipeline-automation`, `verification-before-completion`, `blender-export-pipelines` if exports affected.
**Depends on:** Hero look/geometry accepted. Not on the critical path for film v3.

## Context

Pokhara has 12 all-3D sets and two snapshots (`pokhara_town` v2; version tool `bounce/tools/pokhara_version.py`). Shared libraries (`nepalikit.py`, `himalaya*.py`, `proplib.py`, `sets.py` looks) are used elsewhere. Sibling sets were built and verified before the current hero round; changing shared code globally could shift them.

## Tasks and gates

### S1 — Decide shared vs hero-only
For each change from sections 10–13, classify:
- **Shared-safe:** material/kit improvement that every set wants and that costs nothing extra.
- **Hero-only:** geometry/detail that depends on Pokhara-specific layout or budget; keep in `pokhara_*` or flag with an option defaulting off.

Record a table in `pokhara/notes/SHARED_PROPAGATION_2026-12-30.md`.

**Gate S1:** classification table; no change is "shared" without a reason.

### S2 — Regression check on siblings
For shared-safe changes, run the existing tests and one probe/still per affected set (or existing proof regeneration if available). Do not render full sibling films. Check object/tri counts for surprise growth.

**Gate S2:** tests pass; affected set counts within small delta; before/after probe stills for any visibly changed set.

### S3 — Snapshots and docs
If shared changes alter set content, bump the relevant version snapshot only with approval; update `pokhara` set history. Do not mass-reformat or move files.

**Gate S3:** version check output logged; no sibling needs a rebuild to stay green.

## Stop rule

If a shared change requires editing more than two sibling-specific check paths or breaks a sibling proof that cannot be fixed cheaply, classify it hero-only instead. The hero film is the deliverable; sibling parity is follow-up.
