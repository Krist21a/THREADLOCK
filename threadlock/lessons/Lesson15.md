---
tags:
  - THREADLOCK
  - robotics
lesson: 15
---

# Lesson 15 · MPC 与风险敏感控制

一个动作平均损失低，却可能偶尔产生严重后退。风险敏感控制会关注分布尾部。控制器只执行候选计划的第一个动作，再利用新观测重算。

## 工位里的问题

[learning/transfer.py](../learning/transfer.py) 的动作接口和状态复制。教学示例只求一次有限候选选择。下方参数和数据用于教学算例。

## 从假设到公式

对长度 H 的候选序列 $U$，模型递推 $s_{t+1}=f(s_t,u_t,\xi_t)$，场景总代价 $C=\sum_t c(s_t,u_t)+c_T$。均值控制最小化样本平均。损失上尾 $\mathrm{CVaR}_\alpha=\min_\eta[\eta+E(C-\eta)_+/(1-\alpha)]$。若代价连续，目标对 $\eta$ 的导数为 $1-P(C>\eta)/(1-\alpha)$，最小点为 $\alpha$ 分位数。等权五场景、$\alpha=0.8$ 时，最差的一个样本正好占 20%，直接取最大损失。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 228 行](labs.py#L228) 的 `lesson15`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson15():
    # 二步离散规划，边控制边缩短时域。每行代表一个两步候选的五个等权场景代价。
    cost = np.array([[.1, .1, .1, .1, 1.3], [.4, .4, .4, .4, .5], [.6]*5])
    options = ["直接卸载", "检查再卸载", "等待再检查"]
    k = 1  # 5个等概率样本的最坏20%。
    tail = np.sort(cost, axis=1)[:, -k:].mean(1)
    avg = cost.mean(1)
    assert avg.argmin() == 0 and tail.argmin() == 1
    return dict(neutral=options[avg.argmin()], risk_averse=options[tail.argmin()],
                cvar=tail.tolist())

print(lesson15())
```

## 逐段读代码

三行依次为三个候选两步计划，列为同一组五个场景。按行计算平均和上尾均值，再分别返回损失最小的候选。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 15
```

平均损失为 0.34、0.42、0.60，普通准则选直接卸载。最坏 20% 为 1.3、0.5、0.6，风险准则选先查。例题代价是人工构造，不能作为实测策略表现。

## 常见误区与失败分析

把收益上尾写成损失上尾会奖励坏结果。若尾部质量不是整数个样本，边界样本需要按比例拆分。

## 留给你的实验

- **独立练习**　用纸笔求同一组数据在 $\alpha=0.7$ 下的结果。
- **进阶挑战**　用同一随机场景库滚动规划 18 个时隙，记录每步时延的中位数、95 分位和超时率，超时走预先约定的安全动作。
- **面试问题**　为何不能等整段动作执行完再看反馈？
- **答辩追问**　如何在模型外推不可靠时，区分模型误差和场景随机性产生的尾部风险？

---

[14 接触世界模型](Lesson14.md)　·　[目录](README.md)　·　[16 模仿学习与 Diffusion Policy](Lesson16.md)
