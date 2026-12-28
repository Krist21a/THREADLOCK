"""THREADLOCK 20 个教学实验。仅第 1 课读取项目 XML，其余均为归一化或指定单位的教学例题。"""
import argparse
import math
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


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


def lesson03():
    q = np.array([.2, .42, -.14])
    h = 1e-6
    finite = np.column_stack([(tip(q + h * e) - tip(q - h * e)) / (2*h)
                              for e in np.eye(3)])
    err = np.max(np.abs(jacobian(q) - finite))
    rank = np.linalg.matrix_rank(jacobian(np.zeros(3)))
    assert err < 1e-9 and rank == 1
    return dict(max_error=err, rank_straight=int(rank))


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


def force_qp(load, friction, weights, limits):
    mu, w, cap = map(np.asarray, (friction, weights, limits))
    if (load < 0 or np.any(mu <= 0) or np.any(w <= 0) or np.any(cap < 0)
            or load > mu @ cap + 1e-12):
        raise ValueError("载荷不可行或参数非法")
    lo, hi = 0., float(np.max(cap * w / mu))
    for _ in range(64):
        lam = (lo + hi) / 2
        forces = np.minimum(cap, lam * mu / w)
        if mu @ forces < load:
            lo = lam
        else:
            hi = lam
    return np.minimum(cap, hi * mu / w)


def lesson06():
    result = force_qp(.23, [.6, .4], [1., 2.], [.25, .4])
    assert np.allclose(result, [.25, .20])
    return dict(normal_N=result.round(6).tolist(), capacity_N=result @ [.6, .4])


def lesson07():
    J = np.array([[1., 1., 0.], [0., 1., 1.]])
    P = np.eye(3) - np.linalg.pinv(J) @ J
    secondary = np.array([0., 0., .3])
    dq = P @ secondary
    assert np.linalg.norm(J @ dq) < 1e-12 and dq[2] > 0
    return dict(projected=dq.round(6).tolist(), leakage=np.linalg.norm(J @ dq))


def lesson08():
    # 第一层要求 x+y 接近 b。第二层希望 y 接近 c。变量上界不变。
    b, c, xmax, ymax = .9, .05, .55, .8
    primary = np.clip(b, 0, xmax + ymax)
    left, right = max(0., primary - xmax), min(ymax, primary)
    y = np.clip(c, left, right)
    x = primary - y
    assert np.allclose([x, y], [.55, .35])
    return dict(x=x, y=y, primary_loss=(x + y - b)**2, secondary_loss=(y-c)**2)


def impedance(x, v, xd, vd, stiffness, damping):
    return stiffness * (xd - x) + damping * (vd - v)


def lesson09():
    m, k, dt = .12, 140., .0005
    b = 2 * math.sqrt(m*k)
    x, v, target, reaction = .0, .0, .002, -.07
    for _ in range(1200):
        f = impedance(x, v, target, 0, k, b) + reaction
        v += dt * f / m
        x += dt * v
    assert abs(x - (target + reaction/k)) < 1e-8
    return dict(damping_Ns_m=b, achieved_mm=x*1000, static_loss_mm=(target-x)*1000)


def lesson10():
    L, EI, F = .10, 5e-5, .001
    exact = F * L**3 / (3 * EI)
    values = []
    for n in (5, 10, 20, 40):
        h = L/n
        lever = (np.arange(n) + .5) * h
        theta = F * lever / (EI/h)
        values.append(float(theta @ lever))
    assert abs(values[-1]-exact) < abs(values[0]-exact)/50
    return dict(continuum_mm=1e3*exact, discrete_mm=np.round(np.array(values)*1e3, 6).tolist())


def lesson11():
    # 两路传感器已标定到同一横向误差，单位 mm。缺测直接剔除。
    z = np.array([.09, .16, np.nan])
    std = np.array([.03, .06, .001])
    keep = np.isfinite(z)
    precision = 1 / std[keep]**2
    x = precision @ z[keep] / precision.sum()
    assert np.isclose(x, .104)
    return dict(estimate_mm=x, std_mm=1/np.sqrt(precision.sum()))


def lesson12():
    x, P, Q, R = 3., .1**2, .01**2, .04**2
    history = []
    for u, z in [(.10, 3.12), (.05, np.nan), (.03, 3.16)]:
        x += u
        P += Q
        if np.isfinite(z):
            K = P / (P + R)
            x += K*(z - x)
            P = (1-K)**2 * P + K*K*R
        history.append([x, P])
    assert history[1][1] > history[0][1] > history[-1][1] > 0
    return dict(mean_and_variance=np.round(history, 7).tolist())


def entropy(p):
    p = np.asarray(p)
    p = p[p > 0]
    return -np.sum(p * np.log2(p))


def lesson13():
    prior = np.array([.8, .2])
    likelihood = np.array([[.95, .05], [.15, .85]])  # 行为状态，列为无警和报警。
    joint = prior[:, None] * likelihood
    probability = joint.sum(0)
    post = joint / probability
    gain = entropy(prior) - sum(probability[i]*entropy(post[:, i]) for i in range(2))
    assert 0 < gain < entropy(prior) and post[1, 1] > prior[1]
    return dict(information_bits=gain, defect_if_alarm=post[1, 1])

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


def lesson15():
    # 二步离散规划，边控制边缩短时域。每行代表一个两步候选的五个等权场景代价。
    cost = np.array([[.1, .1, .1, .1, 1.3], [.4, .4, .4, .4, .5], [.6]*5])
    options = ["直接卸载", "检查再卸载", "等待再检查"]
    k = 1  # 5个等概率样本的最坏20%。
    tail = np.sort(cost, axis=1)[:, -k:].mean(1)
    avg = cost.mean(1)
    assert avg.argmin() == 0 and tail.argmin() == 1
    return dict(neutral=options[avg.argmin()], risk_averse=options[tail.argmin()],
                cvar=tail.tolist())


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


def ppo_gradient(x, sample, advantage, old, current, sigma, clip):
    new_error = sample - current*x
    old_error = sample - old*x
    ratio = np.exp((old_error**2-new_error**2)/(2*sigma**2))
    inactive = ((advantage > 0) & (ratio > 1+clip)) | ((advantage < 0) & (ratio < 1-clip))
    gradient = ratio * advantage * new_error * x / sigma**2
    return float(np.mean(np.where(inactive, 0., gradient)))


def lesson17(seed=17):
    # 一步终止的教学环境。固定基控 u0=-.5x，残差策略的最优均值为 -.5x。
    rng = np.random.default_rng(seed)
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


def lesson19():
    rng = np.random.default_rng(19)
    x = np.linspace(-.0008, .0008, 30)
    y = .012 + 82*x + rng.normal(0, .0004, len(x))
    A = np.column_stack([x, np.ones(len(x))])
    k, b = np.linalg.lstsq(A[::2], y[::2], rcond=None)[0]
    residual = y[1::2] - (k*x[1::2] + b)
    assert abs(k - 82) < 1
    return dict(k_N_m=k, offset_N=b, test_rmse_N=np.mean(residual**2)**.5)


def lesson20():
    # 人工配对例，非历史或本轮实验成绩。
    a = np.array([1]*3 + [0]*7 + [1]*2)
    b = np.array([1]*3 + [1]*6 + [0] + [0]*2)
    delta = b - a
    gains = int(np.sum(delta == 1))
    losses = int(np.sum(delta == -1))
    n = gains + losses
    p = min(1., 2*sum(math.comb(n, j) for j in range(min(gains, losses)+1))/2**n)
    upper_zero = 1 - .05**(1/len(a))
    assert gains == 6 and losses == 2 and np.isclose(p, .2890625)
    return dict(net=delta.mean(), discordant=n, exact_p=p, hypothetical_zero_upper=upper_zero)


def detect_slip(fn, ft, speed, mu):
    """合成信号连续三帧判据，单位 N 和 m/s。"""
    candidate = ((np.asarray(fn) > 0) & (slip_margin(fn, ft, mu) < .01)
                 & (np.abs(speed) > .0005))
    flags = np.zeros(len(candidate), dtype=bool)
    flags[2:] = candidate[:-2] & candidate[1:-1] & candidate[2:]
    return flags


train_residual = lesson17


def main(case):
    for n in range(1, 21) if case == 0 else [case]:
        print(f"{n:02d}", globals()[f"lesson{n:02d}"]())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lesson", type=int, nargs="?", default=0, choices=range(21))
    main(parser.parse_args().lesson)
