---
tags:
  - THREADLOCK
  - robotics
lesson: 5
---

# Lesson 05 · 摩擦锥与接触力

法向夹力提供切向承载能力，但剩余余量只有结合接触材料和相对运动才能解释。切向力在变，不足以断定整条带已滑走。

## 工位里的问题

[run.py](../run.py) 的 Cycle.frame、Cycle.step 和 [learning/transfer.py](../learning/transfer.py) 的 _sense。下方参数和数据用于教学算例。

## 从假设到公式

理想各向同性库仑模型满足 $f_n\ge0$ 和 $\sqrt{f_{t1}^2+f_{t2}^2}\le\mu f_n$。令接触合力偏角 $\beta$，则 $\tan\beta=\|f_t\|/f_n\le\mu$。定义余量 $m=\mu f_n-\|f_t\|$，量纲为 N。摩擦系数误差 $\delta\mu$ 贡献 $f_n\delta\mu$ 的一阶偏差。局部部分滑移可能早于整体达到锥边。把余量低与相对速度高相交，只得到预警代理。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 81 行](labs.py#L81) 的 `lesson05`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def slip_margin(fn, ft, mu):
    return mu * np.asarray(fn) - np.linalg.norm(ft, axis=-1)

def lesson05():
    fn = np.array([.18, .18, .18])
    ft = np.array([[.044, .025], [.081, .029], [.096, .041]])
    margin = slip_margin(fn, ft, .5)
    # 教学判据要求切向相对速度同时超阈值，避免把锥边静摩擦当滑动。
    speed = np.array([.0003, .0001, .0012])
    warning = (margin < .01) & (speed > .0005)
    assert warning.tolist() == [False, False, True]
    return dict(margin_N=margin.round(5).tolist(), warnings=warning.tolist())

print(lesson05())
```

## 逐段读代码

slip_margin 沿最后一维合成切向力。再用逻辑与把接近饱和且相对速度超过 0.5 mm/s 的样本筛出。第三行是故意设置的超锥测量，适合测试异常处理。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 5
```

应只标记第三个样本。第二帧接近锥边但速度很低。试把 µ 从 0.5 调到 0.8，先在纸上重算余量。真实测量需先补偿零漂和时延。

## 常见误区与失败分析

把多个接触切向力绝对值相加当作净推力会忽略方向抵消。软接触求解器输出和代理摩擦系数也未必遵循理想硬锥。

## 留给你的实验

- **独立练习**　完成练习 5，增加无接触屏蔽、三帧持续触发和恢复滞回。另用独立位移测量标注滑移起点。
- **进阶挑战**　用带速测量和分布式触觉训练检测器，按材料分组留出。报告检测延迟、漏检和每分钟误报。
- **面试问题**　为什么摩擦余量为零仍可能静止？
- **答辩追问**　如何排除传感器滞后让接触峰值看起来领先滑移的假象？

---

[04 抓取矩阵与力闭合](Lesson04.md)　·　[目录](README.md)　·　[06 多指内力与力分配](Lesson06.md)
