"""填写七组函数，保留接口。用 python -B check_exercises.py 1 逐题检查。"""
import numpy as np


def jacobian(q, lengths=(.043, .028, .019)):
    """返回平面三关节末端位置的 2×3 Jacobian，单位 m/rad。"""
    raise NotImplementedError


def grasp_matrix(points):
    """输入一组 (x,y)，输出世界系平面 3×2n 抓取矩阵。"""
    raise NotImplementedError


def force_qp(load, friction, weights, limits):
    """最小化 0.5*sum(w*n²)，满足 mu@n>=load 且 0<=n<=limits。不可行抛 ValueError。"""
    raise NotImplementedError


def impedance(x, v, xd, vd, stiffness, damping):
    """闭环弹簧阻尼反馈，返回控制力，不含环境反力。"""
    raise NotImplementedError


def slip_margin(fn, ft, mu):
    """输入 n 个法向力和 n×2 切向力，返回摩擦余量。"""
    raise NotImplementedError


def detect_slip(fn, ft, speed, mu):
    """有接触、余量小于0.01 N、相对速率大于0.0005 m/s，连续满足3帧才报警。"""
    raise NotImplementedError


def train_world(features, delta, ridge=1e-5):
    """X=[1,支撑,卸载,支撑×卸载]，全部系数加L2，返回动作条件线性模型权重。"""
    raise NotImplementedError


def ppo_gradient(x, sample, advantage, old, current, sigma, clip):
    """输出固定方差、均值 theta*x 的高斯策略裁剪代理目标对 theta 的平均上升方向。"""
    raise NotImplementedError


def train_residual(seed=17):
    """用本题的 ppo_gradient 完成第17课的一步环境训练，返回 weight、base_mse、learned_mse 字典。"""
    raise NotImplementedError
