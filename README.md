# SignGuard AI — road-sign visibility & damage audit

**By Ahmad Faraz Khan, Senior Full-Stack AI Engineer (Islamabad, Pakistan).**

A faded STOP sign at night, a school-crossing sign hidden behind branches,
a speed sign tilted away from traffic: drivers cannot obey signs they
cannot see. Road authorities usually discover these one complaint at a
time. SignGuard AI audits **every** sign on a corridor and answers the
three questions a maintenance team actually has: **how visible is each
sign, what exactly is wrong with it, and which repairs protect the most
drivers first within a limited crew budget?**

![Corridor audit](outputs/corridor_audit.png)
![Defects and detection quality](outputs/defects.png)
![Repair triage](outputs/triage.png)

Demo videos: [`media/presentation.mp4`](media/presentation.mp4) (30 s) and
[`media/workflow.mp4`](media/workflow.mp4) (24 s), 1280×720, rendered from
the real run and real code on the build computer. Dashboard:
[`index.html`](index.html) with English | Urdu | Arabic | Chinese switcher
(one language at a time, RTL for Urdu/Arabic, choice persisted).

## Measured results (seeded synthetic corridor, stated honestly)

Seed `20261231`, 240 signs on a 60 km corridor. Ground-truth defect labels
come from the true simulated state; the detector only sees noisy
camera-style estimates, so the scores below are earned, not staged.
**This is synthetic data — no real camera imagery was used.**

| Metric | Value |
|---|---|
| Signs audited | 240 (60 km corridor) |
| Visibility bands | 91 good · 88 watch · 41 poor · 2 critical · 18 recheck |
| Mean visibility (scored signs) | 69.3 / 100 |
| Defect detection precision / recall / **F1** | 0.736 / 0.891 / **0.806** (macro F1 0.795) |
| Coverage | 92.5% scored, 18 abstained (too small / too occluded to judge) |
| Defective signs found | 117 of 240 |
| Defects flagged | occluded 63 · damaged 33 · tilted 32 · missing reflectivity 28 · faded 22 |
| Top risk | SG-159 STOP sign, km 36.13, visibility 49.3, risk 102.65 |
| 40 crew-hour plan (exact optimum) | 29 repairs in 39.8 h, covers **49.5%** of total risk |
| Greedy plan vs exact | within **0.74%** of optimal risk coverage |
| Tests | **40/40 pass** |
| Runtime | ~21 ms, pure Python standard library, zero dependencies, offline |

Per-label F1: occluded 0.847 · faded 0.829 · damaged 0.814 · tilted 0.787 ·
missing reflectivity 0.696. Night reflectivity is honestly the hardest
label — that is exactly what a real deployment would improve first with a
flash/no-flash image pair.

## How it works

```mermaid
flowchart LR
    A[Corridor sign observations<br/>type, tilt, contrast, occlusion,<br/>graffiti, reflectivity, distance] --> B[Visibility score 0-100<br/>+ uncertainty]
    B --> C{Too small or<br/>too occluded?}
    C -->|yes| D[Abstain: recheck list<br/>never guessed]
    C -->|no| E[Multi-label defects<br/>faded / occluded / tilted /<br/>damaged / missing reflectivity]
    E --> F[Risk ranking<br/>severity x criticality<br/>x traffic x road class]
    F --> G[Budget selection<br/>greedy checked vs<br/>exact DP knapsack]
    G --> H[Crew route<br/>ordered by km marker]
```

- **Scene model** (`signguard/scene.py`) — 10 sign types (stop, school
  crossing, speed limit, yield, sharp curve, pedestrian crossing, no
  entry, direction/distance/tourist info) with shape, colour class,
  criticality (stop/school = 5, info = 1), tilt, fading/contrast,
  occlusion split into vegetation vs other, graffiti/damage, night
  reflectivity, camera distance, km marker, road class and traffic
  volume. Degradation is correlated through a per-sign neglect factor,
  the way real corridors age.
- **Visibility scoring** (`signguard/scoring.py`) — geometric-mean fusion
  of contrast, occlusion, tilt, reflectivity, graffiti and distance into
  0–100, with an uncertainty estimate. Signs too small in frame
  (< 260 px apparent face) or > 80% occluded are **abstained** to a
  recheck list instead of being silently scored.
- **Defect classification + benchmark** (`signguard/defects.py`) —
  multi-label flags from observed values only, benchmarked per label
  against ground truth (precision/recall/F1, coverage reported).
- **Repair triage** (`signguard/triage.py`) — risk = defect severity ×
  sign criticality × log traffic exposure × road-class factor ×
  visibility penalty. Crew-hours depend on the defect mix. Selection
  under a crew-hour budget is greedy by risk/hour, **verified against an
  exact DP knapsack** (0.05 h units) so the optimality gap is measured.
  The chosen stops are ordered by km marker into one crew route.

### Why this is different

Most sign-recognition demos stop at naming the sign. Municipalities do not
need another label — they need a defensible repair order under a budget.
SignGuard's scarce layer is the decision stack after detection:
uncertainty-aware abstention, criticality-weighted risk (a hidden STOP
sign outranks a faded tourist sign every time), and budget selection with
a measured optimality gap, all offline in dependency-free Python that a
district office laptop can run.

## Run it

Windows PowerShell:

```powershell
git clone https://github.com/AhmadFarazKha/signguard-ai.git
cd signguard-ai
python -m signguard demo
python -m signguard triage --budget 40
python -m signguard benchmark
python -m unittest discover -s tests -v
```

Linux / macOS:

```bash
git clone https://github.com/AhmadFarazKha/signguard-ai.git
cd signguard-ai
python3 -m signguard demo
python3 scripts/run_demo.py          # writes outputs/ charts + results.json
python3 -m unittest discover -s tests -v
```

Optional (charts/videos only): `pip install Pillow`, then
`python3 scripts/build_demo_video.py`. The core needs no installs at all.
Open `index.html` in any browser for the 4-language dashboard.

## Project layout

```
signguard/   scene.py scoring.py defects.py triage.py pipeline.py charts.py cli.py
tests/       40 unittest tests
scripts/     run_demo.py  build_demo_video.py
outputs/     results.json + 3 PNG charts from the real run
media/       presentation.mp4 (30 s) + workflow.mp4 (24 s)
index.html   4-language dashboard (EN | UR | AR | ZH, RTL, persisted)
```

## Credits & licences

Original code by Ahmad Faraz Khan, MIT licence (see `LICENSE`). Concepts
drawn from general road-safety practice: sign criticality ordering,
retroreflectivity as the night-visibility criterion, and 0/1 knapsack
budget selection. Pillow (HPND licence) is used only for charts/videos;
ffmpeg (LGPL/GPL) only to encode the demo videos. No third-party data,
models, or imagery are included.

## Limitations (honest)

- Synthetic labelled data only. The observation model (noise growing with
  distance) is a stand-in for a real detector's estimates; precision/recall
  on real dashcam imagery will differ and must be measured before any
  operational use.
- No image processing yet: the pipeline consumes per-sign attribute
  estimates. A YOLO/OpenCV front end that produces those estimates from
  frames is the natural next step; the scoring/triage layers are designed
  to sit behind it unchanged.
- Crew-hours and risk weights are planning estimates, not surveyed costs;
  calibrate them with the maintaining authority.
- Reflectivity from a single daytime estimate is weak (F1 0.696); a
  night pass or flash pair is the honest fix.

## Roadmap

1. Dashcam front end (YOLO + OpenCV) emitting the same observation schema.
2. Night reflectivity pass; GPS-mapped recheck route for abstained signs.
3. Before/after verification: re-audit repaired signs, close the loop.
4. Export work orders (CSV/GeoJSON) for municipal maintenance systems.

## Author

**Ahmad Faraz Khan** — Senior Full-Stack AI Engineer, Islamabad/Rawalpindi,
Pakistan. Open to AI Engineer, Computer Vision and Machine Learning roles,
on-site in Pakistan and remote worldwide.
GitHub: https://github.com/AhmadFarazKha
