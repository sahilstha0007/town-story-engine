# 21 — Pipeline, CI, Tests, Docs, Skills/Agent Routing

**Goal:** Make the repo's checks trustworthy for the real render path: CI matches local enough to fail when it should, tests cover the new behavior, docs point to one active plan, and agents load few correct skills with clear file ownership.

**Owner:** Pipeline & Render Engineer. **Reviewers:** Independent Code seat; Orchestrator.
**Skills:** `verification-before-completion`, `documentation-writer`, `render-github-action`, `systematic-debugging`; `find-skills` only for a confirmed gap.
**Depends on:** Gate 0 archive; runs in parallel with build. **Feeds:** Gate 5 delivery.

## Files (write)

- `.github/workflows/render-pokhara-town.yml` — version parity decision, cheap smoke (already possible via `frames_total=24`), and the single-`look`/multi-TOD question if Gate 2 keeps a TOD arc. Strict all-3D asset fetch already in place (`POKHARA_ASSETS_STRICT=1`).
- `.github/workflows/check-pokhara-viewer.yml` — viewer build/smoke if present.
- Tests: `tests/test_townplan.py`, `tests/test_pokhara_town_cam.py`, `tests/test_himalaya.py`, `tests/test_audio_fixes.py` (untracked), `tests/test_episode_join.py` (untracked), plus new focused tests for new non-trivial logic (export parity, renderer input validation).
- Docs: `pokhara/README.md`, `pokhara/notes/POKHARA_TOWN_CHECKLIST.md`, `POKHARA_TOWN_LOG.md`, `TRUTH_2026-12-30.md`, `pokhara/plan/v3/*`, hub `README`/`AGENTS` pointers only if links break.
- Skill routing table: `pokhara/notes/SKILL_ROUTING_2026-12-30.md` (or in v3 docs).

## Tasks and gates

### P1 — CI / local parity
Known: CI pins Blender 5.0.1; local PATH is 5.3.1; `/usr/bin/blender` is 4.3.2. Decide and document:
- Preferred lazy path: keep CI 5.0.1 if scripts work there; run the Actions smoke early to prove it. Do not bump CI version without a verified tarball URL and a passing smoke.
- If scripts use a 5.3-only API, either add a compatibility shim/test or bump CI with approval; record in the workflow and docs.
- The workflow has no photo input; strict asset fetch is set. Confirm the fetched asset release exists for the render repo (or the procedural all-3D fallback runs) at smoke time.
- Ensure asset fetch (`pokhara-assets-v1` release / `POKHARA_ASSETS_URL`) works or the procedural all-3D fallback is what runs; the artifact must be all-3D.

**Gate P1:** workflow diff reviewed; smoke run recorded; tests pass in local and CI; a deliberate failure (e.g. test) is proven to turn CI red if feasible; no 4.3.2 accidentally used.

### P2 — Tests for the new work
Add/adjust only where logic is non-trivial: layout invariants (lake bounds, shore, island/landmark placement), one-Harley rule, camera beat coverage, audio cue list consistency (no pass-by), export parity. Avoid brittle pixel tests locally (no full renders).

**Gate P2:** `python3 -m unittest ...` and relevant Blender tests pass; new tests fail without the change where practical.

### P3 — Docs cutover
After Gate 0 archive and Gate 2 scope lock: active plan is `pokhara/plan/v3/`; old master plan archived; README points to v3; checklist/log reflect evidence; truth matrix updated as items close; render log linked.

**Gate P3:** `rg "POKHARA_MASTER_DEEPSEEK_PLAN" pokhara --glob '!plan/archive/**'` only historical mentions; no dead doc links; `pokhara/README.md` commands match actual scripts.

### P4 — Skill and agent routing
Write the routing table (task → primary skill → supporting → reviewer). Confirm skill paths exist locally; do not copy/install skills (repo rule: skills sync via `skills/sync-skills.sh`, no hand-copy). Record Astra/NVIDIA decisions from section 04 and any `find-skills` candidate separately for user approval.

**Gate P4:** routing table maps each of the 14 roles to real skill names; no skill installed or edited without approval.

### P5 — Release archive
At delivery: tag/snapshot `pokhara_town` v3 per existing version tool; final file hash; proof index; notes manifest updated; scratch removed from `temp/`/`/tmp` per AGENTS.md (finals in `output/`). Push requires user OK.

**Gate P5:** version check passes; manifest lists final path, SHA256, size, duration; archive/closeout note written.

## Risks / limits

- CI Actions changes itself require push to `render` to take effect; smoke must be approved and watched.
- Don't reformat unrelated dirty files; explicit-path commits only.
- Don't delete `pokhara/pics/` or untracked tests — they may be user evidence.
