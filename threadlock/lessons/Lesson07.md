---
tags:
  - THREADLOCK
  - robotics
lesson: 7
---

# Lesson 07 · 零空间与任务优先级

设两个夹持点是首要任务。手掌仍有某些方向可以动，操作指应尽量使用这些方向接近翻盖。

## 工位里的问题

[rig.py](../rig.py) 的 pairs 与 Planner.pose。现有顺序求解可与这里的联合投影比较。下方参数和数据用于教学算例。

## 从假设到公式

令第一任务速度为 $b$，$J^+$ 为 Moore–Penrose 逆。$v_0=J^+b$ 为最小范数最小二乘解。$N=I-J^+J$，由 $JJ^+J=J$ 得 $JN=0$。因此 $v=v_0+Nz$ 不改变第一任务残差。又有 $N^2=N$。次任务 $Kv\approx c$ 化成 $KNz\approx c-Kv_0$，故可取 $z=(KN)^+(c-Kv_0)$。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 114 行](labs.py#L114) 的 `lesson07`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson07():
    J = np.array([[1., 1., 0.], [0., 1., 1.]])
    P = np.eye(3) - np.linalg.pinv(J) @ J
    secondary = np.array([0., 0., .3])
    dq = P @ secondary
    assert np.linalg.norm(J @ dq) < 1e-12 and dq[2] > 0
    return dict(projected=dq.round(6).tolist(), leakage=np.linalg.norm(J @ dq))

print(lesson07())
```

## 逐段读代码

构造两个耦合约束，第三关节希望正向运动。将这个方向投影到主任务零空间，检查实际首任务速度。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 7
```

应得 (0.1,−0.1,0.1)，主任务泄漏约机器舍入量。用有阻尼逆替代伪逆后，重新计算泄漏，不能再假定恰为零。

## 常见误区与失败分析

当零空间耗尽时，投影可能把有用的动作也全部丢掉。投影后再逐轴截断速度会重新破坏第一任务。

## 留给你的实验

- **独立练习**　加入第三条独立约束，验证投影矩阵趋于零。
- **进阶挑战**　将夹持两指的 Jacobian 拼接，画出手腕锁定与放开时可用奇异值。区分同掌整体漂移与两指相对位移。
- **面试问题**　为什么有阻尼伪逆构造的矩阵通常不再是精确正交投影？
- **答辩追问**　怎样量化次任务造成的首任务泄漏，并区分运动学泄漏和接触弹性位移？

---

[06 多指内力与力分配](Lesson06.md)　·　[目录](README.md)　·　[08 分层二次规划 HQP](Lesson08.md)
