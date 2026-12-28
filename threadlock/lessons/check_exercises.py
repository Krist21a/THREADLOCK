"""从 exercises.py 读你的解。不覆盖答案。--reference 用于自检参考实现。"""
import argparse
import numpy as np


def close(actual, expected, atol=1e-8):
    np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=atol)


def check(n, code):
    if n == 1:
        # 独立中心差分，不复用解析解。
        q = np.array([.5, -.43, .8])
        def fk(q):
            a = np.cumsum(q)
            return np.array([np.cos(a), np.sin(a)]) @ np.array([.043, .028, .019])
        close(code.jacobian(q), np.column_stack([(fk(q+e)-fk(q-e))/2e-6
                                                for e in np.eye(3)*1e-6]))
        close(code.jacobian(np.zeros(3)), [[0., 0., 0.], [.09, .047, .019]])
    elif n == 2:
        G = code.grasp_matrix([(0, .01), (.02, 0)])
        close(G @ np.array([2., 3., -1., .5]), [1, 3.5, -.01])
        close(code.grasp_matrix([(.1,.2)]), [[1,0],[0,1],[-.2,.1]])
    elif n == 3:
        close(code.force_qp(.23, [.6,.4], [1.,2.], [.25,.4]), [.25,.2])
        close(code.force_qp(.3, [1.,1.], [1.,2.], [.5,.4]), [.2,.1])
        try:
            code.force_qp(2., [.6,.2], [1.,1.], [.3,.4])
        except ValueError:
            return
        raise AssertionError("不可行时须拒绝")
    elif n == 4:
        close(code.impedance(.001,.03,.002,0,100,4), -.02)
        close(code.impedance(.002,.03,.002,.03,100,4), 0)
    elif n == 5:
        close(code.slip_margin(np.array([.2,.2]), [[.03,.04],[.09,.12]], .5), [.05,-.05])
        close(code.slip_margin(np.array([0.]), [[0.,0.]], .5), [0.])
        fn = np.array([.2]*3+[0.]+[.2]*4)
        speed = np.array([-.0007]*7+[.0003])
        ft = np.column_stack([np.full(8,.095),np.zeros(8)])
        close(code.detect_slip(fn,ft,speed,.5), [0,0,1,0,0,0,1,0])
    elif n == 6:
        X = np.array([[1.,0,0,0],[1.,1,0,0],[1.,0,1,0],[1.,1,1,1]])
        y = np.array([0.,0.,-.1,-.04])
        close(code.train_world(X,y,0.), [0.,0.,-.1,.06])
        w = code.train_world(X,y,.1)
        close(X.T@(X@w-y)+.1*w, np.zeros(4))
    elif n == 7:
        x = np.array([1.,-.7,.8,.2,1.,1.])
        a = np.array([.28,.12,-.42,.06,.39,-.38])
        A = np.array([.5,-.8,-.5,.35,-.4,.4])
        def objective(w):
            r = np.exp((a*a - (a-w*x)**2) / .08)
            return np.minimum(r*A, np.clip(r,.8,1.2)*A).mean()
        for theta in [0.,.1,-.06]:
            g = (objective(theta+1e-6)-objective(theta-1e-6))/2e-6
            close(code.ppo_gradient(x,a,A,0.,theta,.2,.2),g,atol=1e-6)
        for seed in (17, 53):
            r = code.train_residual(seed)
            close(r["base_mse"], 1/12)
            close(r["learned_mse"], (.5 + r["weight"])**2/3)
            if not r["learned_mse"] < .05 * r["base_mse"]:
                raise AssertionError("残差训练未明显改善均值动作")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("number", type=int, choices=range(1,8), nargs="?")
    p.add_argument("--reference", action="store_true")
    args = p.parse_args()
    if args.reference:
        import labs as solution
    else:
        import exercises as solution
    attempted = [args.number] if args.number else range(1,8)
    for n in attempted:
        try:
            check(n, solution)
            print(n, "PASS")
        except NotImplementedError:
            print(n, "待填写")
