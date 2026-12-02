# AIRo-250-LC v2｜Ø250 mm 紧凑三电机爬管机器人（43.6 cm · 纯激光切割）

参考 **AIRo-5.2**（*IEEE Transactions on Industrial Electronics*, 2022, DOI: `10.1109/TIE.2022.3201301`）的 **「2 被动顺应关节（J1 / J3）+ 1 中心主动串联弹性关节 SEA（J2）」** 毛毛虫四连杆构型，专为课程 **长 1 m、内径 Ø250 mm、需竖直上爬与 90° 过弯** 场景重构的 **v2 紧凑三电机版（100% 激光切割 5 mm 椴木 · 零 3D 打印）**。

所有 CAD 文件均由 AutoCAD 2027 原生生成，严格遵循 **广美实验教学中心激光切割规范**（`AutoCAD 2000 / AC1015` 格式、单位 `mm`、最细线宽 `0.00 mm`、四周 **≥ 6 mm 安全出血线**）。

---

## 零、1:1 真实 3D 装配建模与在线交互预览（v2 紧凑 43.6 cm + 三电机）

> - **在线可交互 3D 装配网页（支持 1 m 竖直爬管演示、360° 旋转、Z 向爆炸拆解、背面三电机特写、J2 SEA 扭转）**：[`viewer/index.html`](viewer/index.html) → **[点击直接在线查看 3D 模型](https://eleanor-wsyy.github.io/AIRo-250-Pipe-Robot/viewer/)**
> - **1:1 通用 3D 实体模型（`.glb`，9.3 MB，可直接导入 Rhino / Blender / 手机查看）**：[`cad/3d-model/AIRo250_5mm_Caterpillar_Assembly.glb`](cad/3d-model/AIRo250_5mm_Caterpillar_Assembly.glb)

![v2 紧凑爬管版 3/4 棚拍主视图](docs/images/render_01_hero_3quarter.png)

![1m 竖直爬管实景比例](docs/images/render_02_side_elevation.png)

![J2 主动 SEA 0% 完整闭合特写](docs/images/render_03_j2_sea_closeup.png)

![背面三电机直驱布局](docs/images/render_04_exploded_assembly.png)

---

## 一、主推切割文件：`2 片 450×300×5 mm 椴木层板`（直接上机）

> 所在目录：[`cad/5mm-basswood-450x300-ACAD2000/`](cad/5mm-basswood-450x300-ACAD2000/)  
> 详细上机参数、电控与电机采购清单见：[`docs/广美激光切割与装配说明_5mm版.md`](docs/广美激光切割与装配说明_5mm版.md)

| 图纸 | AutoCAD 2000（`.dxf`） | AutoCAD 2000（`.dwg`） | 包含零件 |
| :--- | :--- | :--- | :--- |
| **第 1 片 450×300×5 mm** | [`01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dxf`](cad/5mm-basswood-450x300-ACAD2000/01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dxf) | [`01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dwg`](cad/5mm-basswood-450x300-ACAD2000/01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dwg) | 6 片紧凑连杆（`L=180`，其中 `B-2` 预留 J1/J2 两处 JGA25 电机 6 孔位）+ 4 片主轮（W1/W2）+ 舵机座 `P09` + SEA 主动 4 槽盘 `P06` + 从动盘 `P08` |
| **第 2 片 450×300×5 mm** | [`02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dxf`](cad/5mm-basswood-450x300-ACAD2000/02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dxf) | [`02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dwg`](cad/5mm-basswood-450x300-ACAD2000/02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dwg) | 2 片连杆（`D-2` 预留 J3 电机 6 孔位）+ 主轮 W3（2 片）+ Ø54 导轮（4 片）+ **4 片 4 mm 法兰电机驱动盘 `FH1–3 + Spare`** + 6 片轴承压环 `MR1–6` + 窄/宽 5 mm 横撑（各 4 片）+ 定角条 ×2 + **5 mm 割缝试片 `P00`** |
| **1:1 总装与净空工程图** | [`03_AIRo250_5mm_Assembly_1to1_ACAD2000.dxf`](cad/5mm-basswood-450x300-ACAD2000/03_AIRo250_5mm_Assembly_1to1_ACAD2000.dxf) | [`03_AIRo250_5mm_Assembly_1to1_ACAD2000.dwg`](cad/5mm-basswood-450x300-ACAD2000/03_AIRo250_5mm_Assembly_1to1_ACAD2000.dwg) | Ø250 mm 管内 43.6 cm 运动学正侧视 + 三电机与 SEA 端视净空校核 |

### 切板预览（橙色虚线为 6 mm 安全出血框）

![Sheet 1 排版预览](docs/images/01_AIRo250_5mm_Sheet1_450x300_ACAD2000_preview.png)

![Sheet 2 排版预览](docs/images/02_AIRo250_5mm_Sheet2_450x300_ACAD2000_preview.png)

---

## 二、J2 主动弹性关节（SEA）硅胶管装配原理（零 3D 打印）

不用 3D 打印也不用激光切橡胶板：买一根 **外径 8 mm × 内径 3 mm 软硅胶管**，剪 **4 小段（每段长 8 mm）**，直接套在 `P08` 从动盘伸出的 4 根 M3 螺丝上，再将 `P06` 主动 4 槽木盘（8 mm 宽槽口）套在外面，实现防脱、零虚位的串联弹性扭转传动。

![J2 SEA 硅胶管装配示意图](docs/images/J2_SEA_硅胶弹性关节装配示意图.png)

---

## 三、v2 紧凑爬管版核心几何与动力参数（Ø250 mm × 1 m 圆管）

| 参数 | v2 紧凑爬管版数值 | 说明 |
| :--- | :---: | :--- |
| 适配管道规格 | **Ø250.0 mm × 长 1000 mm** | 竖直上爬 + 90° 过弯 |
| 四段连杆中心距 | **180.0 mm × 4** | 窄框 A/C 内距 `25 mm`（外宽 `35 mm`）；宽框 B/D 内距 `36 mm`（外宽 `46 mm`） |
| 中段撑壁角 $\alpha$ | **56.44°** | 高撑壁正压力防竖直下滑，远离自锁死点 |
| 管内折叠总长 | **436.0 mm（43.6 cm）** | 相比 v1 缩短近 25 cm，在 1 m 管中留出 **56.4 cm** 爬行行程 |
| 三轮直驱动力 | **3× JGA25-370 减速电机（12V 60–100RPM）** | 经 4 mm 金属法兰联轴器直连 `FH1–3` 驱动盘，合力牵引 > 3.5 kgf（推重比 > 3.5:1） |
| 主轮外径（3 只） | **Ø96 mm 木轮 + 2 mm 防滑硅胶条 → Ø100 mm** | 2 层 5 mm 椴木叠合 = 10 mm 宽，一侧接法兰驱动、一侧接 608ZZ 轴承 |
| 端导轮（2 只） | **Ø54 mm**，底壁净空 **18.0 mm** | 直管不刮壁、90° 弯头顺滑导向 |
| 3D 圆管弧壁净空 | 耳廓 **25.87 mm** / J2 舵机 **19.16 mm** / 电机 **12.50 mm** | 全部实测无碰壁 |

![1:1 总装与净空校核图](docs/images/03_AIRo250_5mm_Assembly_1to1_ACAD2000_preview.png)

---

## 四、上机切割速查（广美实验教学中心）

1. **导入单位**：毫米（`mm`），比例 `100%`。
2. **图层设置**：
   - `SHEET_FRAME`（灰）/ `BLEED_FRAME`（橙）/ `DIM_REF`（绿）→ **关闭不输出**；
   - `ENGRAVE`（黑）→ **浅雕编号**；
   - `CUT_INNER`（蓝）→ **先切透**（内孔、6 孔电机孔、限位弧槽、桁架镂空、5 mm 榫卯槽）；
   - `CUT_OUTER`（红）→ **后切透**（零件外轮廓）。
3. **首刀试切**：先切 Sheet 2 下方的 **`P00_5MM_CUT_FIRST`** 校准试片，确认 5 mm 椴木切透参数与槽宽松紧后再切两张整板。

---

## 参考资料

- AIRo-5.2: *IEEE Transactions on Industrial Electronics* (2022), DOI: `10.1109/TIE.2022.3201301` ([YouTube Demo](https://www.youtube.com/watch?v=UooL97X750M))
