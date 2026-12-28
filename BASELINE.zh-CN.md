# 双臂柔性排线装配

**夹爪应该何时松开排线？**

[交互实验](https://krist21a.github.io/assembly.html?lang=zh) · [English](BASELINE.md) · [播放仿真](media/demo.mp4) · [实验细节](EXPERIMENTS.md) · [配对结果](evidence/contrasts.txt) · [资产来源](THIRD_PARTY_NOTICES.md)

[![双臂柔性排线装配](media/cover.jpg)](media/demo.mp4)

*双 Panda 仿真 · 20 秒*

两台 Panda 将排线送入连接器。强回拉下，先松手再闭盖的 12 次试验全部失败，先闭盖再定时卸力成功 11 次。

## 对照设计

每个种子从拾取、转运、插入开始。同一夹持状态分叉成两档尾部回拉和三种释放顺序。独立限矩工装负责闭盖，评分包含松手后的保持。

### 7.5 mN

| 策略 | 成功数 | 成功率 |
|:---|---:|---:|
| 闭盖后定时卸力 | 11 / 12 | 91.7% |
| 闭盖后按力卸载 | 10 / 12 | 83.3% |
| 先松手再闭盖 | 0 / 12 | 0.0% |

### 1.5 mN

| 策略 | 成功数 | 成功率 |
|:---|---:|---:|
| 闭盖后定时卸力 | 10 / 12 | 83.3% |
| 闭盖后按力卸载 | 10 / 12 | 83.3% |
| 先松手再闭盖 | 11 / 12 | 91.7% |

强回拉下定时卸力略好于力反馈。证据支持先闭盖。弹簧回拉、卡扣、压紧均为近似模型，尚未验证电气导通或产线公差。

## 复现

在干净目录使用 Python 3.12。前两条只需标准库。安装依赖后可断网运行。请保留 Python 断言。

~~~bash
python -B verify_assets.py
python -B reproduce.py
~~~

在已激活的独立环境中运行深度检查。

~~~bash
python -m pip install -r requirements.txt
python -B reproduce.py --deep
python -B paired.py
python -B reproduce.py --deep --all
~~~

深度检查默认重演种子 4600。最后一条命令从拾取开始重跑全部 12 个种子的 72 条分支，核对失败原因和三处插入深度。两档回拉共用种子，不能当作 24 份独立样本。

## 数据索引

[open_slot](evidence/open_slot.csv) · [release](evidence/release.csv) · [latch](evidence/latch.csv) · [handoff](evidence/handoff.csv)

有关代码、数据与影像的使用范围，详见[权利说明](LICENSE.md)。
