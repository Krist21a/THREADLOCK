# THREADLOCK · 从指尖接触到装配复核

用 Obsidian 打开 `22_THREADLOCK` 整个文件夹，进入 `lessons/README.md`。保留父目录可让源码、手模型和轨迹链接继续可用。每一课包括推导、可运行的最小程序、源码定位、失败诊断、练习与答辩。可以先读纸面推导，在 [exercises.py](exercises.py) 写自己的版本，再展开课内参考实现。

## 先观察同一个工件的两种结局

[开发例 fixed](../trajectories/D_normal_1_fixed.json) 和 [开发例 late](../trajectories/D_normal_1_late.json) 都从约 3.514 mm 的最浅角出发，最终翻盖都接近 0°。前者先压后卸，最浅角仍约 3.498 mm。后者先松再压，仅约 1.752 mm。两者指盖净功都约 0.54 mJ。[禁手盖接触](../trajectories/D_nocontact_1_fixed.json) 后净功为零，盖停在开位。这三个例子来自开发数据，不能计入留出样本。用第 04、05、09、18 课分别解释力矩、摩擦、反力和误放行。

## 本机运行

在本目录打开 PowerShell。使用已经装好 NumPy 和 MuJoCo 的解释器，命令不安装依赖，不写入任何实验文件。不要使用 `-O`，它会关闭教学断言。

```powershell
$py = (Resolve-Path '../../02_MuJoCo_BIT/.venv/Scripts/python.exe').Path
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:PYTHONUTF8='1'
& $py -B labs.py 3
& $py -B labs.py
& $py -B allegro_jacobian.py
& $py -B trace_lab.py ../trajectories/D_normal_1_fixed.npz ../trajectories/D_normal_1_late.npz ../trajectories/D_nocontact_1_fixed.npz
& $py -B paired_lab.py
& $py -B check_exercises.py --reference
& $py -B verify_lessons.py
```

如另存项目，把 `$py` 换成自己的解释器路径。验证环境为 Python 3.12、NumPy 2.2.6、MuJoCo 3.3.7。除第 01 课读 XML，其余课内算例只需要 NumPy。[四指验证](allegro_jacobian.py) 需要 MuJoCo、右手资产和 [design.npz](../hand/design.npz)。[轨迹诊断](trace_lab.py) 需要原始 NPZ。批量核对还需要冻结协议和伴随 JSON。只复制讲义时可先运行单独算例。

## 一　从结构到接触

- [Lesson 01　灵巧手的机械结构与自由度](Lesson01.md)
- [Lesson 02　灵巧手正逆运动学](Lesson02.md)
- [Lesson 03　Jacobian 与微分运动学](Lesson03.md)
- [Lesson 04　抓取矩阵与力闭合](Lesson04.md)
- [Lesson 05　摩擦锥与接触力](Lesson05.md)
- [Lesson 06　多指内力与力分配](Lesson06.md)

先用关节轴和尺寸估计可达性，再推导速度与力。能到达一个点、能在该点产生有用推力、能不移动夹持点地工作是三项不同检查。

## 二　从约束到估计

- [Lesson 07　零空间与任务优先级](Lesson07.md)
- [Lesson 08　分层二次规划 HQP](Lesson08.md)
- [Lesson 09　阻抗控制与柔顺控制](Lesson09.md)
- [Lesson 10　柔性物体动力学](Lesson10.md)
- [Lesson 11　视觉与触觉融合](Lesson11.md)
- [Lesson 12　卡尔曼滤波与状态估计](Lesson12.md)
- [Lesson 13　主动感知与信息增益](Lesson13.md)

跟读 [Planner.pose](../rig.py)、[Cycle.step](../run.py) 和 [read_tags](../perception.py)。注意位置控制、独立阻抗例题、严格分层优化的差别。可见性代理不是相机图像。记录的角点、接触力和压条状态供诊断，训练策略能读取哪些信息必须对照其观测接口。

## 三　从预测到可复算结论

- [Lesson 14　接触世界模型](Lesson14.md)
- [Lesson 15　MPC 与风险敏感控制](Lesson15.md)
- [Lesson 16　模仿学习与 Diffusion Policy](Lesson16.md)
- [Lesson 17　Residual PPO 后训练](Lesson17.md)
- [Lesson 18　隐藏缺陷检测与自主返修](Lesson18.md)
- [Lesson 19　Sim2Real 与参数辨识](Lesson19.md)
- [Lesson 20　如何设计顶会级机器人实验](Lesson20.md)

[学习协议](../learning/protocol.md) 另有轴向代理试验。先读 [Batch.obs 和 Batch.clone](../learning/transfer.py)，再读 [trainset、Policy、rollout、update](../learning/train.py) 与 [forecast 和 run](../learning/assess.py)。这里的策略在四种离散选择间决策，第 17 课的高斯残差算例则直接输出连续动作，二者的概率比推导不同。可对比 [七项独立练习](exercises.md) 的验收要求。

## 哪些结论可以带走

- 课内第 02 至 20 课的数字来自教学数据或解析例题。第 15 课只做一次候选规划，第 16 课只训练单步去噪，第 17 课确实在一步环境采样并做策略更新。它们没有驱动实机，也不能替代整机成绩。
- [独立复算](paired_lab.py) 校验 P1 的协议及每个 NPZ 哈希，核对三分支共同诊断帧，重算深度、回退与指盖外功，再读取冻结的 `passed` 字段做配对检验。没有重新积分或自行重判全部合格条件。原始记录中 20 个母场景先压定时 20 次通过、先松 0 次、先压触觉 20 次。前两法精确双侧 p 约为 0.00000191，后两种先压策略无不一致对，p=1。没有发现触觉相对定时的额外通过率收益，也不能推出两者等效。
- 10 ms 诊断帧上的同时接触时长是近似值。积分步上的扭矩功来自 `dense`。峰值未分接触对时，不能从全局穿透推出座体局部穿透。载荷代理、门槛与硬件限制以 [P1](../protocols/P1.md) 为准，电气导通未测。
- 建议在每章后为 Obsidian 新建独立实验笔记，写清要否证的命题、修改项、数据分区、失败例和证据边界。学习时另建副本，避免更动 [冻结清单](../protocols/P1.lock.json) 中的文件。
