# 来源与修改边界

- [双臂来源与 SHA-256](panda/source.json)来自本地 09 的同一份 [Menagerie Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/franka_emika_panda)，[Apache 2.0](panda/LICENSE)。保留原始文件，运行时复制为两个运动树、加前缀、重力补偿、改后爪衬套和前法兰。几何按 m。
- [右手来源与 SHA-256](wonik_allegro/source.json)为同提交下的 [Wonik Allegro V3](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/wonik_allegro)，[SimLab BSD-2-Clause](wonik_allegro/LICENSE)。以公开 XML 和 11 个 STL 构造右手，源文件不改。运行时合并默认类、重定安装轴、加工具、有限力控与等效惯量。新场景和浏览器资产保留网格比例，未重制厂商商标。
- [连接器原厂材料核验](hirose/README.md)和[账本](hirose/manifest.json)。研究模型采用外形和带端数据独立构造参数化代理。本机已有 STEP 只读核对，未嵌入。未分发原厂图纸。不提供生产图签。
- 基础站、离散带、传感和影像程序分别从本地 09、10、11 的代码与思路演进，见[旧项目审计](../audit/l0/legacy_assets.md)。历史虚拟闭盖驱动仅在独立 L0 镜像内。第三方许可与来源说明一并保留。
- [P1 清单](../protocols/P1.lock.json)核验两个模型目录。导出的 XML 省略绝对网格路径，必须通过项目的 Python 生成器和内存资源加载，不能脱离 assets 直接打开。
