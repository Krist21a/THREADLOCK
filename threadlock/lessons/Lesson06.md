---
tags:
  - THREADLOCK
  - robotics
lesson: 6
---

# Lesson 06 · 多指内力与力分配

先求足够扛住外载的夹力，再讨论是否值得继续加力。两个接触的能力、压坏风险与接触上限不同，平均分配未必合理。

## 工位里的问题

[run.py](../run.py) 的四路 grip_N、[paired.py](../paired.py) 的 peak_grip_N。此课解受限小模型，不把它当成主控制器。下方参数和数据用于教学算例。

## 从假设到公式

若 $Gf=w$ 有解，则 $f=G^+w+(I-G^+G)z$，后项乘 $G$ 为零，是内力候选。用已独立平衡法向反力的接触组简化成 $\min\tfrac12\sum_i w_i n_i^2$，要求 $\mu^T n\ge L$、$0\le n\le c$。正权重时先对容量约束引入乘子 $\lambda\ge0$，逐项最小化 $\frac12w_i n_i^2-\lambda\mu_i n_i$。无约束解 $\lambda\mu_i/w_i$ 投影入盒约束得 $n_i=\min(c_i,\lambda\mu_i/w_i)$。总容量对乘子单调，用二分求最小可行值。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 108 行](labs.py#L108) 的 `lesson06`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def force_qp(load, friction, weights, limits):
    mu, w, cap = map(np.asarray, (friction, weights, limits))
    if (load < 0 or np.any(mu <= 0) or np.any(w <= 0) or np.any(cap < 0)
            or load > mu @ cap + 1e-12):
        raise ValueError("载荷不可行或参数非法")
    lo, hi = 0., float(np.max(cap * w / mu))
    for _ in range(64):
        lam = (lo + hi) / 2
        forces = np.minimum(cap, lam * mu / w)
        if mu @ forces < load:
            lo = lam
        else:
            hi = lam
    return np.minimum(cap, hi * mu / w)

def lesson06():
    result = force_qp(.23, [.6, .4], [1., 2.], [.25, .4])
    assert np.allclose(result, [.25, .20])
    return dict(normal_N=result.round(6).tolist(), capacity_N=result @ [.6, .4])

print(lesson06())
```

## 逐段读代码

先测上限合力是否足够，再以所有项均饱和所需的乘子为右界。循环不需要通用优化器，退出时返回可行侧。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 6
```

应得到 0.25 N、0.20 N，合计切向容量 0.23 N。载荷大于 0.31 N 时必须报告不可行。这里的接触组允许独立法向支撑。

## 常见误区与失败分析

两指对捏的法向力若无外部侧向支撑还必须相等。本小例不是完整六维力平衡，不能把不等法向力直接送给自由排线。

## 留给你的实验

- **独立练习**　完成练习 3。手算等法向力约束下的最小值和可行性，再与例题比较。
- **进阶挑战**　用三维抓取矩阵、摩擦锥内接棱锥和关节力矩界重建问题，观察目标扭矩升高时哪个约束先激活。
- **面试问题**　为什么内力对刚体净扳手为零，却能弯曲排线？
- **答辩追问**　如何用最坏局部压力而不是合力选择软衬厚度？

---

[05 摩擦锥与接触力](Lesson05.md)　·　[目录](README.md)　·　[07 零空间与任务优先级](Lesson07.md)
