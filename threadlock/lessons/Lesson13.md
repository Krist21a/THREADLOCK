---
tags:
  - THREADLOCK
  - robotics
lesson: 13
---

# Lesson 13 · 主动感知与信息增益

选择下一次检查时，先问它能改变多少判断，再问它会不会把正确装配拉坏。观测越丰富不一定越值得执行。

## 工位里的问题

[paired.py](../paired.py) 的 gate、[learning/transfer.py](../learning/transfer.py) 的 PROBE 与 _sense。下方参数和数据用于教学算例。

## 从假设到公式

二元隐藏状态 S 的不确定性 $H(S)=-\sum_s p_s\log_2p_s$。若检查动作 a 不改变状态，联合概率 $p(s,z|a)=p(s)p(z|s,a)$，按列求和得 $p(z|a)$，归一化得后验。预期信息增益 $I=H(S)-\sum_zp(z|a)H(S|z,a)$。若动作改变工件，应先求 $\tilde p(s')=\sum_sP(s'|s,a)p(s)$，再在预测分布上做测量更新，另计损伤代价。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 195 行](labs.py#L195) 的 `lesson13`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def entropy(p):
    p = np.asarray(p)
    p = p[p > 0]
    return -np.sum(p * np.log2(p))

def lesson13():
    prior = np.array([.8, .2])
    likelihood = np.array([[.95, .05], [.15, .85]])  # 行为状态，列为无警和报警。
    joint = prior[:, None] * likelihood
    probability = joint.sum(0)
    post = joint / probability
    gain = entropy(prior) - sum(probability[i]*entropy(post[:, i]) for i in range(2))
    assert 0 < gain < entropy(prior) and post[1, 1] > prior[1]
    return dict(information_bits=gain, defect_if_alarm=post[1, 1])

print(lesson13())
```

## 逐段读代码

第一列代表无警，第二列报警。用行先验乘条件概率构造联合表，逐列归一化，再对两种可能报告的熵加权。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 13
```

先验缺陷 20%，灵敏度 85%，误报率 5%，报警后的缺陷概率约 80.95%，信息增益约 0.3904 bit。无条件放行和最佳检查必须在同一损失表上比较。

## 常见误区与失败分析

把报警后概率当灵敏度属于条件倒置。用实际看到的那一次报警代替全部潜在观测平均，会引入选择偏差。

## 留给你的实验

- **独立练习**　保持灵敏度与误报率，先验改为 1%，重新计算报警后概率。
- **进阶挑战**　加入探测导致良品变浅插的转移概率，找出使静置检查优于拉测的临界值。
- **面试问题**　一项能确定状态的检查为什么可能仍不应执行？
- **答辩追问**　用哪些分支可以分别估计探测动作本身和探测信息的净价值？

---

[12 卡尔曼滤波与状态估计](Lesson12.md)　·　[目录](README.md)　·　[14 接触世界模型](Lesson14.md)
