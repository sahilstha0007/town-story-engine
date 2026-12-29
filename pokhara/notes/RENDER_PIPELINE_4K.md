# Pokhara 2.5D — 4K render plan (GitHub Actions)

_25 Dec 2026 · Target: 8–10 min, 9:16 vertical, 2.5D short film in the MUNA/Pokhara look. Status: spec only — no workflow, benchmark, or film render has been run._

## Locked spec

| Item | Setting |
|---|---|
| Runtime | 8–10 min |
| Frame | 9:16, **2160×3840 (4K UHD vertical)** |
| Frame rate | 24 fps |
| Style | 2.5D (layered plates + camera/parallax comp), not full-3D Cycles |
| Art plates | 4K natively, 10–20% overscan; characters/titles built at 2×; nothing upscaled from 1080p |
| Render | 4K 2.5D comp, chunked across free public GitHub Actions runners |
| Master | ProRes 422 HQ (or 4444 if alpha), Rec.709, 24 fps |
| Delivery | H.264 High, yuv420p, 4K, CRF ~14–16 / 35–60 Mbps, AAC 320 kbps |
| 1080p copy | Downscaled from the 4K master, not rendered separately |

Frame count: 2 min @24 fps = 2,880; 8–10 min = 11,520–14,400 frames. 30 fps adds 25%.

Quality rules:
- The art limits quality, not the renderer. Crisp 4K layers + slow camera moves + clean grain beat upscaled plates.
- No optical-flow frame interpolation on parallax — it warps edges. Render real 24 fps.
- Titles are native vector/PNG at 4K, never enlarged poster text.
- 4K is the ceiling; 8K adds hours and disk for no visible gain on phone/festival screens.

## Why the old "50+ days" does not apply

That figure assumed the worst case on one laptop CPU:

- Every frame was a **full-3D Cycles** render like the poster (22k grass blades, 64 spp).
- 4K vertical, 10 min @24 fps = 14,400 unique frames.
- Measured poster: 2160×2880 @64 spp = **3:42** → 4K ≈ **~5 min/frame** → 14,400 × 5 min ≈ 72,000 min ≈ **50 days nonstop**.

The plan now drops both assumptions: **2.5D comp** (seconds per frame, not minutes) and **20 parallel free public runners** instead of one laptop.

## GitHub Actions facts (docs checked 25 Dec 2026)

| Limit | Value |
|---|---|
| Free public repo, standard runners | Unlimited minutes |
| `ubuntu-latest` standard runner | 4 vCPU, 16 GB RAM, 14 GB SSD |
| Concurrent jobs (Free plan) | 20 (public repos) |
| Max job duration | 6 h |
| Free artifact storage | 500 MB |
| Larger runners / GPUs | Require Team/Enterprise org; billed even on public repos |
| Paid GPU T4 (4-core, Linux) | $0.052/min |

Sources:
- https://docs.github.com/en/billing/reference/actions-runner-pricing
- https://docs.github.com/en/actions/reference/limits
- https://docs.github.com/en/actions/reference/runners/github-hosted-runners

## Estimated wall time (unbenchmarked)

Assumes 20 parallel standard runners, 4–12 s per 4K 2.5D frame (1–3 s at 1080p scaled 4×), and no queue delay.

| Target | Frames | Runner-hours | Wall time @20 jobs |
|---|---|---|---|
| 2 min, 4K, 24 fps | 2,880 | 3.2–9.6 h | **~15–35 min** |
| 8–10 min, 4K, 24 fps | 11,520–14,400 | 13–48 h | **~1–2.5 h** |

For comparison (full-3D, same runners): 8–10 min 1080p ≈ 2–3 days; 4K ≈ 8–12 days. Paid T4 GPU: 2 min 1080p ≈ $50–150; 4K ≈ $200–600.

## Chunked render workflow

1. Split the timeline into chunks (e.g. 10–30 s each).
2. Each GitHub Actions matrix job renders its chunk's frames on `ubuntu-latest`.
3. **Encode the chunk inside the runner** — do not upload 4K PNG sequences.
4. Push encoded chunks to external cloud storage and stitch the final master locally (or in one job).
5. Export the 4K H.264 delivery file and the downscaled 1080p copy from the master.

Why chunk + encode in-runner:
- Each runner has only 14 GB disk and 16 GB RAM; a few seconds of 4K PNGs can fill it.
- Free artifact storage is 500 MB — far below one 4K master (tens of GB) or an 8–10 min H.264 file (~2–4 GB).
- Public repos are public: treat repo files, workflow logs, and any artifact as visible.

## Measured vs assumed

| Number | Status |
|---|---|
| Poster render 3:42 at 2160×2880, Cycles 64 spp, this laptop | Measured |
| 1080×1920 ≈ 74 s/frame; 2160×3840 ≈ 296 s/frame | Pixel-scaled estimates from the poster |
| 1–3 s per 1080p 2.5D frame; 4–12 s per 4K frame | Assumed — no benchmark yet |
| 15–35 min (2 min) and 1–2.5 h (8–10 min) wall time | Extrapolated from those assumptions |
| GitHub Actions limits and pricing | From GitHub docs, 25 Dec 2026 |

## Risks

- **Runner memory/disk:** layered 4K comps may exceed 16 GB RAM or 14 GB disk; smaller chunks or fewer 4K layers per comp may be needed.
- **Artifact/transfer:** GitHub artifacts and repo storage cannot carry the master; external transfer is required.
- **"Free" is conditional:** free unlimited minutes apply only to standard runners on public repos. Larger runners and GPUs are paid, and public repos expose their contents.
- **Timing depends on real comp cost:** the 2× jump from 1080p to 4K per-frame time is an assumption until measured.

## First step before committing

Run a **~100-frame 4K benchmark chunk** on a public repo and record:

- seconds per frame (min/avg/max)
- peak RAM and peak disk per job
- encode time and output size per chunk
- actual queue/start delay across 20 parallel jobs

Then replace the assumed 4–12 s/frame with measured numbers and finalize chunk length and the transfer path.

## Open inputs

- Film premise / script (none provided yet)
- Whether 2.5D artwork/layers already exist or are built from scratch
- Exact 2.5D toolchain to schedule in each runner (Blender 2.5D comp, Python/Pillow, ffmpeg, etc.)
