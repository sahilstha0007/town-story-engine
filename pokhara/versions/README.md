# Pokhara set versions & element coverage

Every Pokhara set has archived version manifests under `pokhara/versions/<set>/v<N>.json`,
with `current.json` pointing at the newest one. A manifest is frozen: it records what the set
actually contains when built (object groups, materials, images, builder calls, content sha256,
code sha256), which catalog elements were found (with evidence), and which story beats are covered.

- `pokhara/versions/catalog.json` — story elements per set and how each is probed (object name glob,
  builder call, material, image, minimum light count).
- `pokhara/versions/story_<set>.json` — story beats and the element ids each beat needs.

## Check the live set (inside Blender, one build, no render)

```
flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 \
    --python bounce/tools/pokhara_version.py -- check --set pokhara_town
```

Prints present/missing elements and story beats; exit 1 if anything is missing.

## Archive the updated set as a new version

```
flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 \
    --python bounce/tools/pokhara_version.py -- snapshot --set pokhara_town --label "round 2 integration"
```

Writes `v<N+1>.json` (refuses to duplicate an identical build unless `--force`) and moves `current.json`.
The previous version stays archived untouched.

## Verify a build matches an archived version

```
flock /tmp/pokhara_blender.lock blender -b --factory-startup --python-exit-code 1 \
    --python bounce/tools/pokhara_version.py -- verify --set pokhara_town [--version N]
```

Exit 0 when the live scene inventory hashes equal the archived manifest.

## Read archive only (plain python3, no Blender)

```
python3 bounce/tools/pokhara_version.py list
python3 bounce/tools/pokhara_version.py show --set pokhara_town [--version N]
python3 bounce/tools/pokhara_version.py diff --set pokhara_town --from 1 --to 2
```

Elements are detected from the real built scene (object groups / builder calls recorded during build),
never from hand-written checklists. Adding a Track B/C element to `pokhara_town.py` with its existing
builder name makes the matching catalog entry flip to present on the next `check`/`snapshot`.
