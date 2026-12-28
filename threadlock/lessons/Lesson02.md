---
tags:
  - THREADLOCK
  - robotics
lesson: 2
---

# Lesson 02 · 灵巧手正逆运动学

先回答指尖落在哪里，再反推怎样弯指。逆映射通常有多解，关节接近伸直时，小的定位误差会放大为很大的角度修正。

## 工位里的问题

[hand/posture.py](../hand/posture.py) 的 eval_fk、[rig.py](../rig.py) 的 Planner.pose。下方参数和数据用于教学算例。

## 从假设到公式

平面三关节的第 $i$ 段绝对角 $\phi_i=\sum_{j\le i}q_j$，逐段相加得 $p=\sum_i l_i(\cos\phi_i,\sin\phi_i)^T$。在当前姿态一阶展开 $p(q+\delta)\approx p(q)+J\delta$。令 $e=p_d-p(q)$，最小化 $\|J\delta-e\|^2+\lambda^2\|\delta\|^2$。梯度为 $2J^T(J\delta-e)+2\lambda^2\delta$，置零得到法方程。利用 $(J^TJ+\lambda^2 I)J^T=J^T(JJ^T+\lambda^2 I)$，得 $\delta=J^T(JJ^T+\lambda^2 I)^{-1}e$。$\lambda>0$ 保证线性方程可解，无法保证非线性目标可达。

## 最小可运行实现

在 `lessons` 目录运行。完整程序见 [labs.py 第 35 行](labs.py#L35) 的 `lesson02`。复制下面代码也可单独执行。

```python
import math
import numpy as np

def tip(q, lengths=(.043, .028, .019)):
    angle = np.cumsum(q)
    return np.array([np.cos(angle), np.sin(angle)]) @ lengths

def jacobian(q, lengths=(.043, .028, .019)):
    angle = np.cumsum(q)
    d = np.array([-np.sin(angle), np.cos(angle)]) * lengths
    return np.cumsum(d[:, ::-1], axis=1)[:, ::-1]

def lesson02():
    q = np.array([.25, .6, .22])
    goal = np.array([.068, .044])
    for i in range(50):
        error = goal - tip(q)
        if np.linalg.norm(error) < 1e-8:
            break
        J = jacobian(q)
        dq = J.T @ np.linalg.solve(J @ J.T + 1e-6 * np.eye(2), error)
        q += np.clip(dq, -.12, .12)
    residual = np.linalg.norm(goal - tip(q))
    assert residual < 1e-7
    return dict(updates=i, q_rad=q.round(6).tolist(), residual_m=residual)

print(lesson02())
```

## 逐段读代码

tip 用累加角求末端。jacobian 按第 03 课求导。每次只解 2×2 方程，再将每轴步长截到 0.12 rad，避免一次跨过局部线性区。

## 复现实验

先按[环境说明](README.md)设置 `$py`，再执行以下命令。

```powershell
& $py -B labs.py 2
```

例题三段长度为教学值，目标为 (68,44) mm。初值下约三次更新，位置残差小于 0.1 µm。这里未设关节限位和防碰撞，残差极小只说明几何方程满足。

## 常见误区与失败分析

毫米坐标混入米制 Jacobian 会让修正放大千倍。把目标移至 (100,0) mm，超出 90 mm 总长，断言应失败。

## 留给你的实验

- **独立练习**　变更初值得到两组末端相近、肘形不同的解，比较最小奇异值。
- **进阶挑战**　对真实手加入腕部六维误差，先确定旋转项的特征长度，再测试限位与自碰。
- **面试问题**　有了解析逆解时，为什么还要保留数值法？
- **答辩追问**　怎样把不可达、迭代未收敛和碰撞淘汰分别计入可行率？

---

[01 灵巧手的机械结构与自由度](Lesson01.md)　·　[目录](README.md)　·　[03 Jacobian 与微分运动学](Lesson03.md)
