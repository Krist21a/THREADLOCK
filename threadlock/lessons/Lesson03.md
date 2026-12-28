---
tags:
  - THREADLOCK
  - robotics
lesson: 3
---

# Lesson 03 · Jacobian 与微分运动学

轻转近掌的关节会带动整条后续指链。Jacobian 的一列就是单位关节速度引起的瞬时指尖速度。

## 工位里的问题

[rig.py](../rig.py) 的 Planner.pose 与 [四指交叉验证](allegro_jacobian.py)。下方参数和数据用于教学算例。

## 从假设到公式

由 $\partial\phi_i/\partial q_j=\mathbf1_{j\le i}$，得到 $J_{:j}=\sum_{i\ge j}l_i[-\sin\phi_i,\cos\phi_i]^T$。三维转动轴 $a_j$ 通过 $o_j$，小转动使点 $p$ 沿圆周移动，$\delta p=\delta q_j\,a_j\times(p-o_j)$。仅祖先关节贡献。中心差分把 $p(q+h e_j)$ 与 $p(q-h e_j)$ 的泰勒展开相减，偶次项消去，除以 $2h$ 后截断误差为 $O(h^2)$，舍入误差约 $O(\epsilon/h)$。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 50 行](labs.py#L50) 的 `lesson03`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def tip(q, lengths=(.043, .028, .019)):
    angle = np.cumsum(q)
    return np.array([np.cos(angle), np.sin(angle)]) @ lengths

def jacobian(q, lengths=(.043, .028, .019)):
    angle = np.cumsum(q)
    d = np.array([-np.sin(angle), np.cos(angle)]) * lengths
    return np.cumsum(d[:, ::-1], axis=1)[:, ::-1]

def lesson03():
    q = np.array([.2, .42, -.14])
    h = 1e-6
    finite = np.column_stack([(tip(q + h * e) - tip(q - h * e)) / (2*h)
                              for e in np.eye(3)])
    err = np.max(np.abs(jacobian(q) - finite))
    rank = np.linalg.matrix_rank(jacobian(np.zeros(3)))
    assert err < 1e-9 and rank == 1
    return dict(max_error=err, rank_straight=int(rank))

print(lesson03())
```

## 逐段读代码

对每段长度先求方向导数，再从最后一列往前累加。用每列独立中心差分验证，最后故意把三节伸直检查是否降秩。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 3
& $py -B allegro_jacobian.py
```

最坏列差应小于 $10^{-9}$ m/rad，伸直秩为 1。再运行 & $py -B allegro_jacobian.py，对真实四指逐列核对祖先轴叉乘、MuJoCo 和差分，容许 $10^{-8}$。此脚本只扰动独立手模型做导数检查。

## 常见误区与失败分析

把局部轴和世界坐标的位置直接叉乘会错。用远端刚体原点替代工具接触点，也会漏掉延长杆的力臂。

## 留给你的实验

- **独立练习**　完成练习 1，不调用现成求导函数。画出差分步长从 $10^{-2}$ 到 $10^{-10}$ 的误差。
- **进阶挑战**　把核对点换成实际中指压梁两端，检查手掌旋转造成的左右高度差。
- **面试问题**　完全伸直时为什么可以产生侧向速度，却不能一阶继续伸长？
- **答辩追问**　给出导数正确、执行仍发生偏差的三种物理原因和区分它们的测试。

---

[02 灵巧手正逆运动学](Lesson02.md)　·　[目录](README.md)　·　[04 抓取矩阵与力闭合](Lesson04.md)
