---
tags:
  - THREADLOCK
  - robotics
lesson: 8
---

# Lesson 08 · 分层二次规划 HQP

如果操作指想继续下压却已接近关节边界，应该保住夹持任务的最优残差。严格层级优化先锁定上层最优，再给下层剩余空间。

## 工位里的问题

[rig.py](../rig.py) 的关节限位处理与 [run.py](../run.py) 的限位记录。本例完整求解一个二维层级问题。下方参数和数据用于教学算例。

## 从假设到公式

令 $0\le x\le X,0\le y\le Y$。第一层最小化 $(x+y-b)^2$，和的可行域为 $[0,X+Y]$，故最优和 $s=\mathrm{clip}(b,0,X+Y)$。第二层固定 $x+y=s$，消去 $x=s-y$，得 $\max(0,s-X)\le y\le\min(Y,s)$。再最小化 $(y-c)^2$，取 $c$ 在此区间的投影。任一优先级较低的选择都不能使上层代价继续下降或恶化。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 123 行](labs.py#L123) 的 `lesson08`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson08():
    # 第一层要求 x+y 接近 b。第二层希望 y 接近 c。变量上界不变。
    b, c, xmax, ymax = .9, .05, .55, .8
    primary = np.clip(b, 0, xmax + ymax)
    left, right = max(0., primary - xmax), min(ymax, primary)
    y = np.clip(c, left, right)
    x = primary - y
    assert np.allclose([x, y], [.55, .35])
    return dict(x=x, y=y, primary_loss=(x + y - b)**2, secondary_loss=(y-c)**2)

print(lesson08())
```

## 逐段读代码

primary 保存第一层可达和。left 与 right 把第一层等式和两个盒约束合并，最后截取第二层意向，再反算第一变量。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 8
```

输出 x=0.55、y=0.35，首层代价 0，次层代价 0.09。把 b 改为 1.6 时首层本身有残差，下一层应保留其最小值。同步更新测试断言。

## 常见误区与失败分析

用极大权重近似层级可能恶化条件数。把本来不可行的首层目标直接锁成等式会导致整个问题无解。

## 留给你的实验

- **独立练习**　把 c 从 0 到 1 扫描，标出激活约束切换点。
- **进阶挑战**　推广为逐层带松弛变量的速度 QP，保留前层达成的任务输出、碰撞距离线性化和速度界，记录最坏求解时长。
- **面试问题**　何时简单投影与分层 QP 可以给出同一解？
- **答辩追问**　在相同控制带宽下，如何证明性能变化来自约束处理而非不同轨迹？

---

[07 零空间与任务优先级](Lesson07.md)　·　[目录](README.md)　·　[09 阻抗控制与柔顺控制](Lesson09.md)
