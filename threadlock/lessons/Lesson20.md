---
tags:
  - THREADLOCK
  - robotics
lesson: 20
---

# Lesson 20 · 如何设计顶会级机器人实验

每个初态像一次配对比赛。两种策略都成功或都失败时，它们并没有为优劣方向增加票数。全过程仍要保留这些一致样本，计算绝对成功率和风险。

## 工位里的问题

[protocols/P1.md](../protocols/P1.md)、[paired.py](../paired.py) 的 freeze、fork 和 score，以及 [research/hypotheses.md](../research/hypotheses.md)。下方参数和数据用于教学算例。

## 从假设到公式

记改善对为 b，恶化对为 c，总母状态 n。配对差 $\hat\Delta=(b-c)/n$。在无方向效应、各对独立且条件交换的零假设下，给定 $m=b+c$，改善数服从 $\mathrm{Binomial}(m,1/2)$。双侧精确 p 值为 $\min(1,2\sum_{j=0}^{\min(b,c)}{m\choose j}2^{-m})$。另一个问题是零失败风险。独立同分布失败率 r 时全成功概率 $(1-r)^n$，令其为 0.05，得到单侧 95% 上界 $1-0.05^{1/n}$。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 310 行](labs.py#L310) 的 `lesson20`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson20():
    # 人工配对例，非历史或本轮实验成绩。
    a = np.array([1]*3 + [0]*7 + [1]*2)
    b = np.array([1]*3 + [1]*6 + [0] + [0]*2)
    delta = b - a
    gains = int(np.sum(delta == 1))
    losses = int(np.sum(delta == -1))
    n = gains + losses
    p = min(1., 2*sum(math.comb(n, j) for j in range(min(gains, losses)+1))/2**n)
    upper_zero = 1 - .05**(1/len(a))
    assert gains == 6 and losses == 2 and np.isclose(p, .2890625)
    return dict(net=delta.mean(), discordant=n, exact_p=p, hypothetical_zero_upper=upper_zero)

print(lesson20())
```

## 逐段读代码

人工构造 12 对二元结果，以差的符号计算不一致对，直接枚举精确尾概率。最后独立演示假如有 12 次无失败时的风险上界。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 20
```

改善 6、恶化 2、净差 33.33 个百分点，双侧 p≈0.2891。假设另有 12 次全成功，单侧上界仍约 22.1%。这些是教学数，勿写入项目表。

## 常见误区与失败分析

同初态分支、每帧、多个步长不能重复计数。p 值较大不能证明两法等效。反复挑表现最好的一版再用原测试集确认会夸大改进。

## 留给你的实验

- **独立练习**　手算 6 个不一致对全部同向的 p 值，再从 12 对中删除两对共同失败，解释受影响的统计量。
- **进阶挑战**　用冻结实验逐例日志分层重采样母状态，给出配对差区间、各组绝对率、联合失败模式、数值敏感性和电气未测标记。
- **面试问题**　为什么配对差与两组各自的置信区间回答不同问题？
- **答辩追问**　如果同手保持明显超过先放，但触觉未超过定时，你会怎样重写题目与摘要？

---

[19 Sim2Real 与参数辨识](Lesson19.md)　·　[目录](README.md)　·　[课程首页](README.md)
