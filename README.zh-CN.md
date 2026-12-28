# THREADLOCK · 双臂灵巧手装配柔性排线

**连接器已经合上，机器人的手就可以松开了吗？**

[播放 32 秒一镜到底](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4) · [English](README.md) · [中文报告](threadlock/paper/zh.md) · [逐例结果](threadlock/results/P1.csv) · [复现说明](threadlock/reproducibility/README.md)

[![双臂夹取、对准和插入排线，灵巧手完成压盖](media/threadlock.gif)](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G.mp4)

*上图为加速预览。正片使用一台 Blender 摄影机连续跟随 H02 仿真，1080p、24 帧每秒，接触处变速并配机械拟音。[无声版](https://raw.githubusercontent.com/Krist21a/THREADLOCK/main/threadlock/cinema/THREADLOCK_G_silent.mp4) · [可编辑场景](threadlock/cinema/THREADLOCK_G.blend) · [逐帧映射](threadlock/cinema/frames.csv)*

无名指钩起翻盖。双臂共同夹起排线，送到连接器入口。拇指与食指保持夹持，中指推动翻盖越过卡点。手指撤离后，仿真台架再施加载荷，检查排线能否保持在位。

## 同样是闭盖，插深相差近两毫米

在 **29010** 号初态中，两种动作顺序最终都让翻盖回到零度附近。先闭盖再松手时，排线最浅角的插深为 **3.496 毫米**。先松手时仅剩 **1.610 毫米**。翻盖把退出来的排线锁在了错误位置。

| 操作顺序 | 机械终点通过 | 再要求全程接触穿透不超过 40 微米 |
|---|---:|---:|
| 先闭盖，再定时卸力 | 20 / 20 | 2 / 20 |
| 先闭盖，再按指衬力卸力 | 20 / 20 | 2 / 20 |
| 先松手，再闭盖 | 0 / 20 | 0 / 20 |

P1 将 20 个独立仿真初态各分成三支，三种策略在同一插接状态开始。这组试验支持先闭盖，指衬反馈未带来额外通过率提升。附加筛查检查每一步的全部接触，暴露了仿真数值精度的限制。P1 从预开盖开始，影片另用 H02 开发工况展示完整开盖过程。尚无实机可靠性、电气导通或磨损数据。

[实验协议](threadlock/protocols/P1.md) · [全程筛查](threadlock/results/P1_audit.csv) · [失败与返修](threadlock/media/F_rework.mp4) · [能力边界](threadlock/STATUS.md) · [20 课自学材料](threadlock/lessons/README.md)

## 本地运行

克隆仓库后可直接打开 [一镜到底放映页](threadlock/cinema/index.html) 和 [研究交互页](threadlock/index.html)。放映页支持逐帧查看翻盖角、插深和夹持力。使用 Python 3.12 独立环境，在仓库根目录运行以下命令。

~~~sh
python -B verify_assets.py
python -m pip install -r threadlock/reproducibility/requirements.txt
python -B threadlock/reproducibility/verify.py
~~~

[旧版双夹爪实验](BASELINE.zh-CN.md) 由独立工装驱动盖轴。[交互演示](https://krist21a.github.io/assembly.html?lang=zh)、[原始提交](https://github.com/Krist21a/THREADLOCK/tree/86785d2f4a6ec37416c5295b70bd986bd7700da5) 和根目录复现脚本继续保留。新版使用灵巧手上的工具，通过接触推动被动盖轴，代码和数据位于 [threadlock](threadlock/)。

[模型与许可](THIRD_PARTY_NOTICES.md) · [复用说明](LICENSE.md) · [引用](CITATION.cff)
