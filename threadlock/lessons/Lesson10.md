---
tags:
  - THREADLOCK
  - robotics
lesson: 10
---

# Lesson 10 · 柔性物体动力学

同一条排线被切成更多段后，如果每段的弹簧不变，整条带的等效刚度也跟着变了。网格收敛要在相同物理参数下考察。

## 工位里的问题

[base.py](../base.py) 的 ribbon、[run.py](../run.py) 的 setcase 与 tape_xyz 记录。下方参数和数据用于教学算例。

## 从假设到公式

对小弯曲梁，势能 $U=\frac12\int EI\kappa^2\,ds$。以单元长 $h$ 和相邻转角 $\theta$ 近似 $\kappa=\theta/h$，得到每个铰链 $U_i=\frac12(EI/h)\theta_i^2$，故 $k_\theta=EI/h$。悬臂末力 F 在距末端 $s$ 处产生 $Fs$，使局部小转角 $Fs\,ds/EI$。乘上力臂积分得端挠度 $\delta=\int_0^L Fs^2/EI\,ds=FL^3/(3EI)$。离散用单元中点求和。动态时每个角的力矩含 $-k_\theta(\theta-\theta_0)-b\dot\theta$。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 150 行](labs.py#L150) 的 `lesson10`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson10():
    L, EI, F = .10, 5e-5, .001
    exact = F * L**3 / (3 * EI)
    values = []
    for n in (5, 10, 20, 40):
        h = L/n
        lever = (np.arange(n) + .5) * h
        theta = F * lever / (EI/h)
        values.append(float(theta @ lever))
    assert abs(values[-1]-exact) < abs(values[0]-exact)/50
    return dict(continuum_mm=1e3*exact, discrete_mm=np.round(np.array(values)*1e3, 6).tolist())

print(lesson10())
```

## 逐段读代码

固定 100 mm 长度、弯曲刚度和端力。每次加倍离散数，按新长度重算角刚度，用局部转角与力臂内积计算端位移。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 10
```

5 段为 6.60 mm，40 段约 6.6656 mm，趋向 6.6667 mm。该结果核对小变形公式和离散尺度，不提供真实复合排线的 EI。

## 常见误区与失败分析

宽片的截面方向、扭转和局部褶皱不由一条中心线完全描述。末端补强区也不是均匀梁。参考 [Discrete Elastic Rods](https://www.cs.columbia.edu/cg/rods/) 的截面处理。

## 留给你的实验

- **独立练习**　保持单元刚度不变重复扫描，说明错误趋势。
- **进阶挑战**　加入 $GJ/h$ 的扭转刚度，独立比较静态弯曲、扭转、释放振荡和时间步四组误差。
- **面试问题**　离散数翻倍时，单元质量与弯曲铰链刚度分别如何变？
- **答辩追问**　什么实测曲线可以否定多刚体带模型，即使它能拟合静态悬垂？

---

[09 阻抗控制与柔顺控制](Lesson09.md)　·　[目录](README.md)　·　[11 视觉与触觉融合](Lesson11.md)
