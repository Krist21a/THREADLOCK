---
tags:
  - THREADLOCK
  - robotics
lesson: 18
---

# Lesson 18 · 隐藏缺陷检测与自主返修

发现异常以后，先判断是否可安全退出。卡住且已受损的排线可能更适合隔离，即便对缺陷类型很有把握。

## 工位里的问题

[paired.py](../paired.py) 的 gate、score 和 [learning/transfer.py](../learning/transfer.py) 的 REJECT。例子只给决策，不执行机械重开。下方参数和数据用于教学算例。

## 从假设到公式

设缺陷后验为 p，误放损失 20。放行期望损失 $20p$。一次返修成本 1，条件成功概率 q，失败附加损失 5，故返修损失 $1+5(1-q)$。隔离损失固定为 4。比较三条直线可得返修优于隔离要求 $q>0.4$，放行优于隔离要求 $p<0.2$，放行优于返修要求 $p<(6-5q)/20$。若某操作不可安全执行，先从动作集中删除。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 286 行](labs.py#L286) 的 `lesson18`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson18():
    # 先判断许可，再按条件成功概率选择返修。损失是无量纲教学值。
    defect = np.array([.01, .4, .95])
    repair = np.array([.9, .8, .1])
    release_loss = 20 * defect
    rework_loss = 1. + 5 * (1 - repair)
    quarantine_loss = np.full(3, 4.)
    losses = np.stack([release_loss, rework_loss, quarantine_loss], axis=1)
    choice = np.array(["放行", "返修", "隔离"])[losses.argmin(1)]
    assert choice.tolist() == ["放行", "返修", "隔离"]
    return dict(decisions=choice.tolist(), costs=losses.tolist())

print(lesson18())
```

## 逐段读代码

样本数组逐个对齐缺陷概率与返修成功率，按列放置三种损失，用每行最小值选动作。确定性平局处理需在测试前声明。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 18
& $py -B trace_lab.py ../trajectories/D_normal_1_fixed.npz ../trajectories/D_normal_1_late.npz
```

三个例子应依次得到放行、返修、隔离。再运行 trace_lab.py 对比 D_normal_1_fixed 与 D_normal_1_late。盖角都接近零，最浅端深却分别约 3.50 和 1.75 mm。

## 常见误区与失败分析

把盖角当缺陷标签会使分类器看起来几乎完美。把拒绝样本删掉会隐藏覆盖率损失。返修动作本身还可诱发新损伤。

## 留给你的实验

- **独立练习**　画出 p、q 平面上的三个决策区域，加入一次复查动作和检测代价。
- **进阶挑战**　设计退出前卸载、接触开盖、重抓、退件、形变复检和再插的状态机。每一步定义超时、停止条件及证据，未跑的动作必须标未验证。
- **面试问题**　分类准确率很高时，为什么仍可能出现很高的漏放行率？
- **答辩追问**　如何在缺陷率与返修成本都不确定时报告决策边界的稳定性？

---

[17 Residual PPO 后训练](Lesson17.md)　·　[目录](README.md)　·　[19 Sim2Real 与参数辨识](Lesson19.md)
