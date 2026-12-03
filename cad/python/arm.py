"""Detailed CAD of the desktop robotic arm (Project 1), built with CadQuery.

World axes: X forward (reach), Y left, Z up. Origin: base axis at desk level.
Reference pose: shoulder 90 deg (upper arm vertical), elbow -90 deg (forearm horizontal, pointing +X).
Servos on the -Y side ("A" parts); flanged bearings and shoulder screws on the +Y side ("B" parts).
Units: mm. Sheet parts: 3 mm 5052-H32 aluminium. Bends: inner radius 3 mm, K-factor 0.44.

Servo geometry measured from DSSERVO's DS3218MG STEP model and the DS3218MG / DS3235 drawings:
  case 40 x 20, shaft 10 mm from the body centre, tab holes 4.5 dia on 49.5 x 10,
  tab underside 12.8 below the case top, tab 3.2 thick, disc horn top 6.1 above the case top.

Run:  python arm.py        (builds the model and prints a summary)
"""
import math
import cadquery as cq
from cadquery import Vector as V
from OCP.gp import gp_Trsf, gp_Ax3, gp_Pnt, gp_Dir

S = cq.Solid

# ------------------------------------------------------------------ key parameters
T = 3.0                               # sheet thickness
R_IN = 3.0                            # bend inner radius
K = 0.44                              # K-factor (5052-H32, R = t)
BA = math.pi / 2 * (R_IN + K * T)     # bend allowance, 90 deg bend = 6.786

L1, L2 = 140.0, 140.0
Z_SH = 102.0                          # shoulder axis height above the desk
Z_EL = Z_SH + L1                      # elbow axis height in the reference pose
X_TOOL = L2                           # tool point = centre of the end plate's front face

HOLE_M3 = 3.2                         # M3 clearance
HOLE_SHOULDER = 4.1                   # clearance for the 4 mm shoulder of a shoulder screw
SEAT_F604 = 12.0                      # F604 bearing seat (bearing OD 12)
HORN_CLEAR = 21.0                     # clearance for the 20 mm disc horn
HORN_PCD = [(7, 0), (-7, 0), (0, 7), (0, -7)]   # horn's 4 tapped M3 holes, 14 mm PCD
HORN_SCREW_CLEAR = 8.0                # clearance for the horn's centre screw head
CSK_D = 6.3                           # 90 deg countersink diameter for M3 flat heads

SERVOS = {                            # local frame: shaft on Z through the origin, Z = height from the bottom
    "DS3218MG": dict(case_top=40.4, tab_bot=27.6),
    "DS3235": dict(case_top=37.2, tab_bot=24.4),
}
TAB_T = 3.2
STANDOFF_SERVO = 10.0                 # tabs stand off the mounting plate on 10 mm M3 standoffs
GAP_CASE = 0.4                        # case top to plate (10 standoff - 9.6 tab-top-to-case-top)
SERVO_HOLES = [(-34.75, -5), (-34.75, 5), (14.75, -5), (14.75, 5)]   # tab holes (X, Y) in the servo frame

# Y stack across the joints (plate faces)
Y_FORE = (17.5, 20.5)                 # forearm plates |y|, 35 mm spacers
Y_UA_A = (-26.2, -23.2)               # upper arm, servo side
Y_UA_B = (21.8, 24.8)                 # upper arm, bearing side (45 mm spacers)
Y_BR_A = (-31.9, -28.9)               # shoulder bracket, servo side
Y_BR_B = (28.0, 31.0)                 # shoulder bracket, bearing side

# Z stack at the base
Z_BASE = (0.0, 3.0)
LEG = 45.0
Z_TOP = (Z_BASE[1] + LEG, Z_BASE[1] + LEG + T)                          # 48-51
BASE_WASHER = 0.5                                                       # DIN 125 washer under each base-servo tab
SERVO_BASE_Z0 = Z_TOP[0] - GAP_CASE - BASE_WASHER - SERVOS["DS3218MG"]["case_top"]   # 6.7
Z_TT = (SERVO_BASE_Z0 + 46.5, SERVO_BASE_Z0 + 46.5 + T)                 # turntable on the horn: 53.2-56.2
Z_RING = (Z_TOP[1], Z_TOP[1] + 2.0)                                     # PTFE ring 51-53 (0.2 under the turntable)
Z_FL = (Z_TT[1], Z_TT[1] + T)                                           # bracket flanges 56.2-59.2

BR_HALF_W = 22.0                      # bracket uprights 44 wide, R22 top
UA_HALF_W = 14.0                      # upper arm plates 28 wide
UA_TOP_C = Z_EL + 7.0                 # centre of the upper arm's top radius
FA_HALF_W = 13.0                      # forearm plates 26 wide
FA_FL_HALF = 10.5                     # forearm end flange 21 tall (bend reliefs above/below)
FL_LEN = 15.0                         # forearm flange: outer face of plate to flange tip
BR_FL_LEN = 16.0                      # bracket flange: outer face of upright to flange tip
UA_SPACERS = (150.0, 195.0)           # z of the upper arm spacers
FA_SPACERS = (50.0, 100.0)            # x of the forearm spacers
FA_FL_HOLES = [(s * 10.0, dz) for s in (-1, 1) for dz in (-6.0, 6.0)]   # (y, z - Z_EL)
TOOL_HOLES = [(sy * 15.0, sz * 15.0) for sy in (-1, 1) for sz in (-1, 1)]


def flange_hole_y(y_out, s):
    """Centre of the flat part of a bracket flange (s = +1 for +Y)."""
    return y_out + s * (R_IN + (BR_FL_LEN - R_IN) / 2)


FL_HOLES_A = [(sx * 14.0, flange_hole_y(Y_BR_A[0], -1)) for sx in (1, -1)]
FL_HOLES_B = [(sx * 14.0, flange_hole_y(Y_BR_B[1], 1)) for sx in (1, -1)]
LEG_XY = [(sx * 50.0, sy * 50.0) for sx in (1, -1) for sy in (1, -1)]
CLAMP_XY = [(sx * 80.0, sy * 80.0) for sx in (1, -1) for sy in (1, -1)]
RING_LOC = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
            for r in (58.4,) for a in (45, 135, 225, 315)]


# ------------------------------------------------------------------ helpers
def box(x0, x1, y0, y1, z0, z1):
    return S.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _ax(axis):
    return {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[axis]


def _pt(axis, c1, c2, a):
    return {"x": V(a, c1, c2), "y": V(c1, a, c2), "z": V(c1, c2, a)}[axis]


def cyl(axis, c1, c2, r, a0, a1):
    """Cylinder along 'x', 'y' or 'z' from a0 to a1; (c1, c2) are the other two coords in xyz order."""
    return S.makeCylinder(r, a1 - a0, _pt(axis, c1, c2, a0), _ax(axis))


def hexprism(axis, c1, c2, a0, a1, af=5.5):
    r = af / math.sqrt(3)
    pts = [(r * math.cos(math.radians(60 * i)), r * math.sin(math.radians(60 * i))) for i in range(6)]
    w = cq.Workplane("XY").polyline(pts).close().extrude(a1 - a0).val()
    if axis == "z":
        return w.translate(V(c1, c2, a0))
    if axis == "y":
        return w.rotate(V(0, 0, 0), V(1, 0, 0), -90).translate(V(c1, a0, c2))
    return w.rotate(V(0, 0, 0), V(0, 1, 0), 90).translate(V(a0, c1, c2))


def csk(axis, c1, c2, face, into):
    """90 deg countersink cutter for an M3 flat head; face = plate surface, into = +1/-1 direction into the plate."""
    d = (CSK_D - HOLE_M3) / 2
    return S.makeCone(CSK_D / 2 + 0.5, HOLE_M3 / 2, d + 0.5, _pt(axis, c1, c2, face - into * 0.5), _ax(axis) * into)


def place(shape, xdir, zdir, origin):
    """Map a local shape into the world: local X -> xdir, local Z -> zdir, local origin -> origin."""
    t = gp_Trsf()
    t.SetTransformation(gp_Ax3(gp_Pnt(*origin), gp_Dir(*zdir), gp_Dir(*xdir)), gp_Ax3())
    return cq.Shape.cast(shape.transformShape(cq.Matrix(t)).wrapped)


def cut_all(solid, tools):
    for t in tools:
        solid = solid.cut(t)
    return solid


# ------------------------------------------------------------------ fasteners (heads and nuts modelled; shanks sit in clearance holes)
def button_head(axis, c1, c2, face, out):
    """ISO 7380 M3 button head (5.7 dia x 1.65) sitting on `face`, standing out in direction `out`."""
    a0, a1 = sorted((face, face + out * 1.65))
    return cyl(axis, c1, c2, 2.85, a0, a1)


def socket_head(axis, c1, c2, face, out):
    a0, a1 = sorted((face, face + out * 3.0))
    return cyl(axis, c1, c2, 2.75, a0, a1).cut(hexprism(axis, c1, c2, a0 - 1, a1 + 1, af=2.5))


def nut(axis, c1, c2, face, out, h=2.4):
    a0, a1 = sorted((face, face + out * h))
    return hexprism(axis, c1, c2, a0, a1).cut(cyl(axis, c1, c2, 1.5, a0 - 1, a1 + 1))


def standoff(axis, c1, c2, a0, a1):
    return hexprism(axis, c1, c2, a0, a1).cut(cyl(axis, c1, c2, 1.25, a0 - 1, a1 + 1))


def f604_y(y_face, outward, zc, xc=0.0):
    """F604 flanged bearing (4 x 12 x 4, flange 13.5 x 1.0) seated in a plate whose outer face is at y_face."""
    y_in = y_face - outward * T
    bore = cyl("y", xc, zc, 2.0, -999, 999)
    body = cyl("y", xc, zc, 6.0, *sorted((y_in, y_face))).cut(bore)
    fl = cyl("y", xc, zc, 6.75, *sorted((y_face, y_face + outward * 1.0))).cut(bore)
    return body.fuse(fl)


def shoulder_screw(y_head_face, shoulder_len, zc, xc=0.0):
    """Shoulder screw, M3 thread, 4 mm shoulder, head 6 x 3 on the +Y side; head underside at y_head_face."""
    head = cyl("y", xc, zc, 3.0, y_head_face, y_head_face + 3.0).cut(
        hexprism("y", xc, zc, y_head_face + 1.0, y_head_face + 4.0, af=2.0))
    sh = cyl("y", xc, zc, 2.0, y_head_face - shoulder_len, y_head_face)
    th = cyl("y", xc, zc, 1.5, y_head_face - shoulder_len - 4.0, y_head_face - shoulder_len)
    return head.fuse(sh).fuse(th)


def sleeve_y(y0, y1, zc, xc=0.0):
    """Spacer sleeve 6 OD x 4.1 ID: touches only the bearing inner ring (F604 inner-ring land ~6.1)."""
    return cyl("y", xc, zc, 3.0, y0, y1).cut(cyl("y", xc, zc, 2.05, y0 - 1, y1 + 1))


# ------------------------------------------------------------------ bought parts (simplified, measured)
def servo_local(kind):
    d = SERVOS[kind]
    ct, tb = d["case_top"], d["tab_bot"]
    body = box(-30, 10, -10, 10, 0, ct)
    tabs = box(-37.2, 17.2, -10, 10, tb, tb + TAB_T)
    for (x, y) in SERVO_HOLES:
        tabs = tabs.cut(cyl("z", x, y, 2.25, tb - 1, tb + TAB_T + 1))
        end = 17.2 if x > 0 else -37.2
        tabs = tabs.cut(box(min(x, end) - 0.01, max(x, end) + 0.01, y - 1.1, y + 1.1, tb - 1, tb + TAB_T + 1))
    boss = cyl("z", 0, 0, 5.9, ct, ct + 1.1)
    spline = cyl("z", 0, 0, 3.0, ct + 1.1, ct + 5.1)
    return body.fuse(tabs).fuse(boss).fuse(spline)


def horn_local(kind):
    ct = SERVOS[kind]["case_top"]
    hub = cyl("z", 0, 0, 4.5, ct + 1.6, ct + 3.6)
    disc = cyl("z", 0, 0, 10.0, ct + 3.6, ct + 6.1)
    h = hub.fuse(disc)
    h = h.cut(cyl("z", 0, 0, 3.0, ct + 1.5, ct + 5.1)).cut(cyl("z", 0, 0, 1.6, ct, ct + 7))
    for (x, y) in HORN_PCD:
        h = h.cut(cyl("z", x, y, 1.25, ct + 3.5, ct + 6.2))
    return h


# ------------------------------------------------------------------ custom parts
def base_plate():
    p = box(-90, 90, -90, 90, *Z_BASE)
    tools = [cyl("z", x, y, HOLE_M3 / 2, -1, 5) for (x, y) in LEG_XY + CLAMP_XY]
    tools += [csk("z", x, y, Z_BASE[0], +1) for (x, y) in LEG_XY]            # countersunk from below (sits flat on the desk)
    return cut_all(p, tools)


def top_plate():
    p = box(-60, 60, -60, 60, *Z_TOP)
    tools = [cyl("z", x, y, HOLE_M3 / 2, 40, 60) for (x, y) in LEG_XY + SERVO_HOLES + RING_LOC]
    tools.append(cyl("z", 0, 0, HORN_CLEAR / 2, 40, 60))
    tools += [csk("z", x, y, Z_TOP[1], -1) for (x, y) in SERVO_HOLES]         # flush under the turntable
    return cut_all(p, tools)


def ptfe_ring():
    return cyl("z", 0, 0, 55, *Z_RING).cut(cyl("z", 0, 0, 48, 0, 100))


def turntable():
    p = cyl("z", 0, 0, 55, *Z_TT)
    tools = [cyl("z", x, y, HOLE_M3 / 2, 40, 70) for (x, y) in HORN_PCD + FL_HOLES_A + FL_HOLES_B]
    tools.append(cyl("z", 0, 0, HORN_SCREW_CLEAR / 2, 40, 70))
    tools += [csk("z", x, y, Z_TT[0], +1) for (x, y) in FL_HOLES_A + FL_HOLES_B]   # flush underneath
    return cut_all(p, tools)


def l_profile_yz(y_out, y_in, z_top):
    """Bracket cross-section in the YZ plane: upright between y_out/y_in, flange running outward on Z_FL."""
    s = 1 if y_out > y_in else -1
    yc, zc = y_out + s * R_IN, Z_FL[1] + R_IN
    ro = R_IN + T
    a45 = math.sqrt(0.5)
    return (cq.Workplane("YZ")
            .moveTo(y_in, z_top).lineTo(y_in, zc)
            .threePointArc((yc - s * ro * a45, zc - ro * a45), (yc, Z_FL[0]))
            .lineTo(y_out + s * BR_FL_LEN, Z_FL[0]).lineTo(y_out + s * BR_FL_LEN, Z_FL[1]).lineTo(yc, Z_FL[1])
            .threePointArc((yc - s * R_IN * a45, zc - R_IN * a45), (y_out, zc))
            .lineTo(y_out, z_top).close())


def bracket(side):
    y_out, y_in = (Y_BR_A[0], Y_BR_A[1]) if side == "A" else (Y_BR_B[1], Y_BR_B[0])
    z_top = Z_SH + BR_HALF_W
    solid = l_profile_yz(y_out, y_in, z_top).extrude(BR_HALF_W, both=True).val()
    ylo, yhi = sorted((y_out, y_in))
    corner = box(-BR_HALF_W - 1, BR_HALF_W + 1, ylo - 1, yhi + 1, Z_SH, z_top + 1).cut(
        cyl("y", 0, Z_SH, BR_HALF_W, ylo - 2, yhi + 2))
    solid = solid.cut(corner)
    if side == "A":
        tools = [cyl("y", 0, Z_SH, HORN_CLEAR / 2, ylo - 1, yhi + 1)]
        tools += [cyl("y", x, Z_SH + u, HOLE_M3 / 2, ylo - 1, yhi + 1) for (u, x) in SERVO_HOLES]
        fl = FL_HOLES_A
    else:
        tools = [cyl("y", 0, Z_SH, SEAT_F604 / 2, ylo - 1, yhi + 1)]
        fl = FL_HOLES_B
    tools += [cyl("z", x, y, HOLE_M3 / 2, Z_FL[0] - 1, Z_FL[1] + 1) for (x, y) in fl]
    return cut_all(solid, tools)


def upper_arm(side):
    y0, y1 = Y_UA_A if side == "A" else Y_UA_B
    p = box(-UA_HALF_W, UA_HALF_W, y0, y1, Z_SH, UA_TOP_C)
    p = p.fuse(cyl("y", 0, Z_SH, UA_HALF_W, y0, y1)).fuse(cyl("y", 0, UA_TOP_C, UA_HALF_W, y0, y1))
    tools = [cyl("y", 0, z, HOLE_M3 / 2, y0 - 1, y1 + 1) for z in UA_SPACERS]
    if side == "A":
        tools += [cyl("y", x, Z_SH + z, HOLE_M3 / 2, y0 - 1, y1 + 1) for (x, z) in HORN_PCD]
        tools.append(cyl("y", 0, Z_SH, HORN_SCREW_CLEAR / 2, y0 - 1, y1 + 1))
        tools.append(cyl("y", 0, Z_EL, HORN_CLEAR / 2, y0 - 1, y1 + 1))
        tools += [cyl("y", x, Z_EL + u, HOLE_M3 / 2, y0 - 1, y1 + 1) for (u, x) in SERVO_HOLES]
    else:
        tools.append(cyl("y", 0, Z_SH, HOLE_SHOULDER / 2, y0 - 1, y1 + 1))
        tools.append(cyl("y", 0, Z_EL, SEAT_F604 / 2, y0 - 1, y1 + 1))
    return cut_all(p, tools)


FA_XB = X_TOOL - T - R_IN - T          # 131: where the forearm's end bend starts


def forearm(side):
    s = -1 if side == "A" else 1
    y_out, y_in = s * Y_FORE[1], s * Y_FORE[0]
    xb = FA_XB
    yc = y_in - s * R_IN
    a45 = math.sqrt(0.5)
    ro = R_IN + T
    prof = (cq.Workplane("XY")
            .moveTo(0, y_out).lineTo(xb, y_out)
            .threePointArc((xb + ro * a45, yc + s * ro * a45), (xb + ro, yc))
            .lineTo(xb + ro, y_out - s * FL_LEN).lineTo(xb + R_IN, y_out - s * FL_LEN).lineTo(xb + R_IN, yc)
            .threePointArc((xb + R_IN * a45, yc + s * R_IN * a45), (xb, y_in))
            .lineTo(0, y_in).close())
    z0, z1 = Z_EL - FA_HALF_W, Z_EL + FA_HALF_W
    solid = prof.extrude(z1 - z0).val().translate(V(0, 0, z0))
    ylo, yhi = sorted((y_out, y_in))
    solid = solid.fuse(cyl("y", 0, Z_EL, FA_HALF_W, ylo, yhi))
    tools = [box(xb - 1.0, X_TOOL + 1, -30, 30, Z_EL + FA_FL_HALF, Z_EL + FA_HALF_W + 1),   # bend reliefs
             box(xb - 1.0, X_TOOL + 1, -30, 30, Z_EL - FA_HALF_W - 1, Z_EL - FA_FL_HALF)]
    tools += [cyl("y", x, Z_EL, HOLE_M3 / 2, ylo - 1, yhi + 1) for x in FA_SPACERS]
    tools += [cyl("x", y, Z_EL + dz, HOLE_M3 / 2, X_TOOL - 9, X_TOOL + 1) for (y, dz) in FA_FL_HOLES if y * s > 0]
    if side == "A":
        tools += [cyl("y", x, Z_EL + z, HOLE_M3 / 2, ylo - 1, yhi + 1) for (x, z) in HORN_PCD]
        tools.append(cyl("y", 0, Z_EL, HORN_SCREW_CLEAR / 2, ylo - 1, yhi + 1))
    else:
        tools.append(cyl("y", 0, Z_EL, HOLE_SHOULDER / 2, ylo - 1, yhi + 1))
    return cut_all(solid, tools)


def end_plate():
    p = box(X_TOOL - T, X_TOOL, -25, 25, Z_EL - 25, Z_EL + 25)
    tools = [cyl("x", y, Z_EL + z, HOLE_M3 / 2, X_TOOL - 5, X_TOOL + 1) for (y, z) in FA_FL_HOLES + TOOL_HOLES]
    tools += [csk("x", y, Z_EL + z, X_TOOL, -1) for (y, z) in FA_FL_HOLES]    # flush tool face
    return cut_all(p, tools)


# ------------------------------------------------------------------ assembly
AL, AL_SO, PT, ST, BRASS, SV = "5052 Al", "6061 Al", "PTFE", "Steel", "Brass", "Servo"
COL = {AL: (0.78, 0.80, 0.83), AL_SO: (0.55, 0.62, 0.72), PT: (0.96, 0.96, 0.92), ST: (0.30, 0.30, 0.33),
       BRASS: (0.80, 0.65, 0.30), SV: (0.12, 0.30, 0.62), "horn": (0.85, 0.30, 0.20)}


def build():
    """Returns a list of parts: dict(name, pno, solid, mat, col, group). group = base | turn | upper | fore."""
    P = []

    def add(name, pno, solid, mat, group, col=None):
        P.append(dict(name=name, pno=pno, solid=solid, mat=mat, col=col or COL[mat], group=group))

    def many(name, pno, solids, mat, group):
        for i, s in enumerate(solids):
            add(f"{name} {i + 1}", pno, s, mat, group)

    # ---- base (fixed)
    add("Base plate", "ARM-001", base_plate(), AL, "base")
    many("Base leg 45", "FST-010", [standoff("z", x, y, Z_BASE[1], Z_TOP[0]) for (x, y) in LEG_XY], AL_SO, "base")
    add("Base top plate", "ARM-007", top_plate(), AL, "base")
    many("Leg screw (top)", "FST-005", [button_head("z", x, y, Z_TOP[1], +1) for (x, y) in LEG_XY], ST, "base")
    add("PTFE slide ring", "ARM-008", ptfe_ring(), PT, "base")
    many("Ring locator screw", "FST-005", [button_head("z", x, y, Z_TOP[1], +1) for (x, y) in RING_LOC], ST, "base")
    many("Ring locator nut", "FST-003", [nut("z", x, y, Z_TOP[0], -1) for (x, y) in RING_LOC], ST, "base")

    o = (0, 0, SERVO_BASE_Z0)
    add("Base servo DS3218MG", "SRV-001", place(servo_local("DS3218MG"), (1, 0, 0), (0, 0, 1), o), SV, "base")
    tt = SERVO_BASE_Z0 + SERVOS["DS3218MG"]["tab_bot"]
    many("Base servo washer", "FST-009", [cyl("z", x, y, 3.5, tt + TAB_T, tt + TAB_T + BASE_WASHER).cut(
        cyl("z", x, y, 1.6, 0, 99)) for (x, y) in SERVO_HOLES], ST, "base")
    many("Base servo standoff 10", "FST-012", [standoff("z", x, y, tt + TAB_T + BASE_WASHER, Z_TOP[0])
                                               for (x, y) in SERVO_HOLES], AL_SO, "base")
    many("Base servo tab screw", "FST-008", [socket_head("z", x, y, tt, -1) for (x, y) in SERVO_HOLES], ST, "base")

    # ---- turntable group (rotates with the base servo)
    add("Base horn", "SRV-004", place(horn_local("DS3218MG"), (1, 0, 0), (0, 0, 1), o), AL, "turn", COL["horn"])
    add("Turntable", "ARM-002", turntable(), AL, "turn")
    many("Turntable horn screw", "FST-005", [button_head("z", x, y, Z_TT[1], +1) for (x, y) in HORN_PCD], ST, "turn")
    add("Shoulder bracket A (servo side)", "ARM-003A", bracket("A"), AL, "turn")
    add("Shoulder bracket B (bearing side)", "ARM-003B", bracket("B"), AL, "turn")
    many("Bracket flange nyloc nut", "FST-004", [nut("z", x, y, Z_FL[1], +1, h=4.0) for (x, y) in FL_HOLES_A + FL_HOLES_B],
         ST, "turn")

    ct = SERVOS["DS3235"]["case_top"]
    y0 = Y_BR_A[0] - (ct + GAP_CASE)                           # servo bottom
    o = (0, y0, Z_SH)
    add("Shoulder servo DS3235", "SRV-002", place(servo_local("DS3235"), (0, 0, 1), (0, 1, 0), o), SV, "turn")
    yt = y0 + SERVOS["DS3235"]["tab_bot"]
    many("Shoulder servo standoff 10", "FST-012", [standoff("y", x, Z_SH + u, yt + TAB_T, Y_BR_A[0])
                                                   for (u, x) in SERVO_HOLES], AL_SO, "turn")
    many("Shoulder servo tab screw", "FST-008", [socket_head("y", x, Z_SH + u, yt, -1) for (u, x) in SERVO_HOLES],
         ST, "turn")
    many("Shoulder servo plate screw", "FST-005", [button_head("y", x, Z_SH + u, Y_BR_A[1], +1)
                                                   for (u, x) in SERVO_HOLES], ST, "turn")
    add("Shoulder bearing F604ZZ", "BRG-001", f604_y(Y_BR_B[1], +1, Z_SH), ST, "turn")

    # ---- upper arm group (rotates with the shoulder)
    add("Shoulder horn", "SRV-004", place(horn_local("DS3235"), (0, 0, 1), (0, 1, 0), o), AL, "upper", COL["horn"])
    add("Upper arm A (servo side)", "ARM-004A", upper_arm("A"), AL, "upper")
    add("Upper arm B (bearing side)", "ARM-004B", upper_arm("B"), AL, "upper")
    many("Shoulder horn screw", "FST-005", [button_head("y", x, Z_SH + z, Y_UA_A[1], +1) for (x, z) in HORN_PCD],
         ST, "upper")
    yh = Y_BR_B[1] + 1.0                                     # head on the bearing's inner ring (flange side)
    add("Shoulder screw 4 x 10", "FST-001", shoulder_screw(yh, 10.0, Z_SH), ST, "upper")
    add("Shoulder sleeve", "ARM-009", sleeve_y(Y_UA_B[1], Y_BR_B[0], Z_SH), BRASS, "upper")
    add("Shoulder nut", "FST-003", nut("y", 0, Z_SH, Y_UA_B[0], -1), ST, "upper")
    many("Upper arm spacer 45", "FST-010", [standoff("y", 0, z, Y_UA_A[1], Y_UA_B[0]) for z in UA_SPACERS], AL_SO, "upper")
    many("Upper arm spacer screw", "FST-005", [button_head("y", 0, z, Y_UA_A[0], -1) for z in UA_SPACERS] +
         [button_head("y", 0, z, Y_UA_B[1], +1) for z in UA_SPACERS], ST, "upper")

    ct = SERVOS["DS3218MG"]["case_top"]
    y0 = Y_UA_A[0] - (ct + GAP_CASE)
    o = (0, y0, Z_EL)
    add("Elbow servo DS3218MG", "SRV-003", place(servo_local("DS3218MG"), (0, 0, 1), (0, 1, 0), o), SV, "upper")
    yt = y0 + SERVOS["DS3218MG"]["tab_bot"]
    many("Elbow servo standoff 10", "FST-012", [standoff("y", x, Z_EL + u, yt + TAB_T, Y_UA_A[0])
                                                for (u, x) in SERVO_HOLES], AL_SO, "upper")
    many("Elbow servo tab screw", "FST-008", [socket_head("y", x, Z_EL + u, yt, -1) for (u, x) in SERVO_HOLES],
         ST, "upper")
    many("Elbow servo plate screw", "FST-005", [button_head("y", x, Z_EL + u, Y_UA_A[1], +1)
                                                for (u, x) in SERVO_HOLES], ST, "upper")
    add("Elbow bearing F604ZZ", "BRG-001", f604_y(Y_UA_B[1], +1, Z_EL), ST, "upper")

    # ---- forearm group (rotates with the elbow)
    add("Elbow horn", "SRV-004", place(horn_local("DS3218MG"), (0, 0, 1), (0, 1, 0), o), AL, "fore", COL["horn"])
    add("Forearm A (servo side)", "ARM-005A", forearm("A"), AL, "fore")
    add("Forearm B (bearing side)", "ARM-005B", forearm("B"), AL, "fore")
    many("Elbow horn screw", "FST-005", [button_head("y", x, Z_EL + z, -Y_FORE[0], +1) for (x, z) in HORN_PCD],
         ST, "fore")
    yh = Y_UA_B[1] + 1.0
    add("Elbow screw 4 x 8", "FST-002", shoulder_screw(yh, 8.0, Z_EL), ST, "fore")
    add("Elbow sleeve", "ARM-010", sleeve_y(Y_FORE[1], Y_UA_B[0], Z_EL), BRASS, "fore")
    add("Elbow nut", "FST-003", nut("y", 0, Z_EL, Y_FORE[0], -1), ST, "fore")
    many("Forearm spacer 35", "FST-011", [standoff("y", x, Z_EL, -Y_FORE[0], Y_FORE[0]) for x in FA_SPACERS],
         AL_SO, "fore")
    many("Forearm spacer screw", "FST-005", [button_head("y", x, Z_EL, -Y_FORE[1], -1) for x in FA_SPACERS] +
         [button_head("y", x, Z_EL, Y_FORE[1], +1) for x in FA_SPACERS], ST, "fore")
    add("End plate", "ARM-006", end_plate(), AL, "fore")
    many("End plate nyloc nut", "FST-004", [nut("x", y, Z_EL + z, X_TOOL - 2 * T, -1, h=4.0) for (y, z) in FA_FL_HOLES],
         ST, "fore")
    return P


if __name__ == "__main__":
    P = build()
    for p in P:
        assert p["solid"].isValid(), p["name"]
    comp = cq.Compound.makeCompound([p["solid"] for p in P])
    bb = comp.BoundingBox()
    print(len(P), "solids")
    print(f"bbox x {bb.xmin:.1f}..{bb.xmax:.1f}  y {bb.ymin:.1f}..{bb.ymax:.1f}  z {bb.zmin:.1f}..{bb.zmax:.1f}")
