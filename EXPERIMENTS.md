# When should the gripper let go?

### Three fixtures, three different questions

1. The [open slot](src/09_FPC_Assembly/protocol.md) isolates inspection and retry. Retry passes 23/24, inspect once 17/24 and adaptive inspection 18/24.
2. In the [unlatched fixture](src/10_FPC_FH12A/protocol.md), the servo cohort seats 24/24 while held. Only 9/24 meet both held and released criteria.
3. The [latch experiment](src/11_FPC_Latch/routed.md) uses 4600–4605 and 7400–7405. The three policies share pickup and release preparation. The two nominal loads reuse those seeds. Treat them as paired conditions. This additional experiment was designed after inspection of earlier results.

### Mechanical contract

The independent geometry targets a 30-contact, 0.5 mm pitch connector. Tape width is 15.5 mm and nominal end thickness is 0.30 mm. The 0.52 mm opening is a modeling choice. A spring anchor moves by 2.50 mm during release. Actual tension depends on the tape motion. The routed force is capped at 11 mN.

[Scoring code](src/11_FPC_Latch/benchmark.py) requires held depth ≥3.30 mm and hands-free depth ≥3.20 mm. It also checks maximum depth, penetration, jaw separation, stop contact, lid angle ≤2°, compression ≥0.04 N and proof pull ≥0.035 N. A pass indicates mechanical retention in this fixture. [Model assumptions](src/11_FPC_Latch/MECHANICS.md) and [branching code](src/11_FPC_Latch/routed.py) specify the constraints.

Each row of handoff.csv is keyed by seed, level and mode. The prefix hash ties paired conditions to a common state. Check the failure column before interpreting end depth. The timed policy's extra success under strong pull rules out a claim of superior force feedback.

## Paired analysis

The standalone contrast report uses 5,000 paired bootstrap draws with random seed 124, grouped by seed. Intervals are descriptive percentile ranges, unadjusted for multiple comparisons. A zero-width bootstrap interval reflects the observed pairs only.

~~~text
handoff {'level': 'heavy'} | active vs late | +10 -0 =2 | delta +83.33 pp | 95% bootstrap [+58.33, +100.00] | 12 seed blocks
handoff {'level': 'heavy'} | active vs fixed | +0 -1 =11 | delta -8.33 pp | 95% bootstrap [-25.00, +0.00] | 12 seed blocks
handoff {'level': 'light'} | active vs late | +0 -1 =11 | delta -8.33 pp | 95% bootstrap [-25.00, +0.00] | 12 seed blocks
handoff {'level': 'light'} | active vs fixed | +0 -0 =12 | delta +0.00 pp | 95% bootstrap [+0.00, +0.00] | 12 seed blocks
~~~

[Reproduction instructions](README.md) · [Asset inventory](SHA256SUMS)
