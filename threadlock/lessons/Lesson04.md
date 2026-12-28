---
tags:
  - THREADLOCK
  - robotics
lesson: 4
---

# Lesson 04 · 抓取矩阵与力闭合

两根手指可以互相挤压而不推动工件。抓取矩阵把每个接触点的力汇总为关于同一参考点的合力与合力矩。

## 工位里的问题

[run.py](../run.py) 的 Cycle.step，特别看接触局部坐标变换和绕铰链的叉乘。下方参数和数据用于教学算例。

## 从假设到公式

平面点 $r=(x,y)$ 上力 $f=(f_x,f_y)$ 产生 $w=(f_x,f_y,xf_y-yf_x)$。所以 $G_i=\begin{bmatrix}1&0\\0&1\\-y&x\end{bmatrix}$，横拼后 $w=Gf$。设摩擦锥边界列构成 $B$，非负系数产生 $GB\alpha$。若 $R=GB$ 满行秩，任意目标有实系数解 $R\beta=w$。再有严格正向量 $c>0,Rc=0$，则取 $t\ge\max_i(-\beta_i/c_i,0)$ 就能让 $\beta+tc$ 逐项非负，仍产生 $w$。这给出本题无力上限的平面力闭合证书。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 65 行](labs.py#L65) 的 `lesson04`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def grasp_matrix(points):
    return np.hstack([np.array([[1., 0.], [0., 1.], [-y, x]]) for x, y in points])

def lesson04():
    G = grasp_matrix([(-.00775, 0), (.00775, 0)])
    # 接触1向右，接触2向左。每个接触取二维摩擦锥两条边。
    edges = np.array([[1., 1., 0, 0], [.4, -.4, 0, 0],
                      [0, 0, -1., -1.], [0, 0, .4, -.4]])
    rays = G @ edges
    rank = np.linalg.matrix_rank(rays)
    positive_balance = np.linalg.norm(rays @ np.ones(4))
    assert rank == 3 and positive_balance < 1e-12
    return dict(planar_rank=int(rank), balance=positive_balance)

print(lesson04())
```

## 逐段读代码

两点设在横向 ±7.75 mm。edges 的前两列属于左接触、后两列属于右接触，切向分量各取两种极限。检验满秩和严格正组合是否为零。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 4
```

应得平面秩 3、平衡残差 0。在两接触只留法向力时，外部切向载荷无法平衡。建议与 [Modern Robotics 第12章](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-3-force-closure/) 对照。

## 常见误区与失败分析

满秩允许负系数，负法向力相当于黏附。即使平面力闭合成立，三维点接触仍难以抵抗绕两接触连线的扭矩。

## 留给你的实验

- **独立练习**　完成练习 2。把参考点平移 10 mm，验证净力不变而力矩改变。
- **进阶挑战**　加入最大法向力，求能抵抗的最大尾部回拉，区分任意方向与任意大小。
- **面试问题**　抓取矩阵和操作 Jacobian 各自的输入、输出是什么？
- **答辩追问**　若夹持点在软片上迁移，如何更新抓取矩阵并验证其有效期？

---

[03 Jacobian 与微分运动学](Lesson03.md)　·　[目录](README.md)　·　[05 摩擦锥与接触力](Lesson05.md)
