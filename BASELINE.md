# Closing the latch

**When should the gripper let go?**

[Interactive study](https://krist21a.github.io/assembly.html) · [中文](BASELINE.zh-CN.md) · [Watch the simulation](media/demo.mp4) · [Experiment notes](EXPERIMENTS.md) · [Paired outcomes](evidence/contrasts.txt) · [Sources](THIRD_PARTY_NOTICES.md)

[![Bimanual assembly](media/cover.jpg)](media/demo.mp4)

*MuJoCo · 2 × Panda · 20 s*

Two Panda arms feed a flexible cable into a connector. Under the stronger pull, releasing it before closing the latch lost all twelve trials.

## Experimental design

Each seed starts with pickup, transport and insertion. Fork the same held state into three release sequences at each of two nominal tail loads. The score includes retention after release. A separate torque-limited fixture drives the lid.

### 7.5 mN

| Policy | Successes | Rate |
|:---|---:|---:|
| Close · timed release | 11 / 12 | 91.7% |
| Close · force feedback | 10 / 12 | 83.3% |
| Release first | 0 / 12 | 0.0% |

### 1.5 mN

| Policy | Successes | Rate |
|:---|---:|---:|
| Close · timed release | 10 / 12 | 83.3% |
| Close · force feedback | 10 / 12 | 83.3% |
| Release first | 11 / 12 | 91.7% |

**Interpretation.** The timing baseline matches or beats force feedback under the stronger pull. These data support closing first. The spring load, detent and compression are modeled. Electrical continuity and production tolerances remain untested.

## Reproduce

Start with a clean copy. These first two checks use only the Python standard library.

~~~bash
python -B verify_assets.py
python -B reproduce.py
~~~

In an activated Python 3.12 environment, run the deeper checks.

~~~bash
python -m pip install -r requirements.txt
python -B reproduce.py --deep
python -B paired.py
python -B reproduce.py --deep --all
~~~

Rerun pickup through release in MuJoCo for seed 4600. Check failure labels, three distances within 0.00001 mm and the absence of solver warnings. Add --all for all 12 seeds and 72 branches.

Successful checks print PASS. Use normal Python mode with assertions enabled. The verified environment is CPython 3.12.3 on Windows x64. The scripts accept local inputs and require no network after dependency installation.

## Evidence

[open_slot](evidence/open_slot.csv) · [release](evidence/release.csv) · [latch](evidence/latch.csv) · [handoff](evidence/handoff.csv)

The standalone contrast report uses 5,000 paired bootstrap draws with random seed 124, grouped by seed. Intervals are descriptive percentile ranges, unadjusted for multiple comparisons. A zero-width bootstrap interval reflects the observed pairs only.

See [experiment notes](EXPERIMENTS.md) for scoring, ablations and the separation between replay and regeneration. See [rights and reuse](LICENSE.md). Use the [citation metadata](CITATION.cff) for attribution.
