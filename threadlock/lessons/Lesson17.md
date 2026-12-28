---
tags:
  - THREADLOCK
  - robotics
lesson: 17
---

# Lesson 17 · Residual PPO 后训练

专家能稳定完成一部分任务时，只让策略调整剩余误差。本例故意让基控只纠正一半位置偏差，观察策略是否能用奖励学到另一半。

## 工位里的问题

[learning/transfer.py](../learning/transfer.py) 的 Batch.step 是独立代理环境。本课只在一步连续动作例中实现 PPO，主仿真与训练边界以研究报告为准。下方参数和数据用于教学算例。

## 从假设到公式

令控制量 $u=u_0+r$，$r\sim\mathcal N(\theta x,\sigma^2)$。记录旧策略采样值和参数 $\theta_o$。同方差使归一化常数相消，$\log\rho=[(r-\theta_o x)^2-(r-\theta x)^2]/(2\sigma^2)$。优势一般为 $\sum_{j\ge0}(\gamma\lambda)^j\delta_{t+j}$，$\delta_t=R_t+\gamma(1-d_t)V_{t+1}-V_t$。一步终止时只剩 $A=R-V$。最大化 $\min(\rho A,\mathrm{clip}(\rho,1-\epsilon,1+\epsilon)A)$。若 $A>0$ 且比率过大，或 $A<0$ 且比率过小，梯度为零。其余处分支求导得 $\rho A(r-\theta x)x/\sigma^2$。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 265 行](labs.py#L265) 的 `lesson17`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def ppo_gradient(x, sample, advantage, old, current, sigma, clip):
    new_error = sample - current*x
    old_error = sample - old*x
    ratio = np.exp((old_error**2-new_error**2)/(2*sigma**2))
    inactive = ((advantage > 0) & (ratio > 1+clip)) | ((advantage < 0) & (ratio < 1-clip))
    gradient = ratio * advantage * new_error * x / sigma**2
    return float(np.mean(np.where(inactive, 0., gradient)))

def lesson17():
    # 一步终止的教学环境。固定基控 u0=-.5x，残差策略的最优均值为 -.5x。
    rng = np.random.default_rng(17)
    theta, critic, sigma = 0., 0., .2
    initial_loss = (.5 + theta)**2 / 3
    for _ in range(25):
        x = rng.uniform(-1, 1, 512)
        old = theta
        residual = old*x + rng.normal(0, sigma, len(x))
        action = -.5*x + residual
        reward = -(x + action)**2
        advantage = reward - critic
        critic += .3 * np.mean(advantage)
        for _ in range(4):
            grad = ppo_gradient(x, residual, advantage, old, theta, sigma, .2)
            theta += .08 * grad
    final_loss = (.5+theta)**2 / 3
    assert final_loss < .05 * initial_loss
    return dict(weight=theta, base_mse=initial_loss, learned_mse=final_loss)

print(lesson17())
```

## 逐段读代码

每批用旧均值采 512 个残差，由动作计算下一状态与真实教学奖励。固定该批旧策略和优势，进行四次上升更新。标量 critic 用回报向均值移动。另以有限差分验证正负优势和截断方向。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 17
```

25 批共 12800 次一步交互。最优均值权重为 −0.5，实跑约 −0.4993。评估用确定性均值策略，$x$ 均匀分布于 ±1，故理论 MSE 为 $(0.5+\theta)^2/3$。加入采样噪声后的期望损失还须加 $\sigma^2$。

## 常见误区与失败分析

同批每次更新都重算旧概率会让比率失效。把截断看作物理力矩上限也有风险。[PPO](https://arxiv.org/abs/1707.06347) 与 [GAE](https://arxiv.org/abs/1506.02438) 的对象分别是策略更新与优势估计。

## 留给你的实验

- **独立练习**　完成练习 7。先验算裁剪梯度，再独立写采样、价值更新、重复优化、固定种子重跑和权重保存。
- **进阶挑战**　把一步环境改成有限时域，明确终止与超时的不同 bootstrap，比较零残差、固定参数和不同训练种子。
- **面试问题**　为什么优势为负时应截断的是过小的概率比？
- **答辩追问**　怎样证明性能来自环境交互产生的强化学习，而不是从标签反推干净动作？

---

[16 模仿学习与 Diffusion Policy](Lesson16.md)　·　[目录](README.md)　·　[18 隐藏缺陷检测与自主返修](Lesson18.md)
