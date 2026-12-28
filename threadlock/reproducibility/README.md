# Reproduction · 复核与复跑

Run from the repository root with Python 3.12. The Windows reference run used NumPy 2.2.6, SciPy 1.18.1 and MuJoCo 3.3.7. Use normal Python with assertions enabled.

~~~sh
python -B verify_assets.py
python -m pip install -r threadlock/reproducibility/requirements.txt
python -B threadlock/reproducibility/verify.py
~~~

The first command uses only the standard library. The second verification step loads the model, checks the frozen P1 and H3 inputs, examines the auxiliary protocol digests, checks that no actuator drives the cover or shoe, recounts all 60 P1 branches and verifies the packaged trajectory and film hashes. It reads the archived replay reports. To integrate the H02 controls again, use the following commands in a clean working copy.

~~~sh
cd threadlock
python -B cinema/integrate.py
python -B cinema/path.py
~~~

On Windows the following commands, run from the **repository root**, recreate a complete H02 run or regenerate all paired P1 trials. They write new timestamped directories under threadlock/tmp. Use a Python 3.12 virtual environment with the dependencies above.

~~~powershell
./threadlock/reproducibility/reproduce.ps1 -Stage demo
./threadlock/reproducibility/reproduce.ps1 -Stage primary -Workers 2
~~~

## What is included

The [catalog](../trajectories/catalog.json) records original SHA-256 digests for archived arrays. Seven arrays are packaged directly. They cover H02, W01, W5_51801, the held state of P1 seed 29010 and its three outcomes. For the remaining trials the check compares metadata against the catalog. Full trajectories can be regenerated with the study scripts. The exploratory D controls used in the summary come from the original sidecars. Archived training checkpoints, individual optimizer updates, private environment logs and frame caches are omitted. Some lab notes describe the larger local archive. The original Menagerie READMEs reference upstream files.

## 中文说明

在仓库根目录用 Python 3.12 运行页首三条命令。第一条对照全库文件清单，最后一条加载模型并复核协议、结果、轨迹与影片。Windows 下的 demo 和 primary 会在独立目录重跑，避免覆盖存档。其他扩展试验和训练应在单独的工作副本中运行。

仓库包含 H02、W01、W5_51801 和 P1 第 29010 组的共同夹持状态及三个结果，共七份数组。其余轨迹保留原始摘要和实验记录。未随库附带的数组只核对记录与摘要，不把这一项计作完整动力学复跑。训练检查点、每步优化数据、私有日志与逐帧渲染缓存留在本地。补充试验的 [冻结清单](../protocols/extensions.json) 使用相对路径，保留了原清单之间的哈希引用。部分研究笔记描述的是完整本地归档。

[影片工程](../cinema/README.md) · [研究边界](../STATUS.md) · [旧版复现](../../BASELINE.md)
