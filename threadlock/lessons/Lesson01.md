---
tags:
  - THREADLOCK
  - robotics
lesson: 1
---

# Lesson 01 · 灵巧手的机械结构与自由度

纸片能塞进狭缝，捏纸的两根手指却未必能跟进去。先区分关节变量、驱动输入和能在接触面产生的独立运动方向。

## 工位里的问题

[右手模型](../assets/wonik_allegro/right_hand.xml) 的 worldbody 与 actuator，以及 [rig.py](../rig.py) 的 drawing、assemble。尺寸来自当前右手 XML。

## 从假设到公式

对开链的四个手指，每指四个独立转轴。若运动约束为 $c(q)=0$，对时间求导得 $C\dot q=0$。秩零化度定理给出局部可行速度空间维数 $d=n-\mathrm{rank}(C)$，需约束在该点附近常秩。自由手 $n=16$。若两处无滑移点相对固定环境各给出三条独立约束，且叠加后确有秩 6，则余 10 维。被夹物会动时必须把它的速度一并列入，不能直接扣六。MJCF 胶囊首项是半径，原生指腹横径 $2(0.012)\times1000=24$ mm，约为 15.5 mm 带宽的 1.548 倍。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 12 行](labs.py#L12) 的 `lesson01`。复制下面代码也可单独执行。

```python
import math
import numpy as np
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT = Path.cwd().parent

def lesson01():
    root = ET.parse(ROOT / "assets/wonik_allegro/right_hand.xml")
    hinges = root.findall(".//worldbody//joint")
    drives = root.findall(".//actuator/position")
    by_name = {j.get("name") for j in hinges}
    assert by_name == {u.get("joint") for u in drives}
    pad = root.find(".//default[@class='fingertip_collision']/geom")
    diameter = 2000 * float(pad.get("size").split()[0])
    assert len(hinges) == len(drives) == 16
    return dict(axes=len(hinges), diameter_mm=diameter, ratio=diameter / 15.5)

print(lesson01())
```

## 逐段读代码

读取实际关节集合，用关节名与每个位置执行器连接的关节对照。只数 worldbody 下的实例，忽略 default 模板。最后提取碰撞胶囊半径。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 1
```

运行后应见 16 轴、24 mm。尺寸比只是干涉预警。若沿边缘侧捏，直径大于带宽仍可能接触。刚性附件改变外形和惯量，没有新增独立自由度。

## 常见误区与失败分析

把模型中所有 joint 标签都当轴会数进默认模板。把关节数当作接触方向数又会漏掉运动奇异。

## 留给你的实验

- **独立练习**　写出掌基坐标系下四指树状拓扑，标出无名指没有工具时仍可能阻挡的空间。
- **进阶挑战**　在不改原模型的副本上比较原生和定制件的碰撞包络与惯量，分开报告运动学可行和动态合规。
- **面试问题**　四个欠驱动关节等于四个独立控制输入吗？怎样从传动映射判断？
- **答辩追问**　如何用同一组目标姿态排除缩放手模型带来的虚假改善？

---

[课程首页](README.md)　·　[目录](README.md)　·　[02 灵巧手正逆运动学](Lesson02.md)
