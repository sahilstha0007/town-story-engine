# 00 — Archive and Baseline Truth (Gate 0)

**Goal:** Preserve the old plan and every uncommitted change, establish what is actually true at HEAD, and leave one active plan. No creative edits in this gate.

**Owner:** Orchestrator + one read-only audit agent.
**Skills:** `writing-plans`, `verification-before-completion`.

## Why first

- `POKHARA_MASTER_DEEPSEEK_PLAN.md` has 197 uncommitted lines; the working tree also has uncommitted prop code and untracked tests/pictures.
- Plan checkboxes are stale: commits `43dbf7f`, `925e4a1`, `0128bbe`, `66b0577` touch work listed under T33/T37/T43, while the plan still shows many old boxes unchecked.
- Without a snapshot, `git mv` of a dirty file mixes old and new plan content and can hide user work.

## Archive target

```
pokhara/plan/archive/v2-master-2026-12-30/
  README.md                      what this archive is, source commit, date
  POKHARA_MASTER_DEEPSEEK_PLAN.md   exact working-tree copy as archived
  POKHARA_TOWN_CHECKLIST.md      exact working-tree copy
  POKHARA_TOWN_LOG.md            exact working-tree copy
  master-plan-working-tree.patch git diff of the plan before archive
  proof-index.md                 paths to existing pics/proofs/renders, no media copied
```

Do not duplicate the existing 2.5D archive or the 642 MB tarball. Git holds history; this folder only protects dirty state and gives a readable marker.

New active plan after Gate 2:

```
pokhara/plan/v3/README.md
pokhara/plan/v3/00..22_*.md          copied from this package after Gate 0 passes
```

## Tasks

### T-A1 — Snapshot dirty state (read-only)

Run in `/home/sahil/town-story-engine`:

```bash
git rev-parse HEAD
git status --short
git diff --stat
git diff -- pokhara/plan/POKHARA_MASTER_DEEPSEEK_PLAN.md > /tmp/pokhara-master-plan.patch
git diff -- bounce/render/setlib/pokhara_props.py > /tmp/pokhara-props.patch
```

**Acceptance:** patches non-empty; status list saved; HEAD recorded. No writes in repo.

### T-A2 — Write archive folder

Create the target folder. Copy the three docs byte-for-byte from the working tree, plus the plan patch. Write `README.md` with HEAD, date, source paths, and note that the pre-existing 2.5D archive remains separate.

**Acceptance:** `sha256sum` matches source/target for copied docs; patch applies cleanly in a scratch clone (or `git apply --check` against HEAD).

### T-A3 — Decide what happens to uncommitted code/research

- `bounce/render/setlib/pokhara_props.py` (+562 lines) belongs to world/culture work. It is **not** archived and reverted; leave it in the working tree and list it in the truth matrix as "present, unverified".
- `tests/test_audio_fixes.py`, `tests/test_episode_join.py`, `pokhara/pics/` also stay; mark ownership/open status.
- Only after the user confirms: commit these as a coherent checkpoint (`props: add stupa/aarati/willow/lotus builders` etc.) or leave them for their owning build section. Never stage unrelated files.

**Acceptance:** each dirty Pokhara path has a disposition: keep-uncommitted, commit, or discard (discard only with explicit user approval).

### T-A4 — Cut over active plan

Once archive is verified:

1. Add `pokhara/plan/archive/v2-master-2026-12-30/` and the checkpoint commit (if approved).
2. Remove the active old master plan from `pokhara/plan/` in a separate explicit commit (use `git rm` only after archive is tracked) or replace it with a one-line pointer to `v3/README.md`.
3. Update pointers in `pokhara/README.md`, `pokhara/notes/POKHARA_TOWN_CHECKLIST.md`, `pokhara/notes/POKHARA_TOWN_LOG.md`, and `POKHARA_MASTER_DEEPSEEK_PLAN.md` history refs to say v2 is archived.
4. Copy this package to `pokhara/plan/v3/`.

**Acceptance:** only one active plan tree (`pokhara/plan/v3/`); every old link resolves; `rg "POKHARA_MASTER_DEEPSEEK_PLAN" pokhara --glob '!plan/archive/**'` only finds historical mentions.

### T-A5 — Truth matrix

Create `pokhara/notes/TRUTH_2026-12-30.md` with one row per old track T01–T44 (and old T18/T26/T27/T29–T44 in detail): state = DONE / PARTIAL / OPEN / STALE-CLAIM, evidence (commit, file, proof path, test output), owner section in v3. Rules:

- A checked box is not evidence. A commit touching a file is not completion.
- DONE needs: code + test or proof + docs match.
- PARTIAL needs: what exists and what fails/missing.
- STALE-CLAIM: plan says done but current code/proof disagrees.

**Acceptance:** every T01–T44 row filled; no "unknown" without a verification command listed.

## Baseline truth checks to run once (read-only)

Run only after the archive commit, one thing at a time:

```bash
python3 -m unittest tests.test_townplan tests.test_pokhara_town_cam -v
blender -b --factory-startup --python-exit-code 1 --python tests/test_himalaya.py
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/pokhara_version.py -- check --set pokhara_town
cd pokhara/viewer && npm run build
```

Also list `bounce/clips/pokhara_town/out/` and `proofs/realism/` to see which storyboard/draft/final files actually exist. Check last Actions runs read-only: `gh run list -R sahilstha0007/town-story-render --limit 15` and `gh run list -R sahilstha0007/town-story-render --workflow render-pokhara-town.yml --limit 5`. Do not launch a render or dispatch in Gate 0.

**Acceptance:** command output pasted into the truth matrix; failures become gaps, not blockers to planning. No full local render — rendering goes through `render-github-action` (section 14). Local Blender is only for unit tests and single-frame probes (`flock /tmp/pokhara_blender.lock`).

## Gate 0 exit

- Archive folder exists with matching hashes.
- Dirty paths all have a disposition.
- New active plan path exists or is queued for copy.
- Truth matrix complete.
- No unrelated file staged; no push.

## Risks

- `git status` shows hundreds of unrelated dirty files. Never use `git add -A`.
- Do not delete untracked `pokhara/pics/` or tests: they may be user work.
- If the old plan differs from what is written here, the archive wins; update v3 gaps after reading it.
