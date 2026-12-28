<div align="center">

# THREADLOCK

**When can a robot let go of a flexible circuit?**

[![MuJoCo](https://img.shields.io/badge/MuJoCo-Physics_Sim-0F172A?style=flat-square)](https://mujoco.org/)
[![Robots](https://img.shields.io/badge/Setup-2%C3%97_Panda_%2B_Allegro_Hand-1E3A8A?style=flat-square)](threadlock/STATUS.md)
[![Blender Cinema](https://img.shields.io/badge/Film-1080p_Single--Take_Blender-F59E0B?style=flat-square)](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4)
[![Paired P1](https://img.shields.io/badge/Paired_P1-20%2F20_vs_0%2F20-10B981?style=flat-square)](threadlock/results/P1.csv)

**English** · [中文](README.zh-CN.md) · [32 s Film](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4) · [Paper](threadlock/paper/en.md) · [Trial Data](threadlock/results/P1.csv) · [Reproduce](threadlock/reproducibility/README.md) · [Interactive Baseline](https://krist21a.github.io/assembly.html)

</div>

<div align="center">
  <a href="https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4">
    <img src="media/threadlock.gif" alt="Two Panda arms insert a flexible circuit and an Allegro hand closes the connector" width="94%" />
  </a>
  <br /><sub>Accelerated preview · Full film follows one continuous H02 MuJoCo trial via a single Blender camera (1080p, 24 fps, variable speed, synthesized sound) · <a href="https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G_silent.mp4">Silent film</a> · <a href="threadlock/cinema/THREADLOCK_G.blend">Editable scene</a> · <a href="threadlock/cinema/frames.csv">Frame map</a></sub>
</div>

Two **Franka Panda** arms share a flexible printed circuit (FPC). An **Allegro dexterous hand** lifts the connector cover with its ring finger, holds the cable at the entrance with thumb and index finger, and presses the cover shut with its middle finger. After withdrawal, the simulator tests retention under load.

---

## 🎬 Blender Cinema Gallery (H02 Single-Take)

<table>
  <tr>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/wide.png" alt="THREADLOCK wide cinema view" width="100%" />
      <sub><b>Wide Establishing View</b> · Dual Panda arms + Allegro hand &amp; fixture</sub>
    </td>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/entry.png" alt="Flexible circuit alignment at connector entry" width="100%" />
      <sub><b>Connector Entry Alignment</b> · FPC approaching the open latch</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/front.png" alt="Front view of dexterous latch closure" width="100%" />
      <sub><b>Front Closure View</b> · Simultaneous holding &amp; latch actuation</sub>
    </td>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/palm.png" alt="Palm perspective during connector closure" width="100%" />
      <sub><b>Palm Perspective</b> · Ring / thumb / index / middle coordination</sub>
    </td>
  </tr>
</table>

---

## 🔬 Key Finding: A Closed Cover Can Hide a Shallow Insertion

In matched trial **29010**, the connector cover ended near `0°` in both branches. When the fingers **held the circuit through closure**, the shallowest corner ended **`3.496 mm`** inside. **Releasing first** left it at **`1.610 mm`** — the cover trapped the circuit in the wrong position.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="threadlock/perception/P1_29010_active.png" alt="Trial 29010 active hold through closure" width="100%" />
      <sub><b>Close While Holding (29010)</b> · Shallowest corner <b>3.496 mm</b> inside</sub>
    </td>
    <td align="center" width="50%">
      <img src="threadlock/perception/P1_29010_late.png" alt="Trial 29010 release before closure" width="100%" />
      <sub><b>Release First (29010)</b> · Shallowest corner <b>1.610 mm</b> (shallow trap)</sub>
    </td>
  </tr>
</table>

<div align="center">
  <img src="threadlock/connectors/trial_01/mechanisms.png" alt="Connector latch mechanics diagram" width="88%" />
  <br /><sub>Connector latch mechanics and passive cover-pivot contact geometry</sub>
</div>

### Paired Branch Flow & P1 Results

```mermaid
flowchart LR
    A["20 Matched Simulated States<br/>(Pre-opened cover)"] --> B["Branch 1: Close → Timed Unload"]
    A --> C["Branch 2: Close → Pad-Force Unload"]
    A --> D["Branch 3: Release → Close"]
    B --> E["Withdrawal &amp; Load Test<br/>20 / 20 mechanical"]
    C --> F["Withdrawal &amp; Load Test<br/>20 / 20 mechanical"]
    D --> G["Withdrawal &amp; Load Test<br/>0 / 20 mechanical"]
```

| Release Order | Mechanical Endpoint | Also Within `40 µm` Throughout |
| :--- | :---: | :---: |
| **Close, then unload on a timer** | **20 / 20** | 2 / 20 |
| **Close, then unload using pad forces** | **20 / 20** | 2 / 20 |
| **Release, then close** | **0 / 20** | 0 / 20 |

Each of 20 matched states branched into all three policies. The extra screen checks numerical penetration at every contact and step, exposing simulator precision limits. Closing first improved retention under these conditions; force feedback showed no further gain over timing. *The P1 comparison starts with an open cover; the film shows the separate H02 development run. Hardware performance, wear, and electrical continuity remain untested.*

[Study protocol](threadlock/protocols/P1.md) · [Per-step audit summary](threadlock/results/P1_audit.csv) · [Failure & rework film](threadlock/media/F_rework.mp4) · [Known limits](threadlock/STATUS.md) · [20 lessons (ZH)](threadlock/lessons/README.md)

---

## 🚀 Run & Explore Locally

Open the [cinema player](threadlock/cinema/index.html) or [interactive research player](threadlock/index.html) locally after cloning (frame stepping with synchronized flap angle, insertion depth, and grip force).

Use **Python 3.12** in a clean environment at the repository root:

```sh
python -B verify_assets.py
python -m pip install -r threadlock/reproducibility/requirements.txt
python -B threadlock/reproducibility/verify.py
```

See the [reproduction guide](threadlock/reproducibility/README.md) for the H02 replay and published-data scope.

---

## 🕰️ Earlier Benchmark

The [original dual-gripper benchmark](BASELINE.md) used an independent fixture to turn the lid. Its code, [experiment notes](EXPERIMENTS.md), [interactive study](https://krist21a.github.io/assembly.html), and [original revision](https://github.com/Krist21a/THREADLOCK/tree/86785d2f4a6ec37416c5295b70bd986bd7700da5) remain available. Root commands `python -B reproduce.py` and `python -B paired.py` belong to that benchmark. The dexterous-hand study lives in [`threadlock/`](threadlock/).

[Asset provenance](THIRD_PARTY_NOTICES.md) · [Rights & reuse](LICENSE.md) · [Citation](CITATION.cff)
