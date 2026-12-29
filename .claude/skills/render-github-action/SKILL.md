---
name: render-github-action
description: Render a town story video on GitHub Actions instead of this computer — trigger the cloud Blender render, watch it, and download the finished out.mp4. Use when the user says "render on GitHub", "@render-github-action", "GitHub Actions render", "render in the cloud", or asks to push changes so Actions renders them.
---

# Render with GitHub Actions (`@render-github-action`)

Two repos, two jobs:

| repo | what it is for |
|---|---|
| `sahilstha0007/town-story-engine` | the townstory repo: engine, skills, stories, collaboration. Push your work here. |
| `sahilstha0007/town-story-render` | the render repo: only place GitHub Actions renders are dispatched from. |

Both repos' `main` hold the same engine code. Locally (WSL `/home/sahil/town-story-engine`) the remotes are:
`fork` = `town-story-engine`, `render` = `town-story-render`, `origin` = someone else's upstream (never push there).

Actions only sees **committed and pushed** files. Uncommitted edits, ignored files and untracked files do not exist to
the runner.

## 1. Push before you render

Make sure the clip/episode, its `plan.json` or episode JSON, and any new assets are committed. Then push your branch
to both repos (fast-forward from the shared `main`):

```bash
git push fork HEAD:main      # townstory repo (collaboration)
git push render HEAD:main    # render repo (what Actions checks out)
```

Always pass `-R sahilstha0007/town-story-render` to every `gh` command. Plain `gh run list` inside this repo would use
`origin` (the upstream repo) and fail.

## 2. Pick the workflow

### A. Episode JSON (R15 pipeline, recommended) — `render-episode.yml`

```bash
gh workflow run render-episode.yml -R sahilstha0007/town-story-render --ref main \
  -f episode=episodes/my_episode.json -f quality=preview
```

Inputs:
- `episode` (required): path to the episode JSON committed in the repo, e.g. `episodes/my_episode.json`
- `quality`: `preview` (default, fast, 540x960-ish) or `final` (1080x1920)
- `res`: override resolution e.g. `540x960` (empty = quality default)
- `samples`: override samples (empty = quality default)
- `outlines`: `true`/`false` (default `true`, manhwa outline/cel pass)
- `chunk_frames`: frames per parallel matrix job (default `20`)

Jobs: `prep-blender` (one Blender 5.0.1 download) -> `prep` (TTS + lip sync + bake, no Blender) -> `render` (one job
per chunk, up to 12 in parallel) -> `join` (mux audio/captions + pixel verification).

Final artifact: **`final-<name>`** (`<name>` = episode filename without `.json`). It contains
`bounce/clips/<name>/out.mp4`, `scene_meta.json`, `captions.ass`, `captions.json`, `intro_card.png` and the QA reports.

### B. Classic split clip (R6 pipeline) — `render-split.yml`

For a staged `bounce/clips/<clip>/plan.json` clip:

```bash
gh workflow run render-split.yml -R sahilstha0007/town-story-render --ref main \
  -f clip=my_clip -f chunk_frames=20 -f samples=24 -f res=1080x1920
```

Inputs: `clip` (required), `target`, `segs` (comma list of part numbers; empty = all), `seg_frames` (JSON map of
frame ranges, overrides `segs` and skips join), `export_blend` (`"true"` = only export a .blend, no render),
`blend_seg`, `auto_join` (boolean, default true), `chunk_frames` (default `20`, `0` = one job per segment),
`samples` (default `24`), `res` (default `1080x1920`).

Jobs: `voice` (TTS + check) -> `prep-blender` -> `render` (matrix over segments/chunks) -> optional `export-blend` ->
`join` (`make_video.py post`).

Final artifact: **`<clip>-video`** (contains `out.mp4`). Intermediate artifacts: `voice-<clip>`,
`part-<clip>-<seg><suffix>` (e.g. `part-my_clip-5a`), `blend-<clip>-seg<N>`.

### C. Join already-rendered runs — `join-runs.yml`

When parts were rendered in one or two earlier runs and only joining is left:

```bash
gh workflow run join-runs.yml -R sahilstha0007/town-story-render --ref main \
  -f clip=my_clip -f run1=<run-id> -f run2=<optional-run-id>
```

Final artifact: **`<clip>-video`**.

### Legacy workflows (only if the user asks)

- `render-video.yml` — old single-clip render (`clip`, `mode=preview|final`); also auto-triggers on a push to `main`
  that touches `.github/workflows/render-video.yml` or `bounce/clips/sneeze_teleports/**`. Artifact:
  `<clip>-video`.
- `join-video.yml` — old hard-coded parts join from two specific run IDs.

## 3. Watch the run

```bash
gh run list -R sahilstha0007/town-story-render --workflow render-episode.yml -L 5
gh run watch <run-id> -R sahilstha0007/town-story-render --exit-status
```

Renders can take a long time (preview minutes, final can run 30-60+ min). Start `gh run watch` in the background or
poll occasionally; do not block the chat on it. To check status non-blockingly:

```bash
gh run view <run-id> -R sahilstha0007/town-story-render --json status,conclusion,jobs \
  --jq '{status, conclusion, jobs: [.jobs[] | {name, status, conclusion}]}'
```

If it failed, read only the failing step logs:

```bash
gh run view <run-id> -R sahilstha0007/town-story-render --log-failed
```

Fix, commit, push to both repos, and dispatch again. To retry without changes:
`gh run rerun <run-id> -R sahilstha0007/town-story-render` (add `--failed` to retry only failed jobs).

## 4. Get the video

```bash
gh run download <run-id> -R sahilstha0007/town-story-render -n final-<name> -D /tmp/render-<name>
find /tmp/render-<name> -name out.mp4
```

For `render-split.yml` / `join-runs.yml`, use `-n <clip>-video` and put `out.mp4` at
`bounce/clips/<clip>/out.mp4`. The user's finished file is always `bounce/clips/<clip>/out.mp4`.

## Rules and gotchas

- Workflow files, episode JSON, `plan.json`, scripts, new sets/props/avatars **must be committed and pushed** to
  `town-story-render` before dispatch.
- `episode` is relative to the repo root (`episodes/<name>.json`). Clip name = basename without `.json`.
- Run `python make_video.py check <clip>` (classic) or check the episode locally before spending Actions minutes.
- No secrets are needed: narration uses the free default voice (`edge`) and auth uses the built-in `GITHUB_TOKEN`.
- Public repos: standard `ubuntu-latest` runner minutes are free. Keep jobs reasonable; preview first, final second.
- Artifact retention: prep/chunk artifacts ~1 day; final video artifacts 30 days. Download the video when done.
- `--ref` matters: `main` works in both repos; if you pushed your work to another branch on the render repo, pass
  `--ref <that-branch>`.
- Use `-R sahilstha0007/town-story-render` on every `gh` command (or `GH_REPO=sahilstha0007/town-story-render`).
- If `gh` is not logged in, ask the user to run `gh auth login` (never ask for their token in chat).
