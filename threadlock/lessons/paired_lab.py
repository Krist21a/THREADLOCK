"""核验同一母状态、重算四项连续量并从已冻结机械判定做配对检验。只读。"""
from pathlib import Path
import json
import math
import hashlib
import numpy as np
from trace_lab import measure

ROOT = Path(__file__).resolve().parents[1]


def paired(diff):
    win = int((diff > 0).sum())
    loss = int((diff < 0).sum())
    n = win + loss
    p = min(1., sum(math.comb(n, k) for k in range(min(win, loss)+1))*2. / 2**n)
    return dict(gains=win, losses=loss, delta=float(diff.mean()), p_exact=p)


def main():
    lock = ROOT / "protocols/P1.lock.json"
    protocol = hashlib.sha256(lock.read_bytes()).hexdigest()
    seeds = json.loads(lock.read_text(encoding="utf-8"))["inputs"]["seeds"]
    methods = ["fixed", "late", "active"]
    hits = {m: [] for m in methods}
    slips = {m: [] for m in methods}
    for seed in seeds:
        prefix = None
        for m in methods:
            path = ROOT / f"trajectories/P1_{seed}_{m}.npz"
            meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
            score = meta["score"]
            if (meta["protocol"] != protocol or score["seed"] != seed or score["mode"] != m):
                raise ValueError("协议或实验身份不匹配 " + path.name)
            result = measure(path)
            with np.load(path, allow_pickle=False) as z:
                h = int(z["hold_idx"].item()) + 1
                current = np.hstack([z["qpos"][:h], z["qvel"][:h], z["ctrl"][:h]])
            if prefix is not None and not np.array_equal(prefix, current):
                raise ValueError("诊断帧的共同前缀不一致 " + path.name)
            prefix = current
            hits[m].append(int(score["passed"]))
            slips[m].append(result["backslide_mm"])
    for m in methods:
        print(m, "passes", sum(hits[m]), "/", len(seeds),
              "median backslide [mm]", round(float(np.median(slips[m])), 6))
    for left, right in [("fixed","late"), ("active","fixed")]:
        print(left, "-", right, paired(np.subtract(hits[left], hits[right])))


if __name__ == "__main__":
    main()
