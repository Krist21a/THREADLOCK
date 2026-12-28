# 主问题应放在闭盖期间的载荷交接

## 两个最直接的反例

[Jiang 等的 DexMulti](https://arxiv.org/abs/2603.11655) 用 xArm7、Allegro 或 LEAP 在持物时推开盒盖并把物体放进去。[作者结果表](https://dexmulti.github.io/)中，留出物体开盖为 22/31，对照为 12/31，但再抓第二物体仅为 3/15，对照是 7/15。不同任务下排名会变。[正文实验与局限](https://events.infovaya.com/uploads/documents/pdfviewer/1c/39/232160-1443.pdf)也指出厚大的手指不易操作薄件。不能宣称首次单手同时持物与开盖。

[HANDFUL](https://arxiv.org/pdf/2604.25126) 将手指视为有限资源，借助接触奖励和课程筛选初始抓法。表 IV 中，实机持物并按键成功 8/15，持物拉屉 6/15，再抓 4/15。实机转移涉及检索仿真轨迹，作者说明了状态观测与物体多样性限制。配合 [SeqMultiGrasp](https://hesic73.github.io/SeqMultiGrasp/) 的手指子集约束，预留一根指头也不足以成为独立贡献。

工业端更接近具体工艺。[CN206864848U](https://patents.google.com/patent/CN206864848U/zh) 将持带、开盖和压块装入同一末端。[CN107317213A](https://patents.google.com/patent/CN107317213A/zh) 出现开盖、保持和扣盖指，保持指支撑的是盖。[NACHI 图 2](https://www.nachi-fujikoshi.co.jp/dcms_media/other/39B2.pdf#page=3) 已含锁定确认。跨公开资料仍缺一套同初态量化数据，把推盖反力、夹持连续性、压条接管及两指全撤后的排线姿态串起来。此判断只限本轮可见证据。

## 逐项收敛

|候选|已有证据|尚可检验的窄问题|
|---|---|---|
|同手双操作|[MultiGrasp](https://yzhu.io/publication/grasp2024ral/paper.pdf) 测同时举起，DexMulti 与 HANDFUL 做保持加第二操作|第二物体最终要限制第一物体的运动，闭盖反力沿手掌反馈，何种夹持时序能避免浅角回退|
|自我验证|[Mirto 等](https://iris.unicampania.it/handle/11591/587857) 用触觉、RGB 和插后拉测验证端子，[LATCH 预印本](https://arxiv.org/abs/2612.38887) 有锁入力拟合与故障恢复|同样动作和等待时间下，额外观测减少多少误放行，探测诱发多少退件|
|何时释放|[Gómez 等](https://doi.org/10.1007/s10514-018-09823-2) 根据拉力方向进行人机交接|接收者是无传感器的被动压条。定时释放已很强时，触觉在未知摩擦、预紧和回拉下能否提供增益|
|接触世界模型|[DexTouch-WM 预印本](https://arxiv.org/abs/2609.20649) 已做动作条件视触预测和代理策略评估|分支预测能否改变释放或复核选择，并在独立重积分中改善结果|
|结构与控制|[FFC 主动指甲与吸盘](https://www.newdexterity.org/multimodalcablegripper)、[PLATO](https://arxiv.org/abs/2602.05156) 和[参数化手优化](https://arxiv.org/abs/2604.27557) 均有先例|在相同法兰、力矩和间隙下，附件如何改变闭盖反力及可行姿态集合|

## 三个容易误读的任务

- [Ling 等 §2.5](https://arxiv.org/pdf/2502.12514) 使用 15 位、1 mm 节距 FFC。感知模块 385 条测试的七类准确率 97.92%。100 个带记忆插入测试经多次抬起和横移后最终完成。它没有给出本料号翻盖操作的首试成功率。即使假定独立同分布，100 次无失败对应单侧 95% 失效率上界仍约为 2.95%。
- [Yang 等 TIM](https://ieeexplore.ieee.org/abstract/document/10049073) 讨论 Redmi Note 11 的部分遮挡、数字孪生单应标定和位姿奖励。[Li 等 T-ASE 正文](https://rasevents.org/uploads/documents/pdfviewer/71/0b/203735-4564.pdf) 是双吸盘加凸起压接，仿真起点已抓取。两者不能转述为 FH12A 水平翻盖成功。
- [Yamaguchi 等](https://www.fujipress.jp/ijat/au/ijate001900030280/) 的超过 70% 指抓取前的到达动作。[LATCH](https://arxiv.org/abs/2612.38887) 从预定义失败态恢复的 15/15 与常规实机的 19/20 属于两个分母。

## 建议的主研究问题

在无盖轴驱动的 FH12A 重建机构中，从相同插稳状态开始，保持同掌夹持直到其他手指完成压盖，再卸载，能否相对等时先放提高双臂全撤后的机械保持率？预先记录两角最浅深度、推盖功和压条载荷以检验解释。只有在这种机械路径可信后才研究反馈释放比调好的定时多提供多少价值。

论证的第一步是做出成功与失败都能追溯动力来源的接触，用反事实禁接触和禁压条试验验证。若同掌反力导致更差结果，同样构成可报告的发现。若仅局部压盖台架成功，结论限于该台架。
