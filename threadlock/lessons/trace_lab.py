"""从原始 NPZ 读开发轨迹。无写入、无重积分、无仿真控制输出。"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

DEFAULT = Path(__file__).resolve().parents[1]/"trajectories"/"D_normal_1_fixed.npz"


def measure(path):
    sidecar = path.with_suffix(".json")
    meta = json.loads(sidecar.read_text(encoding="utf-8-sig")) if sidecar.exists() else {}
    checked = "sha256" in meta
    if checked and hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("NPZ 与伴随记录的 SHA-256 不一致")
    with np.load(path, allow_pickle=False) as z:
        corners = z["corner_mm"][:, :, 0]
        depth = corners.min(1)
        h = int(z["hold_idx"].item())
        if not (0 <= h < len(depth)) or not np.isfinite(depth).all():
            raise ValueError("缺失共同起点或深度记录")
        if not np.allclose(depth, z["depth"], rtol=0, atol=1e-9):
            raise ValueError("最浅角深度不一致")
        dense = dict(zip(z["columns"].tolist(), z["dense"].T))
        dt = float(z["dt"].item())
        if not np.allclose(np.diff(dense["t"]), dt, atol=1e-10, rtol=0):
            raise ValueError("积分步不连续")
        t = z["t"]
        if not np.all(np.diff(t) > 0):
            raise ValueError("记录帧的时刻必须严格递增")
        # 时间按相邻记录帧右端近似，首帧无权重。夹持阈值只用于教学诊断。
        grip = z["grip_N"][:, 2:4]
        hit = (grip.min(axis=1) > .01) & (z["roller_N"] > .001) & (t >= t[h])
        peak, finger = np.unravel_index(np.argmax(grip), grip.shape)
        work = np.sum(dense["torque_Nm"] * dense["velocity_rad_s"]) * dt
        report = dict(path=path.name, paired_sha256=checked,
                      seed=int(z["seed"].item()), held_mm=float(depth[h]),
                      end_mm=float(depth[-1]), end_spread_mm=float(np.ptp(corners[-1])),
                      backslide_mm=float(depth[h]-depth[h:].min()),
                      cover_work_mJ=float(1000*work),
                      peak_front_N=float(grip[peak, finger]), peak_phase=str(z["phase"][peak]),
                      peak_front_s=float(t[peak]), peak_finger=["index", "thumb"][finger],
                      co_contact_ms=float(1000*np.diff(t, prepend=t[0])[hit].sum()),
                      peak_all_penetration_um=float(dense["peak_pen_mm"].max()*1000),
                      final_angle_deg=float(np.rad2deg(z["latch_angle"][-1])),
                      electrical="unmeasured")
    for key in ["held_mm", "end_mm", "backslide_mm", "cover_work_mJ"]:
        if key in meta.get("score", {}) and not np.isclose(report[key], meta["score"][key],
                                                           atol=1e-8, rtol=0):
            raise ValueError(f"伴随指标 {key} 与独立重算不符")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    args = parser.parse_args()
    for path in args.paths or [DEFAULT]:
        print(json.dumps(measure(path), ensure_ascii=False, indent=2))
