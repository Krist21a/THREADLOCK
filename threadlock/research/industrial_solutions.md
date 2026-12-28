# 工业证据与可比较任务

核验日为本机 2026-12-28。直接核对产品页、制造商技术报告、目录、图纸及公开权利要求。演示页只核查文字和图示。未实测节拍或接触可靠性。证据索引见 [检索记录](industrial_queries.csv)、[专利](patents.csv) 和 [原厂数据账本](../assets/hirose/README.md)。

## 已有设备能完成哪些动作

| 工业方案与工位图片入口 | 能确认的能力 | 不能由此推出 |
|---|---|---|
| [ABB 应用报道，2025-07-02](https://new.abb.com/news/detail/127283/wbstr-abbs-cobots-and-small-robots-bring-efficiency-and-precision-to-flexible-printed-circuits-cable-assembly) | GoFa 或 IRB 1100、视觉、力控、可换夹具、预定位与输送，自动插入、锁止和过程检查。厂商给出 28 s 节拍目标和 98% 良率陈述。 | 未知分母、料号、遮挡程度、返修计入方式及连续夹力。厂商公差不能设为本项目入口阈值。 |
| [NACHI Technical Report Vol.39 B2，Yoshitaka Oi，图 1–6](https://www.nachi-fujikoshi.co.jp/dcms_media/other/39B2.pdf) | 流程覆盖工件识别、解锁、取料、插入、锁定、锁定确认。双相机、LED、快换吸附或夹持单元、QR 和影像追溯。5–41 mm 来自更换单元。文中最短 7 s 以抓到检为口径。 | 不能解读为同一工具泛化或整站平均节拍。图中未提供闭盖时夹持载荷连续性。 |
| [深圳明信实用新型](https://patents.google.com/patent/CN206864848U/zh) 和 [精确插拔机构图 11–14 的实施例](https://patents.google.com/patent/CN107317213A/zh) | 前者同一末端真空吸附、阶梯夹紧、气缸开盖手指及压块。后者视觉、开盖指、保持指、扣盖指分工。 | 第二种的保持指支撑打开的盖，插后机构后退再下压。两文均不能给出本任务的持带力、微滑、时序优劣。 |
| [显示屏自动插拔设备，权 1、图 3](https://patents.google.com/patent/CN115498479A/zh) | 插接组件带开关盖机构，实例还包含通电测试、重开和分离。 | 不等同发现隐藏缺陷并选择自主返修。 |
| [北航扣合末端及感知，权 8–9](https://patents.google.com/patent/CN116690617A/zh) | 弹性按压头、负压吸取、阵列切向力阈值和法向分布拟合用于判偏与矫正。 | 公母头扣合与横插翻盖任务有别，触觉本身已有先例。 |

## 按真实结构拆分试验

下表尺寸均为 mm，顺序为沿针排宽 × 沿入带方向深 × 高。所列候选均已查实 30 位、0.5 节距的具体料号。选型不表示复现或库存确认。

| 具体器件 | 尺寸／接触 | 需要实现与复核的差异 |
|---|---|---|
| [FH12A-30S-0.5SH(55)](https://www.hirose.com/en/product/p/CL0586-0556-5-55) | 19.5 × 7 × 2，上接点 | 前翻 ZIF。开盖、平插、持带、均压闭盖。不能凭盖角判定带端可靠。 |
| [FH12-30S-0.5SH(55)](https://www.hirose.com/en/product/p/CL0586-0525-1-55) | 19.1 × 6.4 × 2，下接点 | 前翻 ZIF，导体朝下。重设入口、底面接触、触点可见性和干涉。 |
| [FH34SRJ-30S-0.5SH(50)](https://www.hirose.com/en/product/p/CL0580-1232-0-50) | 17 × 3.8 × 1，上下接点 | [目录 16–18 页](https://www.hirose.com/en/product/series/FH34SRJ/documents?path=%2Fapi%2Fv1%2Fseries%2FFH34SRJ%2Fdocuments%2Fproduct_series_catalog%2Fcontent%3Flang%3DEN#page=16)规定出厂开，勿空合。后侧中部或整体旋压，中央开启不超过 90°。上接点使用时可比对带端图形线和座口边缘。3.45/3.8 是开闭外廓深度。 |
| [SMK EA-51 CFPC530-0101F](https://www.smk.co.jp/en/products/lineup/connectors/fpc-ffc/EA-51/CFPC530-0101F) | 18.7 × 6.75 × 3.2，下接点，信号厚 0.3，地 0.5 | 直角 Non-ZIF，插入即锁，顶部观察窗。需配套排线、插入阻力和独立卡接模型，去除推盖环节。不能用 FH12A 胶片直接替换。 |

[京瓷 6817 演示](https://ele.kyocera.com/en/technical/con_robot/)的 FPC 插入与同页另一段板对板双臂 SCARA 演示应分开引用。[6810](https://ele.kyocera.com/en/technical/495981/)用两侧弹簧在到底时锁定并支持光学检查。[IRISO Auto I-Lock](https://www.irisoele.com/en/technology/knowledge/auto-i-lock/)省去翻盖动作，部分产品带检视窗。若能更改连接器，比较首过率、换型、返修代价和节拍时要把专用带材、PCB 改版和供料成本一起计入。

## 反证与试验约束

自动插接、按盖、同工具分指、锁定检查、触觉纠偏及暂持均有先例。应检验共享手掌中的推盖反力对持带载荷和两角后退的影响，以及何时有足够信息卸力。公平比较包括同初态先松、定时保持、局部反馈、等时等待、观测遮蔽与独立接触式压块。若多指方案仅优于先松，不能据此声称优于治具或定时法。机构防错也是反例，[IRISO PCT 权利要求 1](https://patents.google.com/patent/WO2010140437A1/en)用锁件位置约束压件旋转，直接改变浅插可否闭盖。

专利表按公开文本记录，近似技术和共同申请人不视为独立对照。WIPO PATENTSCOPE 的站点检索未返回可读目标记录，两条 WO 直链在本次工具中不可读，改核 Google Patents 所载 PCT 原文。未对全部同族、国家阶段、审查意见或权利有效性做判断。没有获得数据的地方不作新颖性或实施自由保证。
