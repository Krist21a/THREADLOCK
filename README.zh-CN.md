<div align="center">

# THREADLOCK · 双臂灵巧手装配柔性排线

**连接器已经合上，机器人的手就可以松开了吗？**

[![MuJoCo](https://img.shields.io/badge/MuJoCo-Physics_Sim-0F172A?style=flat-square)](https://mujoco.org/)
[![Robots](https://img.shields.io/badge/Setup-2%C3%97_Panda_%2B_Allegro_Hand-1E3A8A?style=flat-square)](threadlock/STATUS.md)
[![Blender Cinema](https://img.shields.io/badge/Film-1080p_Single--Take_Blender-F59E0B?style=flat-square)](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4)
[![Paired P1](https://img.shields.io/badge/Paired_P1-20%2F20_vs_0%2F20-10B981?style=flat-square)](threadlock/results/P1.csv)

[English](README.md) · **中文** · [32 秒一镜到底](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4) · [中文报告](threadlock/paper/zh.md) · [逐例结果](threadlock/results/P1.csv) · [复现说明](threadlock/reproducibility/README.md) · [旧版交互页](https://krist21a.github.io/assembly.html?lang=zh)

</div>

<div align="center">
  <a href="https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4">
    <img src="media/threadlock.gif" alt="双臂夹取、对准和插入排线，灵巧手完成压盖" width="94%" />
  </a>
  <br /><sub>加速预览 · 正片使用一台 Blender 摄影机连续跟随 H02 仿真（1080p、24 fps，接触处变速并配机械拟音）· <a href="https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G_silent.mp4">无声版</a> · <a href="threadlock/cinema/THREADLOCK_G.blend">可编辑场景</a> · <a href="threadlock/cinema/frames.csv">逐帧映射</a></sub>
</div>

双 **Franka Panda** 机械臂协作夹取柔性排线（FPC），**Allegro 灵巧手**以无名指钩起翻盖、拇指与食指稳持排线入口、中指推动翻盖越过卡点；手指撤离后，仿真台架继续施加载荷，检验排线能否稳固保持在位。

---

## 🎬 Blender 电影级关键帧（H02 一镜到底）

<table>
  <tr>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/wide.png" alt="THREADLOCK 全景视角" width="100%" />
      <sub><b>全景机位</b> · 双 Panda 机械臂、Allegro 灵巧手与连接器工装</sub>
    </td>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/entry.png" alt="柔性排线对准连接器入口" width="100%" />
      <sub><b>入口对准</b> · 柔性排线接近已掀开的连接器插槽</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/front.png" alt="前视压盖瞬间" width="100%" />
      <sub><b>前视压盖</b> · 持线与推盖动作并行协同</sub>
    </td>
    <td align="center" width="50%">
      <img src="threadlock/blender/hero/palm.png" alt="掌心视角闭盖配合" width="100%" />
      <sub><b>掌心视角</b> · 无名指 / 拇指 / 食指 / 中指分工配合</sub>
    </td>
  </tr>
</table>

---

## 🔬 核心发现：同样是闭盖，插深相差近两毫米

在 **29010** 号配对初态中，两种动作顺序最终都让翻盖回到零度附近。**先闭盖再松手**时，排线最浅角的插深为 **`3.496 mm`**；**先松手再闭盖**仅剩 **`1.610 mm`**——翻盖反而把退出来的排线锁死在了错误位置。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="threadlock/perception/P1_29010_active.png" alt="29010 先闭盖再松手" width="100%" />
      <sub><b>先闭盖再松手（29010）</b> · 最浅角插深 <b>3.496 mm</b></sub>
    </td>
    <td align="center" width="50%">
      <img src="threadlock/perception/P1_29010_late.png" alt="29010 先松手再闭盖" width="100%" />
      <sub><b>先松手再闭盖（29010）</b> · 最浅角仅剩 <b>1.610 mm</b>（浅插锁死）</sub>
    </td>
  </tr>
</table>

<div align="center">
  <img src="threadlock/connectors/trial_01/mechanisms.png" alt="连接器锁扣机理示意" width="88%" />
  <br /><sub>连接器锁扣机理与被动盖轴接触几何</sub>
</div>

### 配对分叉实验与 P1 结果

```mermaid
flowchart LR
    A["20 个配对仿真初态<br/>（预开盖插接状态）"] --> B["分支 1：先闭盖 → 定时卸力"]
    A --> C["分支 2：先闭盖 → 指衬力卸力"]
    A --> D["分支 3：先松手 → 再闭盖"]
    B --> E["撤离与载荷保持<br/>20 / 20 机械通过"]
    C --> F["撤离与载荷保持<br/>20 / 20 机械通过"]
    D --> G["撤离与载荷保持<br/>0 / 20 机械通过"]
```

| 操作顺序 | 机械终点通过 | 再要求全程接触穿透 ≤ `40 µm` |
| :--- | :---: | :---: |
| **先闭盖，再定时卸力** | **20 / 20** | 2 / 20 |
| **先闭盖，再按指衬力卸力** | **20 / 20** | 2 / 20 |
| **先松手，再闭盖** | **0 / 20** | 0 / 20 |

P1 将 20 个独立仿真初态各分成三支，在完全相同的插接状态起跑。结果显示先闭盖显著改善保持率，而指衬力反馈未带来额外通过率提升；附加的全接触筛查也诚实暴露了仿真数值穿透的精度边界。*P1 从预开盖开始，正片另用 H02 开发工况展示完整开盖过程；尚无实机可靠性、电气导通或磨损数据。*

[实验协议](threadlock/protocols/P1.md) · [全程筛查](threadlock/results/P1_audit.csv) · [失败与返修影片](threadlock/media/F_rework.mp4) · [能力边界](threadlock/STATUS.md) · [20 课自学材料](threadlock/lessons/README.md)

---

## 🚀 本地播放与复现

克隆仓库后可直接打开 [一镜到底放映页](threadlock/cinema/index.html) 与 [研究交互页](threadlock/index.html)，支持逐帧同步查看翻盖角、插深和夹持力。

在仓库根目录使用 **Python 3.12** 独立环境运行：

```sh
python -B verify_assets.py
python -m pip install -r threadlock/reproducibility/requirements.txt
python -B threadlock/reproducibility/verify.py
```

H02 回放与数据范围详见 [复现说明](threadlock/reproducibility/README.md)。

---

## 🕰️ 早期双夹爪基准

[旧版双夹爪实验](BASELINE.zh-CN.md) 由独立工装驱动盖轴。其[实验笔记](EXPERIMENTS.md)、[交互演示](https://krist21a.github.io/assembly.html?lang=zh)、[原始提交](https://github.com/Krist21a/THREADLOCK/tree/86785d2f4a6ec37416c5295b70bd986bd7700da5) 与根目录复现脚本（`python -B reproduce.py`、`python -B paired.py`）均继续保留；新版灵巧手研究位于 [`threadlock/`](threadlock/)。

[模型与许可](THIRD_PARTY_NOTICES.md) · [复用说明](LICENSE.md) · [引用](CITATION.cff)
