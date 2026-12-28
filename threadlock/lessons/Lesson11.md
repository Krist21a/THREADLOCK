---
tags:
  - THREADLOCK
  - robotics
lesson: 11
---

# Lesson 11 · 视觉与触觉融合

相机能看整体姿态，触觉能读接触变化。只有先把两者标定到同一物理量和时刻，直接加权才有意义。

## 工位里的问题

[perception.py](../perception.py) 的 read_tags 与 [learning/transfer.py](../learning/transfer.py) 的 _sense。前者用可见测点代理，后者是一维代理环境。下方参数和数据用于教学算例。

## 从假设到公式

设 $z_i=x+\epsilon_i$，噪声独立零均值高斯，方差 $R_i$。负对数似然去常数为 $\frac12\sum_i(z_i-x)^2/R_i$。令导数 $\sum_i(x-z_i)/R_i=0$，得 $\hat x=(\sum_i z_i/R_i)/(\sum_i1/R_i)$。二次项的曲率给出方差 $(\sum_i1/R_i)^{-1}$。若共享偏差则用协方差 $\Sigma$ 得 $\hat x=(\mathbf1^T\Sigma^{-1}z)/(\mathbf1^T\Sigma^{-1}\mathbf1)$。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 163 行](labs.py#L163) 的 `lesson11`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson11():
    # 两路传感器已标定到同一横向误差，单位 mm。缺测直接剔除。
    z = np.array([.09, .16, np.nan])
    std = np.array([.03, .06, .001])
    keep = np.isfinite(z)
    precision = 1 / std[keep]**2
    x = precision @ z[keep] / precision.sum()
    assert np.isclose(x, .104)
    return dict(estimate_mm=x, std_mm=1/np.sqrt(precision.sum()))

print(lesson11())
```

## 逐段读代码

示例把两路已映射的横向误差和一路缺测放入数组，先删除 NaN，再算精度权重。第三路故意有很小的名义噪声，展示错误填零的危险。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 11
```

应得到约 0.104 mm 与 0.02683 mm 标准差。把缺测填零会让看似最精确的传感器主导错误判断。若所有通道缺失，应保留预测或拒绝更新。

## 常见误区与失败分析

用力值和毫米数直接求均值没有物理意义。共享标定误差会使独立融合低估不确定性。

## 留给你的实验

- **独立练习**　模拟两路同向增加 0.04 mm 的偏差，检查理论方差是否反映偏差。
- **进阶挑战**　把指腹力通过标定曲线转为滑移概率，建立非线性观测模型，用延迟队列回放时间错位。
- **面试问题**　为什么两个非常精确的传感器仍可能共同给出错误答案？
- **答辩追问**　怎样用同一动作遮蔽视觉增量，分离新信息和额外停顿的作用？

---

[10 柔性物体动力学](Lesson10.md)　·　[目录](README.md)　·　[12 卡尔曼滤波与状态估计](Lesson12.md)
