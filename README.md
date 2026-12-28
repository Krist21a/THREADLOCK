# THREADLOCK

**When can a robot let go of a flexible circuit?**

[Watch the 32 s film](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4) · [中文](README.zh-CN.md) · [Paper](threadlock/paper/en.md) · [Trial data](threadlock/results/P1.csv) · [Reproduce](threadlock/reproducibility/README.md)

[![Two Panda arms insert a flexible circuit and an Allegro hand closes the connector](media/threadlock.gif)](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4)

*Accelerated preview. The full film follows a single MuJoCo trial through one continuous Blender camera move. 1080p, 24 fps, variable speed, synthesized mechanical sound. [Silent film](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G_silent.mp4) · [Editable scene](threadlock/cinema/THREADLOCK_G.blend) · [Frame map](threadlock/cinema/frames.csv)*

Two Panda arms share a flexible printed circuit. The ring finger lifts the connector cover. The thumb and index finger hold the cable at the entrance while the middle finger presses the cover shut. After withdrawal, the model tests retention under load.

## A closed cover can hide a shallow insertion

In trial **29010**, the cover ended near zero degrees in both branches. When the fingers held the circuit through closure, the shallowest corner ended **3.496 mm** inside. Releasing first left it at **1.610 mm**. The cover trapped the circuit in the wrong position.

| Release order | Mechanical endpoint | Also within 40 µm throughout |
|---|---:|---:|
| Close, then unload on a timer | 20 / 20 | 2 / 20 |
| Close, then unload using pad forces | 20 / 20 | 2 / 20 |
| Release, then close | 0 / 20 | 0 / 20 |

Each of 20 matched simulated states branched into all three policies. The extra screen checks numerical penetration at every contact and step. Closing first improved retention in these conditions. Force feedback showed no further gain over timing. The P1 comparison starts with an open cover. The film shows the separate H02 development run. Hardware performance, wear and electrical continuity remain untested.

[Study protocol](threadlock/protocols/P1.md) · [Per-step audit summary](threadlock/results/P1_audit.csv) · [Failure and rework film](threadlock/media/F_rework.mp4) · [Limits](threadlock/STATUS.md)

## Run the study

Use Python 3.12 in a clean environment at the root of this repository.

~~~sh
python -B verify_assets.py
python -m pip install -r threadlock/reproducibility/requirements.txt
python -B threadlock/reproducibility/verify.py
~~~

Open [the film player](threadlock/cinema/index.html) or [the research dashboard](threadlock/index.html) locally after cloning. The player supports frame stepping and synchronized simulation readings. See [the reproduction guide](threadlock/reproducibility/README.md) for the H02 replay and the scope of the published data.

## Earlier work

The [original dual-gripper benchmark](BASELINE.md) used an independent fixture to turn the lid. Its code, [experiment notes](EXPERIMENTS.md), [interactive study](https://krist21a.github.io/assembly.html) and [original revision](https://github.com/Krist21a/THREADLOCK/tree/86785d2f4a6ec37416c5295b70bd986bd7700da5) remain available. The root commands `python -B reproduce.py` and `python -B paired.py` belong to that benchmark.

[Asset provenance](THIRD_PARTY_NOTICES.md) · [Rights and reuse](LICENSE.md) · [Citation](CITATION.cff)
