# 04 — overlapping action (cape, hair, feathers lag behind)

Module: `bounce/core/realism/overlapping_action.py` · Test: `tests/test_realism_overlapping_action.py`
Status: solver + data contract only (integrator/renderer wiring is a P2 follow-up; see "Engine / renderer hook").

## Source spec mapping

Source prompt: `SOURCE_PROMPTS_THREEJS.md` → "Overlapping Action" (units 1 stud = 0.28 m; source gravity
9.8 m/s² = 35.0 studs/s², header's 9.81 = 35.04; push cap 120 m/s² = 428.57 studs/s²; 240 Hz stepping).

| Source clause | Implementation |
|---|---|
| Every bone has its own direction, swings toward its goal like a spring with a brake | Each segment is an independent 2nd-order angular spring on the unit sphere around its own world goal direction. Natural frequency `ω = 2π·f`, damping ratio `brake ∈ [0,1]` (1 = critical, no swing). |
| No bone driven by the bone before it | No linked-bone/Verlet/PBD constraints: segments share only the anchor and goal family, never each other's angle. |
| Feathers: goal stiff on head; 6 Hz root → 2 Hz tip; brake .2 | `kind="feather"`: `freq_root=6`, `freq_tip=2`, `brake=0.2`, gravity 35.0, wind as below. |
| Tail: goal stiff on hips; 4 Hz root → 1.9 Hz tip; brake .2 | `kind="tail"`: `freq_root=4`, `freq_tip=1.9`, `brake=0.2`, gravity 35.0. |
| Wind of own speed bends back, most at tip, tenth of speed there | Feather/tail goal tilts backward by `min(1.2 rad, 0.1 · speed_m_s · (k+1)/n)`; tip gets the full `0.1 × speed`, root a fraction. |
| Sudden push reaches them; never count more than 120 m/s² | Body push = anchor acceleration (finite-diff of anchor world path), magnitude clamped to `max_accel` (default 120 m/s²) in apparent gravity: `down·g − accel`. |
| Cape goal: 9.8 down + 3× speed backward; 1.8 Hz shoulder → 1.1 Hz hem; brake .5; small ripples | `kind="cape"`: goal vector `(0,0,−g) − 3·(vx,vy,0)`; `freq_root=1.8`, `freq_tip=1.1`, `brake=0.5`; small deterministic lateral ripples (`ripple=0.04 rad`) scale with speed and run down segments at incommensurate phases. |
| Step 240 times a second | `STEP_HZ=240`; per frame `nsub = ceil(dt·240)`, capped at 120 substeps (`dt` itself clamps at 0.5 s). |
| Check: cape flies back ~35° below level while blue hangs; never same twice; nothing trembles | At 4.71 m/s (16.82 studs/s) with source gravity the settled cape hem sits ~34.7° below level; moving cape rows vary smoothly frame to frame (< 0.05 rad); at rest it settles to exact zeros. |
| Five cape columns keep distance / keep out of back | **Not implemented** — see "Known limits": single chain output per config, no cloth/column spacing or collision. |

Legacy chains without `kind` (the pre-rewrite API) stay valid: `kind="accessory"` defaults to gravity 50, no wind,
freq 3 → 1.5 Hz, and derives the brake per segment from `damping` (`brake = damping / (2ω)`, clamped `0..1`).

## Behaviour

Each configured chain is a set of independent segment directions simulated in world space from the frame anchor:

- **Initial state**: frame 0 starts in the settled rest pose — every segment points down (`-Z`) with zero angular
  velocity; its swing row is `[0.0, 0.0, 0.0]`.
- **Anchor**: `anchor_world(root, anchor)` from root + yaw + static local offset. Per frame, velocity and acceleration
  are backward finite differences of the anchor world path over the clamped `dt`; acceleration is clamped to
  `max_accel / 0.28` studs/s².
- **Goal per segment**:
  - `feather` / `tail`: `(0, 0, −gravity) − clamped_accel`, then tilted horizontally backward along motion by the
    wind angle (`0.1 rad per m/s`, ramped root → tip, max 1.2 rad).
  - `cape`: `(0, 0, −gravity) − wind·(vx, vy, 0)` (wind default 3.0) plus small speed-scaled lateral ripple.
  - `accessory`: `(0, 0, −gravity) − clamped_accel` (legacy behaviour).
  - Zero-magnitude goal (e.g. `gravity=0` at rest) keeps that segment's last valid goal direction.
- **Integration**: each substep integrates `a = ω²(g − d) − 2ζω v` on the tangent plane, projects `v` tangent to `d`,
  advances and renormalises `d`. Overdamped `ζ=1` has no overshoot; underdamped (`0.2`, `0.5`) rebounds. With
  `ω = 0` (`stiffness=0` or zero frequency) the spring torque is off and the segment holds direction.
- **Solver**: fixed `STEP_HZ=240` target (`ceil(dt·240)` substeps, ≤120); `stiffness` scales frequency by `sqrt`.
- **No-chain path**: when `params["chains"]` is empty and `head_follow` is false, the result is an exact deep copy
  of the input — no `secondary` key is added. Unsupported rigs return an unmodified deep copy.
- **Safety**: empty input returns `[]`; a 1-frame track returns its one frame with rest (zero) swings and no NaNs;
  missing/malformed `root`, `joints`, `r15_joints`, `t`, chain names or values fall back to safe defaults.
- **Determinism / immutability**: no random, clock or global state; deterministic ripples use accumulated simulation
  time and segment index; input frames and chain config dicts are never mutated.

## Data contract

Every configured chain writes one entry per frame:

```python
frame["secondary"][chain_name] = [[x, y, z], ...]   # radians, one triple per segment
```

- Length is exactly `segments`; values are finite floats rounded to 6 decimals (tiny values clean to `0.0`).
- The same `frame["secondary"]` shape is emitted for R6 and R15. `apply` does not invent renderer keys or bones.
- Angles are **actor yaw-local swing angles relative to rest hanging down**, not world angles and not full bone
  quaternions:
  - `x` (first component): forward/back deflection; `+` tilts the segment tip forward (`+Y` local).
  - `y` (second): lateral deflection; `+` tilts the tip to the actor's right (`+X` local).
  - `z` (third): reserved twist about the segment axis; currently always `0.0`.
  - Reconstruct the local segment direction: `(sin(y), cos(y) * sin(x), -cos(y) * cos(x))`.
  - For example, root acceleration in `+X` makes the trailing chain tip move toward `-X` local, so `y < 0` on the
    first frames; the rebound makes `y > 0` before settling to zero.
  - Because segments are independent, the renderer connects segment `k`'s direction from the anchor/previous joint
    sequentially for display; the simulation itself never feeds one segment's direction into the next.
- If the input already has `secondary`, other chain keys are preserved and configured chain names are overwritten.
- Input frames are never mutated; every output frame (and nested lists/dicts) is a new copy.

## Anchor / world approximation

`anchor_world(root, anchor)` derives the anchor point from the pose frame root only:

```
root = [x, y, z, yaw]                  # studs, radians; x right, y forward, z up
local = anchor offset [ox, oy, oz]     # actor-local: x right, y forward, z up
world = (x + ox*cos(yaw) - oy*sin(yaw),
         y + ox*sin(yaw) + oy*cos(yaw),
         z + oz)
```

This matches `bounce/core/anim.py` yaw convention (`forward = (-sin yaw, cos yaw)`). Named local offsets in
`ANCHOR_OFFSETS`:

| Name | Local offset `[x, y, z]` (studs) | Meaning |
|---|---|---|
| `Root` | `[0, 0, 0]` | Feet/root origin |
| `Hips`, `LowerTorso` | `[0, 0, 2.06]` | Hip height from R15 `rig_meta` (~2.06) |
| `Chest`, `UpperTorso` | `[0, 0, 3.15]` | Upper torso / shoulder region (~3.15) |
| `Head` | `[0, 0, 4.35]` | Head centre-ish (total height ~4.92) |

A chain's `"anchor"` may also be an explicit local offset `[x, y, z]` (for example a cape mount slightly behind
the chest, `[0, -0.25, 3.1]`). Unknown names fall back to `UpperTorso`.

**Approximation**: the anchor is purely root + yaw + static local offset. Torso pitch/roll/twist, head nod/tilt/turn,
spine bend, pivot and foot-grounding transforms are not evaluated. It is a lightweight kinematic anchor for deriving
the chain's world motion; the renderer should attach the visual chain to the real bone when it consumes the output.
World-space simulation means gravity always pulls toward world `-Z`; converting the resulting segment direction into
actor yaw-local angles is what makes body turns/translation show as lag.

## R6 / R15 notes

Neither rig has cape, hair or feather bones yet:

- **R6**: `joints` has only `Torso`, `Head`, `Left/Right Arm`, `Left/Right Leg`. Chains are simulated and written to
  `frame["secondary"]` exactly as on R15; no R6 joints are modified by default. Optional `head_follow=True` adds a
  small additive lag to `joints["Head"]` (see below).
- **R15**: 15 fixed joints from `rig_meta.json` (`LowerTorso`, `UpperTorso`, `Head`, arms to `Hand`, legs to `Foot`);
  there are no secondary bones either. `r15_joints` and `joints` pass through untouched; only `frame["secondary"]` is
  added. `head_follow` is ignored on R15 (always pass-through for that option).
- **R6 `head_follow` opt-in** (`params["head_follow"]`, default `False`): runs a hidden 1-segment virtual chain
  anchored at `Head` and adds `head_follow_gain * [swing_x, swing_y]` (clamped to `±0.2 rad`) to
  `joints["Head"][0]` (nod axis) and `[1]` (tilt axis); `z` is untouched. Missing `Head` defaults to `[0, 0, 0]`.
  The virtual chain is never emitted under `secondary`. This is a small cosmetic fallback, not a cape solver; arms
  are not modified. With `head_follow=True` and no chains, no `secondary` key is created.
- **Missing DOF clamps (documented, not faked)**: no rig has separate cape/feather/tail bones, no twist (`z=0`),
  no cloth columns, no collision, and no per-bone root/tip distinction beyond frequency/wind ramps within a chain.
  All secondary motion is returned as per-segment swing triples on both rigs; R6 cannot use `head_follow` on arms.

## Params

Top-level `PARAMS` (partial `params` dict overrides; defaults are not mutated):

| Param | Default | Meaning |
|---|---|---|
| `chains` | `[]` | List of chain config dicts. Empty + `head_follow=False` = exact pass-through copy. |
| `head_follow` | `False` | R6-only opt-in additive `joints["Head"]` lag; ignored on R15. |
| `head_follow_gain` | `0.15` | Radians of Head lag per radian of virtual-chain swing (clamped `>= 0`). |
| `fps` | `30.0` | Fallback frame rate when `frame["t"]` is missing, non-numeric or non-increasing. |

Per-chain keys (`CHAIN_DEFAULTS` fills anything omitted; `resolve_chain()` validates a copy):

| Chain key | Default | Meaning / clamp |
|---|---|---|
| `name` | `"chain_<index>"` | Key under `frame["secondary"]`. |
| `anchor` | `"UpperTorso"` | Named anchor in `ANCHOR_OFFSETS` or explicit local `[x, y, z]`; unknown → `UpperTorso`. |
| `segments` | `4` | Number of links, integer clamped to `1..64`; one swing row per link. |
| `segment_len` | `0.5` | Link length in studs (`rest_offset` only; dynamics are angular), clamped `>= 1e-3`. |
| `kind` | `"accessory"` | `accessory`, `feather`, `tail`, `cape` (selects preset freq/brake/wind/gravity/ripple). Unknown → `accessory`. |
| `stiffness` | `1.0` | Scales spring frequency by `sqrt(stiffness)`, clamped `0..1` (`0` = no spring torque). |
| `damping` | `4.0` | Legacy rate (1/s), clamped `>= 0`; when no explicit `brake` and kind is `accessory` (or damping supplied), per-segment `brake = damping / (2ω)` clamped `0..1`. |
| `brake` | preset / `None` | Damping ratio `0..1` (1 = no swinging), overrides damping-derived brake when set. |
| `gravity` | preset / `50.0` | Downward acceleration along world `-Z`, studs/s² (`0` = weightless). Presets use 35.0 for feather/tail/cape; legacy default 50.0. |
| `freq_root` | preset | Root natural frequency Hz, clamped `0.05..20`. Presets: feather 6, tail 4, cape 1.8, accessory 3. |
| `freq_tip` | preset | Tip natural frequency Hz, clamped `0.05..20`. Presets: feather 2, tail 1.9, cape 1.1, accessory 1.5. |
| `swing_hz` | — | Optional scalar or `[root_hz, tip_hz]` overriding kind frequencies. |
| `wind` | preset / `0.0` | Cape: backward speed multiplier (3.0). Feather/tail: radians per m/s (0.1). Accessory: 0. Clamped `>= 0`. |
| `ripple` | preset / `0.0` | Cape lateral ripple amplitude radians (0.04), clamped `0..0.5`. |
| `max_accel` | `120.0` | Body-push acceleration clamp in m/s² (`120` → 428.57 studs/s²; `0` disables push). |

Timing: `dt = t[i] - t[i-1]`, clamped to `[1e-4, 0.5]` seconds; invalid/non-positive `t` uses `1 / fps`.
The first frame is never stepped. Frame 0 is always rest.

Helpers / constants exported: `anchor_world(root, anchor)`, `resolve_chain(chain, index=0)`,
`rest_offset(chain)` (local rest points from anchor origin through `-Z`, `segments + 1` points),
`rest_swing(chain)` (zero rows), `STUD_M=0.28`, `GRAVITY_STUDS=35.0`, `MAX_ACCEL_MS2=120.0`,
`MAX_ACCEL_STUDS`, `STEP_HZ=240.0`, plus `ANCHOR_OFFSETS`, `CHAIN_DEFAULTS`.

## Recommended engine / renderer hook (integrator, P2)

- **Where to call**: invoke the solver once on the baked frame list per actor, after `Scene.bake` pose/look layers and
  before export/render, for example with per-character chain configs from plan/rig metadata:
  `frames = overlapping_action.apply(frames, rig="R15" if rig.type == "R15" else "R6", params={"chains": chains})`.
  Keep `chains=[]` by default so existing scenes render identically.
- **Suggested chain configs** (once geometry exists): cape `{"kind":"cape","anchor":"UpperTorso","segments":5}`,
  feathers `{"kind":"feather","anchor":"Head","segments":3}`, tail `{"kind":"tail","anchor":"Hips","segments":4}`
  (five cape columns would need 5 column configs with laterally offset anchors until cloth columns exist).
- **Bake placement**: in `bounce/core/anim.py::Scene.bake`, add `secondary` to each actor state dict (or attach it in
  the render-side loader) from the solver output; `frame["secondary"]` is already JSON-friendly (plain lists/floats).
- **Renderer attachment (not implemented here)**: no rig has cape/hair/feather geometry yet. When added, parent
  procedural chain bones/curves under the real `UpperTorso`/`Head` bone (or under root) and apply each segment's
  local rotation as `Rx(x)` then `Ry(-y)` relative to its hanging rest direction; or rebuild the polyline by adding
  `segment_len * dir_local` per segment from the anchor. Do not re-simulate per render frame — consume the baked
  `secondary` rows so preview and final match. R15 attach should use the actual bone matrix; R6 can attach to the root
  or a simple torso/head empty. `head_follow` is already applied to R6 `joints["Head"]` by the solver.
- **Do not** let the R6/R15 joint loops overwrite `secondary`; it is a separate key from `joints`/`r15_joints`.

## Known limits

- **No visible effect yet**: R6 and R15 have no cape/feather/hair bones; this module only produces the solver and
  the `frame["secondary"]` contract. Renderer geometry/attachment is a P2 follow-up.
- **Five cape columns / cloth constraints not implemented**: one chain per config; `columns` spacing ("five columns
  keep their distance"), self-collision, "keep it out of his back", and collisions with body/arms/ground are absent.
  A multi-column look needs multiple offset-anchor chain configs or a future cloth pass.
- **Anchor approximation**: ignores torso/head/spine joint rotations, lean, crouch, root pivot and ground contact.
  A chain anchored to `Head` or `UpperTorso` follows root translation/yaw only, not head nods or torso bends; actual
  attachment should be reconciled with the bone matrix in P2.
- **No twist DOF**: output is 2 swing angles per segment plus reserved `z=0`; no roll/twist about the link axis, no
  per-segment mass/bend stiffness.
- **Gimbal representation near lateral horizontal**: the 2-angle swing encoding is degenerate when a segment points
  near horizontal sideways (`y ≈ ±π/2`); `x` can jump by ~π while the 3D direction changes smoothly, and directions
  near straight overhead are not distinguishable. Caused by the fixed data contract, not the spring solver.
- **Wind uses instantaneous finite-difference speed**: a teleport/cut in root position creates a one-frame speed spike
  (wind can saturate at its angle clamp); acceleration push is clamped to 120 m/s² as specified, wind is not
  speed-capped beyond the angle clamp (`1.2 rad` for feather/tail, vector normalisation for cape).
- **Ripple periodicity**: ripples use two incommensurate deterministic sines (never random), so "never looks the same
  twice" holds visually for normal clip lengths but is not mathematically aperiodic.
- **No pre-roll**: frame 0 starts at settled hanging rest. Clips that begin mid-run/turn have a short start-up
  transient; extend the track backward if pre-warmed motion is needed.
- **Stiffness/damping semantics changed from the first Verlet draft**: `stiffness` now scales spring frequency by
  `sqrt` (still clamped `0..1`); `damping` is mapped to a clamped damping ratio per segment rather than a PBD
  constraint. Legacy chain dicts still run and settle but are not numerically identical to the old Verlet solver.
- **Minor edge cases**: duplicate chain names overwrite the same `secondary` key with the last simulated chain;
  non-chronological `t` falls back to `1/fps`; unsupported rigs and empty/missing inputs are safe copies.
- `head_follow` affects only R6 `Head` (nod/tilt, clamped ±0.2 rad), never arms; R15 ignores it.

## Verification

From the repo root (`/home/sahil/town-story-engine`):

```bash
python3 -m py_compile bounce/core/realism/overlapping_action.py
python3 -m unittest -v tests.test_realism_overlapping_action
```

14 tests cover R6 and R15: no-chain pass-through, static near-rest stability, root acceleration lag → rebound →
settle, gravity vs zero-gravity hanging, determinism/input immutability, 1-frame/empty/missing-field safety, R6
opt-in `head_follow`, legacy helper checks, source kind presets/clamps, cape ~35° below level at 4.71 m/s with
smooth non-repeating ripples, feather/tail tip-dominated wind, independent root/tip oscillation frequencies, and
120-m/s²-capped vs uncapped acceleration push behaviour.
