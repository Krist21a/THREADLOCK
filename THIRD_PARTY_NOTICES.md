# Asset provenance

Panda XML and meshes come from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/franka_emika_panda). The [Apache-2.0 license](src/09_FPC_Assembly/vendor/franka_emika_panda/LICENSE) and [source hashes](src/09_FPC_Assembly/vendor/franka_emika_panda/source.json) travel with them. Upstream README is verbatim and references upstream-only illustration and changelog. [Hirose FH12A-30S-0.5SH(55)](https://www.hirose.com/en/product/p/CL0586-0556-5-55) informed the independently constructed connector. No vendor STEP or drawing is included.

[Credits](media/CREDITS.txt) · [Inventory](SHA256SUMS)

Simulations illustrate research conditions. No manufacturer endorsement is implied.

## THREADLOCK

The second study adds the [Wonik Allegro V3 hand](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/wonik_allegro) with its [SimLab BSD license](threadlock/assets/wonik_allegro/LICENSE) and [source record](threadlock/assets/wonik_allegro/source.json). The [Panda license](threadlock/assets/panda/LICENSE) and both original model directories are retained. The generated scene combines the two arms, modifies mounting and contact geometry, and adds fingertip tooling, a flexible cable, a passive cover and a test fixture. Blender materials and the PCB dressing serve visualization. The G soundtrack consists of synthesized mechanical effects timed to the simulated motion. It contains no music or recordings.

[Component notes](threadlock/assets/README.md) · [Connector model](threadlock/assets/hirose/README.md) · [Film provenance](threadlock/cinema/README.md)
