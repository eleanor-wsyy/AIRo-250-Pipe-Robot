# AIRo-250-LC｜Ø250 mm 管道检测机器人（纯激光切割验证版）

参考 **AIRo-5.2**（*IEEE Transactions on Industrial Electronics*, 2022, DOI: `10.1109/TIE.2022.3201301`）的 **「2 被动顺应关节（J1 / J3）+ 1 中心主动串联弹性关节 SEA（J2）」** 毛毛虫四连杆构型，面向课程实际 **Ø250 mm 圆管** 重构的 **100% 激光切割验证样机（零 3D 打印）**。

所有 CAD 文件均由 AutoCAD 2027 原生生成，主推的 5 mm 椴木版已严格按照 **广美实验教学中心激光切割规范**（`AutoCAD 2000` 格式、单位 `mm`、最细线宽 `0.00 mm`、四周 **≥ 6 mm 安全出血线**）完成排版与字节校验。

---

## 零、1:1 真实 3D 装配建模与在线交互预览

> - **在线可交互 3D 装配网页（支持 360° 旋转、Z 向爆炸拆解、管径自适应折展、J2 SEA 扭转演示）**：[`viewer/index.html`](viewer/index.html)（GitHub Pages 在线访问：[点击打开 3D 模型](https://eleanor-wsyy.github.io/AIRo-250-Pipe-Robot/viewer/)）
> - **1:1 通用 3D 实体模型（`.glb`，可直接导入 Rhino / Blender / 手机 3D 查看器）**：[`cad/3d-model/AIRo250_5mm_Caterpillar_Assembly.glb`](cad/3d-model/AIRo250_5mm_Caterpillar_Assembly.glb)

![3/4 棚拍主视图](docs/images/render_01_hero_3quarter.png)

![正侧视图：Ø250 mm 管内 M 形贴壁](docs/images/render_02_side_elevation.png)

![J2 主动 SEA 局部微爆特写](docs/images/render_03_j2_sea_closeup.png)

![Z 向全机爆炸拆解图](docs/images/render_04_exploded_assembly.png)

---

## 一、主推切割文件：`2 片 450×300×5 mm 椴木层板`（直接上机）

> 所在目录：[`cad/5mm-basswood-450x300-ACAD2000/`](cad/5mm-basswood-450x300-ACAD2000/)  
> 详细切割参数、装配顺序与五金清单见：[`docs/广美激光切割与装配说明_5mm版.md`](docs/广美激光切割与装配说明_5mm版.md)

| 图纸 | AutoCAD 2000（`.dxf`） | AutoCAD 2000（`.dwg`） | 包含零件 |
| :--- | :--- | :--- | :--- |
| **第 1 片 450×300×5 mm** | [`01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dxf`](cad/5mm-basswood-450x300-ACAD2000/01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dxf) | [`01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dwg`](cad/5mm-basswood-450x300-ACAD2000/01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dwg) | 6 片连杆（A/B/C 各 2 片）+ 主轮 W1（2 片）+ 舵机座 `P09` + AS5600 座 `P10` + SEA 主动 4 槽盘 `P06` + 从动盘 `P08` + 轴承压环 `MR1–2` |
| **第 2 片 450×300×5 mm** | [`02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dxf`](cad/5mm-basswood-450x300-ACAD2000/02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dxf) | [`02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dwg`](cad/5mm-basswood-450x300-ACAD2000/02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dwg) | 2 片连杆（D ×2）+ 主轮 W2/W3（4 片）+ 导轮 G1/G2（4 片）+ 窄/宽 5 mm 榫卯横撑（各 4 片）+ 轴承压环 `MR3–6` + 定角条 `P11` ×2 + **5 mm 割缝试片 `P00`** |
| **1:1 总装与净空工程图** | [`03_AIRo250_5mm_Assembly_1to1_ACAD2000.dxf`](cad/5mm-basswood-450x300-ACAD2000/03_AIRo250_5mm_Assembly_1to1_ACAD2000.dxf) | [`03_AIRo250_5mm_Assembly_1to1_ACAD2000.dwg`](cad/5mm-basswood-450x300-ACAD2000/03_AIRo250_5mm_Assembly_1to1_ACAD2000.dwg) | Ø250 mm 管道正侧视运动学 + 5 mm Z 向叠层净空校核图 |

### 切板预览（橙色虚线为 6 mm 安全出血框）

![Sheet 1 排版预览](docs/images/01_AIRo250_5mm_Sheet1_450x300_ACAD2000_preview.png)

![Sheet 2 排版预览](docs/images/02_AIRo250_5mm_Sheet2_450x300_ACAD2000_preview.png)

---

## 二、J2 主动弹性关节（SEA）硅胶管装配原理（零 3D 打印）

不用 3D 打印也不用激光切橡胶板：买一根 **外径 8 mm × 内径 3 mm 软硅胶管**，剪 **4 小段（每段长 8 mm）**，直接套在 `P08` 从动盘伸出的 4 根 M3 螺丝上，再将 `P06` 主动 4 槽木盘（8 mm 宽槽口）套在外面，实现防脱、零虚位的串联弹性扭转传动。

![J2 SEA 硅胶管装配示意图](docs/images/J2_SEA_硅胶弹性关节装配示意图.png)

---

## 三、Ø250 mm 圆管 1:1 运动学与净空校核

| 参数 | 数值 | 说明 |
| :--- | :---: | :--- |
| 适配管道内径 | **Ø250.0 mm** | 对应课程实际圆管 |
| 四段连杆中心距 | **220.0 mm × 4** | 窄框 A/C 内距 `25 mm`（外宽 `35 mm`）；宽框 B/D 内距 `36 mm`（外宽 `46 mm`） |
| 中段撑壁角 $\alpha$ | **42.99°** | 避开自锁死点，兼顾正压力与牵引 |
| 管内折叠总长 | **683.9 mm** | 含首尾 Ø60 mm 导轮 |
| 主轮外径（3 只） | **Ø98 mm**（缠 1 mm 防滑带后 Ø100 mm） | 2 层 5 mm 椴木叠合 = 10 mm 宽，内置 608ZZ 轴承 + 两侧 `MR` 压环锁紧 |
| 端导轮底壁净空 | **10.0 mm** | 直管不刮壁、入弯导向 |
| 3D 圆管弧壁净空 | 耳廓 **25.87 mm** / J2 舵机舱 **19.16 mm** | 全程不碰圆管侧壁 |

![1:1 总装与净空校核图](docs/images/03_AIRo250_5mm_Assembly_1to1_ACAD2000_preview.png)

---

## 四、上机切割速查（广美实验教学中心）

1. **导入单位**：毫米（`mm`），比例 `100%`。
2. **图层设置**：
   - `SHEET_FRAME`（灰）/ `BLEED_FRAME`（橙）/ `DIM_REF`（绿）→ **关闭不输出**；
   - `ENGRAVE`（黑）→ **浅雕编号**；
   - `CUT_INNER`（蓝）→ **先切透**（内孔、弧形限位槽、桁架镂空、5 mm 榫卯槽）；
   - `CUT_OUTER`（红）→ **后切透**（零件外轮廓）。
3. **首刀试切**：先单独切 Sheet 2 右下角的 **`P00_5MM_CUT_FIRST`** 校准试片，确认 5 mm 椴木能一刀切透且插槽/轴承孔松紧合适，再切整板。

---

## 五、目录结构与备用版本

- [`cad/5mm-basswood-450x300-ACAD2000/`](cad/5mm-basswood-450x300-ACAD2000/)：**主推 5 mm 椴木版**（2 片 `450×300 mm`，AutoCAD 2000 格式 + 6 mm 出血线）。
- [`cad/3mm-sheet-600x400-reference/`](cad/3mm-sheet-600x400-reference/)：备用 **3 mm 亚克力/椴木版**（2 片 `600×400 mm`），配套说明见 [`docs/激光切割与装配说明_3mm版.md`](docs/激光切割与装配说明_3mm版.md)。
- [`scripts/`](scripts/)：全参数化 Python + AutoCAD 2027 命令行生成脚本（若实测板厚或激光割缝有偏差，改顶部参数即可一键重出全套 CAD）。

---

## 参考资料

- AIRo-5.2: *IEEE Transactions on Industrial Electronics* (2022), DOI: `10.1109/TIE.2022.3201301` ([YouTube Demo](https://www.youtube.com/watch?v=UooL97X750M))
