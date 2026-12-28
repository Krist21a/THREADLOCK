# THREADLOCK  /  G　双臂装配，一镜到底

**先看 THREADLOCK_G.mp4。** 从双 Panda 工作站开始，视线沿着灵巧手落到翻盖上，跟随两只手夹起柔性排线，最后绕到接插件背面看锁止后的金属引脚。H02 是一次开发仿真，画面以 Blender Cycles 渲染。展示时请保留仿真与变速说明。

## 放映

- [展示版](THREADLOCK_G.mp4)附 48 kHz 立体声机械拟音。[无声版](THREADLOCK_G_silent.mp4)使用相同的 H.264 视频流。画面内没有烧录的字幕、标尺、图表或转场。1920 × 1080，24 fps，768 帧，32 秒。
- 双击 [index.html](index.html) 在本地浏览器放映。空格播放或暂停，左右方向键逐帧，F 全屏，M 静音。下方六个入口按观看主题定位。右上角可调出仿真读数，读数留在影片画幅以外。全屏时会自动隐藏控制条。如浏览器不支持 H.264，请直接用播放器打开 MP4。
- [THREADLOCK_G.blend](THREADLOCK_G.blend) 已包含模型、程序材质、摄影棚、灯光、相机与动画。打开后按小键盘 0 可切换相机视图。动画关键帧全在场景里，放映用拟音单独保存在 mechanics.wav。
- 只需分享放映页时，将 index.html、samples.js、两个 MP4、frames.csv 留在同一文件夹。交付整套工程时，请连同机器人模型的署名和许可一起保留。

## 沿着镜头看

| 影片时间 | 值得留意的动作 |
|---|---|
| 00–04 秒 | 先辨认支撑臂和安装四指灵巧手的操作臂。相机由米级视野推向 PCB。 |
| 04–08 秒 | 无名指的薄钩从盖沿下方进入。翻盖越过卡点后继续旋开，钩尖退出。 |
| 08–13 秒 | 镜头跟随手部返回托轨。后爪夹持尾部，拇、食指夹住前端。 |
| 13–17 秒 | 两臂共同抬升并转运。两处夹持点之间的排线自然下垂。 |
| 17–22 秒 | 排线补强端对准入口，逐渐进入槽内。注意前端的夹持在尾爪卸载后仍然持续。 |
| 22–27 秒 | 中指的压头先接触翻盖组件，再推动翻盖落座。约 25.56 秒盖角回到零附近，此后拇、食指卸力。 |
| 27–32 秒 | 手指离开，镜头绕向焊脚。末段保留了 H02 的台架扰动与保持复核。 |

## 画面和证据

[逐帧映射](frames.csv) 的 frame 从 1 开始，movie_s 从 0 开始，step 对应 H02 的 0.5 ms 积分步。图像帧中心依次抽取第 0 至 24940 步中的 768 个不同状态，12.47 秒仿真连续变速至 32 秒放映。第 768 帧中心在影片时间 31.9583 秒。phase 是所在控制区间，nearest_100Hz_sample 是最近的诊断索引。读数页用积分步读取翻盖角，用最近的 100 Hz 样本读取插深和力。诊断时间误差不超过 5 ms。

- [动力学复算](checks/replay.json) 以 H02 关节指令、原被动卡止力矩和台架加载重放。仿真器积分产生姿态，翻盖没有独立电机。仿真中有预先定义的台架外力，末段掀盖扰动和尾端加载没有另画实体试验机。路径脚本随后在离线数据上做正运动学，供摄影使用。
- [场景核对](checks/scene.json) 从已保存的 Blender 文件读出 768 帧、64 个刚体的位置和方向。单透视相机，时间线标记仅作导航。没有相机切换或视频序列片段。逐帧位置偏差小于 0.00004 mm，表示从仿真到 Blender 的坐标转录误差。变换间采用线性插值供运动模糊采样。显示网格到相机光心的检查仅覆盖帧中心，不能证明实体镜头可达或接触安全。
- [声音时间表](checks/sound.json) 标出了 8 次拟音事件。关节速度控制电机声，接触信号与盖角控制短促的机械声。声学效果为合成设计，没有实机录音或背景音乐。
- [成片校验](checks/THREADLOCK_G-verification.json) 记录视频流、帧数、时间戳、峰值和 SHA-256。[帧摘要](checks/THREADLOCK_G-frames.csv) 记录原始 PNG 的哈希。逐帧 PNG 可由场景重新渲染。
- 模型为工程代理，渲染中的 PCB 走线、丝印、螺钉和棚拍灯光用于展示。主张范围限于这一次仿真。画面本身不能证明电气导通、零穿透、实机安全、可靠性或同策略在新工况的成功率。

## 重新渲染

按本机测试配置使用 Blender 4.5.18 LTS、支持 OptiX 的 NVIDIA GPU、FFmpeg 7.1（含 libx264）、Python 3.12 与 NumPy。制作时使用 14 采样、OptiX 降噪、0.30 帧快门和 AgX。摄影棚为等比例毫米场景，每个 Blender 坐标单位代表 1 mm。景深按场景缩放，光圈读数不能直接照搬到实物镜头。

用干净的工程副本打开 PowerShell，进入 cinema 目录。用实际可执行文件路径替换以下命令中的程序名。请在工作副本上操作，以保留交付版本。若只需调灯或观察镜头，直接用 Blender 打开工程即可。

    .\rebuild.ps1 -Blender blender -FFmpeg ffmpeg -Python python -Name G_rerender

脚本先核对原始镜头和动作，再输出 frames/G_0001.png 至 G_0768.png，编码并校验影片。相同工程中断后可用 -Resume 复用已经写完的帧。只有在同版 768 张 PNG 齐全时才使用 -EncodeOnly。任何镜头修改都会改变与原始取景的比较，请将修改另存并按需在 Blender 内直接渲染。不同 GPU、降噪器或软件版本可能产生像素差异。

## 从指令重建

仓库保留了 H02.npz、仿真建模模块、模型资源、Blender 基础场景和本片制作脚本。若需从 H02 指令重建，在干净副本的threadlock 目录运行以下命令。复算版本为 MuJoCo 3.3.7、NumPy 2.2.6、SciPy 1.18.1。最后一行会在副本中重新保存场景。

    python cinema/integrate.py
    python cinema/path.py
    python cinema/telemetry.py
    python cinema/foley.py
    blender --background --factory-startup --disable-autoexec blender/H02.blend -t 3 --python-exit-code 1 -P cinema/set.py

Blender 场景本身可独立打开。完整副本用于重建与核对。G 是额外制作的展示版，原 A–F 影片和冻结研究文件保持原样。

## 模型署名

双臂采用 [MuJoCo Menagerie 的 Franka Emika Panda](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/franka_emika_panda)，保留 [Apache 2.0 许可](../assets/panda/LICENSE)。右手采用 [Wonik Allegro V3](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/wonik_allegro)，保留 [SimLab BSD 许可](../assets/wonik_allegro/LICENSE)。工程组合了两套机械臂，调整手部装配方向、法兰和夹爪，增加了指尖工具和接触代理。连接器按研究参数独立建模，不包含厂商的原始 STEP 或生产图纸。



