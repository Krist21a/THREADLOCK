---
tags:
  - THREADLOCK
  - robotics
lesson: 19
---

# Lesson 19 · Sim2Real 与参数辨识

先拿能测量的一项关系做校准。用不同位移下的载荷估算刚度时，零点偏差必须一起估计，否则刚度会把传感器误差也吸收掉。

## 工位里的问题

[base.py](../base.py) 的 sample、ribbon 与 [sensors.py](../sensors.py) 的 detent。真实台架的数据处理必须另留原始记录。下方参数和数据用于教学算例。

## 从假设到公式

小行程假设 $F_i=kx_i+b+\epsilon_i$。最小化平方残差，对 b 求导令零得 $b=\bar F-k\bar x$。代回后对 k 求导得 $k=\sum_i(x_i-\bar x)(F_i-\bar F)/\sum_i(x_i-\bar x)^2$。位移无变化时分母为零，刚度不可辨识。以 m 和 N 为单位拟合，若位移读数为 mm，需先除以 1000。动态项 $c\dot x$ 需要独立变化的速度才能与刚度分开。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 299 行](labs.py#L299) 的 `lesson19`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def lesson19():
    rng = np.random.default_rng(19)
    x = np.linspace(-.0008, .0008, 30)
    y = .012 + 82*x + rng.normal(0, .0004, len(x))
    A = np.column_stack([x, np.ones(len(x))])
    k, b = np.linalg.lstsq(A[::2], y[::2], rcond=None)[0]
    residual = y[1::2] - (k*x[1::2] + b)
    assert abs(k - 82) < 1
    return dict(k_N_m=k, offset_N=b, test_rmse_N=np.mean(residual**2)**.5)

print(lesson19())
```

## 逐段读代码

合成 30 条含噪力位移数据。每隔一行选择训练点，用最小二乘同时估刚度和偏置，再在余下点算 RMSE。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 19
```

生成参数 82 N/m 和 0.012 N。例题回归约 81.58 N/m 和 0.01194 N。交错留出只是同曲线插值测试。该结果不能回填 FH12A 规格。

## 常见误区与失败分析

仅测加载支路会掩盖迟滞。用同一零件连续采样加密不等于增加独立样本。位移噪声明显时普通最小二乘也会有偏。

## 留给你的实验

- **独立练习**　固定 b=0 重算，并把位移范围改为单侧，观察估值如何漂移。
- **进阶挑战**　分别拟合加载和卸载，按连接器实体分组留出，画残差随速度、温度和循环次数的变化。
- **面试问题**　零点漂移与真实预紧力怎样通过实验分开？
- **答辩追问**　如果两套模型都拟合静态曲线，哪项独立动态实验最能区分它们？

---

[18 隐藏缺陷检测与自主返修](Lesson18.md)　·　[目录](README.md)　·　[20 如何设计顶会级机器人实验](Lesson20.md)
