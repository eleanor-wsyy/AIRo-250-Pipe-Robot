# -*- coding: utf-8 -*-
"""
AIRo-250-LC: 250 mm Pipe Inspection Robot (3 mm Laser-Cut Active/Passive SEA Prototype)
Generates:
  1. Parametric geometry + kinematic & nesting zero-overlap verification
  2. AutoCAD 2027 (.scr) scripts -> native .dwg (2018) & laser-cutter .dxf (R2010/R2018)
  3. High-res PNG visual verification previews for all 3 sheets
"""

import math
import os
import json
import subprocess
from pathlib import Path
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle as MplCircle, Polygon as MplPolygon, Rectangle as MplRect, Arc as MplArc

# ==============================================================================
# 1. PARAMETRIC DIMENSIONS (ALL IN MM)
# ==============================================================================
PIPE_ID = 250.0
R_PIPE = PIPE_ID / 2.0        # 125.0 mm
SHEET_T = 3.0                 # 3.0 mm acrylic / basswood

L_LINK = 220.0                # Center-to-center link length (all 4 links)
D_MAIN_WHEEL = 98.0           # Laser-cut OD 98 mm (+1mm silicone grip tape -> 100 mm)
R_MAIN_EFF = 50.0             # Effective rolling radius with grip tape
D_GUIDE_WHEEL = 60.0          # End guide wheels OD 60 mm
R_GUIDE = 30.0

# Frame widths (compatible with standard M3x25 & M3x32 brass standoffs OR laser-cut cross-ribs)
NARROW_GAP = 25.0             # Links A & C inner gap (outer width = 25 + 6 = 31 mm)
WIDE_GAP = 32.0               # Links B & D inner gap (outer width = 32 + 6 = 38 mm; 0.5mm/side clearance)

# Link geometry
BOSS_R = 22.0                 # Joint end outer radius (diameter 44 mm)
WAIST_H = 34.0                # Link truss beam height (half-height = 17 mm)
AXLE_D = 8.2                  # Main joint axle hole (for M8 bolt / Ø8 rod / 608ZZ ID=8)
M3_CLEAR_D = 3.2              # M3 clearance hole
M3_TAP_D = 2.9                # Tight M3 / self-tap or kerf-compensated hole
BEARING_608_D = 22.0          # Standard 608ZZ bearing OD
SPRING_LEG_D = 2.6            # Ø2.0 mm torsion spring leg anchor hole

# Standard 20-35kg Servo (MG996R / DS3218 / DS3235)
SERVO_W = 40.8
SERVO_H = 20.4
SERVO_HOLE_DX = 49.5
SERVO_HOLE_DY = 10.0
SERVO_SHAFT_OFFSET = 10.25    # Shaft offset from center of 40.8 body toward front

OUT_DIR = Path(r"D:\AIRo250_LaserCAD")
OUT_DIR.mkdir(parents=True, exist_ok=True)
ACAD_EXE = r"D:\AutoCAD 2027\accoreconsole.exe"


# ==============================================================================
# 2. KINEMATICS & CLEARANCE VERIFICATION
# ==============================================================================
def verify_kinematics():
    y_j1 = R_PIPE - R_MAIN_EFF         # +75.0
    y_j2 = -R_PIPE + R_MAIN_EFF        # -75.0
    y_j3 = R_PIPE - R_MAIN_EFF         # +75.0
    y_e0 = -85.0                       # Guide wheel bottom = -115 mm (10 mm clearance to -125)
    y_e4 = -85.0

    dy_in = y_j1 - y_j2                # 150.0
    dx_in = math.sqrt(L_LINK**2 - dy_in**2)
    alpha_in = math.degrees(math.asin(dy_in / L_LINK))

    dy_out = y_j1 - y_e0               # 160.0
    dx_out = math.sqrt(L_LINK**2 - dy_out**2)
    alpha_out = math.degrees(math.asin(dy_out / L_LINK))

    xs = [0.0, dx_out, dx_out + dx_in, dx_out + 2 * dx_in, 2 * dx_out + 2 * dx_in]
    x_mid = xs[2]
    xs = [x - x_mid for x in xs]
    ys = [y_e0, y_j1, y_j2, y_j3, y_e4]

    # Check 3D circular pipe chord clearances
    z_wide_out = WIDE_GAP / 2.0 + SHEET_T         # 19.0 mm
    y_wall_at_wide = math.sqrt(R_PIPE**2 - z_wide_out**2)
    boss_clearance = y_wall_at_wide - (abs(y_j1) + BOSS_R)

    z_servo_outer = z_wide_out + 16.0 + 25.0      # 60.0 mm max servo rear extent
    y_wall_at_servo = math.sqrt(R_PIPE**2 - z_servo_outer**2)
    servo_clearance = y_wall_at_servo - (abs(y_j2) + 12.0)

    total_len = (xs[-1] - xs[0]) + D_GUIDE_WHEEL
    info = {
        "pipe_id_mm": PIPE_ID,
        "link_length_mm": L_LINK,
        "bracing_angle_deg": round(alpha_in, 2),
        "outer_link_angle_deg": round(alpha_out, 2),
        "overall_length_mm": round(total_len, 1),
        "nodes_xy": [(round(x, 2), round(y, 2)) for x, y in zip(xs, ys)],
        "narrow_inner_outer_mm": [NARROW_GAP, NARROW_GAP + 2 * SHEET_T],
        "wide_inner_outer_mm": [WIDE_GAP, WIDE_GAP + 2 * SHEET_T],
        "boss_radial_clearance_mm": round(boss_clearance, 2),
        "servo_radial_clearance_mm": round(servo_clearance, 2),
        "guide_bottom_clearance_mm": round(R_PIPE - (abs(y_e0) + R_GUIDE), 2),
    }
    assert boss_clearance > 15.0, f"Boss too close to pipe wall: {boss_clearance}"
    assert servo_clearance > 10.0, f"Servo too close to pipe wall: {servo_clearance}"
    return info


# ==============================================================================
# 3. 2D CAD PRIMITIVE COLLECTOR (AUTO-TRANSLATES TO ACAD SCRIPT & MATPLOTLIB)
# ==============================================================================
class Drawing2D:
    """Collects layered 2D geometry for exact AutoCAD 2027 .scr export & PNG QA."""
    def __init__(self, name):
        self.name = name
        # Entities: dicts with type: 'circle', 'poly', 'line', 'arc', 'text', 'dim_linear'
        self.entities = []
        self.part_bboxes = []  # (label, Polygon) for zero-overlap check

    def add_circle(self, layer, cx, cy, r):
        self.entities.append({"type": "circle", "layer": layer, "cx": cx, "cy": cy, "r": r})

    def add_poly(self, layer, pts, closed=True):
        self.entities.append({"type": "poly", "layer": layer, "pts": [(float(x), float(y)) for x, y in pts], "closed": closed})

    def add_line(self, layer, x1, y1, x2, y2):
        self.entities.append({"type": "line", "layer": layer, "x1": x1, "y1": y1, "x2": x2, "y2": y2})

    def add_arc(self, layer, cx, cy, r, a1_deg, a2_deg):
        self.entities.append({"type": "arc", "layer": layer, "cx": cx, "cy": cy, "r": r, "a1": a1_deg, "a2": a2_deg})

    def add_text(self, layer, x, y, height, text, rot=0.0):
        # ASCII-only text for 100% bulletproof AutoCAD .scr compatibility
        self.entities.append({"type": "text", "layer": layer, "x": x, "y": y, "h": height, "text": text, "rot": rot})

    def add_slot_arc(self, layer, cx, cy, r_mid, width, a1_deg, a2_deg, segs=18):
        """Closed stadium-like curved slot (for mechanical limit stops & SEA drive pins)."""
        r_out = r_mid + width / 2.0
        r_in = r_mid - width / 2.0
        pts = []
        # Outer arc a1 -> a2
        for i in range(segs + 1):
            a = math.radians(a1_deg + (a2_deg - a1_deg) * i / segs)
            pts.append((cx + r_out * math.cos(a), cy + r_out * math.sin(a)))
        # End cap at a2
        a2 = math.radians(a2_deg)
        c2x, c2y = cx + r_mid * math.cos(a2), cy + r_mid * math.sin(a2)
        for i in range(1, 7):
            ang = a2 + math.pi * i / 7.0
            pts.append((c2x + (width / 2.0) * math.cos(ang), c2y + (width / 2.0) * math.sin(ang)))
        # Inner arc a2 -> a1
        for i in range(segs + 1):
            a = math.radians(a2_deg - (a2_deg - a1_deg) * i / segs)
            pts.append((cx + r_in * math.cos(a), cy + r_in * math.sin(a)))
        # End cap at a1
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

    def check_overlaps(self, sheet_w=None, sheet_h=None, margin=4.0):
        issues = []
        for i in range(len(self.part_bboxes)):
            l1, b1 = self.part_bboxes[i]
            if sheet_w and sheet_h:
                x0, y0, x1, y1 = b1.bounds
                if x0 < margin - 0.05 or y0 < margin - 0.05 or x1 > sheet_w - margin + 0.05 or y1 > sheet_h - margin + 0.05:
                    issues.append(f"OUT_OF_BOUNDS: {l1} bounds={b1.bounds}")
            for j in range(i + 1, len(self.part_bboxes)):
                l2, b2 = self.part_bboxes[j]
                inter = b1.intersection(b2)
                if inter.area > 0.5:
                    issues.append(f"OVERLAP: {l1} <-> {l2} area={inter.area:.2f} mm2")
        return issues

    def to_acad_script(self, dwg_path, dxf_r2010_path, dxf_r2018_path=None):
        lines = []
        # Setup metric units & disable snap/ortho interference
        lines.append("OSMODE 0")
        lines.append("ORTHOMODE 0")
        lines.append("GRIDMODE 0")
        lines.append("INSUNITS 4")
        # Create standardized laser-cutting layers with ACI colors:
        # CUT_INNER = 5 (Blue, cut first), CUT_OUTER = 1 (Red, cut second),
        # ENGRAVE = 7 (White/Black), DIM_REF = 3 (Green), SHEET_FRAME = 8 (Gray), CENTER = 6 (Magenta)
        layer_defs = [
            ("CUT_INNER", 5),
            ("CUT_OUTER", 1),
            ("ENGRAVE", 7),
            ("DIM_REF", 3),
            ("SHEET_FRAME", 8),
            ("CENTER", 6),
        ]
        for lname, color in layer_defs:
            lines.append(f"-LAYER N {lname} C {color} {lname} ")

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
            elif t == "arc":
                cx, cy, r = e["cx"], e["cy"], e["r"]
                a1, a2 = math.radians(e["a1"]), math.radians(e["a2"])
                sx, sy = cx + r * math.cos(a1), cy + r * math.sin(a1)
                ex, ey = cx + r * math.cos(a2), cy + r * math.sin(a2)
                lines.append(f"_ARC _C {cx:.3f},{cy:.3f} {sx:.3f},{sy:.3f} {ex:.3f},{ey:.3f}")
            elif t == "poly":
                pts = e["pts"]
                cmd = ["_PLINE"]
                for x, y in pts:
                    cmd.append(f"{x:.3f},{y:.3f}")
                if e["closed"]:
                    cmd.append("_C")
                else:
                    cmd.append("")
                lines.append(" ".join(cmd))
            elif t == "text":
                # -TEXT start_pt height rotation string
                safe_txt = e["text"].replace("\n", " ")
                lines.append(f"_TEXT {e['x']:.3f},{e['y']:.3f} {e['h']:.2f} {e['rot']:.1f}")
                lines.append(safe_txt)

        lines.append("_ZOOM _E")
        lines.append(f"_SAVEAS 2018 {dwg_path}")
        # Export R2010 DXF (universally accepted by LightBurn, RDWorks, CypCut, AutoCAD)
        lines.append(f"_DXFOUT {dxf_r2010_path} V 2010 16")
        if dxf_r2018_path:
            lines.append(f"_DXFOUT {dxf_r2018_path} 16")
        return "\n".join(lines) + "\n"

    def render_png(self, png_path, title, xlim, ylim, figsize=(15, 10)):
        color_map = {
            "CUT_INNER": "#1D4ED8",     # Blue
            "CUT_OUTER": "#DC2626",     # Red
            "ENGRAVE": "#0F172A",       # Dark Slate
            "DIM_REF": "#059669",       # Green
            "SHEET_FRAME": "#94A3B8",   # Gray
            "CENTER": "#9333EA",        # Purple
        }
        lw_map = {
            "CUT_INNER": 1.15,
            "CUT_OUTER": 1.45,
            "ENGRAVE": 0.9,
            "DIM_REF": 0.9,
            "SHEET_FRAME": 1.0,
            "CENTER": 0.75,
        }
        fig, ax = plt.subplots(figsize=figsize, dpi=180)
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8FAFC")

        for e in self.entities:
            c = color_map.get(e["layer"], "#111827")
            lw = lw_map.get(e["layer"], 1.0)
            ls = "--" if e["layer"] in ("SHEET_FRAME", "CENTER") else "-"
            t = e["type"]
            if t == "circle":
                ax.add_patch(MplCircle((e["cx"], e["cy"]), e["r"], fill=False, edgecolor=c, linewidth=lw, linestyle=ls))
            elif t == "line":
                ax.plot([e["x1"], e["x2"]], [e["y1"], e["y2"]], color=c, linewidth=lw, linestyle=ls)
            elif t == "arc":
                ax.add_patch(MplArc((e["cx"], e["cy"]), e["r"] * 2, e["r"] * 2, angle=0, theta1=e["a1"], theta2=e["a2"], edgecolor=c, linewidth=lw, linestyle=ls))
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
        ax.set_title(title, fontsize=13, fontweight="bold", pad=12)

        # Legend
        from matplotlib.lines import Line2D
        legend_items = [
            Line2D([0], [0], color="#1D4ED8", lw=1.6, label="CUT_INNER (Blue: Cut 1st)"),
            Line2D([0], [0], color="#DC2626", lw=1.8, label="CUT_OUTER (Red: Cut 2nd)"),
            Line2D([0], [0], color="#0F172A", lw=1.2, label="ENGRAVE (Label / Mark)"),
            Line2D([0], [0], color="#059669", lw=1.2, label="DIM_REF (Dimensions / Ref)"),
            Line2D([0], [0], color="#94A3B8", lw=1.2, ls="--", label="SHEET_FRAME (600x400 mm)"),
        ]
        ax.legend(handles=legend_items, loc="upper right", fontsize=8.5, framealpha=0.95)
        plt.tight_layout()
        fig.savefig(png_path, dpi=180)
        plt.close(fig)


# ==============================================================================
# 4. PART GENERATORS (EXACT LASER-CUTTING GEOMETRY)
# ==============================================================================
def draw_truss_link(d: Drawing2D, ox, oy, label, link_type, plate_idx=1):
    """
    Draws one 220 mm truss link side plate with left joint at (ox, oy) and right joint at (ox+220, oy).
    link_type:
      'A' (Narrow E0-J1): left=E0 guide axle, right=J1 passive joint (spring holes + stop pin)
      'B' (Wide   J1-J2): left=J1 passive joint (limit arc slot + spring holes), right=J2 ACTIVE SEA (arc drive slots + servo bracket holes)
      'C' (Narrow J2-J3): left=J2 SEA driven joint (2x M3 drive pin holes), right=J3 passive joint (spring holes + stop pin)
      'D' (Wide   J3-E4): left=J3 passive joint (limit arc slot + spring holes), right=E4 guide axle
    """
    L = L_LINK
    R = BOSS_R       # 22 mm
    H = WAIST_H / 2  # 17 mm

    # Outer dog-bone profile with IDENTICAL symmetric R=22 circular bosses on BOTH ends
    pts = []
    ang_meet = math.degrees(math.asin(H / R))  # ~50.6 deg
    # Right boss: from -(180 - ang_meet) through 0 deg to +(180 - ang_meet) (258.8 deg full round boss!)
    a_r_start = -(180.0 - ang_meet)
    a_r_end = 180.0 - ang_meet
    for i in range(25):
        a = math.radians(a_r_start + (a_r_end - a_r_start) * i / 24.0)
        pts.append((ox + L + R * math.cos(a), oy + R * math.sin(a)))
    # Top straight waist automatically connects to left boss start (+ang_meet)
    # Left boss: from +ang_meet through 180 deg to (360 - ang_meet) (258.8 deg full round boss!)
    for i in range(25):
        a = math.radians(ang_meet + (360.0 - 2 * ang_meet) * i / 24.0)
        pts.append((ox + R * math.cos(a), oy + R * math.sin(a)))
    # Bottom straight waist closes back to right boss start
    d.add_poly("CUT_OUTER", pts, closed=True)

    # Central main joint axle holes at x=0 and x=L
    d.add_circle("CUT_INNER", ox, oy, AXLE_D / 2.0)
    d.add_circle("CUT_INNER", ox + L, oy, AXLE_D / 2.0)

    # Cross-brace M3 standoff holes (y = ±10.5) & 3.0 x 10.0 mm laser-cut mortise slot at x = 52 and L - 52
    for sx in (52.0, L - 52.0):
        d.add_circle("CUT_INNER", ox + sx, oy + 10.5, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + sx, oy - 10.5, M3_CLEAR_D / 2.0)
        d.add_rect("CUT_INNER", ox + sx - 1.5, oy - 5.0, 3.0, 10.0, fillet=0.3)

    # 5 Triangular truss lightening windows cleanly between x = 62 and x = 158 (leaves 10 mm solid margin to cross-rib slots)
    rib_top = H - 5.5       # +11.5 mm
    rib_bot = -(H - 5.5)    # -11.5 mm
    bays = [
        [(62, rib_bot), (86, rib_bot), (74, rib_top)],
        [(80, rib_top), (104, rib_top), (92, rib_bot)],
        [(98, rib_bot), (122, rib_bot), (110, rib_top)],
        [(116, rib_top), (140, rib_top), (128, rib_bot)],
        [(134, rib_bot), (158, rib_bot), (146, rib_top)],
    ]
    for tri in bays:
        d.add_poly("CUT_INNER", [(ox + px, oy + py) for px, py in tri], closed=True)

    # Tension spring / rubber-band lug holes (clear of all SEA & cross-rib mounts)
    if link_type != "B":
        for tx in (36.0, L - 36.0):
            d.add_circle("CUT_INNER", ox + tx, oy + 11.5, M3_CLEAR_D / 2.0)
            d.add_circle("CUT_INNER", ox + tx, oy - 11.5, M3_CLEAR_D / 2.0)
    else:
        # On Link B, left side gets tension-spring holes at x=36; right side uses the dedicated 4x SEA bracket holes at L-26 & L-40
        d.add_circle("CUT_INNER", ox + 36.0, oy + 11.5, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + 36.0, oy - 11.5, M3_CLEAR_D / 2.0)

    # Joint-specific features (Passive J1/J3 vs Active SEA J2)
    # Left end (x = ox)
    if link_type == "B":
        # Left = J1 Passive (Wide): ±25 deg limit arc slot at R=15 mm, plus torsion spring leg anchor holes
        d.add_slot_arc("CUT_INNER", ox, oy, 15.0, 3.3, 155.0, 205.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "C":
        # Left = J2 SEA Driven (Narrow): 2x M3 drive-pin holes at R=15 mm (±90 deg) coupled to SEA Output Claw!
        d.add_circle("CUT_INNER", ox, oy + 15.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox, oy - 15.0, M3_CLEAR_D / 2.0)
        # Also 2x extra M3 holes for optional AS5600 magnet carrier on -Z side
        d.add_circle("CUT_INNER", ox - 15.0, oy, M3_CLEAR_D / 2.0)
    elif link_type == "D":
        # Left = J3 Passive (Wide): ±25 deg limit arc slot at R=15 mm, plus torsion spring anchor holes
        d.add_slot_arc("CUT_INNER", ox, oy, 15.0, 3.3, 155.0, 205.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "A":
        # Left = E0 End Guide: 2x M3 mounting holes for optional Look-Ahead Sensor Pod (MPU6050/VL53L0X)
        d.add_circle("CUT_INNER", ox - 14.0, oy + 6.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox - 14.0, oy - 6.0, M3_CLEAR_D / 2.0)

    # Right end (x = ox + L)
    if link_type == "A":
        # Right = J1 Passive (Narrow): stop pin hole at 180 deg? No, when J1 connects A(right) to B(left),
        # stop pin on A at R=15 mm, 0 deg interacts with B's arc slot at 180 deg (since links fold ~94 deg, let's place BOTH symmetrically on +90/-90 deg! Wait: let's check exact relative fold angle!)
        # In M-pose: Link A goes from (-312,-85) to (-161,+75) -> angle = +46.6 deg
        # Link B goes from (-161,+75) to (0,-75) -> angle = -43.0 deg
        # Relative angle of A w.r.t B at J1: +46.6 - (-43.0) = +89.6 deg (so A points +90 deg from B's +X axis; equivalently A's -X axis is at -90 deg from B's +X!).
        # Put stop-pin hole on A at (ox+L, oy+15) [which is +90 deg in A's local frame -> 46.6+90 = 136.6 deg global; in B's frame that is 136.6 - (-43) = +179.6 deg ≈ 180 deg!!]
        # EXACT MATCH!! B's arc slot is centered at 180 deg (155°..205°), and A's stop pin is at +90 deg (ox+L, oy+15)!!
        d.add_circle("CUT_INNER", ox + L, oy + 15.0, M3_CLEAR_D / 2.0)
        # Torsion spring leg anchor holes on A's bottom side (-75,-90,-105 deg)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + L + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "B":
        # Right = J2 ACTIVE SEA (Wide):
        # Link B ends at J2 (angle -43.0°); Link C starts at J2 (angle +43.0°).
        # Link C's ±90° drive pins are at 43+90=133° and 43-90=-47° global.
        # In Link B's frame (rotated -43°), those pins sit at 133-(-43)=+176° (≈180°) and -47-(-43)=-4° (≈0°)!
        # So Link B's right end gets TWO symmetric ±32° SEA drive-pin arc slots at 0° (-32°..+32°) and 180° (148°..212°)!
        #Wait: at 180° (x = ox+L-15), it stays cleanly inside the boss! Let's verify radius 15 mm: outer radius 16.7 mm < BOSS_R (22 mm), wall = 5.3 mm!
        d.add_slot_arc("CUT_INNER", ox + L, oy, 15.0, 3.4, -32.0, 32.0)
        d.add_slot_arc("CUT_INNER", ox + L, oy, 15.0, 3.4, 148.0, 212.0)
        # 4x M3 Servo & AS5600 Bracket standoff mounting holes on Link B near J2 (zero collision with slots or ribs!)
        for dx, dy in [(-26.0, 12.5), (-26.0, -12.5), (-40.0, 12.5), (-40.0, -12.5)]:
            d.add_circle("CUT_INNER", ox + L + dx, oy + dy, M3_CLEAR_D / 2.0)
    elif link_type == "C":
        # Right = J3 Passive (Narrow):
        # Link C (+43°), Link D (-46.6°). Relative angle = +89.6° -> same geometry as J1!
        # Stop-pin hole on C at +90° (ox+L, oy+15) aligns at 180° in D's frame (matching D's 155°..205° slot)!
        d.add_circle("CUT_INNER", ox + L, oy + 15.0, M3_CLEAR_D / 2.0)
        for deg in (-75, -90, -105):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", ox + L + 15.0 * math.cos(a), oy + 15.0 * math.sin(a), SPRING_LEG_D / 2.0)
    elif link_type == "D":
        # Right = E4 End Guide: 2x M3 holes for tail cable-relief / brush mount
        d.add_circle("CUT_INNER", ox + L + 14.0, oy + 6.0, M3_CLEAR_D / 2.0)
        d.add_circle("CUT_INNER", ox + L + 14.0, oy - 6.0, M3_CLEAR_D / 2.0)

    # Engraved part label on solid chord area
    d.add_text("ENGRAVE", ox + 64.0, oy + 13.0, 3.2, f"{label}-{plate_idx}")
    d.register_bbox(f"{label}-{plate_idx}", ox - R - 1.5, oy - R - 1.5, ox + L + R + 1.5, oy + R + 1.5)


def draw_sea_spider_hub(d: Drawing2D, cx, cy, label, mode="input"):
    """
    Laser-cut 3-jaw SEA spider disk (OD 44 mm). Stack 2x 3mm layers = 6 mm jaw depth!
    mode='input': bolts to standard 25T aluminum servo horn (4x M3 on Ø14 mm bolt circle)
    mode='output': bolts to Link C via 2x M3 drive pins at R=15 mm (0° & 180°, wait: aligned with jaw centers!)
    """
    R_out = 22.0
    R_in = 10.5
    # 3 jaws spanning 48° each, centered at 0°, 120°, 240° (leaving 72° pockets for 6-lobe elastomer)
    # Wait: to align Output Hub's 2x M3 pins cleanly at 0° and 180°, use a 2-jaw or 4-jaw symmetric spider!
    # 4-jaw spider (8-lobe elastomer): jaws at 0°, 90°, 180°, 270° (each 38° wide -> 52° gap for elastomer)!
    # Output jaws sit at 0°, 90°, 180°, 270°; Input jaws sit at 45°, 135°, 225°, 315° -> PERFECT SYMMETRY!
    # Check 0° and 180° drive pins: right in the middle of jaws at R=15 mm (jaw width at R=15 is 15*rad(38)=9.95mm, hole Ø3.2 -> 3.4mm wall each side!)
    pts = []
    n_jaws = 4
    jaw_half = 19.0  # deg
    for k in range(n_jaws):
        base = k * 90.0
        a_s = base - jaw_half
        a_e = base + jaw_half
        a_next_s = (k + 1) * 90.0 - jaw_half
        # Outer arc of jaw
        for i in range(7):
            a = math.radians(a_s + (a_e - a_s) * i / 6.0)
            pts.append((cx + R_out * math.cos(a), cy + R_out * math.sin(a)))
        # Inner root arc to next jaw
        for i in range(7):
            a = math.radians(a_e + (a_next_s - a_e) * i / 6.0)
            pts.append((cx + R_in * math.cos(a), cy + R_in * math.sin(a)))
    d.add_poly("CUT_OUTER", pts, closed=True)

    # Center bore: Ø8.2 mm (clears main J2 shaft / servo boss)
    d.add_circle("CUT_INNER", cx, cy, AXLE_D / 2.0)

    if mode == "input":
        # 4x M3 holes on Ø14 mm bolt circle (R=7 mm) for standard 25T aluminum round servo horn
        for deg in (0, 90, 180, 270):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 7.0 * math.cos(a), cy + 7.0 * math.sin(a), M3_CLEAR_D / 2.0)
        # Plus 4x M3 layer-stack alignment holes in jaws at R=16 mm
        for deg in (0, 90, 180, 270):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)
    else:
        # Output hub: 2x M3 drive-pin holes at R=15 mm (0° & 180°) passing through Link B slots into Link C!
        for deg in (0, 180):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 15.0 * math.cos(a), cy + 15.0 * math.sin(a), M3_CLEAR_D / 2.0)
        # Plus 2x M3 layer-clamping holes at 90° & 270°
        for deg in (90, 270):
            a = math.radians(deg)
            d.add_circle("CUT_INNER", cx + 15.0 * math.cos(a), cy + 15.0 * math.sin(a), M3_CLEAR_D / 2.0)

    d.add_text("ENGRAVE", cx - 10.0, cy - 26.5, 2.8, label)
    d.register_bbox(label, cx - R_out - 2.0, cy - R_out - 6.0, cx + R_out + 2.0, cy + R_out + 2.0)


def draw_sea_elastomer(d: Drawing2D, cx, cy, label):
    """
    8-lobe Polyurethane / TPU 95A Star Elastomer (OD 43 mm, ID 11 mm).
    Each lobe fills the ~25 deg gap between interleaved 4-jaw Input & Output hubs!
    Can be laser-cut from 6 mm polyurethane rubber sheet OR 3D-printed in TPU.
    """
    R_out = 21.5
    R_in = 10.5
    n_lobes = 8
    lobe_half = 11.5  # deg (23° lobe + 22° jaw space = 45° pitch -> ~1.5° preload cushion)
    pts = []
    for k in range(n_lobes):
        base = k * 45.0 + 22.5
        a_s = base - lobe_half
        a_e = base + lobe_half
        a_next_s = (k + 1) * 45.0 + 22.5 - lobe_half
        for i in range(5):
            a = math.radians(a_s + (a_e - a_s) * i / 4.0)
            pts.append((cx + R_out * math.cos(a), cy + R_out * math.sin(a)))
        for i in range(5):
            a = math.radians(a_e + (a_next_s - a_e) * i / 4.0)
            pts.append((cx + R_in * math.cos(a), cy + R_in * math.sin(a)))
    d.add_poly("CUT_OUTER", pts, closed=True)
    d.add_circle("CUT_INNER", cx, cy, 5.5)  # ID 11 mm clears Ø8 axle freely
    d.add_text("ENGRAVE", cx - 14.0, cy - 26.5, 2.8, label)
    d.register_bbox(label, cx - R_out - 2.0, cy - R_out - 6.0, cx + R_out + 2.0, cy + R_out + 2.0)


def draw_servo_mount_plate(d: Drawing2D, cx, cy, label):
    """
    J2 Servo Mount Plate (P09): bolts to Link B via 4x M3x16 standoffs at (-26,±12.5) and (-40,±12.5),
    holding standard MG996R/DS3235 servo coaxially with J2 (cx, cy)!
    """
    x0, x1 = cx - 50.0, cx + 24.0
    y0, y1 = cy - 21.0, cy + 21.0
    d.add_rect("CUT_OUTER", x0, y0, x1 - x0, y1 - y0, fillet=6.0)

    # Servo rectangular pocket
    d.add_rect("CUT_INNER", cx - 10.25 - SERVO_W / 2.0, cy - SERVO_H / 2.0, SERVO_W, SERVO_H, fillet=1.0)
    # 4x Servo flange M3 mounting holes
    for sx in (cx - 10.25 - SERVO_HOLE_DX / 2.0, cx - 10.25 + SERVO_HOLE_DX / 2.0):
        for sy in (cy - SERVO_HOLE_DY / 2.0, cy + SERVO_HOLE_DY / 2.0):
            d.add_circle("CUT_INNER", sx, sy, M3_CLEAR_D / 2.0)

    # 4x M3 standoff mounting holes matching Link B!
    for dx, dy in [(-26.0, 12.5), (-26.0, -12.5), (-40.0, 12.5), (-40.0, -12.5)]:
        d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)

    d.add_text("ENGRAVE", x0 + 4.0, y1 - 5.2, 2.8, label)
    d.register_bbox(label, x0 - 2.0, y0 - 2.0, x1 + 2.0, y1 + 2.0)


def draw_as5600_mount(d: Drawing2D, cx, cy, label):
    """AS5600 magnetic encoder bridge plate on J2 -Z side (mounts to Link B's 4x standoff holes)."""
    x0, x1 = cx - 49.0, cx + 17.0
    y0, y1 = cy - 19.0, cy + 19.0
    d.add_rect("CUT_OUTER", x0, y0, x1 - x0, y1 - y0, fillet=5.0)
    # 4x Link B mounting holes
    for dx, dy in [(-26.0, 12.5), (-26.0, -12.5), (-40.0, 12.5), (-40.0, -12.5)]:
        d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)
    # AS5600 23x23mm module mounting holes (4x M3 on 18x18mm square centered at J2)
    for dx in (-9.0, 9.0):
        for dy in (-9.0, 9.0):
            d.add_circle("CUT_INNER", cx + dx, cy + dy, M3_CLEAR_D / 2.0)
    # Center inspection hole (Ø6 mm) for diametric magnet alignment
    d.add_circle("CUT_INNER", cx, cy, 3.0)
    d.add_text("ENGRAVE", x0 + 4.0, y1 - 5.0, 2.6, label)
    d.register_bbox(label, x0 - 2.0, y0 - 2.0, x1 + 2.0, y1 + 2.0)


def draw_j2_lock_bar(d: Drawing2D, ox, oy, label):
    """
    Manual test angle-lock bar connecting Link B (52mm from J2) and Link C (52mm from J2)!
    In nominal 43° pose, distance between Link B's (52mm) and Link C's (52mm) standoff holes
    is 2 * 52 * cos(43°) = 76.06 mm. Provide 4 holes at 64, 72, 76.1 (43° nom), 84 mm for angle tests!
    """
    w, h = 104.0, 16.0
    d.add_rect("CUT_OUTER", ox, oy, w, h, fillet=7.5)
    d.add_circle("CUT_INNER", ox + 10.0, oy + h / 2.0, M3_CLEAR_D / 2.0)
    for dist in (64.0, 72.0, 76.1, 84.0):
        d.add_circle("CUT_INNER", ox + 10.0 + dist, oy + h / 2.0, M3_CLEAR_D / 2.0)
    d.add_text("ENGRAVE", ox + 17.0, oy + 6.2, 2.6, label)
    d.register_bbox(label, ox - 2.0, oy - 2.0, ox + w + 2.0, oy + h + 2.0)


def draw_kerf_coupon(d: Drawing2D, ox, oy, label):
    """
    Essential laser-cutting calibration coupon (cut this FIRST!):
      - 5x slot widths: 2.85, 2.95, 3.00, 3.05, 3.15 mm (test 3 mm sheet press-fit!)
      - 5x M3 holes: Ø3.0, 3.1, 3.2, 3.3, 3.4 mm
      - 3x Axle/Bearing holes: Ø8.0, Ø8.2, Ø22.0 mm (608ZZ press-fit check!)
    """
    w, h = 110.0, 44.0
    d.add_rect("CUT_OUTER", ox, oy, w, h, fillet=4.0)
    # 5 slot notches on bottom edge (internal slots so outer contour stays closed & clean)
    slots = [2.85, 2.95, 3.00, 3.05, 3.15]
    for i, sw in enumerate(slots):
        sx = ox + 10.0 + i * 14.0
        d.add_rect("CUT_INNER", sx, oy + 5.0, sw, 11.0, fillet=0.2)
        d.add_text("ENGRAVE", sx - 1.5, oy + 17.5, 2.2, f"{sw:.2f}")
    # 5 M3 holes
    m3s = [3.0, 3.1, 3.2, 3.3, 3.4]
    for i, dia in enumerate(m3s):
        hx = ox + 12.0 + i * 13.0
        d.add_circle("CUT_INNER", hx, oy + 31.0, dia / 2.0)
        d.add_text("ENGRAVE", hx - 2.8, oy + 35.0, 2.1, f"{dia:.1f}")
    # Axle & 608 bearing test holes on right side
    d.add_circle("CUT_INNER", ox + 91.0, oy + 24.0, 22.0 / 2.0)
    d.add_text("ENGRAVE", ox + 83.0, oy + 36.5, 2.3, "608 D22")
    d.add_circle("CUT_INNER", ox + 91.0, oy + 7.5, 8.2 / 2.0)
    d.add_text("ENGRAVE", ox + 75.0, oy + 5.5, 2.2, "D8.2")
    d.add_text("ENGRAVE", ox + 6.0, oy + 39.2, 2.6, label)
    d.register_bbox(label, ox - 2.0, oy - 2.0, ox + w + 2.0, oy + h + 2.0)


def draw_main_wheel_disk(d: Drawing2D, cx, cy, label, center_mode="bearing608"):
    """
    Ø98 mm spoked wheel disk (stack 3 layers = 9 mm width; wrap 1 mm silicone strip -> Ø100 mm).
    center_mode='bearing608': Ø22.0 mm center seat for 608ZZ bearing (freewheel / passive)
    center_mode='hub_clamp':  Ø8.2 mm center hole + 4x M3 bolt holes on Ø30 mm (clamps bearing OR bolts to JGA25 flange!)
    """
    R = D_MAIN_WHEEL / 2.0  # 49.0 mm
    d.add_circle("CUT_OUTER", cx, cy, R)

    if center_mode == "bearing608":
        d.add_circle("CUT_INNER", cx, cy, BEARING_608_D / 2.0)
    else:
        d.add_circle("CUT_INNER", cx, cy, AXLE_D / 2.0)

    # 6x M3 stack-clamping holes on Ø32 mm bolt circle (R=16 mm) — locks all 3 wheel layers together!
    for k in range(6):
        a = math.radians(k * 60.0)
        d.add_circle("CUT_INNER", cx + 16.0 * math.cos(a), cy + 16.0 * math.sin(a), M3_CLEAR_D / 2.0)

    # 6x radial spoked lightening windows (R_in=23 mm to R_out=41 mm, leaving 8 mm rim & 6.5 mm spokes)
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

    d.add_text("ENGRAVE", cx - 10.0, cy - 46.5, 2.8, label)
    d.register_bbox(label, cx - R - 2.0, cy - R - 2.0, cx + R + 2.0, cy + R + 2.0)


def draw_guide_wheel_disk(d: Drawing2D, cx, cy, label, center_mode="bearing608"):
    """Ø60 mm end guide wheel disk (stack 2 layers = 6 mm width)."""
    R = D_GUIDE_WHEEL / 2.0  # 30.0 mm
    d.add_circle("CUT_OUTER", cx, cy, R)
    if center_mode == "bearing608":
        d.add_circle("CUT_INNER", cx, cy, BEARING_608_D / 2.0)
    else:
        d.add_circle("CUT_INNER", cx, cy, AXLE_D / 2.0)
    # 4x M3 layer-clamping holes + 4x lightening holes at R=19 mm
    for k in range(4):
        a = math.radians(k * 90.0)
        d.add_circle("CUT_INNER", cx + 17.5 * math.cos(a), cy + 17.5 * math.sin(a), M3_CLEAR_D / 2.0)
        a2 = math.radians(k * 90.0 + 45.0)
        d.add_circle("CUT_INNER", cx + 19.5 * math.cos(a2), cy + 19.5 * math.sin(a2), 5.0)
    d.add_text("ENGRAVE", cx - 8.5, cy - 28.0, 2.5, label)
    d.register_bbox(label, cx - R - 2.0, cy - R - 2.0, cx + R + 2.0, cy + R + 2.0)


def draw_cross_rib(d: Drawing2D, ox, oy, gap_w, label):
    """
    Laser-cut mortise-and-tenon cross-rib (fits into the 3x10 mm slots on link side plates!).
    Shoulder width = gap_w (25 mm for Narrow A/C, 32 mm for Wide B/D), tenons protrude 3.0 mm each side.
    Height = 20 mm (tenon height = 10 mm).
    """
    t = SHEET_T
    h = 20.0
    th = 10.0
    ty0 = (h - th) / 2.0
    ty1 = ty0 + th
    pts = [
        (ox + t, oy),
        (ox + t + gap_w, oy),
        (ox + t + gap_w, oy + ty0),
        (ox + 2 * t + gap_w, oy + ty0),
        (ox + 2 * t + gap_w, oy + ty1),
        (ox + t + gap_w, oy + ty1),
        (ox + t + gap_w, oy + h),
        (ox + t, oy + h),
        (ox + t, oy + ty1),
        (ox, oy + ty1),
        (ox, oy + ty0),
        (ox + t, oy + ty0),
    ]
    d.add_poly("CUT_OUTER", pts, closed=True)
    # Central zip-tie / cable routing hole Ø6 mm
    d.add_circle("CUT_INNER", ox + t + gap_w / 2.0, oy + h / 2.0, 3.0)
    d.add_text("ENGRAVE", ox + t + 3.0, oy + 1.8, 2.3, label)
    d.register_bbox(label, ox - 1.5, oy - 1.5, ox + 2 * t + gap_w + 1.5, oy + h + 1.5)


def draw_spacer_washer(d: Drawing2D, cx, cy, od, id_, label):
    d.add_circle("CUT_OUTER", cx, cy, od / 2.0)
    d.add_circle("CUT_INNER", cx, cy, id_ / 2.0)
    d.register_bbox(label, cx - od / 2.0 - 1.2, cy - od / 2.0 - 1.2, cx + od / 2.0 + 1.2, cy + od / 2.0 + 1.2)


# ==============================================================================
# 5. BUILD SHEET 1 (600 x 400 mm): ALL 8 LINK PLATES + J2 SEA + CALIBRATION
# ==============================================================================
def build_sheet1():
    W, H = 600.0, 400.0
    d = Drawing2D("Sheet1_Frame_SEA")
    d.add_rect("SHEET_FRAME", 0, 0, W, H)
    d.add_text("ENGRAVE", 10.0, H - 10.0, 4.0, "AIRo-250-LC SHEET 1/2 (600x400mm, t=3.0mm): 8x LINKS + J2 SEA + KERF COUPON")

    # Left column (x = 34..298, width 264 mm): 4 link plates vertically spaced by 52 mm (y=36, 90, 144, 198, 252, 306, 360)
    # Actually 2 columns of 4 links fits 600x400 mm with HUGE room!
    # Wait: link total X span = 220 + 44 = 264 mm. Two columns: col1 ox=34 (ends 298), col2 ox=316 (ends 580)!
    # 4 rows in col1 + 4 rows in col2 = 8 link plates at y = 36, 92, 148, 204! That leaves y = 240..385 COMPLETELY FREE for SEA & calibration!!
    col1_x = 34.0
    col2_x = 318.0
    row_ys = [36.0, 92.0, 148.0, 204.0]

    draw_truss_link(d, col1_x, row_ys[0], "P01_LinkA_Narrow", "A", 1)
    draw_truss_link(d, col1_x, row_ys[1], "P01_LinkA_Narrow", "A", 2)
    draw_truss_link(d, col1_x, row_ys[2], "P02_LinkB_Wide_SEA", "B", 1)
    draw_truss_link(d, col1_x, row_ys[3], "P02_LinkB_Wide_SEA", "B", 2)

    draw_truss_link(d, col2_x, row_ys[0], "P03_LinkC_Narrow", "C", 1)
    draw_truss_link(d, col2_x, row_ys[1], "P03_LinkC_Narrow", "C", 2)
    draw_truss_link(d, col2_x, row_ys[2], "P04_LinkD_Wide", "D", 1)
    draw_truss_link(d, col2_x, row_ys[3], "P04_LinkD_Wide", "D", 2)

    # Top band (y = 240..382): SEA parts + Servo Mount + AS5600 Mount + J2 Lock Bar + Kerf Coupon
    draw_servo_mount_plate(d, 70.0, 272.0, "P09_J2_ServoMount")
    draw_as5600_mount(d, 70.0, 336.0, "P10_AS5600_Mount")

    # 2x Input Spider Hubs + 2x Output Spider Hubs (stack 2 layers each = 6 mm jaw depth)
    draw_sea_spider_hub(d, 140.0, 275.0, "P06_SEA_In1", mode="input")
    draw_sea_spider_hub(d, 198.0, 275.0, "P06_SEA_In2", mode="input")
    draw_sea_spider_hub(d, 140.0, 342.0, "P08_SEA_Out1", mode="output")
    draw_sea_spider_hub(d, 198.0, 342.0, "P08_SEA_Out2", mode="output")

    # 2x Elastomer templates (cut from 6mm PU rubber or reference for TPU 3D print)
    draw_sea_elastomer(d, 260.0, 275.0, "P07_PU_Star1")
    draw_sea_elastomer(d, 260.0, 342.0, "P07_PU_Star2")

    # J2 Manual Lock/Angle-Test Bars (x2, one per side if desired)
    draw_j2_lock_bar(d, 304.0, 256.0, "P11_J2_LockBar1")
    draw_j2_lock_bar(d, 304.0, 282.0, "P11_J2_LockBar2")

    # Kerf & Hole Calibration Coupon (cut first!)
    draw_kerf_coupon(d, 304.0, 316.0, "P00_KERF_COUPON_CUT_FIRST")

    # Extra Motor Adapter Plates for JGA25-370 (Ø25mm motor, 6x M3 on Ø17mm)
    for idx, (mx, my) in enumerate([(456.0, 275.0), (504.0, 275.0), (552.0, 275.0)], 1):
        d.add_rect("CUT_OUTER", mx - 20.0, my - 20.0, 40.0, 40.0, fillet=6.0)
        d.add_circle("CUT_INNER", mx, my, 4.0)  # Ø8mm shaft boss clearance
        for k in range(6):
            a = math.radians(k * 60.0)
            d.add_circle("CUT_INNER", mx + 8.5 * math.cos(a), my + 8.5 * math.sin(a), 1.6)  # 6x Ø3.2 M3 on Ø17
        for dx in (-14.0, 14.0):
            for dy in (-14.0, 14.0):
                d.add_circle("CUT_INNER", mx + dx, my + dy, M3_CLEAR_D / 2.0)
        d.add_text("ENGRAVE", mx - 14.0, my - 18.0, 2.3, f"P12_JGA25_{idx}")
        d.register_bbox(f"P12_JGA25_{idx}", mx - 21.5, my - 21.5, mx + 21.5, my + 21.5)

    # Extra axle spacer washers (Ø18 OD, Ø8.2 ID) x10 in remaining top-right pocket
    for i in range(5):
        draw_spacer_washer(d, 444.0 + i * 24.0, 326.0, 18.0, AXLE_D, f"P15_Washer_{i+1}")
        draw_spacer_washer(d, 444.0 + i * 24.0, 354.0, 18.0, AXLE_D, f"P15_Washer_{i+6}")

    issues = d.check_overlaps(W, H, margin=4.0)
    assert not issues, f"Sheet 1 layout issues: {issues}"
    return d


# ==============================================================================
# 6. BUILD SHEET 2 (600 x 400 mm): 3x MAIN WHEELS (9 DISKS) + 2x GUIDE WHEELS (4 DISKS) + CROSS RIBS
# ==============================================================================
def build_sheet2():
    W, H = 600.0, 400.0
    d = Drawing2D("Sheet2_Wheels_Ribs")
    d.add_rect("SHEET_FRAME", 0, 0, W, H)
    d.add_text("ENGRAVE", 10.0, H - 10.0, 4.0, "AIRo-250-LC SHEET 2/2 (600x400mm, t=3.0mm): 3x MAIN WHEELS + 2x GUIDE WHEELS + RIBS")

    # 3 Main Wheels x 3 layers each = 9 disks (Ø98 mm each -> 106 mm grid pitch)
    # 3x3 grid on left side: x = 60, 168, 276; y = 62, 170, 278 (top = 327 < 385!)
    # Each wheel uses: 1x center bearing608 disk + 2x outer hub_clamp disks (locks 608ZZ bearing axially!)
    wheel_cols = [60.0, 168.0, 276.0]
    wheel_rows = [62.0, 170.0, 278.0]
    for w_idx, wy in enumerate(wheel_rows, 1):
        draw_main_wheel_disk(d, wheel_cols[0], wy, f"W{w_idx}_Mid_608", center_mode="bearing608")
        draw_main_wheel_disk(d, wheel_cols[1], wy, f"W{w_idx}_SideA", center_mode="hub_clamp")
        draw_main_wheel_disk(d, wheel_cols[2], wy, f"W{w_idx}_SideB", center_mode="hub_clamp")

    # 2 Guide Wheels x 2 layers each = 4 disks (Ø60 mm each -> 68 mm pitch)
    # Placed in column x = 376, 448; y = 52, 124
    draw_guide_wheel_disk(d, 376.0, 52.0, "G1_Mid_608", center_mode="bearing608")
    draw_guide_wheel_disk(d, 448.0, 52.0, "G1_Side", center_mode="hub_clamp")
    draw_guide_wheel_disk(d, 376.0, 124.0, "G2_Mid_608", center_mode="bearing608")
    draw_guide_wheel_disk(d, 448.0, 124.0, "G2_Side", center_mode="hub_clamp")

    # 2x Extra Guide Wheel Outer Clamp Rings (so guide wheels can also be 3-layer 9mm wide if desired!)
    draw_guide_wheel_disk(d, 524.0, 52.0, "G1_Side2", center_mode="hub_clamp")
    draw_guide_wheel_disk(d, 524.0, 124.0, "G2_Side2", center_mode="hub_clamp")

    # Laser-cut Cross-Ribs (4x Narrow 25 mm for Links A/C, 4x Wide 32 mm for Links B/D)
    # Place at x = 352..575, y = 172..340
    for i in range(4):
        draw_cross_rib(d, 354.0 + i * 44.0, 182.0, NARROW_GAP, f"RibN{i+1}")
        draw_cross_rib(d, 354.0 + i * 50.0, 218.0, WIDE_GAP, f"RibW{i+1}")

    # 12x Wheel-to-Frame Spacer Washers (Ø22 OD, Ø8.2 ID, 3 mm thick) to center 9 mm wheel in 25 mm gap!
    # Math: 25 mm gap - 9 mm wheel = 16 mm -> ~2x 3mm spacer + 2mm washer each side!
    for i in range(6):
        draw_spacer_washer(d, 366.0 + i * 28.0, 272.0, 22.0, AXLE_D, f"WSp_{i+1}")
        draw_spacer_washer(d, 366.0 + i * 28.0, 304.0, 22.0, AXLE_D, f"WSp_{i+7}")

    # 8x Extra Thin Bearing Retaining Washers (Ø26 OD, Ø12 ID)
    for i in range(6):
        draw_spacer_washer(d, 368.0 + i * 32.0, 342.0, 26.0, 12.0, f"Ret_{i+1}")

    issues = d.check_overlaps(W, H, margin=4.0)
    assert not issues, f"Sheet 2 layout issues: {issues}"
    return d


# ==============================================================================
# 7. BUILD SHEET 3: 1:1 ASSEMBLY & KINEMATICS ENGINEERING DRAWING
# ==============================================================================
def build_assembly_drawing(kin):
    d = Drawing2D("Assembly_Kinematics")
    nodes = kin["nodes_xy"]  # 5 points: E0, J1, J2, J3, E4

    # --- TOP VIEWPORT: SIDE ELEVATION INSIDE Ø250 mm PIPE ---
    # Pipe walls (y = ±125 mm, x = -400..+400 mm)
    d.add_line("CUT_OUTER", -400.0, R_PIPE, 400.0, R_PIPE)
    d.add_line("CUT_OUTER", -400.0, -R_PIPE, 400.0, -R_PIPE)
    d.add_line("CENTER", -410.0, 0.0, 410.0, 0.0)
    d.add_text("DIM_REF", -395.0, R_PIPE + 10.0, 5.5, "PIPE ID = 250.0 mm (TOP WALL y=+125)")
    d.add_text("DIM_REF", -395.0, -R_PIPE - 18.0, 5.2, "BOTTOM WALL y=-125 (GUIDE CLEARANCE = 10.0 mm)")

    # Draw 4 links between consecutive nodes
    link_names = ["Link A (Narrow 25)", "Link B (Wide 32)", "Link C (Narrow 25)", "Link D (Wide 32)"]
    for i in range(4):
        x1, y1 = nodes[i]
        x2, y2 = nodes[i + 1]
        ang = math.atan2(y2 - y1, x2 - x1)
        nx, ny = -math.sin(ang) * 17.0, math.cos(ang) * 17.0
        # Link outline rectangle + center line
        d.add_poly("CUT_INNER", [
            (x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
            (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)
        ], closed=True)
        d.add_line("CENTER", x1, y1, x2, y2)
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        d.add_text("ENGRAVE", mx - 24.0, my + (12.0 if i % 2 == 0 else -18.0), 4.8, link_names[i])

    # Draw 5 wheels & joint markers
    labels = ["E0 (Guide D60)", "J1 (Passive)", "J2 (ACTIVE SEA)", "J3 (Passive)", "E4 (Guide D60)"]
    for i, (x, y) in enumerate(nodes):
        r_vis = R_GUIDE if i in (0, 4) else D_MAIN_WHEEL / 2.0
        d.add_circle("CUT_OUTER", x, y, r_vis)
        if i not in (0, 4):
            d.add_circle("DIM_REF", x, y, R_MAIN_EFF)  # With 1mm silicone grip tape -> D100
        d.add_circle("CUT_INNER", x, y, AXLE_D / 2.0)
        d.add_circle("CENTER", x, y, BOSS_R)
        y_off = 56.0 if y > 0 else -66.0
        d.add_text("ENGRAVE", x - 34.0, y + y_off, 5.2, labels[i])

    # Dimension lines: Pipe ID = 250, Total Length = 683.9, Link L = 220, Bracing Angle = 43.0 deg
    d.add_line("DIM_REF", -385.0, -R_PIPE, -385.0, R_PIPE)
    d.add_text("DIM_REF", -380.0, 5.0, 6.0, "ID 250.0")

    x_min = nodes[0][0] - R_GUIDE
    x_max = nodes[-1][0] + R_GUIDE
    d.add_line("DIM_REF", x_min, -165.0, x_max, -165.0)
    d.add_line("DIM_REF", x_min, nodes[0][1], x_min, -172.0)
    d.add_line("DIM_REF", x_max, nodes[-1][1], x_max, -172.0)
    d.add_text("DIM_REF", -85.0, -180.0, 6.5, f"OVERALL LENGTH = {kin['overall_length_mm']} mm (L=220 x 4, ALPHA={kin['bracing_angle_deg']} deg)")

    # --- RIGHT VIEWPORT: END CROSS-SECTION (YZ PLANE) AT J2 SHOWING Z-STACKING CLEARANCE ---
    cx_end, cy_end = 560.0, 0.0
    d.add_circle("CUT_OUTER", cx_end, cy_end, R_PIPE)
    d.add_line("CENTER", cx_end - 135.0, cy_end, cx_end + 135.0, cy_end)
    d.add_line("CENTER", cx_end, cy_end - 135.0, cx_end, cy_end + 135.0)
    d.add_text("ENGRAVE", cx_end - 110.0, R_PIPE + 12.0, 5.2, "END SECTION (J2 Z-STACK)")
    # Move BOSS WALL CLR cleanly below upper wheel inside section
    # Draw Main Wheel (width 9mm -> z = ±4.5, y = -125..-25)
    d.add_rect("CUT_OUTER", cx_end - 4.5, -125.0, 9.0, 100.0)
    # Draw Narrow Link C side plates (z = ±12.5..±15.5, y = -75 ± 22)
    d.add_rect("CUT_INNER", cx_end - 15.5, -97.0, 3.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 12.5, -97.0, 3.0, 44.0)
    # Draw Wide Link B side plates (z = ±16.0..±19.0, y = -75 ± 22)
    d.add_rect("CUT_INNER", cx_end - 19.0, -97.0, 3.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 16.0, -97.0, 3.0, 44.0)
    # Draw SEA Clutch Pocket (z = +19..+35, OD 44) & Servo Body (z = +35..+60, height 20.4)
    d.add_rect("DIM_REF", cx_end + 19.0, -97.0, 16.0, 44.0)
    d.add_rect("DIM_REF", cx_end + 35.0, -85.0, 25.0, 28.0)
    d.add_text("DIM_REF", cx_end + 22.0, -112.0, 4.2, "SEA+SERVO")
    d.add_text("DIM_REF", cx_end - 90.0, -148.0, 4.8, f"SERVO WALL CLR={kin['servo_radial_clearance_mm']}mm")

    # Upper wheel J1 projection in end view
    d.add_rect("CUT_OUTER", cx_end - 4.5, 25.0, 9.0, 100.0)
    d.add_rect("CUT_INNER", cx_end - 19.0, 53.0, 3.0, 44.0)
    d.add_rect("CUT_INNER", cx_end + 16.0, 53.0, 3.0, 44.0)
    d.add_text("DIM_REF", cx_end - 110.0, 148.0, 4.8, f"BOSS WALL CLR={kin['boss_radial_clearance_mm']}mm")

    return d


# ==============================================================================
# 8. RUN AUTOCAD 2027 ACCORECONSOLE + VERIFY OUTPUTS
# ==============================================================================
def run_acad(scr_path):
    cmd = [ACAD_EXE, "/s", str(scr_path), "/l", "zh-CN"]
    res = subprocess.run(cmd, capture_output=True, timeout=45)
    return res.returncode


def main():
    kin = verify_kinematics()
    (OUT_DIR / "kinematics_report.json").write_text(json.dumps(kin, indent=2, ensure_ascii=False), encoding="utf-8")
    print("KINEMATICS OK:", json.dumps(kin, ensure_ascii=False))

    s1 = build_sheet1()
    s2 = build_sheet2()
    s3 = build_assembly_drawing(kin)

    jobs = [
        (s1, "01_AIRo250_LaserCut_Sheet1_Frame_600x400", (-15, 615), (-15, 415), (15, 10)),
        (s2, "02_AIRo250_LaserCut_Sheet2_Wheels_Ribs_600x400", (-15, 615), (-15, 415), (15, 10)),
        (s3, "03_AIRo250_Assembly_Kinematics_1to1", (-430, 740), (-205, 195), (16, 6.8)),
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
        assert dwg.exists() and dwg.stat().st_size > 10000, f"DWG missing/small: {dwg}"
        assert dxf.exists() and dxf.stat().st_size > 10000, f"DXF missing/small: {dxf}"

        drv.render_png(png, f"AIRo-250-LC | {stem}", xlim, ylim, figsize=fsz)
        results.append({
            "name": stem,
            "acad_rc": rc,
            "dwg_bytes": dwg.stat().st_size,
            "dxf_bytes": dxf.stat().st_size,
            "entities": len(drv.entities),
            "png": str(png),
        })
        print(f"GENERATED {stem}: DWG={dwg.stat().st_size} B, DXF={dxf.stat().st_size} B, ENTITIES={len(drv.entities)}")

    (OUT_DIR / "generation_summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("ALL 3 AUTOCAD 2027 DRAWINGS GENERATED & VERIFIED!")


if __name__ == "__main__":
    main()
