# -*- coding: utf-8 -*-
"""Generate a super clear, Chinese-annotated 2-panel SEA Silicone-Tube Assembly Diagram for teammates."""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, FancyBboxPatch, Rectangle, FancyArrowPatch, Wedge

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 7.2), dpi=200, gridspec_kw={"width_ratios": [1.0, 1.25]})
fig.patch.set_facecolor("#FFFFFF")

# ==============================================================================
# LEFT PANEL: FRONT VIEW — HOW THE 4 SILICONE TUBES ENGAGE BETWEEN P06 & P08
# ==============================================================================
ax1.set_facecolor("#F8FAFC")
ax1.set_aspect("equal")
ax1.set_xlim(-34, 34)
ax1.set_ylim(-35, 34)
ax1.axis("off")
ax1.set_title("① 正视图：4 根硅胶套管怎么卡在木盘里？", fontsize=13.5, fontweight="bold", color="#0F172A", pad=12)

# Background: P08 solid driven wood disk (Ø44 mm)
ax1.add_patch(Circle((0, 0), 22.0, facecolor="#E2C799", edgecolor="#92400E", lw=1.6, ls="--", alpha=0.55, zorder=1))

# Foreground: P06 4-slot driving wood wheel (59° lobes at 45/135/225/315°, exact 8mm slots at 0/90/180/270°)
R_out, R_in = 22.0, 10.8
pts = []
for k in range(4):
    base = k * 90.0 + 45.0
    a_s, a_e = base - 29.5, base + 29.5
    a_next_s = (k + 1) * 90.0 + 45.0 - 29.5
    for i in range(10):
        a = math.radians(a_s + (a_e - a_s) * i / 9.0)
        pts.append((R_out * math.cos(a), R_out * math.sin(a)))
    for i in range(8):
        a = math.radians(a_e + (a_next_s - a_e) * i / 7.0)
        pts.append((R_in * math.cos(a), R_in * math.sin(a)))
ax1.add_patch(Polygon(pts, closed=True, facecolor="#F5DEB3", edgecolor="#B45309", lw=2.0, zorder=3))

# Center 25T Metal Servo Horn (Ø20 mm) & M8 shaft hole
ax1.add_patch(Circle((0, 0), 10.0, facecolor="#CBD5E1", edgecolor="#475569", lw=1.4, zorder=4))
ax1.add_patch(Circle((0, 0), 4.1, facecolor="#FFFFFF", edgecolor="#1E293B", lw=1.5, zorder=5))
for deg in (45, 135, 225, 315):
    a = math.radians(deg)
    ax1.add_patch(Circle((7.0 * math.cos(a), 7.0 * math.sin(a)), 1.6, facecolor="#334155", edgecolor="#0F172A", lw=0.8, zorder=6))

# 4x Captive Silicone Tubes (OD 8 mm, ID 3 mm) sleeved onto P08's 4 M3 steel pins at R=15 mm (0/90/180/270°)
for deg in (0, 90, 180, 270):
    a = math.radians(deg)
    px, py = 15.0 * math.cos(a), 15.0 * math.sin(a)
    # Orange silicone tube (OD 8mm -> r=4.0)
    ax1.add_patch(Circle((px, py), 4.0, facecolor="#FB923C", edgecolor="#C2410C", lw=1.8, zorder=7))
    # Inner M3 steel screw (Ø3mm -> r=1.5)
    ax1.add_patch(Circle((px, py), 1.5, facecolor="#475569", edgecolor="#0F172A", lw=1.2, zorder=8))

# Rotation & squeeze arrows
arr1 = FancyArrowPatch((19, 17), (12, 24), connectionstyle="arc3,rad=0.25",
                       arrowstyle="-|>,head_length=6,head_width=4", color="#1D4ED8", lw=2.2, zorder=9)
ax1.add_patch(arr1)
ax1.text(17.5, 24.5, "舵机带动 P06 旋转", fontsize=10, fontweight="bold", color="#1D4ED8", ha="center")

# Callout annotations on Left Panel
ax1.annotate("剪 4 小段硅胶管\n(外径8 × 内径3mm，长8mm)\n直接套在 M3 螺丝上！",
             xy=(15.0, 3.8), xytext=(15.5, -27.5),
             fontsize=9.5, fontweight="bold", color="#C2410C", ha="center",
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFF7ED", edgecolor="#FB923C", lw=1.4),
             arrowprops=dict(arrowstyle="->", color="#C2410C", lw=1.6, connectionstyle="arc3,rad=0.15"), zorder=10)

ax1.annotate("P06 主动 4 槽木盘\n(5mm 椴木，槽宽 8mm\n刚好紧咬硅胶管)",
             xy=(-14.5, 13.5), xytext=(-22.5, 25.0),
             fontsize=9.2, color="#92400E", ha="center",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF3C7", edgecolor="#D97706", lw=1.2),
             arrowprops=dict(arrowstyle="->", color="#B45309", lw=1.4), zorder=10)

ax1.annotate("背面的 P08 从动木盘\n(4 根 M3 螺丝穿过这里\n向外伸出 8mm 挂硅胶管)",
             xy=(-16.5, -13.5), xytext=(-20.0, -28.0),
             fontsize=9.0, color="#334155", ha="center",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F1F5F9", edgecolor="#64748B", lw=1.2),
             arrowprops=dict(arrowstyle="->", color="#475569", lw=1.4), zorder=10)

ax1.text(0, -34.2, "工作原理：舵机转 P06 → 木槽挤压 4 个硅胶套 → 弹性缓冲推动 M3 螺丝 → 带动 P08 与连杆 C",
         fontsize=8.8, color="#0F172A", ha="center", fontweight="bold")


# ==============================================================================
# RIGHT PANEL: SIDE EXPLODED Z-STACK SECTION — EXACT LAYER ORDER AT J2
# ==============================================================================
ax2.set_facecolor("#F8FAFC")
ax2.set_xlim(-5, 118)
ax2.set_ylim(-36, 36)
ax2.axis("off")
ax2.set_title("② 侧视剖面叠层图：J2 关节从内到外怎么装？（单位 mm）", fontsize=13.5, fontweight="bold", color="#0F172A", pad=12)

# Center J2 main axle centerline
ax2.plot([-2, 114], [0, 0], color="#9333EA", ls="--", lw=1.2, zorder=1)
ax2.text(113, 1.5, "J2 中心轴", fontsize=8.5, color="#7E22CE", ha="right")

# Helper to draw vertical layer slab
def draw_slab(x, w, h, fc, ec, label_top=None, label_bot=None, z=3):
    ax2.add_patch(FancyBboxPatch((x, -h/2), w, h, boxstyle="round,pad=0.3", facecolor=fc, edgecolor=ec, lw=1.6, zorder=z))
    if label_top:
        ax2.text(x + w/2, h/2 + 2.5, label_top, fontsize=8.8, fontweight="bold", color=ec, ha="center", va="bottom")
    if label_bot:
        ax2.text(x + w/2, -h/2 - 2.5, label_bot, fontsize=8.2, color="#334155", ha="center", va="top")

# 1. Link C (Narrow +Z plate, 5mm) at x=6..11
draw_slab(6, 5, 44, "#DBEAFE", "#1D4ED8", label_top="连杆 C\n(被驱动)", label_bot="5mm木板")

# 2. Link B (Wide +Z plate, 5mm) at x=16..21, with ±32° arc slot cutout shown at y=±15
draw_slab(16, 5, 44, "#E0E7FF", "#4338CA", label_top="连杆 B\n(固定基准)", label_bot="开±32°弧槽")
for sy in (15, -15):
    ax2.add_patch(Rectangle((15.8, sy - 2.0), 5.4, 4.0, facecolor="#FFFFFF", edgecolor="#4338CA", lw=1.0, ls=":", zorder=4))

# 3. P08 Driven Disk (5mm) at x=27..32
draw_slab(27, 5, 44, "#E2C799", "#92400E", label_top="P08\n从动盘", label_bot="5mm木板")

# 4. P06 Driving 4-Slot Wheel (5mm) at x=38..43
draw_slab(38, 5, 44, "#F5DEB3", "#B45309", label_top="P06\n主动4槽盘", label_bot="套在硅胶外")
for sy in (15, -15):
    ax2.add_patch(Rectangle((37.8, sy - 4.2), 5.4, 8.4, facecolor="#FFF7ED", edgecolor="#B45309", lw=1.2, ls="--", zorder=4))

# 5. M3x25 Drive Screws (at y=+15 and y=-15)
for sy in (15, -15):
    ax2.add_patch(Rectangle((4, sy - 1.3), 41, 2.6, facecolor="#64748B", edgecolor="#0F172A", lw=1.1, zorder=6))
    ax2.add_patch(Rectangle((2, sy - 2.6), 2.2, 5.2, facecolor="#334155", edgecolor="#0F172A", lw=1.0, zorder=6))
    ax2.add_patch(Rectangle((32, sy - 2.4), 2.5, 4.8, facecolor="#94A3B8", edgecolor="#0F172A", lw=0.9, zorder=7))
    ax2.add_patch(FancyBboxPatch((36.0, sy - 3.9), 8.2, 7.8, boxstyle="round,pad=0.2",
                                 facecolor="#FB923C", edgecolor="#C2410C", lw=1.8, alpha=0.92, zorder=8))

# 6. 25T Aluminum Servo Horn (x=47..51, h=20) bolted to P06
draw_slab(47, 4, 20, "#CBD5E1", "#475569", label_top=None, label_bot=None, z=5)
for sy in (7, -7):
    ax2.add_patch(Rectangle((41.5, sy - 0.9), 10.0, 1.8, facecolor="#475569", edgecolor="#0F172A", lw=0.8, zorder=7))
ax2.annotate("25T 金属舵盘\n(4颗M3锁在P06)",
             xy=(49.0, 10.2), xytext=(53.0, 29.0),
             fontsize=8.3, fontweight="bold", color="#334155", ha="center",
             arrowprops=dict(arrowstyle="->", color="#475569", lw=1.2), zorder=10)

# 7. P09 Servo Mount Plate (5mm wood) at x=60..65
draw_slab(60, 5, 46, "#DCFCE7", "#15803D", label_top="P09\n舵机座", label_bot=None)
for sy in (21, -21):
    ax2.add_patch(Rectangle((21, sy - 1.1), 39, 2.2, facecolor="#EAB308", edgecolor="#A16207", lw=1.0, zorder=2))
ax2.annotate("4根 M3×18 铜柱\n连接连杆B与P09",
             xy=(48.0, 21.8), xytext=(86.0, 28.0),
             fontsize=8.3, color="#A16207", ha="center", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEFCE8", edgecolor="#EAB308", lw=1.0),
             arrowprops=dict(arrowstyle="->", color="#A16207", lw=1.2), zorder=10)

# 8. Standard 20-35kg Servo Body (mounted on P09, shaft coupling to 25T horn)
ax2.add_patch(FancyBboxPatch((65, -13), 38, 26, boxstyle="round,pad=0.6", facecolor="#1E293B", edgecolor="#0F172A", lw=1.8, zorder=4))
ax2.add_patch(Rectangle((51, -2.8), 14, 5.6, facecolor="#94A3B8", edgecolor="#0F172A", lw=1.2, zorder=5))
ax2.text(84, 0, "标准舵机\nDS3235 /\nMG996R", fontsize=9.5, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=6)

# Big highlight callout pointing directly to the orange silicone sleeves in side view
ax2.annotate("硅胶管就套在这里！\n(外径8 × 内径3mm × 长8mm，共4段)\n套在螺丝上被 P06 槽口包住，绝不会掉！",
             xy=(40.0, -18.8), xytext=(74.0, -31.0),
             fontsize=9.2, fontweight="bold", color="#C2410C", ha="center",
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFF7ED", edgecolor="#FB923C", lw=1.5),
             arrowprops=dict(arrowstyle="->", color="#C2410C", lw=1.8, connectionstyle="arc3,rad=-0.12"), zorder=10)

ax2.text(10, -34.2, "← 机器人内侧（轮子方向）", fontsize=8.8, color="#475569", ha="left")
ax2.text(108, -34.2, "机器人外侧（舵机方向）→", fontsize=8.8, color="#475569", ha="right")

plt.suptitle("AIRo-250-LC｜J2 主动弹性关节（SEA）硅胶管安装示意图（纯激光切割 · 零 3D 打印）",
             fontsize=14.5, fontweight="bold", color="#0F172A", y=0.98)
plt.tight_layout(rect=[0, 0, 1, 0.94])

out1 = r"D:\AIRo250_LaserCAD_5mm\J2_SEA_硅胶弹性关节装配示意图.png"
out2 = r"C:\Users\路西法\Desktop\GAFA\AIRo250_5mm椴木激光切割版_450x300\J2_SEA_硅胶弹性关节装配示意图.png"
fig.savefig(out1, dpi=200)
fig.savefig(out2, dpi=200)
plt.close(fig)
print("SAVED DIAGRAM OK:", out2)
