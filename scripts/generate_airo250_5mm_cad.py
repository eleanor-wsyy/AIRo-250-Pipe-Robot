# -*- coding: utf-8 -*-
"""
AIRo-250-LC v2 (Compact 43.6 cm, 3-Motor Vertical Climbing + Active SEA, 5 mm Basswood)
Strictly compliant with GAFA Experimental Teaching Center Laser-Cutting Rules:
  - Sheet: 2x 450 x 300 x 5.0 mm basswood plywood
  - Format: AutoCAD 2000 (.dwg AND .dxf V 2000, verified AC1015 header)
  - Unit: Millimeters (mm, INSUNITS=4), finest hairline lineweight (0.00 mm)
  - Bleed margin: >= 6.0 mm inset on all 4 edges (zero edge-hugging!)
  - Compact kinematics for 1 m vertical + 90-deg bend Ø250 mm pipe:
      * Link length L = 180.0 mm (overall robot length = 436.0 mm = 43.6 cm!)
      * Bracing angle alpha = 56.44 deg (high vertical climbing normal force)
      * 3x JGA25-370 motor mounts pre-cut directly on J1/J2/J3 + 3x 4mm Flange Drive Hubs
      * J2 Active SEA: P06 4-slot wheel (8.0 mm slots) + P08 4-pin disk + 4x captive OD8xID3 silicone sleeves
"""

import math
import json
import subprocess
from pathlib import Path
from shapely.geometry import box
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle as MplCircle
from matplotlib.lines import Line2D

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS (v2 COMPACT 43.6 CM, 5.0 MM BASSWOOD, ALL IN MM)
# ==============================================================================
PIPE_ID = 250.0
R_PIPE = PIPE_ID / 2.0        # 125.0 mm
SHEET_T = 5.0                 # 5.0 mm basswood plywood
SHEET_W = 450.0
SHEET_H = 300.0
BLEED = 6.0                   # >= 6.0 mm bleed margin on all 4 sides

L_LINK = 180.0                # Compact 180 mm link -> 43.6 cm total length!
D_MAIN_WHEEL = 96.0           # Laser-cut Ø96 mm (+2 mm soft silicone grip strip -> Ø100 mm)
R_MAIN_EFF = 50.0
D_GUIDE_WHEEL = 54.0          # Compact Ø54 mm end guide wheels
R_GUIDE = 27.0

# Frame widths for t = 5.0 mm plates:
# Narrow (Links A & C): inner gap = 25.0 mm -> outer width = 35.0 mm
# Wide   (Links B & D): inner gap = 36.0 mm -> outer width = 46.0 mm (0.5 mm clearance/side)
NARROW_GAP = 25.0
WIDE_GAP = 36.0

BOSS_R = 22.0                 # Joint boss radius (OD 44 mm)
WAIST_H = 34.0                # Beam height (half = 17 mm)
AXLE_D = 8.2                  # M8 bolt / Ø8 rod / coupler clearance
M3_CLEAR_D = 3.2
BEARING_608_D = 22.0          # 608ZZ bearing OD
SPRING_LEG_D = 2.6            # Torsion spring leg anchor hole

# Standard 20-35kg Servo (MG996R / DS3218 / DS3235)
SERVO_W = 40.8
SERVO_H = 20.4
SERVO_HOLE_DX = 49.5
SERVO_HOLE_DY = 10.0

# JGA25-370 Geared Motor (6x M3 on Ø17 mm bolt circle -> R = 8.5 mm)
JGA25_BOLT_R = 8.5

OUT_DIR = Path(r"D:\AIRo250_LaserCAD_5mm")
OUT_DIR.mkdir(parents=True, exist_ok=True)
ACAD_EXE = r"D:\AutoCAD 2027\accoreconsole.exe"


# ==============================================================================
# 2. KINEMATICS, 90-DEG BEND & 3D PIPE WALL CLEARANCE VERIFICATION
# ==============================================================================
def verify_kinematics():
    y_j1 = R_PIPE - R_MAIN_EFF         # +75.0
    y_j2 = -R_PIPE + R_MAIN_EFF        # -75.0
    y_j3 = R_PIPE - R_MAIN_EFF         # +75.0
    y_e0 = -80.0                       # Guide wheel bottom = -107.0 (18 mm bottom clearance)
    y_e4 = -80.0

    dy_in = y_j1 - y_j2                # 150.0
    dx_in = math.sqrt(L_LINK**2 - dy_in**2)
    alpha_in = math.degrees(math.asin(dy_in / L_LINK))

    dy_out = y_j1 - y_e0               # 155.0
    dx_out = math.sqrt(L_LINK**2 - dy_out**2)
    alpha_out = math.degrees(math.asin(dy_out / L_LINK))

    xs = [0.0, dx_out, dx_out + dx_in, dx_out + 2 * dx_in, 2 * dx_out + 2 * dx_in]
    x_mid = xs[2]
    xs = [x - x_mid for x in xs]
    ys = [y_e0, y_j1, y_j2, y_j3, y_e4]

    # 3D curved pipe chord clearances (t = 5.0 mm)
    z_wide_out = WIDE_GAP / 2.0 + SHEET_T         # 23.0 mm
    y_wall_at_wide = math.sqrt(R_PIPE**2 - z_wide_out**2)
    boss_clearance = y_wall_at_wide - (abs(y_j1) + BOSS_R)

    # J2 Servo on +Z (z up to 66 mm)
    z_servo_outer = z_wide_out + 18.0 + 25.0      # 66.0 mm
    y_wall_at_servo = math.sqrt(R_PIPE**2 - z_servo_outer**2)
    servo_clearance = y_wall_at_servo - (abs(y_j2) + 12.0)

    # JGA25-370 Motor on -Z (Ø25 mm x 52 mm -> z from -23 to -75 mm)
    z_motor_outer = z_wide_out + 52.0             # 75.0 mm
    y_wall_at_motor = math.sqrt(R_PIPE**2 - z_motor_outer**2)
    motor_clearance = y_wall_at_motor - (abs(y_j1) + 12.5)

    total_len = (xs[-1] - xs[0]) + D_GUIDE_WHEEL
    info = {
        "edition": "v2_Compact_43.6cm_3Motor_5mm_Basswood_ACAD2000",
        "cad_version": "AutoCAD 2000 (DWG & DXF, AC1015)",
        "unit": "mm",
        "bleed_margin_mm": BLEED,
        "sheet_thickness_mm": SHEET_T,
        "sheet_size_mm": [SHEET_W, SHEET_H],
        "pipe_id_mm": PIPE_ID,
        "pipe_length_target_mm": 1000.0,
        "link_length_mm": L_LINK,
        "bracing_angle_deg": round(alpha_in, 2),
        "outer_link_angle_deg": round(alpha_out, 2),
        "overall_length_mm": round(total_len, 1),
        "climbing_travel_in_1m_pipe_mm": round(1000.0 - total_len, 1),
        "nodes_xy": [(round(x, 2), round(y, 2)) for x, y in zip(xs, ys)],
        "narrow_inner_outer_mm": [NARROW_GAP, NARROW_GAP + 2 * SHEET_T],
        "wide_inner_outer_mm": [WIDE_GAP, WIDE_GAP + 2 * SHEET_T],
        "boss_radial_clearance_mm": round(boss_clearance, 2),
        "servo_radial_clearance_mm": round(servo_clearance, 2),
        "jga25_motor_radial_clearance_mm": round(motor_clearance, 2),
        "guide_bottom_clearance_mm": round(R_PIPE - (abs(y_e0) + R_GUIDE), 2),
    }
    assert boss_clearance > 15.0
    assert servo_clearance > 10.0
    assert motor_clearance > 10.0
    return info


# ==============================================================================
# 3. 2D DRAWING ENGINE (AUTOCAD 2000 FORMAT + BLEED CHECK + MATPLOTLIB QA)
# ==============================================================================
class Drawing2D:
    def __init__(self, name):
        self.name = name
        self.entities = []
        self.part_bboxes = []

    def add_circle(self, layer, cx, cy, r):
        self.entities.append({"type": "circle", "layer": layer, "cx": cx, "cy": cy, "r": r})

    def add_poly(self, layer, pts, closed=True):
        self.entities.append({"type": "poly", "layer": layer, "pts": [(float(x), float(y)) for x, y in pts], "closed": closed})

    def add_line(self, layer, x1, y1, x2, y2):
        self.entities.append({"type": "line", "layer": layer, "x1": x1, "y1": y1, "x2": x2, "y2": y2})

    def add_text(self, layer, x, y, height, text, rot=0.0):
        self.entities.append({"type": "text", "layer": layer, "x": x, "y": y, "h": height, "text": text, "rot": rot})

    def add_slot_arc(self, layer, cx, cy, r_mid, width, a1_deg, a2_deg, segs=18):
        r_out = r_mid + width / 2.0
        r_in = r_mid - width / 2.0
        pts = []
        for i in range(segs + 1):
            a = math.radians(a1_deg + (a2_deg - a1_deg) * i / segs)
            pts.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        a2 = math.radians(a2_deg)
        c2x, c2y = cx + r_mid * math.cos(a2), cy + r_mid * math.sin(a2)
        for i in range(1, 7):
            ang = a2 + math.pi * i / 7.0
            pts.append((c2x + (width / 2.0) * math.cos(ang), c2y + (width / 2.0) * math.sin(ang)))
        for i in range(segs + 1):
            a = math.radians(a2_deg - (a2_deg - a1_deg) * i / segs)
            pts.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
        a1 = math.radians(a1_deg)
        c1x, c1y = cx + r_mid * math.cos(a1), cy + r_mid * math.sin(a1)
        for i in range(1, 7):
            ang = a1 + math.pi + math.pi * i / 7.0
            pts.append((c1x + (width / 2.0) * math.cos(ang), c1y + (width / 2.0) * math.sin(ang)))
        self.add_poly(layer, pts, closed=True)

    def add_rect(self, layer, x, y, w, h, fillet=0.0):
        if fillet <= 0.01:
            pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        else:
            r = min(fillet, w / 2.0 - 0.1, h / 2.0 - 0.1)
            pts = []
            corners = [
                (x + w - r, y + r, -90, 0),
                (x + w - r, y + h - r, 0, 90),
                (x + r, y + h - r, 90, 180),
                (x + r, y + r, 180, 270),
            ]
            for cx, cy, s, e in corners:
                for i in range(5):
                    a = math.radians(s + (e - s) * i / 4.0)
                    pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.add_poly(layer, pts, closed=True)

    def register_bbox(self, label, xmin, ymin, xmax, ymax):
        self.part_bboxes.append((label, box(xmin, ymin, xmax, ymax)))

    def check_overlaps(self, sheet_w=None, sheet_h=None, bleed=6.0, min_part_gap=2.0):
        issues = []
        for i in range(len(self.part_bboxes)):
            l1, b1 = self.part_bboxes[i]
            if sheet_w and sheet_h:
                x0, y0, x1, y1 = b1.bounds
                if x0 < bleed - 0.05 or y0 < bleed - 0.05 or x1 > sheet_w - bleed + 0.05 or y1 > sheet_h - bleed + 0.05:
                    issues.append(f"BLEED_VIOLATION(<{bleed}mm): {l1} bounds={tuple(round(v,2) for v in b1.bounds)}")
            for j in range(i + 1, len(self.part_bboxes)):
                l2, b2 = self.part_bboxes[j]
                dist = b1.distance(b2)
                if dist < min_part_gap - 0.05:
                    issues.append(f"TOO_CLOSE/OVERLAP: {l1} <-> {l2} dist={dist:.2f} mm")
        return issues

    def to_acad_script(self, dwg_2000_path, dxf_2000_path):
        lines = ["OSMODE 0", "ORTHOMODE 0", "GRIDMODE 0", "INSUNITS 4", "LWDEFAULT 0"]
        for lname, color in [
            ("CUT_INNER", 5), ("CUT_OUTER", 1), ("ENGRAVE", 7),
            ("DIM_REF", 3), ("SHEET_FRAME", 8), ("BLEED_FRAME", 2), ("CENTER", 6),
        ]:
            lines.append(f"-LAYER N {lname} C {color} {lname} LW 0.00 {lname} ")

        cur_layer = None
        for e in self.entities:
            if e["layer"] != cur_layer:
                lines.append(f"-LAYER S {e['layer']} ")
                cur_layer = e["layer"]
            t = e["type"]
            if t == "circle":
                lines.append(f"_CIRCLE {e['cx']:.3f},{e['cy']:.3f} {e['r']:.3f}")
            elif t == "line":
                lines.append(f"_LINE {e['x1']:.3f},{e['y1']:.3f} {e['x2']:.3f},{e['y2']:.3f} ")
            elif t == "poly":
                cmd = ["_PLINE"] + [f"{x:.3f},{y:.3f}" for x, y in e["pts"]] + (["_C"] if e["closed"] else [""])
                lines.append(" ".join(cmd))
            elif t == "text":
                lines.append(f"_TEXT {e['x']:.3f},{e['y']:.3f} {e['h']:.2f} {e['rot']:.1f}")
                lines.append(e["text"].replace("\n", " "))

        lines.append("_ZOOM _E")
        lines.append(f"_SAVEAS 2000 {dwg_2000_path}")
        lines.append(f"_DXFOUT {dxf_2000_path} V 2000 16")
        return "\n".join(lines) + "\n"

    def render_png(self, png_path, title, xlim, ylim, figsize=(14, 9.5)):
        color_map = {
            "CUT_INNER": "#1D4ED8", "CUT_OUTER": "#DC2626", "ENGRAVE": "#0F172A",
            "DIM_REF": "#059669", "SHEET_FRAME": "#64748B", "BLEED_FRAME": "#D97706", "CENTER": "#9333EA",
        }
        lw_map = {
            "CUT_INNER": 1.15, "CUT_OUTER": 1.45, "ENGRAVE": 0.9,
            "DIM_REF": 0.9, "SHEET_FRAME": 1.2, "BLEED_FRAME": 1.0, "CENTER": 0.75,
        }
        fig, ax = plt.subplots(figsize=figsize, dpi=180)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8FAFC")
        for e in self.entities:
            c = color_map.get(e["layer"], "#111827")
            lw = lw_map.get(e["layer"], 1.0)
            ls = "--" if e["layer"] in ("SHEET_FRAME", "BLEED_FRAME", "CENTER") else "-"
            t = e["type"]
            if t == "circle":
                ax.add_patch(MplCircle((e["cx"], e["cy"]), e["r"], fill=False, edgecolor=c, linewidth=lw, linestyle=ls))
            elif t == "line":
                ax.plot([e["x1"], e["x2"]], [e["y1"], e["y2"]], color=c, linewidth=lw, linestyle=ls)
            elif t == "poly":
                xs = [p[0] for p in e["pts"]]
                ys = [p[1] for p in e["pts"]]
                if e["closed"]:
                    xs.append(xs[0]); ys.append(ys[0])
                ax.plot(xs, ys, color=c, linewidth=lw, linestyle=ls)
            elif t == "text":
                ax.text(e["x"], e["y"], e["text"], fontsize=max(5.5, e["h"] * 1.45), color=c,
                        rotation=e["rot"], family="monospace", va="bottom", ha="left")
        ax.set_aspect("equal", "box")
        ax.set_xlim(xlim); ax.set_ylim(ylim)
        ax.grid(True, linestyle=":", linewidth=0.45, color="#CBD5E1")
        ax.set_xlabel("X (mm)", fontsize=10); ax.set_ylabel("Y (mm)", fontsize=10)
        ax.set_title(title, fontsize=12.5, fontweight="bold", pad=12)
        legend_items = [
            Line2D([0], [0], color="#1D4ED8", lw=1.6, label="CUT_INNER (Blue: Cut 1st)"),
            Line2D([0], [0], color="#DC2626", lw=1.8, label="CUT_OUTER (Red: Cut 2nd)"),
            Line2D([0], [0], color="#0F172A", lw=1.2, label="ENGRAVE (Part ID)"),
            Line2D([0], [0], color="#D97706", lw=1.2, ls="--", label="BLEED_FRAME (6mm Safe Area)"),
            Line2D([0], [0], color="#64748B", lw=1.2, ls="--", label="SHEET_FRAME (450x300 mm)"),
        ]
        ax.legend(handles=legend_items, loc="upper right", fontsize=8.0, framealpha=0.95)
        plt.tight_layout()
        fig.savefig(png_path, dpi=180)
        plt.close(fig)


# ==============================================================================
# 4. PART GENERATORS (v2 COMPACT L=180 MM + 3x JGA25-370 MOTOR MOUNTS)
# ==============================================================================
def add_jga25_pattern(d: Drawing2D, cx, cy):
    """6x M3 mounting holes on Ø17 mm circle (R=8.5 mm) for direct JGA25-370 motor mounting."""
    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        d.add_circle("CUT_INNER", cx + JGA25_BOLT_R * math.cos(a), cy + JGA25_BOLT_R * math.sin(a), M3_CLEAR_D / 2.0)


def draw_truss_link(d: Drawing2D, ox, oy, label, link_type, plate_idx=1):
    """
    Compact L = 180 mm truss link (outer span = 224 x 44 mm).
    Wide plates (B-2 & D-2 on -Z side) carry pre-cut JGA25-370 motor mounting patterns at J1, J2, J3!
    """
    L = L_LINK
    R = BOSS_R
    H = WAIST_H / 2.0

    pts = []
    ang_meet = math.degrees(math.asin(H / R))
    a_r_start, a_r_end = -(180.0 - ang_meet), 180.0 - ang_meet
    for i in range(25):
        a = math.radians(a_r_start + (a_r_end - a_r_start) * i / 24.0)
        pts.append((ox + L + R * math.cos(a), oy + R * math.sin(a)))
    for i in range(25):
        a = math.radians(ang_meet + (360.0 - 2 * ang_meet) * i / 24.0)
        pts.append((ox + R * math.cos(a), oy + R * math.sin(a)))
    d.add_poly("CUT_OUTER", pts, closed=True)

    # Central axle holes (Ø8.2 mm)
    d.add_circle("CUT_INNER", ox, oy, AXLE_D / 2.0)
    d.add_circle("CUT_INNER", ox + L, oy, AXLE_D / 2.0)

    # 5.0 x 10.0 mm mortise cross-rib slots & dual M3 standoff holes at x = 49 and L - 49 (131)
    for sx in (49.0, L - 49.0):
        d.add_circle("CUT_INNER", ox + sx, oy + 11.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + sx, oy - 11.0, M3_CLEAR_D / 2.0)
        d.add_rect("CUT_INNER", ox + sx - SHEET_T / 2.0, oy - 5.0, SHEET_T, 10.0, fillet=0.4)

    # 3 Clean Triangular Truss Lightening Windows between x = 58 and x = 122
    rib_top, rib_bot = H - 5.5, -(H - 5.5)
    bays = [
        [(58, rib_bot), (84, rib_bot), (71, rib_top)],
        [(77, rib_top), (103, rib_top), (90, rib_bot)],
        [(96, rib_bot), (122, rib_bot), (109, rib_top)],
    ]
    for tri in bays:
        d.add_poly("CUT_INNER", [(ox + px, oy + py) for px, py in tri], closed=True)

    # Tension-spring / rubber-band lug holes (clear of SEA & ribs)
    if link_type != "B":
        for tx in (34.0, L - 34.0):
            d.add_circle("CUT_INNER", ox + tx, oy + 11.5, M3_CLEAR_D / 2.0)
            d.add_circle("CUT_INNER", ox + tx, oy - 11.5, M3_CLEAR_D / 2.0)
    else:
        d.add_circle("CUT_INNER", ox + 34.0, oy + 11.5, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + 34.0, oy - 11.5, M3_CLEAR_D / 2.0)

    # Left joint features
    if link_type == "B":
        # Left = J1 Passive (Wide) + JGA25 Motor #1 mounting pattern on plate_idx==2 (-Z side)!
        d.add_slot_arc("CUT_INNER", ox, oy, 15.0, 3.3, 155.0, 205.0)
        if plate_idx == 2:
            add_jga25_pattern(d, ox, oy)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "C":
        # Left = J2 SEA Driven (Narrow)
        d.add_circle("CUT_INNER", ox, oy + 15.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox, oy - 15.0, M3_CLEAR_D / 2.0)
    elif link_type == "D":
        # Left = J3 Passive (Wide) + JGA25 Motor #3 mounting pattern on plate_idx==2 (-Z side)!
        d.add_slot_arc("CUT_INNER", ox, oy, 15.0, 3.3, 155.0, 205.0)
        if plate_idx == 2:
            add_jga25_pattern(d, ox, oy)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "A":
        d.add_circle("CUT_INNER", ox - 14.0, oy + 6.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox - 14.0, oy - 6.0, M3_CLEAR_D / 2.0)

    # Right joint features
    if link_type == "A":
        # Right = J1 Passive (Narrow)
        d.add_circle("CUT_INNER", ox + L, oy + 15.0, M3_CLEAR_D / 2.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + L + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "B":
        # Right = J2 ACTIVE SEA (plate_idx==1: +Z servo side) + JGA25 Motor #2 (plate_idx==2: -Z motor side)!
        if plate_idx == 1:
            d.add_slot_arc("CUT_INNER", ox + L, oy, 15.0, 3.4, -32.0, 32.0)
            d.add_slot_arc("CUT_INNER", ox + L, oy, 15.0, 3.4, 148.0, 212.0)
        else:
            add_jga25_pattern(d, ox + L, oy)
        for dx, dy in [(-25.0, 12.5), (-25.0, -12.5), (-38.0, 12.5), (-38.0, -12.5)]:
            d.add_circle("CUT_INNER", ox + L + dx, oy + dy, M3_CLEAR_D / 2.0)
    elif link_type == "C":
        d.add_circle("CUT_INNER", ox + L, oy + 15.0, M3_CLEAR_D / 2.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + L + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "D":
        d.add_circle("CUT_INNER", ox + L + 14.0, oy + 6.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + L + 14.0, oy - 6.0, M3_CLEAR_D / 2.0)

    d.add_text("ENGRAVE", ox + 56.0, oy + 12.8, 2.8, f"{label}-{plate_idx}")
    d.register_bbox(f"{label}-{plate_idx}", ox - R, oy - R, ox + L + R, oy + R)


def draw_sea_spider_hub(d: Drawing2D, cx, cy, label, mode="input"):
    """Captive 4-Silicone-Sleeve SEA: P06 4-slot (8.0 mm) + P08 solid Ø44 pin-carrier."""
    R_out = 22.0
    if mode == "input":
        R_in = 10.8
        pts = []
        for k in range(4):
            base = k * 90.0 + 45.0
            a_s, a_e = base - 29.5, base + 29.5
            a_next_s = (k + 1) * 90.0 + 45.0 - 29.5
            for i in range(9):
                a = math.radians(a_s + (a_e - a_s) * i / 8.0)
                pts.append((cx + R_out * math.cos(a), cy + R_out * math.sin(a)))
            for i in range(7):
                a = math.radians(a_e + (a_next_s - a_e) * i / 6.0)
                pts.append((cx + R_in * math.cos(a), cy + R_in * math.sin(a)))
        d.add_poly("CUT_OUTER", pts, closed=True)
        d.add_circle("CUT_INNER", cx, cy, AXLE_D / 2.0)
        for deg in (45, 135, 225, 315):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 7.0 * math.cos(a), cy + 7.0 * math.sin(a), M3_CLEAR_D / 2.0)
    else:
        d.add_circle("CUT_OUTER", cx, cy, R_out)
        d.add_circle("CUT_INNER", cx, cy, AXLE_D / 2.0)
        for deg in (0, 90, 180, 270):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 15.0 * math.cos(a), cy + 15.0 * math.sin(a), M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", cx - 8.5, cy - 11.5, 2.2, label)
    d.register_bbox(label, cx - R_out, cy - R_out, cx + R_out, cy + R_out)


def draw_servo_mount_plate(d: Drawing2D, cx, cy, label):
    x0, x1 = cx - 48.0, cx + 23.0
    y0, y1 = cy - 20.5, cy + 20.5
    d.add_rect("CUT_OUTER", x0, y0, x1 - x0, y1 - y0, fillet=6.0)
    d.add_rect("CUT_INNER", cx - 10.25 - SERVO_W / 2.0, cy - SERVO_H / 2.0, SERVO_W, SERVO_H, fillet=1.0)
    for sx in (cx - 10.25 - SERVO_HOLE_DX / 2.0, cx - 10.25 + SERVO_HOLE_DX / 2.0):
        for sy in (cy - SERVO_HOLE_DY / 2.0, cy + SERVO_HOLE_DY / 2.0):
            d.add_circle("CUT_INNER", sx, sy, M3_CLEAR_D / 2.0)
    for dx, dy in [(-25.0, 12.5), (-25.0, -12.5), (-38.0, 12.5), (-38.0, -12.5)]:
        d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", x0 + 4.0, y1 - 5.0, 2.4, label)
    d.register_bbox(label, x0, y0, x1, y1)


def draw_j2_lock_bar(d: Drawing2D, ox, oy, label):
    """Manual angle-lock bar connecting Link B (x=49) & Link C (x=49) at J2!
    At alpha=56.44 deg, chord distance = 2*49*cos(56.44°) = 54.17 mm -> holes at 46, 54.2, 62, 70 mm."""
    w, h = 88.0, 15.0
    d.add_rect("CUT_OUTER", ox, oy, w, h, fillet=7.0)
    d.add_circle("CUT_INNER", ox + 9.0, oy + h / 2.0, M3_CLEAR_D / 2.0)
    for dist in (46.0, 54.2, 62.0, 70.0):
        d.add_circle("CUT_INNER", ox + 9.0 + dist, oy + h / 2.0, M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", ox + 15.0, oy + 5.8, 2.3, label)
    d.register_bbox(label, ox, oy, ox + w, oy + h)


def draw_kerf_coupon_5mm(d: Drawing2D, ox, oy, label):
    w, h = 108.0, 44.0
    d.add_rect("CUT_OUTER", ox, oy, w, h, fillet=4.0)
    for i, sw in enumerate([4.85, 4.95, 5.00, 5.05, 5.15]):
        sx = ox + 7.5 + i * 14.0
        d.add_rect("CUT_INNER", sx, oy + 4.5, sw, 10.5, fillet=0.3)
        d.add_text("ENGRAVE", sx - 0.5, oy + 16.5, 1.9, f"{sw:.2f}")
    for i, dia in enumerate([3.0, 3.1, 3.2, 3.3, 3.4]):
        hx = ox + 10.5 + i * 13.0
        d.add_circle("CUT_INNER", hx, oy + 30.5, dia / 2.0)
        d.add_text("ENGRAVE", hx - 2.3, oy + 34.5, 1.9, f"{dia:.1f}")
    d.add_circle("CUT_INNER", ox + 91.0, oy + 24.5, 22.0 / 2.0)
    d.add_text("ENGRAVE", ox + 83.0, oy + 36.5, 2.0, "608 D22")
    d.add_circle("CUT_INNER", ox + 91.0, oy + 7.5, 8.2 / 2.0)
    d.add_text("ENGRAVE", ox + 77.0, oy + 5.5, 1.9, "D8.2")
    d.add_text("ENGRAVE", ox + 5.5, oy + 39.2, 2.2, label)
    d.register_bbox(label, ox, oy, ox + w, oy + h)


def draw_main_wheel_disk(d: Drawing2D, cx, cy, label):
    """Ø96 mm spoked wheel disk (wrap 2 mm silicone grip strip -> Ø100 mm; stack 2x5mm = 10 mm wide)."""
    R = D_MAIN_WHEEL / 2.0  # 48.0 mm
    d.add_circle("CUT_OUTER", cx, cy, R)
    d.add_circle("CUT_INNER", cx, cy, BEARING_608_D / 2.0)
    for k in range(6):
        a = math.radians(k * 60.0)
        d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)
    for k in range(6):
        a_mid = k * 60.0 + 30.0
        a1, a2 = a_mid - 19.0, a_mid + 19.0
        pts = []
        for i in range(9):
            a = math.radians(a1 + (a2 - a1) * i / 8.0)
            pts.append((cx + 40.0 * math.cos(a), cy + 40.0 * math.sin(a)))
        for i in range(9):
            a = math.radians(a2 - (a2 - a1) * i / 8.0)
            pts.append((cx + 22.5 * math.cos(a), cy + 22.5 * math.sin(a)))
        d.add_poly("CUT_INNER", pts, closed=True)
    d.add_text("ENGRAVE", cx - 8.5, cy - 45.5, 2.5, label)
    d.register_bbox(label, cx - R, cy - R, cx + R, cy + R)


def draw_guide_wheel_disk(d: Drawing2D, cx, cy, label):
    """Ø54 mm compact guide wheel disk (stack 2x5mm = 10 mm wide, Ø22 608ZZ seat)."""
    R = D_GUIDE_WHEEL / 2.0  # 27.0 mm
    d.add_circle("CUT_OUTER", cx, cy, R)
    d.add_circle("CUT_INNER", cx, cy, BEARING_608_D / 2.0)
    for k in range(4):
        a = math.radians(k * 90.0)
        d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)
        a2 = math.radians(k * 90.0 + 45.0)
        d.add_circle("CUT_INNER", cx + 18.5 * math.cos(a2), cy + 18.5 * math.sin(a2), 4.0)
    d.add_text("ENGRAVE", cx - 7.0, cy - 25.0, 2.3, label)
    d.register_bbox(label, cx - R, cy - R, cx + R, cy + R)


def draw_wheel_hub_ring(d: Drawing2D, cx, cy, label, is_motor_flange=False):
    """
    5 mm Wheel Hub Ring (OD 38 mm, 6x M3 on R=16 mm to bolt onto Main Wheel):
      - is_motor_flange=False (MR1-3): Bearing retainer ring (ID 14 mm) on +Z side of wheel.
      - is_motor_flange=True  (FH1-3): 4mm Metal Flange Coupler drive hub (center Ø10.2 mm + 4x M3 on Ø16 mm -> R=8.0 mm!)
        Bolts directly to standard 4mm rigid flange coupler on JGA25-370 shaft -> ZERO-SLIP direct drive!
    """
    R = 19.0
    d.add_circle("CUT_OUTER", cx, cy, R)
    if is_motor_flange:
        # Center Ø10.2 mm clears 4mm flange coupler boss (Ø10 mm), 4x M3 on Ø16 mm (R=8.0 mm) locks coupler!
        d.add_circle("CUT_INNER", cx, cy, 5.1)
        for deg in (45, 135, 225, 315):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 8.0 * math.cos(a), cy + 8.0 * math.sin(a), M3_CLEAR_D / 2.0)
    else:
        d.add_circle("CUT_INNER", cx, cy, 7.0)
    for k in range(6):
        a = math.radians(k * 60.0)
        d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", cx - 6.0, cy - 12.2, 2.0, label)
    d.register_bbox(label, cx - R, cy - R, cx + R, cy + R)


def draw_cross_rib(d: Drawing2D, ox, oy, gap_w, label):
    t = SHEET_T
    h = 20.0
    th = 10.0
    ty0, ty1 = (h - th) / 2.0, (h + th) / 2.0
    pts = [
        (ox + t, oy), (ox + t + gap_w, oy),
        (ox + t + gap_w, oy + ty0), (ox + 2 * t + gap_w, oy + ty0),
        (ox + 2 * t + gap_w, oy + ty1), (ox + t + gap_w, oy + ty1),
        (ox + t + gap_w, oy + h), (ox + t, oy + h),
        (ox + t, oy + ty1), (ox, oy + ty1),
        (ox, oy + ty0), (ox + t, oy + ty0),
    ]
    d.add_poly("CUT_OUTER", pts, closed=True)
    d.add_circle("CUT_INNER", ox + t + gap_w / 2.0, oy + h / 2.0, 3.0)
    d.add_text("ENGRAVE", ox + t + 3.0, oy + 1.8, 2.2, label)
    d.register_bbox(label, ox, oy, ox + 2 * t + gap_w, oy + h)


# ==============================================================================
# 5. SHEET 1 (450 x 300 x 5 mm, BLEED >= 6 mm): 6x LINKS + 4x MAIN WHEELS + SEA
# ==============================================================================
def build_sheet1():
    d = Drawing2D("v2_5mm_Sheet1_450x300_ACAD2000")
    d.add_rect("SHEET_FRAME", 0, 0, SHEET_W, SHEET_H)
    d.add_rect("BLEED_FRAME", BLEED, BLEED, SHEET_W - 2 * BLEED, SHEET_H - 2 * BLEED)
    d.add_text("DIM_REF", 8.0, SHEET_H + 3.0, 3.5, "AIRo-250-LC v2 (43.6cm, 3-MOTOR, t=5mm) SHEET 1/2 [450x300, 6mm BLEED, ACAD2000]")

    # 6 Compact Links (L=180 -> x=8..232, y=7..293 -> >= 7mm bleed everywhere!)
    ys = [29.0, 77.4, 125.8, 174.2, 222.6, 271.0]
    draw_truss_link(d, 30.0, ys[0], "P01_LinkA_N", "A", 1)
    draw_truss_link(d, 30.0, ys[1], "P01_LinkA_N", "A", 2)
    draw_truss_link(d, 30.0, ys[2], "P02_LinkB_SEA", "B", 1)     # +Z: SEA slots
    draw_truss_link(d, 30.0, ys[3], "P02_LinkB_MTR", "B", 2)     # -Z: JGA25 Motor #1 & #2 holes!
    draw_truss_link(d, 30.0, ys[4], "P03_LinkC_N", "C", 1)
    draw_truss_link(d, 30.0, ys[5], "P03_LinkC_N", "C", 2)

    # Right Zone (x=238..442 -> 204 mm wide!): 4x Main Wheels (W1 & W2) + P09 + P06 + P08 + FH1
    draw_main_wheel_disk(d, 289.0, 58.0, "W1_L1")
    draw_main_wheel_disk(d, 289.0, 160.0, "W1_L2")
    draw_main_wheel_disk(d, 391.0, 58.0, "W2_L1")
    draw_main_wheel_disk(d, 391.0, 160.0, "W2_L2")

    # Top-right band (y=214..292): P09 Servo Mount (71x41) + P06 SEA Drive (Ø44) + P08 Driven (Ø44)
    draw_servo_mount_plate(d, 290.0, 268.0, "P09_ServoMnt")
    draw_sea_spider_hub(d, 344.0, 268.0, "P06_SEA_In", mode="input")
    draw_sea_spider_hub(d, 394.0, 268.0, "P08_SEA_Out", mode="output")

    issues = d.check_overlaps(SHEET_W, SHEET_H, bleed=BLEED, min_part_gap=3.0)
    assert not issues, f"Sheet 1 issues: {issues}"
    return d


# ==============================================================================
# 6. SHEET 2 (450 x 300 x 5 mm, BLEED >= 6 mm): 2x LINKS + W3 + GUIDES + HUBS + RIBS + P00
# ==============================================================================
def build_sheet2():
    d = Drawing2D("v2_5mm_Sheet2_450x300_ACAD2000")
    d.add_rect("SHEET_FRAME", 0, 0, SHEET_W, SHEET_H)
    d.add_rect("BLEED_FRAME", BLEED, BLEED, SHEET_W - 2 * BLEED, SHEET_H - 2 * BLEED)
    d.add_text("DIM_REF", 8.0, SHEET_H + 3.0, 3.5, "AIRo-250-LC v2 (43.6cm, 3-MOTOR, t=5mm) SHEET 2/2 [450x300, 6mm BLEED, ACAD2000]")

    # Bottom-left: remaining 2 Link D plates (D-1 +Z, D-2 -Z with JGA25 Motor #3 holes!)
    draw_truss_link(d, 30.0, 30.0, "P04_LinkD_W", "D", 1)
    draw_truss_link(d, 30.0, 78.0, "P04_LinkD_MTR", "D", 2)

    # Bottom-right (x=238..442, y=8..100): P00 Kerf Coupon (108x44) + 2x LockBar (88x15) + 4x Narrow Ribs (35x20)
    draw_kerf_coupon_5mm(d, 240.0, 52.0, "P00_5MM_CUT_FIRST")
    draw_j2_lock_bar(d, 240.0, 28.0, "P11_LockBar1")
    draw_j2_lock_bar(d, 240.0, 8.0, "P11_LockBar2")
    # 4x Narrow Ribs (35x20) at x=356 & x=398, y=10, 36, 62? Even cleaner: 2x2 grid at x=356, 398; y=12, 42
    draw_cross_rib(d, 356.0, 12.0, NARROW_GAP, "RibN1")
    draw_cross_rib(d, 398.0, 12.0, NARROW_GAP, "RibN2")
    draw_cross_rib(d, 356.0, 42.0, NARROW_GAP, "RibN3")
    draw_cross_rib(d, 398.0, 42.0, NARROW_GAP, "RibN4")

    # Middle row: Remaining 2x Main Wheel W3 (Ø96 mm) at (58, 158) & (160, 158)
    draw_main_wheel_disk(d, 58.0, 158.0, "W3_L1")
    draw_main_wheel_disk(d, 160.0, 158.0, "W3_L2")

    # Middle-right (x=216..442, y=106..206):
    # 3x Motor Flange Drive Hubs (FH1, FH2, FH3 — 4xM3 on Ø16 for JGA25 4mm coupler!)
    # + 3x Bearing Retainer Rings (MR1, MR2, MR3 — for +Z side of W1/W2/W3)
    # + 3x Extra Retainer Rings (MR4, MR5, MR6 — if running all-passive manual mode first!)
    draw_wheel_hub_ring(d, 240.0, 132.0, "FH1_4mm", is_motor_flange=True)
    draw_wheel_hub_ring(d, 284.0, 132.0, "FH2_4mm", is_motor_flange=True)
    draw_wheel_hub_ring(d, 328.0, 132.0, "FH3_4mm", is_motor_flange=True)
    draw_wheel_hub_ring(d, 372.0, 132.0, "MR4_Pass", is_motor_flange=False)
    draw_wheel_hub_ring(d, 416.0, 132.0, "MR5_Pass", is_motor_flange=False)

    draw_wheel_hub_ring(d, 240.0, 178.0, "MR1_608", is_motor_flange=False)
    draw_wheel_hub_ring(d, 284.0, 178.0, "MR2_608", is_motor_flange=False)
    draw_wheel_hub_ring(d, 328.0, 178.0, "MR3_608", is_motor_flange=False)
    draw_wheel_hub_ring(d, 372.0, 178.0, "MR6_Pass", is_motor_flange=False)

    # Top row (y=214..292): 4x Guide Wheels Ø54 mm (cx=38, 98, 158, 218, cy=254) + 4x Wide Ribs (46x20)
    for cx, nm in [(38.0, "G1_L1"), (98.0, "G1_L2"), (158.0, "G2_L1"), (218.0, "G2_L2")]:
        draw_guide_wheel_disk(d, cx, 254.0, nm)

    # 4x Wide Ribs (46x20) in 2x2 grid at x=260, 314; y=224, 254
    draw_cross_rib(d, 260.0, 224.0, WIDE_GAP, "RibW1")
    draw_cross_rib(d, 314.0, 224.0, WIDE_GAP, "RibW2")
    draw_cross_rib(d, 260.0, 254.0, WIDE_GAP, "RibW3")
    draw_cross_rib(d, 314.0, 254.0, WIDE_GAP, "RibW4")

    # Plus 1x Spare P06 / JGA25 Spacer Ring in remaining top-right pocket (x=370..442)
    draw_wheel_hub_ring(d, 404.0, 248.0, "FH_Spare", is_motor_flange=True)

    issues = d.check_overlaps(SHEET_W, SHEET_H, bleed=BLEED, min_part_gap=3.0)
    assert not issues, f"Sheet 2 issues: {issues}"
    return d


# ==============================================================================
# 7. SHEET 3: 1:1 ASSEMBLY & KINEMATICS (COMPACT 43.6 CM + 3 MOTORS)
# ==============================================================================
def build_assembly_drawing(kin):
    d = Drawing2D("v2_5mm_Assembly_1to1_ACAD2000")
    nodes = kin["nodes_xy"]

    d.add_line("CUT_OUTER", -320.0, R_PIPE, 320.0, R_PIPE)
    d.add_line("CUT_OUTER", -320.0, -R_PIPE, 320.0, -R_PIPE)
    d.add_line("CENTER", -330.0, 0.0, 330.0, 0.0)
    d.add_text("DIM_REF", -315.0, R_PIPE + 10.0, 5.2, "PIPE ID = 250.0 mm | v2 COMPACT 43.6 cm (3x JGA25 MOTORS + J2 SEA)")
    d.add_text("DIM_REF", -315.0, -R_PIPE - 18.0, 5.0, "BOTTOM WALL y=-125 (GUIDE CLEARANCE = 18.0 mm, FOR 1m VERTICAL + 90-DEG BEND)")

    link_names = ["Link A (180)", "Link B (180+MTR)", "Link C (180)", "Link D (180+MTR)"]
    for i in range(4):
        x1, y1 = nodes[i]; x2, y2 = nodes[i + 1]
        ang = math.atan2(y2 - y1, x2 - x1)
        nx, ny = -math.sin(ang) * 17.0, math.cos(ang) * 17.0
        d.add_poly("CUT_INNER", [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], closed=True)
        d.add_line("CENTER", x1, y1, x2, y2)
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        d.add_text("ENGRAVE", mx - 24.0, my + (12.0 if i % 2 == 0 else -18.0), 4.5, link_names[i])

    labels = ["E0 (D54)", "J1 (MTR1+Spring)", "J2 (MTR2+SEA)", "J3 (MTR3+Spring)", "E4 (D54)"]
    for i, (x, y) in enumerate(nodes):
        r_vis = R_GUIDE if i in (0, 4) else D_MAIN_WHEEL / 2.0
        d.add_circle("CUT_OUTER", x, y, r_vis)
        if i not in (0, 4):
            d.add_circle("DIM_REF", x, y, R_MAIN_EFF)
        d.add_circle("CUT_INNER", x, y, AXLE_D / 2.0)
        d.add_circle("CENTER", x, y, BOSS_R)
        d.add_text("ENGRAVE", x - 32.0, y + (55.0 if y > 0 else -64.0), 4.8, labels[i])

    d.add_line("DIM_REF", -305.0, -R_PIPE, -305.0, R_PIPE)
    d.add_text("DIM_REF", -300.0, 5.0, 5.5, "ID 250.0")

    x_min = nodes[0][0] - R_GUIDE
    x_max = nodes[-1][0] + R_GUIDE
    d.add_line("DIM_REF", x_min, -162.0, x_max, -162.0)
    d.add_line("DIM_REF", x_min, nodes[0][1], x_min, -170.0)
    d.add_line("DIM_REF", x_max, nodes[-1][1], x_max, -170.0)
    d.add_text("DIM_REF", -135.0, -180.0, 6.0, f"OVERALL LENGTH = {kin['overall_length_mm']} mm (L=180x4, ALPHA={kin['bracing_angle_deg']} deg)")

    # End Section View (YZ Plane at J2 showing -Z JGA25 Motor & +Z SEA Servo)
    cx_end, cy_end = 475.0, 0.0
    d.add_circle("CUT_OUTER", cx_end, cy_end, R_PIPE)
    d.add_line("CENTER", cx_end - 135.0, cy_end, cx_end + 135.0, cy_end)
    d.add_line("CENTER", cx_end, cy_end - 135.0, cx_end, cy_end + 135.0)
    d.add_text("ENGRAVE", cx_end - 115.0, R_PIPE + 12.0, 5.0, "END SECTION (3-MOTOR + SEA)")

    # Lower wheel J2 + frames + Motor (-Z) + SEA/Servo (+Z)
    d.add_rect("CUT_OUTER", cx_end - 5.0, -125.0, 10.0, 100.0)
    d.add_rect("CUT_INNER", cx_end - 17.5, -97.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 12.5, -97.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end - 23.0, -97.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 18.0, -97.0, 5.0, 44.0)
    # JGA25-370 Motor on -Z (z = -23..-75, Ø25)
    d.add_rect("DIM_REF", cx_end - 75.0, -87.5, 52.0, 25.0)
    d.add_text("DIM_REF", cx_end - 76.0, -102.0, 4.0, "JGA25 MTR")
    # SEA + Servo on +Z
    d.add_rect("DIM_REF", cx_end + 23.0, -97.0, 18.0, 44.0)
    d.add_rect("DIM_REF", cx_end + 41.0, -85.0, 25.0, 28.0)
    d.add_text("DIM_REF", cx_end + 22.0, -112.0, 4.0, "SEA+SERVO")
    d.add_text("DIM_REF", cx_end - 110.0, -148.0, 4.6, f"MTR CLR={kin['jga25_motor_radial_clearance_mm']}mm | SERVO CLR={kin['servo_radial_clearance_mm']}mm")

    # Upper wheel J1 + Motor #1 on -Z
    d.add_rect("CUT_OUTER", cx_end - 5.0, 25.0, 10.0, 100.0)
    d.add_rect("CUT_INNER", cx_end - 23.0, 53.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 18.0, 53.0, 5.0, 44.0)
    d.add_rect("DIM_REF", cx_end - 75.0, 62.5, 52.0, 25.0)
    d.add_text("DIM_REF", cx_end - 115.0, 148.0, 4.6, f"BOSS CLR={kin['boss_radial_clearance_mm']}mm")
    return d


def run_acad(scr_path):
    res = subprocess.run([ACAD_EXE, "/s", str(scr_path), "/l", "zh-CN"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    return res.returncode


def main():
    kin = verify_kinematics()
    (OUT_DIR / "kinematics_report_5mm.json").write_text(json.dumps(kin, indent=2, ensure_ascii=False), encoding="utf-8")
    print("KINEMATICS v2 COMPACT OK:", json.dumps(kin, ensure_ascii=False))

    jobs = [
        (build_sheet1(), "01_AIRo250_5mm_Sheet1_450x300_ACAD2000", (-12, 462), (-12, 318), (13.5, 9.2)),
        (build_sheet2(), "02_AIRo250_5mm_Sheet2_450x300_ACAD2000", (-12, 462), (-12, 318), (13.5, 9.2)),
        (build_assembly_drawing(kin), "03_AIRo250_5mm_Assembly_1to1_ACAD2000", (-350, 650), (-205, 195), (16, 6.8)),
    ]

    results = []
    for drv, stem, xlim, ylim, fsz in jobs:
        dwg = OUT_DIR / f"{stem}.dwg"
        dxf = OUT_DIR / f"{stem}.dxf"
        scr = OUT_DIR / f"{stem}.scr"
        png = OUT_DIR / f"{stem}_preview.png"
        for p in (dwg, dxf):
            if p.exists(): p.unlink()
        scr.write_text(drv.to_acad_script(dwg, dxf), encoding="ascii")
        rc = run_acad(scr)
        assert dwg.exists() and dwg.stat().st_size > 10000
        assert dxf.exists() and dxf.stat().st_size > 10000
        dwg_hdr = dwg.read_bytes()[:6].decode("ascii", errors="ignore")
        dxf_txt = dxf.read_text(encoding="latin1", errors="ignore")[:2000]
        assert dwg_hdr == "AC1015", f"Expected AC1015 in {dwg}, got {dwg_hdr}"
        assert "AC1015" in dxf_txt
        drv.render_png(png, f"AIRo-250-LC v2 Compact 43.6cm (5mm, ACAD2000, 6mm Bleed) | {stem}", xlim, ylim, figsize=fsz)
        results.append({"name": stem, "cad_hdr": dwg_hdr, "dwg_bytes": dwg.stat().st_size, "dxf_bytes": dxf.stat().st_size, "entities": len(drv.entities)})
        print(f"GENERATED {stem} [{dwg_hdr}]: DWG={dwg.stat().st_size} B, DXF={dxf.stat().st_size} B, ENTITIES={len(drv.entities)}")

    (OUT_DIR / "generation_summary_5mm.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("ALL v2 COMPACT AUTOCAD 2000 DRAWINGS GENERATED & VERIFIED!")


if __name__ == "__main__":
    main()
