---
tags:
  - THREADLOCK
  - robotics
lesson: 16
---

# Lesson 16 · 模仿学习与 Diffusion Policy

两条示教绕过同一个障碍，一条走左边，一条走右边。对动作做平方损失回归会倾向中间路径，而中间可能正好撞到盖子。

## 工位里的问题

[run.py](../run.py) 的 commands 与 vision、[配对程序](../paired.py) 的 write_record。示教数据必须保留策略当时可见的信息。下方参数和数据用于教学算例。

## 从假设到公式

在条件 x 下，$\partial_a E[(a-u)^2|x]=2(a-E[u|x])$，故普通行为克隆的最优点是条件均值。扩散训练构造 $u_t=\sqrt{\bar\alpha_t}u_0+\sqrt{1-\bar\alpha_t}\epsilon$。最小化 $\|\epsilon-\hat\epsilon_\theta(x,u_t,t)\|^2$，同理得到条件期望噪声。移项得 $\hat u_0=(u_t-\sqrt{1-\bar\alpha_t}\hat\epsilon)/\sqrt{\bar\alpha_t}$。此式展示单步去噪，生成完整轨迹还需多时间尺度和反向采样。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 240 行](labs.py#L240) 的 `lesson16`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson16():
    rng = np.random.default_rng(16)
    x = rng.normal(size=3000)
    clean = .7*x + .2*rng.normal(size=len(x))
    alpha = .64
    eps = rng.normal(size=len(x))
    noisy = np.sqrt(alpha)*clean + np.sqrt(1-alpha)*eps
    X = np.column_stack([x, noisy])
    w = np.linalg.lstsq(X[:2400], eps[:2400], rcond=None)[0]
    estimate = (noisy[2400:] - np.sqrt(1-alpha)*(X[2400:] @ w))/np.sqrt(alpha)
    mse = np.mean((estimate-clean[2400:])**2)
    baseline = np.mean((noisy[2400:]-clean[2400:])**2)
    assert mse < baseline
    return dict(one_step_mse=mse, raw_mse=baseline)

print(lesson16())
```

## 逐段读代码

构造一个合成观测及动作分布，固定一个噪声等级，用最小二乘训练条件去噪器。最后 600 条留作去噪评估，比较恢复值和直接使用带噪目标的误差。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 16
```

单步 MSE 约从 0.392 变为 0.035。测试输入含加噪真实动作，这只验证去噪训练。部署不能拿真实未来动作当输入。参阅 [Diffusion Policy](https://arxiv.org/abs/2303.04137) 和 [DDPM](https://arxiv.org/abs/2006.11239)。

## 常见误区与失败分析

把同一条轨迹切成相邻窗口后随机分区会夸大泛化。多步生成还必须纳入采样延迟。

## 留给你的实验

- **独立练习**　将动作改成左右双峰，画条件均值随 x 的变化，检查直线均值是否落在低概率区。
- **进阶挑战**　实现不同噪声时间的条件网络，在同一观测和训练数据上比较行为克隆、ACT 与扩散策略，保留闭环吞吐。
- **面试问题**　动作分块如何缓解控制抖动，又为何可能增大突发接触风险？
- **答辩追问**　如何设计一个不依赖专家未来轨迹的闭环评估？

---

[15 MPC 与风险敏感控制](Lesson15.md)　·　[目录](README.md)　·　[17 Residual PPO 后训练](Lesson17.md)
