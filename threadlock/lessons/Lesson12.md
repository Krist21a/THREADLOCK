---
tags:
  - THREADLOCK
  - robotics
lesson: 12
---

# Lesson 12 · 卡尔曼滤波与状态估计

一次被挡住不应把插深归零。先根据动作预测，再让测量按可信度纠正。越久看不到目标，不确定性通常越大。

## 工位里的问题

[perception.py](../perception.py) 的缺失观测，以及 [learning/transfer.py](../learning/transfer.py) 的 memory。记住上次测量与卡尔曼滤波有不同假设。下方参数和数据用于教学算例。

## 从假设到公式

设状态 $x_k=x_{k-1}+u_k+w_k$，测量 $z_k=x_k+v_k$，噪声独立方差分别 Q、R。预测均值 $x^-=x+u$，方差 $P^-=P+Q$。更新 $\hat x=x^-+K(z-x^-)$，代入测量式得到误差 $(1-K)e^-+Kv$。因此 $P^+=(1-K)^2P^-+K^2R$。对 K 求导置零得 $K=P^-/(P^-+R)$，二阶导为正。无测量时直接沿用预测分布。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 174 行](labs.py#L174) 的 `lesson12`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson12():
    x, P, Q, R = 3., .1**2, .01**2, .04**2
    history = []
    for u, z in [(.10, 3.12), (.05, np.nan), (.03, 3.16)]:
        x += u
        P += Q
        if np.isfinite(z):
            K = P / (P + R)
            x += K*(z - x)
            P = (1-K)**2 * P + K*K*R
        history.append([x, P])
    assert history[1][1] > history[0][1] > history[-1][1] > 0
    return dict(mean_and_variance=np.round(history, 7).tolist())

print(lesson12())
```

## 逐段读代码

循环先推进均值和方差，只有测量有效才更新。保留增益两项的协方差写法便于推广为矩阵 Joseph 形式。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 12
```

第二步遮挡，方差从约 0.001381 增至 0.001481 mm²。第三次观测后下降至约 0.000795 mm²。这里不是装配合格阈值。

## 常见误区与失败分析

用旧测量反复更新会重复计算信息。若测量系统性偏移，协方差变小仍会过度自信。

## 留给你的实验

- **独立练习**　故意让过程模型漏掉每步 0.01 mm 后退，比较创新序列的偏置。
- **进阶挑战**　把位置、速度、零偏放入三维状态，检查固定单相机下位置和零偏能否同时辨识。
- **面试问题**　若 R 趋向无穷，增益和后验均值将怎样变化？
- **答辩追问**　接触突然切换时，高斯单峰近似会如何误导释放决策？

---

[11 视觉与触觉融合](Lesson11.md)　·　[目录](README.md)　·　[13 主动感知与信息增益](Lesson13.md)
