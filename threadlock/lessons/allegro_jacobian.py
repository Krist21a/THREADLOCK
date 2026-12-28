"""用已存装配姿态验证真实 Allegro 各手指的关节列，不驱动物体。"""
from pathlib import Path
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parents[1]


def check():
    hand = ROOT / "assets/wonik_allegro"
    model = mj.MjModel.from_xml_string((hand / "right_hand.xml").read_text(encoding="utf-8"),
        assets={p.name: p.read_bytes() for p in (hand / "assets").glob("*.stl")})
    state = mj.MjData(model)
    with np.load(ROOT/"hand/design.npz", allow_pickle=False) as stored:
        q = stored["q"].copy()
    if not all(model.jnt_type == mj.mjtJoint.mjJNT_HINGE) or model.nq != 16:
        raise ValueError("本推导要求独立的十六个旋转关节")

    def update(position):
        state.qpos[:] = position
        mj.mj_forward(model, state)

    errors = {}
    for name in ("ff", "mf", "rf", "th"):
        update(q)
        body = model.body(name+"_tip").id
        offset = np.array([0., 0., .043 if name == "th" else .029])

        def point():
            return state.xpos[body] + state.xmat[body].reshape(3, 3) @ offset

        J = np.zeros((3, model.nv))
        # 回溯祖先体。旁支关节不会改变所选指尖位置。
        parent = body
        while parent:
            first = model.body_jntadr[parent]
            for j in range(first, first + model.body_jntnum[parent]):
                col = model.jnt_dofadr[j]
                J[:, col] = np.cross(state.xaxis[j], point() - state.xanchor[j])
            parent = model.body_parentid[parent]
        Jmj = np.zeros_like(J)
        mj.mj_jac(model, state, Jmj, None, point(), body)
        Jfd = np.zeros_like(J)
        h = 1e-6
        for j, e in enumerate(np.eye(model.nv)):
            update(q + h*e)
            plus = point()
            update(q - h*e)
            Jfd[:, j] = (plus - point())/(2*h)
        error = max(np.max(np.abs(J - Jmj)), np.max(np.abs(J - Jfd)))
        if error > 1e-8:
            raise ValueError((name, error))
        errors[name] = float(error)
    return errors


if __name__ == "__main__":
    print("max |d position / d angle| difference [m/rad]", check())
