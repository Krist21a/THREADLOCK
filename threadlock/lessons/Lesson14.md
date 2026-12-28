---
tags:
  - THREADLOCK
  - robotics
lesson: 14
---

# Lesson 14 · 接触世界模型

如果两条历史看起来相同，一条继续托住，另一条现在松开，未来可能完全相反。忽略动作的模型只会给出两种后果的混合。

## 工位里的问题

[paired.py](../paired.py) 的 snap、fork 与 [learning/transfer.py](../learning/transfer.py) 的 clone。教学脚本仅用合成数据。下方参数和数据用于教学算例。

## 从假设到公式

令支撑观测为 $s$，是否卸载为 $a\in\{0,1\}$，设计特征 $\phi=(1,s,a,sa)$。回归退量变化 $\Delta d=\phi^Tw+\epsilon$，最小化 $\|Xw-y\|^2+\lambda\|w\|^2$。令梯度 $2X^T(Xw-y)+2\lambda w=0$，得正规方程。固定 s，动作效应 $\hat y_1-\hat y_0=w_3+s w_4$，这里的下标从 1 开始。能识别这一效应需要相同状态附近有两种动作支持。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 210 行](labs.py#L210) 的 `lesson14`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def train_world(features, delta, ridge=1e-5):
    X = np.asarray(features, dtype=float)
    return np.linalg.solve(X.T@X + ridge*np.eye(X.shape[1]), X.T@delta)

def lesson14():
    rng = np.random.default_rng(14)
    states = rng.uniform(.2, 1.2, 120)
    support = np.repeat(states, 2)
    unload = np.tile([0., 1.], len(states))
    X = np.column_stack([np.ones(len(unload)), support, unload, support*unload])
    delta = -.02 - .14*unload + .09*support*unload + rng.normal(0, .006, len(X))
    # 先切母状态，再在其内生成两种动作。一个母状态的后代永不跨分区。
    train = np.repeat(np.arange(len(states)) < 90, 2)
    w = train_world(X[train], delta[train])
    err = np.mean(np.abs(X[~train] @ w - delta[~train]))
    hidden = X[:, :2]
    w0 = train_world(hidden[train], delta[train])
    err0 = np.mean(np.abs(hidden[~train] @ w0 - delta[~train]))
    assert err < .01 and err < err0
    return dict(test_parents=30, action_mae_mm=err, masked_mae_mm=err0)

print(lesson14())
```

## 逐段读代码

先生成 120 个母状态，再为每个状态展开两个动作。训练 90 个母状态，测试 30 个。用同样的训练分区拟合去掉动作和交互项的模型。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 14
```

完整模型测试 MAE 约 0.00488 mm，去掉动作约 0.04305 mm。生成公式刻意包含动作交互，结果只检验实现。不能用这两个值证明真实控制获益。

## 常见误区与失败分析

随机打散同母分支可能让相同状态进入训练和测试。把仿真刚度、未来力或锁止标签放进策略特征也会造成泄漏。

## 留给你的实验

- **独立练习**　完成练习 6。保留动作但删除交互项，比较在强支撑和弱支撑组的误差。
- **进阶挑战**　用独立物理分支训练小集成模型，按模型选动作再执行真实积分，报告相对固定策略的决策损失与校准。
- **面试问题**　预测误差更小，为什么最优动作排序反而可能更差？
- **答辩追问**　反事实分支除 qpos、qvel 外还需复制哪些控制、接触迭代和随机状态？

---

[13 主动感知与信息增益](Lesson13.md)　·　[目录](README.md)　·　[15 MPC 与风险敏感控制](Lesson15.md)
