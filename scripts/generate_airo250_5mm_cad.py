# -*- coding: utf-8 -*-
"""
AIRo-250-LC (5 mm Basswood Edition, 2x 450x300 mm Sheets)
Strictly compliant with GAFA Experimental Teaching Center Laser-Cutting Rules:
  - CAD format: AutoCAD 2000 (.dwg AND .dxf V 2000)
  - Unit: Millimeters (mm, INSUNITS=4)
  - Bleed margin: >= 6.0 mm inset from all 4 edges of 450x300 mm board (zero edge-hugging!)
  - Lineweight: 0.00 mm (finest hairline)
  - Also exports closed-manifold binary STL for Bambu Lab TPU 95A 6mm SEA Elastomer!
"""

import math
import json
import struct
import subprocess
from pathlib import Path
from shapely.geometry import box
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle as MplCircle
from matplotlib.lines import Line2D

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS FOR 5.0 MM BASSWOOD (ALL IN MM)
# ==============================================================================
PIPE_ID = 250.0
R_PIPE = PIPE_ID / 2.0        # 125.0 mm
SHEET_T = 5.0                 # 5.0 mm basswood plywood
SHEET_W = 450.0
SHEET_H = 300.0
BLEED = 6.0                   # >= 6.0 mm bleed margin on all 4 sides!

L_LINK = 220.0                # Center-to-center link length (all 4 links)
D_MAIN_WHEEL = 98.0           # Laser-cut OD 98 mm (+1mm silicone grip tape -> 100 mm)
R_MAIN_EFF = 50.0
D_GUIDE_WHEEL = 60.0          # End guide wheels OD 60 mm
R_GUIDE = 30.0

# Frame widths adapted for t = 5.0 mm plates:
# Narrow (Links A & C): inner gap = 25.0 mm -> outer width = 35.0 mm
# Wide   (Links B & D): inner gap = 36.0 mm -> 0.5 mm clearance/side -> outer width = 46.0 mm
NARROW_GAP = 25.0
WIDE_GAP = 36.0

BOSS_R = 22.0                 # Joint boss outer radius (diameter 44 mm)
WAIST_H = 34.0                # Truss beam height (half-height = 17 mm)
AXLE_D = 8.2                  # Main joint axle hole (M8 bolt / Ø8 rod / 608ZZ ID=8)
M3_CLEAR_D = 3.2
BEARING_608_D = 22.0          # Standard 608ZZ bearing OD
SPRING_LEG_D = 2.6            # Torsion spring leg anchor hole

# Standard 20-35kg Servo (MG996R / DS3218 / DS3235)
SERVO_W = 40.8
SERVO_H = 20.4
SERVO_HOLE_DX = 49.5
SERVO_HOLE_DY = 10.0

OUT_DIR = Path(r"D:\AIRo250_LaserCAD_5mm")
OUT_DIR.mkdir(parents=True, exist_ok=True)
ACAD_EXE = r"D:\AutoCAD 2027\accoreconsole.exe"


# ==============================================================================
# 2. KINEMATICS & 3D PIPE WALL CLEARANCE VERIFICATION (5 MM STACK)
# ==============================================================================
def verify_kinematics():
    y_j1 = R_PIPE - R_MAIN_EFF         # +75.0
    y_j2 = -R_PIPE + R_MAIN_EFF        # -75.0
    y_j3 = R_PIPE - R_MAIN_EFF         # +75.0
    y_e0 = -85.0
    y_e4 = -85.0

    dy_in = y_j1 - y_j2
    dx_in = math.sqrt(L_LINK**2 - dy_in**2)
    alpha_in = math.degrees(math.asin(dy_in / L_LINK))

    dy_out = y_j1 - y_e0
    dx_out = math.sqrt(L_LINK**2 - dy_out**2)
    alpha_out = math.degrees(math.asin(dy_out / L_LINK))

    xs = [0.0, dx_out, dx_out + dx_in, dx_out + 2 * dx_in, 2 * dx_out + 2 * dx_in]
    x_mid = xs[2]
    xs = [x - x_mid for x in xs]
    ys = [y_e0, y_j1, y_j2, y_j3, y_e4]

    z_wide_out = WIDE_GAP / 2.0 + SHEET_T         # 23.0 mm
    y_wall_at_wide = math.sqrt(R_PIPE**2 - z_wide_out**2)
    boss_clearance = y_wall_at_wide - (abs(y_j1) + BOSS_R)

    z_servo_outer = z_wide_out + 18.0 + 25.0      # 66.0 mm
    y_wall_at_servo = math.sqrt(R_PIPE**2 - z_servo_outer**2)
    servo_clearance = y_wall_at_servo - (abs(y_j2) + 12.0)

    total_len = (xs[-1] - xs[0]) + D_GUIDE_WHEEL
    info = {
        "edition": "5mm_basswood_2x_450x300mm_ACAD2000_Bleed6mm",
        "cad_version": "AutoCAD 2000 (DWG & DXF)",
        "unit": "mm",
        "bleed_margin_mm": BLEED,
        "sheet_thickness_mm": SHEET_T,
        "sheet_size_mm": [SHEET_W, SHEET_H],
        "pipe_id_mm": PIPE_ID,
        "link_length_mm": L_LINK,
        "bracing_angle_deg": round(alpha_in, 2),
        "outer_link_angle_deg": round(alpha_out, 2),
        "overall_length_mm": round(total_len, 1),
        "nodes_xy": [(round(x, 2), round(y, 2)) for x, y in zip(xs, ys)],
        "narrow_inner_outer_mm": [NARROW_GAP, NARROW_GAP + 2 * SHEET_T],
        "wide_inner_outer_mm": [WIDE_GAP, WIDE_GAP + 2 * SHEET_T],
        "wheel_stack_mm": 2 * SHEET_T,
        "boss_radial_clearance_mm": round(boss_clearance, 2),
        "servo_radial_clearance_mm": round(servo_clearance, 2),
        "guide_bottom_clearance_mm": round(R_PIPE - (abs(y_e0) + R_GUIDE), 2),
    }
    assert boss_clearance > 15.0
    assert servo_clearance > 10.0
    return info


# ==============================================================================
# 3. 2D DRAWING ENGINE (AUTOCAD 2000 FORMAT + BLEED CHECK + MATPLOTLIB QA)
# ==============================================================================
class Drawing2D:
    def __init__(self, name):
        self.name = name
        self.entities = []
        self.part_bboxes = []  # (label, shapely box of TRUE cut geometry + 1mm clearance)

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
        """Register exact cut outer bounds (no extra inflation so bleed check is exact)."""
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
        lines = [
            "OSMODE 0",
            "ORTHOMODE 0",
            "GRIDMODE 0",
            "INSUNITS 4",
            "LWDEFAULT 0",
        ]
        # Layers with 0.00 mm hairline lineweight
        for lname, color in [
            ("CUT_INNER", 5),
            ("CUT_OUTER", 1),
            ("ENGRAVE", 7),
            ("DIM_REF", 3),
            ("SHEET_FRAME", 8),
            ("BLEED_FRAME", 2),
            ("CENTER", 6),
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
        # School requirement: AutoCAD 2000 version for BOTH .dwg and .dxf!
        lines.append(f"_SAVEAS 2000 {dwg_2000_path}")
        lines.append(f"_DXFOUT {dxf_2000_path} V 2000 16")
        return "\n".join(lines) + "\n"

    def render_png(self, png_path, title, xlim, ylim, figsize=(14, 9.5)):
        color_map = {
            "CUT_INNER": "#1D4ED8",
            "CUT_OUTER": "#DC2626",
            "ENGRAVE": "#0F172A",
            "DIM_REF": "#059669",
            "SHEET_FRAME": "#64748B",
            "BLEED_FRAME": "#D97706",
            "CENTER": "#9333EA",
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
                    xs.append(xs[0])
                    ys.append(ys[0])
                ax.plot(xs, ys, color=c, linewidth=lw, linestyle=ls)
            elif t == "text":
                ax.text(e["x"], e["y"], e["text"], fontsize=max(5.5, e["h"] * 1.45), color=c,
                        rotation=e["rot"], family="monospace", va="bottom", ha="left")

        ax.set_aspect("equal", "box")
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.grid(True, linestyle=":", linewidth=0.45, color="#CBD5E1")
        ax.set_xlabel("X (mm)", fontsize=10)
        ax.set_ylabel("Y (mm)", fontsize=10)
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
# 4. PART GENERATORS (5.0 MM BASSWOOD EDITION)
# ==============================================================================
def draw_truss_link(d: Drawing2D, ox, oy, label, link_type, plate_idx=1):
    L = L_LINK
    R = BOSS_R
    H = WAIST_H / 2.0

    pts = []
    ang_meet = math.degrees(math.asin(H / R))
    a_r_start = -(180.0 - ang_meet)
    a_r_end = 180.0 - ang_meet
    for i in range(25):
        a = math.radians(a_r_start + (a_r_end - a_r_start) * i / 24.0)
        pts.append((ox + L + R * math.cos(a), oy + R * math.sin(a)))
    for i in range(25):
        a = math.radians(ang_meet + (360.0 - 2 * ang_meet) * i / 24.0)
        pts.append((ox + R * math.cos(a), oy + R * math.sin(a)))
    d.add_poly("CUT_OUTER", pts, closed=True)

    d.add_circle("CUT_INNER", ox, oy, AXLE_D / 2.0)
    d.add_circle("CUT_INNER", ox + L, oy, AXLE_D / 2.0)

    # 5.0 x 10.0 mm mortise cross-rib slots & dual M3 standoff holes at x = 52 and L - 52
    for sx in (52.0, L - 52.0):
        d.add_circle("CUT_INNER", ox + sx, oy + 11.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + sx, oy - 11.0, M3_CLEAR_D / 2.0)
        d.add_rect("CUT_INNER", ox + sx - SHEET_T / 2.0, oy - 5.0, SHEET_T, 10.0, fillet=0.4)

    rib_top = H - 5.5
    rib_bot = -(H - 5.5)
    bays = [
        [(63, rib_bot), (86, rib_bot), (74.5, rib_top)],
        [(80.5, rib_top), (103.5, rib_top), (92, rib_bot)],
        [(98, rib_bot), (121, rib_bot), (109.5, rib_top)],
        [(115.5, rib_top), (138.5, rib_top), (127, rib_bot)],
        [(133, rib_bot), (157, rib_bot), (145, rib_top)],
    ]
    for tri in bays:
        d.add_poly("CUT_INNER", [(ox + px, oy + py) for px, py in tri], closed=True)

    if link_type != "B":
        for tx in (36.0, L - 36.0):
            d.add_circle("CUT_INNER", ox + tx, oy + 11.5, M3_CLEAR_D / 2.0)
            d.add_circle("CUT_INNER", ox + tx, oy - 11.5, M3_CLEAR_D / 2.0)
    else:
        d.add_circle("CUT_INNER", ox + 36.0, oy + 11.5, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + 36.0, oy - 11.5, M3_CLEAR_D / 2.0)

    if link_type == "B":
        d.add_slot_arc("CUT_INNER", ox, oy, 15.0, 3.3, 155.0, 205.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "C":
        d.add_circle("CUT_INNER", ox, oy + 15.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox, oy - 15.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox - 15.0, oy, M3_CLEAR_D / 2.0)
    elif link_type == "D":
        d.add_slot_arc("CUT_INNER", ox, oy, 15.0, 3.3, 155.0, 205.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "A":
        d.add_circle("CUT_INNER", ox - 14.0, oy + 6.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox - 14.0, oy - 6.0, M3_CLEAR_D / 2.0)

    if link_type == "A":
        d.add_circle("CUT_INNER", ox + L, oy + 15.0, M3_CLEAR_D / 2.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + L + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "B":
        d.add_slot_arc("CUT_INNER", ox + L, oy, 15.0, 3.4, -32.0, 32.0)
        d.add_slot_arc("CUT_INNER", ox + L, oy, 15.0, 3.4, 148.0, 212.0)
        for dx, dy in [(-26.0, 12.5), (-26.0, -12.5), (-40.0, 12.5), (-40.0, -12.5)]:
            d.add_circle("CUT_INNER", ox + L + dx, oy + dy, M3_CLEAR_D / 2.0)
    elif link_type == "C":
        d.add_circle("CUT_INNER", ox + L, oy + 15.0, M3_CLEAR_D / 2.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + L + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "D":
        d.add_circle("CUT_INNER", ox + L + 14.0, oy + 6.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + L + 14.0, oy - 6.0, M3_CLEAR_D / 2.0)

    d.add_text("ENGRAVE", ox + 66.0, oy + 12.8, 3.0, f"{label}-{plate_idx}")
    d.register_bbox(f"{label}-{plate_idx}", ox - R, oy - R, ox + L + R, oy + R)


def draw_sea_spider_hub(d: Drawing2D, cx, cy, label, mode="input"):
    """
    Upgraded Captive Pin-and-Silicone-Sleeve SEA (Zero-Backlash, 5 mm Basswood):
      - mode='input' (P06): 4-slot drive wheel (OD 44 mm) with 4 exact 8.0 mm wide U-slots at R=15 mm
        (0/90/180/270 deg) that snugly capture 4x OD 8mm x ID 3mm silicone tubes sleeved onto P08's M3 pins!
        Center mounts to standard 25T round servo horn (4x M3 on R=7 mm at 45/135/225/315 deg).
      - mode='output' (P08): Solid Ø44 mm driven disk with 4x M3 pin holes at R=15 mm (0/90/180/270 deg).
        2 pins (0/180) pass through Link B's ±32° arc slots into Link C; all 4 pins stick out +Z 8 mm
        carrying 4x captive OD 8mm x ID 3mm silicone tube sleeves inside P06's 4 slots!
    """
    R_out = 22.0
    if mode == "input":
        # 4 lobes of 59 deg each (centered at 45/135/225/315) -> 4 open slots of 31 deg (exact 8.02 mm at R=15!)
        # Slot bottom radius R_in = 10.8 mm (clears OD 8mm sleeve centered at R=15 -> inner edge at R=11.0 mm!)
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
        # 4x M3 servo horn holes at 45/135/225/315 deg (right in solid lobes!)
        for deg in (45, 135, 225, 315):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 7.0 * math.cos(a), cy + 7.0 * math.sin(a), M3_CLEAR_D / 2.0)
    else:
        # Solid Ø44 mm driven pin-carrier disk (strongest possible geometry!)
        d.add_circle("CUT_OUTER", cx, cy, R_out)
        d.add_circle("CUT_INNER", cx, cy, AXLE_D / 2.0)
        for deg in (0, 90, 180, 270):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 15.0 * math.cos(a), cy + 15.0 * math.sin(a), M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", cx - 8.0, cy - 11.5, 2.2, label)
    d.register_bbox(label, cx - R_out, cy - R_out, cx + R_out, cy + R_out)


def elastomer_profile_pts(cx=0.0, cy=0.0):
    R_out, R_in = 21.5, 10.5
    pts = []
    for k in range(8):
        base = k * 45.0 + 22.5
        a_s, a_e, a_next_s = base - 11.5, base + 11.5, (k + 1) * 45.0 + 22.5 - 11.5
        for i in range(5):
            a = math.radians(a_s + (a_e - a_s) * i / 4.0)
            pts.append((cx + R_out * math.cos(a), cy + R_out * math.sin(a)))
        for i in range(5):
            a = math.radians(a_e + (a_next_s - a_e) * i / 4.0)
            pts.append((cx + R_in * math.cos(a), cy + R_in * math.sin(a)))
    return pts


def draw_sea_elastomer(d: Drawing2D, cx, cy, label):
    d.add_poly("CUT_OUTER", elastomer_profile_pts(cx, cy), closed=True)
    d.add_circle("CUT_INNER", cx, cy, 5.5)
    d.add_text("ENGRAVE", cx - 14.0, cy - 26.5, 2.6, label)
    d.register_bbox(label, cx - 21.5, cy - 21.5, cx + 21.5, cy + 21.5)


def export_elastomer_stl(stl_path, thickness=6.0):
    """Export closed-manifold binary STL of 6 mm thick 8-lobe TPU 95A SEA Elastomer for Bambu Lab 3D printer."""
    outer = elastomer_profile_pts(0.0, 0.0)
    n = len(outer)
    # Create matching inner circle with same vertex count n (aligned by angle) so annulus strips are 100% manifold quads!
    r_in = 5.5
    inner = []
    for ox, oy in outer:
        ang = math.atan2(oy, ox)
        inner.append((r_in * math.cos(ang), r_in * math.sin(ang)))

    tris = []
    def add_tri(p0, p1, p2):
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        tris.append(((nx / mag, ny / mag, nz / mag), p0, p1, p2))

    z0, z1 = 0.0, thickness
    for i in range(n):
        j = (i + 1) % n
        o0b, o1b = (outer[i][0], outer[i][1], z0), (outer[j][0], outer[j][1], z0)
        o0t, o1t = (outer[i][0], outer[i][1], z1), (outer[j][0], outer[j][1], z1)
        i0b, i1b = (inner[i][0], inner[i][1], z0), (inner[j][0], inner[j][1], z0)
        i0t, i1t = (inner[i][0], inner[i][1], z1), (inner[j][0], inner[j][1], z1)
        # Outer wall (outward normal)
        add_tri(o0b, o1b, o1t)
        add_tri(o0b, o1t, o0t)
        # Inner bore wall (inward normal toward center)
        add_tri(i0b, i1t, i1b)
        add_tri(i0b, i0t, i1t)
        # Top cap (+Z normal)
        add_tri(i0t, o0t, o1t)
        add_tri(i0t, o1t, i1t)
        # Bottom cap (-Z normal)
        add_tri(i0b, o1b, o0b)
        add_tri(i0b, i1b, o1b)

    buf = bytearray(b"AIRo-250 SEA 8-Lobe Elastomer TPU95A 6mm | mm".ljust(80, b" "))
    buf += struct.pack("<I", len(tris))
    for nrm, p0, p1, p2 in tris:
        buf += struct.pack("<12fH", *nrm, *p0, *p1, *p2, 0)
    Path(stl_path).write_bytes(buf)
    return len(tris)


def draw_servo_mount_plate(d: Drawing2D, cx, cy, label):
    x0, x1 = cx - 50.0, cx + 24.0
    y0, y1 = cy - 21.0, cy + 21.0
    d.add_rect("CUT_OUTER", x0, y0, x1 - x0, y1 - y0, fillet=6.0)
    d.add_rect("CUT_INNER", cx - 10.25 - SERVO_W / 2.0, cy - SERVO_H / 2.0, SERVO_W, SERVO_H, fillet=1.0)
    for sx in (cx - 10.25 - SERVO_HOLE_DX / 2.0, cx - 10.25 + SERVO_HOLE_DX / 2.0):
        for sy in (cy - SERVO_HOLE_DY / 2.0, cy + SERVO_HOLE_DY / 2.0):
            d.add_circle("CUT_INNER", sx, sy, M3_CLEAR_D / 2.0)
    for dx, dy in [(-26.0, 12.5), (-26.0, -12.5), (-40.0, 12.5), (-40.0, -12.5)]:
        d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", x0 + 4.0, y1 - 5.2, 2.5, label)
    d.register_bbox(label, x0, y0, x1, y1)


def draw_as5600_mount(d: Drawing2D, cx, cy, label):
    x0, x1 = cx - 49.0, cx + 17.0
    y0, y1 = cy - 19.0, cy + 19.0
    d.add_rect("CUT_OUTER", x0, y0, x1 - x0, y1 - y0, fillet=5.0)
    for dx, dy in [(-26.0, 12.5), (-26.0, -12.5), (-40.0, 12.5), (-40.0, -12.5)]:
        d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)
    for dx in (-9.0, 9.0):
        for dy in (-9.0, 9.0):
            d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)
    d.add_circle("CUT_INNER", cx, cy, 3.0)
    d.add_text("ENGRAVE", x0 + 4.0, y1 - 5.0, 2.4, label)
    d.register_bbox(label, x0, y0, x1, y1)


def draw_j2_lock_bar(d: Drawing2D, ox, oy, label):
    w, h = 104.0, 16.0
    d.add_rect("CUT_OUTER", ox, oy, w, h, fillet=7.5)
    d.add_circle("CUT_INNER", ox + 10.0, oy + h / 2.0, M3_CLEAR_D / 2.0)
    for dist in (64.0, 72.0, 76.1, 84.0):
        d.add_circle("CUT_INNER", ox + 10.0 + dist, oy + h / 2.0, M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", ox + 17.0, oy + 6.2, 2.4, label)
    d.register_bbox(label, ox, oy, ox + w, oy + h)


def draw_kerf_coupon_5mm(d: Drawing2D, ox, oy, label):
    w, h = 112.0, 46.0
    d.add_rect("CUT_OUTER", ox, oy, w, h, fillet=4.0)
    slots = [4.85, 4.95, 5.00, 5.05, 5.15]
    for i, sw in enumerate(slots):
        sx = ox + 8.0 + i * 14.5
        d.add_rect("CUT_INNER", sx, oy + 5.0, sw, 11.0, fillet=0.3)
        d.add_text("ENGRAVE", sx - 0.5, oy + 17.5, 2.0, f"{sw:.2f}")
    m3s = [3.0, 3.1, 3.2, 3.3, 3.4]
    for i, dia in enumerate(m3s):
        hx = ox + 11.0 + i * 13.5
        d.add_circle("CUT_INNER", hx, oy + 32.0, dia / 2.0)
        d.add_text("ENGRAVE", hx - 2.5, oy + 36.0, 2.0, f"{dia:.1f}")
    d.add_circle("CUT_INNER", ox + 94.0, oy + 25.0, 22.0 / 2.0)
    d.add_text("ENGRAVE", ox + 86.0, oy + 37.5, 2.1, "608 D22")
    d.add_circle("CUT_INNER", ox + 94.0, oy + 8.0, 8.2 / 2.0)
    d.add_text("ENGRAVE", ox + 80.0, oy + 6.0, 2.0, "D8.2")
    d.add_text("ENGRAVE", ox + 6.0, oy + 41.0, 2.3, label)
    d.register_bbox(label, ox, oy, ox + w, oy + h)


def draw_main_wheel_disk(d: Drawing2D, cx, cy, label):
    R = D_MAIN_WHEEL / 2.0  # 49.0 mm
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
            pts.append((cx + 41.0 * math.cos(a), cy + 41.0 * math.sin(a)))
        for i in range(9):
            a = math.radians(a2 - (a2 - a1) * i / 8.0)
            pts.append((cx + 23.0 * math.cos(a), cy + 23.0 * math.sin(a)))
        d.add_poly("CUT_INNER", pts, closed=True)
    d.add_text("ENGRAVE", cx - 8.5, cy - 46.5, 2.6, label)
    d.register_bbox(label, cx - R, cy - R, cx + R, cy + R)


def draw_guide_wheel_disk(d: Drawing2D, cx, cy, label):
    R = D_GUIDE_WHEEL / 2.0  # 30.0 mm
    d.add_circle("CUT_OUTER", cx, cy, R)
    d.add_circle("CUT_INNER", cx, cy, BEARING_608_D / 2.0)
    for k in range(4):
        a = math.radians(k * 90.0)
        d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)
        a2 = math.radians(k * 90.0 + 45.0)
        d.add_circle("CUT_INNER", cx + 19.5 * math.cos(a2), cy + 19.5 * math.sin(a2), 4.8)
    d.add_text("ENGRAVE", cx - 7.5, cy - 28.0, 2.4, label)
    d.register_bbox(label, cx - R, cy - R, cx + R, cy + R)


def draw_retainer_ring(d: Drawing2D, cx, cy, label, n_holes=6):
    R = 19.0
    d.add_circle("CUT_OUTER", cx, cy, R)
    d.add_circle("CUT_INNER", cx, cy, 7.0)
    for k in range(n_holes):
        a = math.radians(k * (360.0 / n_holes))
        d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", cx - 5.5, cy - 12.2, 2.1, label)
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
# 5. SHEET 1 (450 x 300 mm, t=5.0mm, BLEED >= 6 mm): 6x LINKS + W1 + SEA
# ==============================================================================
def build_sheet1():
    d = Drawing2D("5mm_Sheet1_450x300_ACAD2000")
    # Board outer frame (450x300) + 6mm Bleed Safe Area (438x288) on non-cutting ref layers
    d.add_rect("SHEET_FRAME", 0, 0, SHEET_W, SHEET_H)
    d.add_rect("BLEED_FRAME", BLEED, BLEED, SHEET_W - 2 * BLEED, SHEET_H - 2 * BLEED)
    d.add_text("DIM_REF", 8.0, SHEET_H + 3.0, 3.5, "AIRo-250-LC (t=5.0mm) SHEET 1/2 [450x300mm, 6mm BLEED, ACAD 2000]")

    # 6 Link Plates on left (ox=30 -> x=8..272, y=29..271 -> y=7..293 -> >= 7mm bleed everywhere, 4.4mm gap!)
    ys = [29.0, 77.4, 125.8, 174.2, 222.6, 271.0]
    draw_truss_link(d, 30.0, ys[0], "P01_LinkA_N", "A", 1)
    draw_truss_link(d, 30.0, ys[1], "P01_LinkA_N", "A", 2)
    draw_truss_link(d, 30.0, ys[2], "P02_LinkB_W_SEA", "B", 1)
    draw_truss_link(d, 30.0, ys[3], "P02_LinkB_W_SEA", "B", 2)
    draw_truss_link(d, 30.0, ys[4], "P03_LinkC_N", "C", 1)
    draw_truss_link(d, 30.0, ys[5], "P03_LinkC_N", "C", 2)

    # Wheel 1 (2x Ø98 mm) stacked vertically: cx=328, cy=58 (y=9..107) and cy=162 (y=113..211)
    draw_main_wheel_disk(d, 328.0, 58.0, "W1_L1")
    draw_main_wheel_disk(d, 328.0, 162.0, "W1_L2")

    # Top-right: P09 Servo Mount (74x42, x=280..354, y=248..290) & P10 AS5600 Mount (66x38, x=374..440, y=250..288)
    draw_servo_mount_plate(d, 330.0, 269.0, "P09_ServoMnt")
    draw_as5600_mount(d, 423.0, 269.0, "P10_AS5600")

    # Far-right column (cx=416 -> x=394..438, right bleed = 12mm!): SEA In, SEA Out, MR1, MR2
    draw_sea_spider_hub(d, 416.0, 32.0, "P06_SEA_In", mode="input")
    draw_sea_spider_hub(d, 416.0, 82.0, "P08_SEA_Out", mode="output")
    draw_retainer_ring(d, 416.0, 132.0, "MR1", n_holes=6)
    draw_retainer_ring(d, 416.0, 178.0, "MR2", n_holes=6)

    issues = d.check_overlaps(SHEET_W, SHEET_H, bleed=BLEED, min_part_gap=3.0)
    assert not issues, f"Sheet 1 issues: {issues}"
    return d


# ==============================================================================
# 6. SHEET 2 (450 x 300 mm, t=5.0mm, BLEED >= 6 mm): 2x LINKS + W2/W3 + GUIDES + RIBS + P00
# ==============================================================================
def build_sheet2():
    d = Drawing2D("5mm_Sheet2_450x300_ACAD2000")
    d.add_rect("SHEET_FRAME", 0, 0, SHEET_W, SHEET_H)
    d.add_rect("BLEED_FRAME", BLEED, BLEED, SHEET_W - 2 * BLEED, SHEET_H - 2 * BLEED)
    d.add_text("DIM_REF", 8.0, SHEET_H + 3.0, 3.5, "AIRo-250-LC (t=5.0mm) SHEET 2/2 [450x300mm, 6mm BLEED, ACAD 2000]")

    # Bottom-left: remaining 2 Link D plates (ox=30, y=30, 78 -> spans x=8..272, y=8..100)
    draw_truss_link(d, 30.0, 30.0, "P04_LinkD_W", "D", 1)
    draw_truss_link(d, 30.0, 78.0, "P04_LinkD_W", "D", 2)

    # Bottom-right (x=278..442, y=8..100): P00 Kerf Coupon (112x46) + 2x LockBar (104x16) + 4x Narrow Ribs (35x20)
    draw_kerf_coupon_5mm(d, 278.0, 52.0, "P00_5MM_CUT_FIRST")
    draw_j2_lock_bar(d, 278.0, 29.0, "P11_LockBar1")
    draw_j2_lock_bar(d, 278.0, 8.0, "P11_LockBar2")
    draw_cross_rib(d, 398.0, 8.0, NARROW_GAP, "RibN1")
    draw_cross_rib(d, 398.0, 32.0, NARROW_GAP, "RibN2")
    draw_cross_rib(d, 398.0, 56.0, NARROW_GAP, "RibN3")
    draw_cross_rib(d, 398.0, 80.0, NARROW_GAP, "RibN4")

    # Middle row (y=107..205): 4x Main Wheel Ø98 (x=9..419 -> left bleed 9mm, right bleed 31mm!)
    for cx, nm in [(58.0, "W2_L1"), (162.0, "W2_L2"), (266.0, "W3_L1"), (370.0, "W3_L2")]:
        draw_main_wheel_disk(d, cx, 156.0, nm)

    # Top row (y=212..292):
    # Left 4x Guide Wheels Ø60 (cx=38, 102, 166, 230, cy=254 -> x=8..260, y=224..284 -> bleed >= 8mm!)
    for cx, nm in [(38.0, "G1_L1"), (102.0, "G1_L2"), (166.0, "G2_L1"), (230.0, "G2_L2")]:
        draw_guide_wheel_disk(d, cx, 254.0, nm)

    # 4x Wide Ribs (46x20) in 2x2 grid: x=266, 316; y=226, 252 (spans x=266..362, y=226..272)
    draw_cross_rib(d, 266.0, 226.0, WIDE_GAP, "RibW1")
    draw_cross_rib(d, 316.0, 226.0, WIDE_GAP, "RibW2")
    draw_cross_rib(d, 266.0, 252.0, WIDE_GAP, "RibW3")
    draw_cross_rib(d, 316.0, 252.0, WIDE_GAP, "RibW4")

    # Remaining 4x Main Retainer Rings (Ø38 -> R=19): 2x2 grid at cx=384, 424; cy=231, 272
    # Check bounds: x in [365, 443] (right bleed=7mm!), y in [212, 291] (top bleed=9mm!), gap to W3_L2(top=205) = 7mm!
    draw_retainer_ring(d, 384.0, 231.0, "MR3", n_holes=6)
    draw_retainer_ring(d, 424.0, 231.0, "MR4", n_holes=6)
    draw_retainer_ring(d, 384.0, 272.0, "MR5", n_holes=6)
    draw_retainer_ring(d, 424.0, 272.0, "MR6", n_holes=6)

    issues = d.check_overlaps(SHEET_W, SHEET_H, bleed=BLEED, min_part_gap=2.0)
    assert not issues, f"Sheet 2 issues: {issues}"
    return d


# ==============================================================================
# 7. SHEET 3: 1:1 ASSEMBLY & KINEMATICS (5 MM STACK, ACAD 2000)
# ==============================================================================
def build_assembly_drawing(kin):
    d = Drawing2D("5mm_Assembly_Kinematics")
    nodes = kin["nodes_xy"]

    d.add_line("CUT_OUTER", -400.0, R_PIPE, 400.0, R_PIPE)
    d.add_line("CUT_OUTER", -400.0, -R_PIPE, 400.0, -R_PIPE)
    d.add_line("CENTER", -410.0, 0.0, 410.0, 0.0)
    d.add_text("DIM_REF", -395.0, R_PIPE + 10.0, 5.5, "PIPE ID = 250.0 mm | 5mm BASSWOOD EDITION (ACAD 2000)")
    d.add_text("DIM_REF", -395.0, -R_PIPE - 18.0, 5.2, "BOTTOM WALL y=-125 (GUIDE CLEARANCE = 10.0 mm)")

    link_names = ["Link A (Narrow 25)", "Link B (Wide 36)", "Link C (Narrow 25)", "Link D (Wide 36)"]
    for i in range(4):
        x1, y1 = nodes[i]
        x2, y2 = nodes[i + 1]
        ang = math.atan2(y2 - y1, x2 - x1)
        nx, ny = -math.sin(ang) * 17.0, math.cos(ang) * 17.0
        d.add_poly("CUT_INNER", [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], closed=True)
        d.add_line("CENTER", x1, y1, x2, y2)
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        d.add_text("ENGRAVE", mx - 24.0, my + (12.0 if i % 2 == 0 else -18.0), 4.8, link_names[i])

    labels = ["E0 (Guide D60)", "J1 (Passive)", "J2 (ACTIVE SEA)", "J3 (Passive)", "E4 (Guide D60)"]
    for i, (x, y) in enumerate(nodes):
        r_vis = R_GUIDE if i in (0, 4) else D_MAIN_WHEEL / 2.0
        d.add_circle("CUT_OUTER", x, y, r_vis)
        if i not in (0, 4):
            d.add_circle("DIM_REF", x, y, R_MAIN_EFF)
        d.add_circle("CUT_INNER", x, y, AXLE_D / 2.0)
        d.add_circle("CENTER", x, y, BOSS_R)
        d.add_text("ENGRAVE", x - 34.0, y + (56.0 if y > 0 else -66.0), 5.2, labels[i])

    d.add_line("DIM_REF", -385.0, -R_PIPE, -385.0, R_PIPE)
    d.add_text("DIM_REF", -380.0, 5.0, 6.0, "ID 250.0")

    x_min = nodes[0][0] - R_GUIDE
    x_max = nodes[-1][0] + R_GUIDE
    d.add_line("DIM_REF", x_min, -165.0, x_max, -165.0)
    d.add_line("DIM_REF", x_min, nodes[0][1], x_min, -172.0)
    d.add_line("DIM_REF", x_max, nodes[-1][1], x_max, -172.0)
    d.add_text("DIM_REF", -110.0, -182.0, 6.2, f"OVERALL LENGTH = {kin['overall_length_mm']} mm (t=5mm, L=220x4, ALPHA={kin['bracing_angle_deg']} deg)")

    cx_end, cy_end = 560.0, 0.0
    d.add_circle("CUT_OUTER", cx_end, cy_end, R_PIPE)
    d.add_line("CENTER", cx_end - 135.0, cy_end, cx_end + 135.0, cy_end)
    d.add_line("CENTER", cx_end, cy_end - 135.0, cx_end, cy_end + 135.0)
    d.add_text("ENGRAVE", cx_end - 115.0, R_PIPE + 12.0, 5.0, "END SECTION (5mm Z-STACK)")

    d.add_rect("CUT_OUTER", cx_end - 5.0, -125.0, 10.0, 100.0)
    d.add_rect("CUT_INNER", cx_end - 17.5, -97.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 12.5, -97.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end - 23.0, -97.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 18.0, -97.0, 5.0, 44.0)
    d.add_rect("DIM_REF", cx_end + 23.0, -97.0, 18.0, 44.0)
    d.add_rect("DIM_REF", cx_end + 41.0, -85.0, 25.0, 28.0)
    d.add_text("DIM_REF", cx_end + 24.0, -112.0, 4.0, "SEA+SERVO")
    d.add_text("DIM_REF", cx_end - 92.0, -148.0, 4.8, f"SERVO WALL CLR={kin['servo_radial_clearance_mm']}mm")

    d.add_rect("CUT_OUTER", cx_end - 5.0, 25.0, 10.0, 100.0)
    d.add_rect("CUT_INNER", cx_end - 23.0, 53.0, 5.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 18.0, 53.0, 5.0, 44.0)
    d.add_text("DIM_REF", cx_end - 115.0, 148.0, 4.8, f"BOSS WALL CLR={kin['boss_radial_clearance_mm']}mm")
    return d


# ==============================================================================
# 8. SEPARATE SHEET 4: 6 MM POLYURETHANE / TPU ELASTOMER (ACAD 2000 + STL)
# ==============================================================================
def build_elastomer_sheet():
    d = Drawing2D("SEA_Elastomer_PU6mm")
    d.add_rect("SHEET_FRAME", 0, 0, 140.0, 80.0)
    d.add_rect("BLEED_FRAME", BLEED, BLEED, 140.0 - 2 * BLEED, 80.0 - 2 * BLEED)
    d.add_text("DIM_REF", 6.0, 83.0, 3.0, "6mm POLYURETHANE RUBBER (OR USE .STL FOR BAMBU TPU 95A)")
    draw_sea_elastomer(d, 40.0, 40.0, "P07_PU_Star_1")
    draw_sea_elastomer(d, 100.0, 40.0, "P07_PU_Star_2")
    issues = d.check_overlaps(140.0, 80.0, bleed=BLEED, min_part_gap=6.0)
    assert not issues, f"Elastomer issues: {issues}"
    return d


def run_acad(scr_path):
    res = subprocess.run([ACAD_EXE, "/s", str(scr_path), "/l", "zh-CN"], capture_output=True, timeout=45)
    return res.returncode


def main():
    kin = verify_kinematics()
    (OUT_DIR / "kinematics_report_5mm.json").write_text(json.dumps(kin, indent=2, ensure_ascii=False), encoding="utf-8")
    print("KINEMATICS 5MM OK:", json.dumps(kin, ensure_ascii=False))

    jobs = [
        (build_sheet1(), "01_AIRo250_5mm_Sheet1_450x300_ACAD2000", (-12, 462), (-12, 318), (13.5, 9.2)),
        (build_sheet2(), "02_AIRo250_5mm_Sheet2_450x300_ACAD2000", (-12, 462), (-12, 318), (13.5, 9.2)),
        (build_assembly_drawing(kin), "03_AIRo250_5mm_Assembly_1to1_ACAD2000", (-430, 740), (-205, 195), (16, 6.8)),
        (build_elastomer_sheet(), "04_AIRo250_SEA_Elastomer_PU6mm_ACAD2000", (-10, 150), (-10, 96), (8, 5.2)),
    ]

    results = []
    for drv, stem, xlim, ylim, fsz in jobs:
        dwg = OUT_DIR / f"{stem}.dwg"
        dxf = OUT_DIR / f"{stem}.dxf"
        scr = OUT_DIR / f"{stem}.scr"
        png = OUT_DIR / f"{stem}_preview.png"
        for p in (dwg, dxf):
            if p.exists():
                p.unlink()
        scr.write_text(drv.to_acad_script(dwg, dxf), encoding="ascii")
        rc = run_acad(scr)
        assert dwg.exists() and dwg.stat().st_size > 10000, f"DWG missing: {dwg}"
        assert dxf.exists() and dxf.stat().st_size > 10000, f"DXF missing: {dxf}"
        # Verify AutoCAD 2000 header signature AC1015 in both DWG & DXF!
        dwg_hdr = dwg.read_bytes()[:6].decode("ascii", errors="ignore")
        dxf_txt = dxf.read_text(encoding="latin1", errors="ignore")[:2000]
        assert dwg_hdr == "AC1015", f"Expected AC1015 (ACAD 2000) in {dwg}, got {dwg_hdr}"
        assert "AC1015" in dxf_txt, f"Expected AC1015 (ACAD 2000) in {dxf}"
        drv.render_png(png, f"AIRo-250-LC (5mm, ACAD 2000, 6mm Bleed) | {stem}", xlim, ylim, figsize=fsz)
        results.append({
            "name": stem,
            "cad_hdr": dwg_hdr,
            "dwg_bytes": dwg.stat().st_size,
            "dxf_bytes": dxf.stat().st_size,
            "entities": len(drv.entities),
        })
        print(f"GENERATED {stem} [{dwg_hdr}]: DWG={dwg.stat().st_size} B, DXF={dxf.stat().st_size} B, ENTITIES={len(drv.entities)}")

    stl_path = OUT_DIR / "04_AIRo250_SEA_Elastomer_TPU6mm_Bambu.stl"
    n_tris = export_elastomer_stl(stl_path, thickness=6.0)
    print(f"GENERATED STL: {stl_path} ({n_tris} tris, {stl_path.stat().st_size} B)")

    (OUT_DIR / "generation_summary_5mm.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("ALL 4 AUTOCAD 2000 DRAWINGS + BAMBU TPU STL GENERATED & VERIFIED!")


if __name__ == "__main__":
    main()
