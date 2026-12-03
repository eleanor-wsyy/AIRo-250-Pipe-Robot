<div align="center">

# AIRo-250 Pipe-Climbing Robot

**面向 Ø250 mm 竖直管道与 90° 弯头的双架构开源爬管机器人硬件工程库**  
*Dual-Architecture Open-Source Hardware Suite for Ø250 mm Vertical & 90° Elbow Pipe Inspection*

<p>
  <a href="https://eleanor-wsyy.github.io/AIRo-250-Pipe-Robot/viewer/">
    <img src="https://img.shields.io/badge/3D_Viewer-Live_Interactive-0A84FF?style=for-the-badge&logo=three.js&logoColor=white" alt="Live 3D Viewer"/>
  </a>
  <img src="https://img.shields.io/badge/Pipe_Spec-Ø250_mm_×_1000_mm-111827?style=for-the-badge" alt="Pipe Spec"/>
  <img src="https://img.shields.io/badge/CAD-Rhino_8_3DM_%7C_ACAD_2000_%7C_GLB-10B981?style=for-the-badge" alt="CAD Formats"/>
  <img src="https://img.shields.io/badge/Mesh_Integrity-Watertight_0_Naked_Edges-6366F1?style=for-the-badge" alt="Watertight"/>
  <a href="https://doi.org/10.1109/TIE.2022.3201301">
    <img src="https://img.shields.io/badge/Ref-IEEE_TIE_2022-F59E0B?style=for-the-badge" alt="IEEE TIE 2022"/>
  </a>
</p>

<p>
  <a href="#一双硬件平台总览">双平台总览</a> ·
  <a href="#二pc250-8wheel-rev7_final3d-打印八轮径向版">PC250-8Wheel (3DM)</a> ·
  <a href="#三airo-250-lc-v2激光切割紧凑三电机版">AIRo-250-LC v2 (激光切割)</a> ·
  <a href="#四在线-3d-交互装配预览">3D 在线预览</a> ·
  <a href="#五仓库目录结构">目录结构</a> ·
  <a href="#六参考资料">参考资料</a>
</p>

</div>

---

## 最新木板改造方案 R4

**3个TT电机＋1个MG996R关节舵机＋67 mm木切拼装轮，现有零件紧凑排为两张450×300×5 mm板。默认木轮，成品橡胶轮不是必购件。**

- [最新尺寸方案与采购清单](docs/AIRo250_TT_MG996R_67mm_R4_最新方案.md)
- [Word版详细方案](docs/AIRo250_TT_MG996R_67mm木轮方案_R4.docx)
- [紧凑两板CAD包下载](cad/tt-mg996r-67mm-5mm-r4/AIRo250_TT_MG996R_5mm_CAD_R4_紧凑两板.zip)
- [展开的DXF图纸、逐件图与预览](cad/tt-mg996r-67mm-5mm-r4/)

**状态：审图试装版，不能直接整批下料。** TT轮毂接口、转接耳板、关节承重支撑、舵机支撑桥和横撑还需定稿。两张板不含这些未完成补件；原3D预览与下文JGA25旧版数据没有同步更新为R4，不能用于证明本版干涉、过弯或爬升性能。

## 一、双硬件平台总览

本仓库面向 **内径 Ø250 mm、管长 1 m、含竖直爬升与 90° 过弯** 的设计目标，保留以下两套原硬件基线；最新TT木轮改造R4的状态与限制见上文。

```mermaid
flowchart LR
    Target["Ø250 mm × 1000 mm 爬管任务"] --> TrackA["方案 A：PC250-8Wheel rev7_final"]
    Target --> TrackB["方案 B：AIRo-250-LC v2"]

    TrackA --> A1["工艺：FDM 3D 打印（Rhino 8 .3dm）"]
    TrackA --> A2["结构：圆盘一体化四臂 + 4× TT 电机嵌入凹槽"]
    TrackA --> A3["装配：MG996R 舵机同轴 Ø3.2 mm M3 贯穿锁紧"]

    TrackB --> B1["工艺：100% 激光切割（2 片 450×300×5 mm 椴木）"]
    TrackB --> B2["结构：43.6 cm 四连杆毛毛虫 + 硅胶管主动 SEA 关节"]
    TrackB --> B3["动力：3× JGA25-370 减速电机直驱（推重比 > 3.5:1）"]
```

| 维度 | 方案 A：`PC250-8Wheel rev7_final` | 方案 B：`AIRo-250-LC v2` |
| :--- | :--- | :--- |
| **定位与工艺** | **3D 打印八轮径向撑壁版**（Rhino 8 `.3dm`） | **纯激光切割紧凑毛毛虫版**（AutoCAD 2000 `.dxf`/`.dwg`） |
| **核心文件** | [`PC250_8wheel_rev7_final.3dm`](PC250_8wheel_rev7_final.3dm) | [`cad/5mm-basswood-450x300-ACAD2000/`](cad/5mm-basswood-450x300-ACAD2000/) |
| **动力配置** | 4× 黄色 TT 减速电机（`65×20×20 mm`）+ 1× MG996R 舵机 | 3× JGA25-370 减速电机（12V 60–100 RPM）+ 1× 中心 SEA 舵机 |
| **结构亮点** | 圆盘与对角臂 Brep 闭合融合、前后四臂同规格局部减薄嵌入式凹槽、舵机同轴 M3 通孔 | 2 被动顺应关节 + 1 硅胶管主动 SEA 关节、零 3D 打印、43.6 cm 折叠总长 |
| **可制造性校验** | `Disc_170` 与 `Moving_Bar` 均 `IsClosed=True, NakedEdges=0` | 符合广美激光切割规范（`AC1015`、`0.00 mm` 线宽、`≥6 mm` 出血） |
| **详细文档** | [`docs/PC250_8wheel_rev7_final_修改说明.md`](docs/PC250_8wheel_rev7_final_修改说明.md) | [`docs/广美激光切割与装配说明_5mm版.md`](docs/广美激光切割与装配说明_5mm版.md) |

---

## 二、`PC250-8Wheel rev7_final`｜3D 打印八轮径向版

> **交付模型**：[`PC250_8wheel_rev7_final.3dm`](PC250_8wheel_rev7_final.3dm)（同时保留原始备份 [`PC250_8wheel_rev7.3dm`](PC250_8wheel_rev7.3dm)）  
> **完整工程验收报告**：[`docs/PC250_8wheel_rev7_final_修改说明.md`](docs/PC250_8wheel_rev7_final_修改说明.md)

### 核心结构升级

1. **圆盘与对角连接件一体化融合（`Disc_170` + `Fixed_Arm_UL` / `LR`）**  
   通过 Rhino 8 精确 Brep 布尔并集将圆盘与左上（`143.17°`）、右下（`-36.83°`）两臂直接融合为单一闭合实体（`IsClosed=True, Disjoint=1, NakedEdges=0`），彻底消除原绑线/螺丝拼接接缝与松动风险。
2. **前后四臂同规格「局部减薄 + 局部开槽」TT 电机嵌入仓**  
   - **严格禁止整体压薄**：`Disc_170` 连接根部（`r = 45.0 ~ 61.2 mm`）与 `Moving_Bar` 中心枢纽及杆身（`|r| ≤ 61.2 mm`）100% 保留原有 **`8.0 mm`** 厚度与原安装位置。
   - **精密嵌入式凹槽**：四处对角末端均开设内腔 **`65.6 × 20.6 × 12.0 mm`** 凹槽（适配 `65 × 20 × 20 mm` 黄色 TT 减速电机，预留 `+0.6 mm` FDM 打印装配间隙）；仅在凹槽底板局部减薄（前臂 `3.5 mm` / 后臂 `3.0 mm`），四周配 `3.0 mm` 侧壁、4 处内侧卡合限位凸台、前后限位挡墙与底板 `Ø12 mm` 后轴过孔。
   - **全空间干涉校核**：前臂电机距前轮净距 `8.5 mm`，后臂电机距后轮净距 `1.0 mm`，圆盘外缘净距 `1.2 mm`，前后两层连杆间距 `3.0 mm`，全装配无干涉。
3. **舵机固定支架与轮辐同轴 M3 贯穿锁紧（`Servo_Mount` + `Disc_170`）**  
   - 将 `Servo_Mount` 左右法兰原有的 4 处旧孔（`(X = ±27.0, Z = ±10.0)`）100% 实心填平齐平。
   - 在 `Servo_Mount` 左右法兰与 `Disc_170` 左右水平轮辐的精确同轴坐标 **`(X = ±27.0 mm, Z = 0.0 mm)`** 开设贯穿式 **`Ø3.2 mm`** 无螺纹 M3 通孔，背面预留 `4.5 mm` 空间供 M3 六角螺母直接锁紧。

### 工程渲染画廊

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/pc250_rev7_final/final_view1_overall.png" alt="PC250 最终整机视图"/><br/>
      <sub><b>图 1｜整机装配透视</b>（前后四臂电机凹槽 + 舵机支架总览）</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/pc250_rev7_final/view2_fusion_closeup.png" alt="圆盘与连接件一体化融合"/><br/>
      <sub><b>图 2｜圆盘与连接件一体化融合</b>（零接缝闭合实体，保留 8 mm 根部厚度）</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/pc250_rev7_final/final_view3_moving_bar_pocket_closeup.png" alt="局部开槽与卡合限位"/><br/>
      <sub><b>图 3｜65.6×20.6 mm 局部嵌入式凹槽特写</b>（局部减薄 + 4 处卡扣 + 后轴过孔）</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/pc250_rev7_final/final_view4_moving_bar_motor_closeup.png" alt="黄色 TT 减速电机嵌入装配"/><br/>
      <sub><b>图 4｜65×20×20 mm TT 减速电机嵌入装配效果</b>（卡合限位、轴孔同心）</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/pc250_rev7_final/view4b_symmetry_overview.png" alt="前侧圆盘双对角装配"/><br/>
      <sub><b>图 5｜前侧圆盘双对角对称装配总览</b>（UL / LR 严格 180° 对称）</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/pc250_rev7_final/view5_servo_mount_closeup.png" alt="舵机固定结构同轴 M3 通孔"/><br/>
      <sub><b>图 6｜舵机固定结构爆炸校验</b>（左右 4 孔实心填平 + ±27 mm 同轴 Ø3.2 mm M3 通孔）</sub>
    </td>
  </tr>
</table>

---

## 三、`AIRo-250-LC v2`｜激光切割紧凑三电机版

本节为原100 mm轮、180 mm孔距版本。最新TT电机、67 mm木轮、200 mm孔距方案请见[R4说明](docs/AIRo250_TT_MG996R_67mm_R4_最新方案.md)。

参考 **AIRo-5.2**（*IEEE Transactions on Industrial Electronics*, 2022）的 **「2 被动顺应关节（J1 / J3）+ 1 中心主动串联弹性关节 SEA（J2）」** 毛毛虫四连杆构型，重构为 **43.6 cm 紧凑三电机版（100% 激光切割 5 mm 椴木 · 零 3D 打印）**。

### 在线 3D 交互装配预览

- **在线可交互网页**（360° 旋转、1 m 竖直爬管演示、Z 向爆炸拆解、背面三电机特写、J2 SEA 扭转）：**[打开 Live 3D Viewer](https://eleanor-wsyy.github.io/AIRo-250-Pipe-Robot/viewer/)**（源码：[`viewer/index.html`](viewer/index.html)）
- **1:1 通用 3D 实体模型（`.glb`, 9.3 MB）**：[`cad/3d-model/AIRo250_5mm_Caterpillar_Assembly.glb`](cad/3d-model/AIRo250_5mm_Caterpillar_Assembly.glb)

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/render_01_hero_3quarter.png" alt="v2 紧凑爬管版主视图"/><br/>
      <sub><b>3/4 棚拍主视图</b>（43.6 cm 紧凑四连杆构型）</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/render_02_side_elevation.png" alt="1m 竖直爬管实景比例"/><br/>
      <sub><b>1 m 竖直爬管实景比例</b>（留出 56.4 cm 爬行行程）</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/render_03_j2_sea_closeup.png" alt="J2 主动 SEA 特写"/><br/>
      <sub><b>J2 主动 SEA 串联弹性关节特写</b>（零 3D 打印硅胶管扭转传动）</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/render_04_exploded_assembly.png" alt="背面三电机直驱布局"/><br/>
      <sub><b>背面三电机直驱布局</b>（3× JGA25-370 经金属法兰直驱）</sub>
    </td>
  </tr>
</table>

### 主推切割图纸：`2 片 450×300×5 mm 椴木层板`（直接上机）

> 所在目录：[`cad/5mm-basswood-450x300-ACAD2000/`](cad/5mm-basswood-450x300-ACAD2000/) · 详细电控与采购清单见 [`docs/广美激光切割与装配说明_5mm版.md`](docs/广美激光切割与装配说明_5mm版.md)

| 图纸 | AutoCAD 2000（`.dxf`） | AutoCAD 2000（`.dwg`） | 包含零件 |
| :--- | :--- | :--- | :--- |
| **Sheet 1（450×300×5 mm）** | [`Sheet1.dxf`](cad/5mm-basswood-450x300-ACAD2000/01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dxf) | [`Sheet1.dwg`](cad/5mm-basswood-450x300-ACAD2000/01_AIRo250_5mm_Sheet1_450x300_ACAD2000.dwg) | 6 片紧凑连杆（`L=180`，`B-2` 预留 J1/J2 JGA25 6 孔位）+ 4 片主轮（W1/W2）+ 舵机座 `P09` + SEA 主动盘 `P06` + 从动盘 `P08` |
| **Sheet 2（450×300×5 mm）** | [`Sheet2.dxf`](cad/5mm-basswood-450x300-ACAD2000/02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dxf) | [`Sheet2.dwg`](cad/5mm-basswood-450x300-ACAD2000/02_AIRo250_5mm_Sheet2_450x300_ACAD2000.dwg) | 2 片连杆（`D-2` 预留 J3 6 孔位）+ 主轮 W3 + Ø54 导轮（×4）+ 4 mm 法兰驱动盘 `FH1–3` + 轴承压环 `MR1–6` + 榫卯横撑 + 试片 `P00` |
| **1:1 总装与净空工程图** | [`Assembly.dxf`](cad/5mm-basswood-450x300-ACAD2000/03_AIRo250_5mm_Assembly_1to1_ACAD2000.dxf) | [`Assembly.dwg`](cad/5mm-basswood-450x300-ACAD2000/03_AIRo250_5mm_Assembly_1to1_ACAD2000.dwg) | Ø250 mm 管内 43.6 cm 运动学正侧视 + 三电机与 SEA 端视净空校核 |

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/01_AIRo250_5mm_Sheet1_450x300_ACAD2000_preview.png" alt="Sheet 1 排版预览"/><br/>
      <sub><b>Sheet 1 排版预览</b>（橙色虚线为 6 mm 安全出血框）</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/02_AIRo250_5mm_Sheet2_450x300_ACAD2000_preview.png" alt="Sheet 2 排版预览"/><br/>
      <sub><b>Sheet 2 排版预览</b>（含首刀试切校准片 <code>P00</code>）</sub>
    </td>
  </tr>
</table>

<details>
<summary><b>展开查看：v2 核心几何参数、J2 硅胶管 SEA 原理与广美上机速查</b></summary>

<br/>

#### 1. 核心几何与动力参数（Ø250 mm × 1 m 圆管）

| 参数 | v2 紧凑爬管版数值 | 说明 |
| :--- | :---: | :--- |
| **适配管道规格** | **Ø250.0 mm × 长 1000 mm** | 竖直上爬 + 90° 过弯 |
| **四段连杆中心距** | **180.0 mm × 4** | 窄框 A/C 内距 `25 mm`（外宽 `35 mm`）；宽框 B/D 内距 `36 mm`（外宽 `46 mm`） |
| **中段撑壁角 α** | **56.44°** | 高撑壁正压力防竖直下滑，远离自锁死点 |
| **管内折叠总长** | **436.0 mm（43.6 cm）** | 相比 v1 缩短近 25 cm，1 m 管内留出 **56.4 cm** 有效爬行行程 |
| **三轮直驱动力** | **3× JGA25-370（12V 60–100 RPM）** | 经 4 mm 金属法兰联轴器直连 `FH1–3` 驱动盘，合力牵引 > 3.5 kgf（推重比 > 3.5:1） |
| **主轮 / 端导轮** | **Ø100 mm（含 2 mm 硅胶条）/ Ø54 mm** | 主轮双层 5 mm 叠合；端导轮底壁净空 **18.0 mm** |
| **3D 弧壁净空** | **耳廓 25.87 / 舵机 19.16 / 电机 12.50 mm** | 全部实测零碰壁 |

#### 2. J2 主动 SEA 硅胶管装配原理（零 3D 打印）

截取 **4 段长 8 mm 的外径 8 mm × 内径 3 mm 软硅胶管**，直接套在 `P08` 从动盘伸出的 4 根 M3 螺丝上，再套入 `P06` 主动 4 槽木盘（8 mm 宽槽口），实现防脱、零虚位的串联弹性扭转传动。

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/images/J2_SEA_硅胶弹性关节装配示意图.png" alt="J2 SEA 硅胶管装配示意图"/><br/>
      <sub><b>J2 SEA 硅胶管装配示意图</b></sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/images/03_AIRo250_5mm_Assembly_1to1_ACAD2000_preview.png" alt="1:1 总装与净空校核图"/><br/>
      <sub><b>1:1 总装与净空校核工程图</b></sub>
    </td>
  </tr>
</table>

#### 3. 上机切割速查（广美实验教学中心）

1. **导入单位**：毫米（`mm`），比例 `100%`。
2. **图层顺序**：
   - `SHEET_FRAME`（灰）/ `BLEED_FRAME`（橙）/ `DIM_REF`（绿）→ **关闭不输出**；
   - `ENGRAVE`（黑）→ **浅雕编号**；
   - `CUT_INNER`（蓝）→ **先切透**（内孔、6 孔电机孔、限位弧槽、桁架镂空、5 mm 榫卯槽）；
   - `CUT_OUTER`（红）→ **后切透**（零件外轮廓）。
3. **首刀试切**：先切 Sheet 2 下方 `P00_5MM_CUT_FIRST` 校准试片，确认 5 mm 椴木切透与榫卯松紧后再切两张整板。

</details>

---

## 四、在线 3D 交互装配预览

直接访问 GitHub Pages 即可在浏览器中交互审阅 1:1 3D 装配体（支持桌面端与移动端）：

- **Live URL**：https://eleanor-wsyy.github.io/AIRo-250-Pipe-Robot/viewer/
- **本地离线打开**：直接用浏览器打开 [`viewer/index.html`](viewer/index.html)

---

## 五、仓库目录结构

```text
AIRo-250-Pipe-Robot/
├── PC250_8wheel_rev7_final.3dm               # [方案 A · 最新] 一体化圆盘 + 4× TT 电机凹槽 + 同轴 M3 舵机座
├── PC250_8wheel_rev7.3dm                     # [方案 A · 原始备份] 八轮径向爬管机器人初版模型
├── cad/
│   ├── tt-mg996r-67mm-5mm-r4/              # 最新TT木轮改造，审图试装版，两板排版
│   ├── 5mm-basswood-450x300-ACAD2000/        # [方案 B · 原JGA25基线] 2 片 450×300×5 mm 椴木 DXF/DWG + 1:1 总装图
│   ├── 3mm-sheet-600x400-reference/          # [方案 B · 参考] 3 mm 板材 600×400 排版参考
│   └── 3d-model/
│       └── AIRo250_5mm_Caterpillar_Assembly.glb  # 1:1 通用 3D 装配实体模型
├── docs/
│   ├── PC250_8wheel_rev7_final_修改说明.md    # 方案 A 详细几何修改与闭合度验收报告
│   ├── 广美激光切割与装配说明_5mm版.md         # 方案 B 激光切割工艺、BOM 与电控装配指南
│   ├── kinematics_report_5mm.json            # 运动学与净空计算数据
│   └── images/                               # 全部工程渲染图、切板预览与装配示意图
├── scripts/                                  # 参数化 CAD 与 SEA 示意图生成脚本
└── viewer/                                   # Three.js 在线 3D 交互预览网页
```

---

## 六、参考资料

- **AIRo-5.2**：*IEEE Transactions on Industrial Electronics* (2022), DOI: [`10.1109/TIE.2022.3201301`](https://doi.org/10.1109/TIE.2022.3201301) · [YouTube 演示视频](https://www.youtube.com/watch?v=UooL97X750M)
