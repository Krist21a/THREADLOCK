---
tags:
  - THREADLOCK
  - robotics
lesson: 9
---

# Lesson 09 · 阻抗控制与柔顺控制

推盖指像连着一个虚拟弹簧。接触越早，实际位置与平滑目标越不同，反力就越大。刚度既影响定位，也改变碰撞后的峰值。

## 工位里的问题

[rig.py](../rig.py) 的位置执行器、[run.py](../run.py) 的 move。课内是独立单轴阻抗例，整机位置控制不能直接称为笛卡尔阻抗。下方参数和数据用于教学算例。

## 从假设到公式

令系统满足 $m\ddot x=f_c+f_e$，取 $f_c=k(x_d-x)+b(\dot x_d-\dot x)$。当目标固定且 $e=x-x_d$ 时，$m\ddot e+b\dot e+ke=f_e$。稳态偏差为 $e=f_e/k$。无外力的特征多项式 $ms^2+bs+k$ 有重实根的条件是 $b=2\sqrt{mk}$。三维中由虚功 $f^T J\delta q=\tau^T\delta q$ 得 $\tau=J^Tf$，还需处理重力、惯性和限幅。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 138 行](labs.py#L138) 的 `lesson09`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def impedance(x, v, xd, vd, stiffness, damping):
    return stiffness * (xd - x) + damping * (vd - v)

def lesson09():
    m, k, dt = .12, 140., .0005
    b = 2 * math.sqrt(m*k)
    x, v, target, reaction = .0, .0, .002, -.07
    for _ in range(1200):
        f = impedance(x, v, target, 0, k, b) + reaction
        v += dt * f / m
        x += dt * v
    assert abs(x - (target + reaction/k)) < 1e-8
    return dict(damping_Ns_m=b, achieved_mm=x*1000, static_loss_mm=(target-x)*1000)

print(lesson09())
```

## 逐段读代码

函数阻尼作用于速度误差。循环先更新速度后更新位置，用半隐式 Euler 模拟负反力，最后与静力公式交叉检查。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 9
```

命令 2 mm、反力 −0.07 N、刚度 140 N/m 时少走 0.5 mm。检查 1.5 mm 是否随步长变小仍成立，再看过渡峰值。

## 常见误区与失败分析

把环境反力的符号接反会产生正反馈。连续系统临界阻尼不保证离散控制在采样延迟下稳定。

## 留给你的实验

- **独立练习**　完成练习 4，把单轴推广为正定矩阵，使用虚功验证关节力矩方向。
- **进阶挑战**　在同一接近速度下扫描刚度与接触时延，画出最大法向力和最终回退量的 Pareto 前沿。
- **面试问题**　阻抗控制与导纳控制分别接受什么输入，给出什么输出？
- **答辩追问**　如何区分驱动限幅、接触软化和机械臂自身柔性导致的压盖偏差？

---

[08 分层二次规划 HQP](Lesson08.md)　·　[目录](README.md)　·　[10 柔性物体动力学](Lesson10.md)
