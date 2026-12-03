"""Flat patterns (2D, for laser cutting) of every sheet part, built from the same parameters as arm.py.

Coordinates: mm, origin at the part's main axis (see the notes on each part). Holes are M3 clearance (3.2)
unless noted. Bent parts use bend allowance BA = pi/2 * (R + K*T) with R = 3, K = 0.44, T = 3.
"""
import math
import cadquery as cq
import arm

A = arm


def _arc_pts(cx, cy, r, a0, a1, n=2):
    """Three points along an arc (start, mid, end), angles in degrees."""
    am = (a0 + a1) / 2
    p = lambda a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    return p(a0), p(am), p(a1)


class Flat:
    def __init__(self, pno, name, outline, holes, bends=(), notes=(), material="3 mm 5052-H32 aluminium", qty=1):
        self.pno, self.name, self.outline, self.holes = pno, name, outline, holes   # holes: list of (x, y, dia, note)
        self.bends, self.notes, self.material, self.qty = list(bends), list(notes), material, qty

    def face(self):
        f = self.outline.val() if isinstance(self.outline, cq.Workplane) else self.outline
        for (x, y, d, _) in self.holes:
            f = f.cut(cq.Face.makeFromWires(cq.Wire.makeCircle(d / 2, cq.Vector(x, y, 0), cq.Vector(0, 0, 1))))
        fs = f.Faces()
        assert len(fs) == 1, self.pno
        return fs[0]


def square(w, h, cx=0.0, cy=0.0):
    return cq.Face.makeFromWires(cq.Workplane("XY").center(cx, cy).rect(w, h).val())


def disc(d):
    return cq.Face.makeFromWires(cq.Wire.makeCircle(d / 2, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)))


def slot(half_w, length):
    """Two R=half_w ends centred at (0,0) and (0,length), straight sides."""
    s, m, e = _arc_pts(0, length, half_w, 0, 180)
    s2, m2, e2 = _arc_pts(0, 0, half_w, 180, 360)
    w = (cq.Workplane("XY").moveTo(half_w, 0).lineTo(*s).threePointArc(m, e)
         .lineTo(*s2).threePointArc(m2, e2).close())
    return cq.Face.makeFromWires(w.val())


def slot_x(half_w, length):
    """Two R=half_w ends centred at (0,0) and (length,0), straight sides."""
    _, m1, e1 = _arc_pts(length, 0, half_w, -90, 90)
    _, m2, e2 = _arc_pts(0, 0, half_w, 90, 270)
    w = (cq.Workplane("XY").moveTo(0, -half_w).lineTo(length, -half_w).threePointArc(m1, e1)
         .lineTo(0, half_w).threePointArc(m2, e2).close())
    return cq.Face.makeFromWires(w.val())


def horn_holes(prefix=""):
    return [(x, y, A.HOLE_M3, prefix + "horn screw") for (x, y) in A.HORN_PCD] + \
           [(0, 0, A.HORN_SCREW_CLEAR, "clearance for the horn's centre screw")]


def flats():
    F = []
    # ---------------------------------------------------------------- ARM-001 base plate (XY, origin on the base axis)
    F.append(Flat("ARM-001", "Base plate", square(180, 180),
                  [(x, y, A.HOLE_M3, "leg screw, countersunk 90 deg x 6.3 on the BOTTOM face") for (x, y) in A.LEG_XY] +
                  [(x, y, A.HOLE_M3, "desk fixing / clamp hole") for (x, y) in A.CLAMP_XY],
                  notes=["Origin = base axis. +X = front of the arm."]))
    # ---------------------------------------------------------------- ARM-007 base top plate
    F.append(Flat("ARM-007", "Base top plate", square(120, 120),
                  [(x, y, A.HOLE_M3, "leg screw") for (x, y) in A.LEG_XY] +
                  [(x, y, A.HOLE_M3, "base servo standoff, countersunk 90 deg x 6.3 on the TOP face")
                   for (x, y) in A.SERVO_HOLES] +
                  [(round(x, 2), round(y, 2), A.HOLE_M3, "PTFE ring locator screw") for (x, y) in A.RING_LOC] +
                  [(0, 0, A.HORN_CLEAR, "base servo boss / horn clearance")],
                  notes=["Origin = base axis (servo shaft). +X = front: the servo body sits towards -X.",
                         "Engrave or mark +X: the servo holes are not symmetric front-to-back."]))
    # ---------------------------------------------------------------- ARM-008 PTFE ring
    ring = disc(110).cut(disc(96))
    F.append(Flat("ARM-008", "PTFE slide ring", ring, [], material="2 mm PTFE sheet",
                  notes=["Floats between the top plate and the turntable (0.2 mm gap under the turntable).",
                         "Kept centred by the 4 locator screw heads on the top plate."]))
    # ---------------------------------------------------------------- ARM-002 turntable
    F.append(Flat("ARM-002", "Turntable", disc(110),
                  horn_holes() +
                  [(x, round(y, 2), A.HOLE_M3, "bracket flange screw, countersunk 90 deg x 6.3 on the BOTTOM face")
                   for (x, y) in A.FL_HOLES_A + A.FL_HOLES_B],
                  notes=["Origin = base axis. +Y side holes (y = +40.5) take bracket B; -Y side (y = -41.4) bracket A."]))
    # ---------------------------------------------------------------- ARM-004A/B upper arm (origin = shoulder axis, +X = towards the elbow)
    ua = slot_x(A.UA_HALF_W, A.UA_TOP_C - A.Z_SH)
    sp = [(z - A.Z_SH, 0, A.HOLE_M3, "spacer") for z in A.UA_SPACERS]
    F.append(Flat("ARM-004A", "Upper arm A (servo side)", ua,
                  horn_holes("shoulder ") + sp +
                  [(A.L1, 0, A.HORN_CLEAR, "elbow servo boss / horn clearance")] +
                  [(A.L1 + u, x, A.HOLE_M3, "elbow servo standoff") for (u, x) in A.SERVO_HOLES],
                  notes=["Origin = shoulder axis; elbow axis at (140, 0)."]))
    F.append(Flat("ARM-004B", "Upper arm B (bearing side)", ua,
                  [(0, 0, A.HOLE_SHOULDER, "shoulder screw (4 mm shoulder)")] + sp +
                  [(A.L1, 0, A.SEAT_F604, "F604 bearing seat: ream to 12 H7 or fix with retaining compound")],
                  notes=["Origin = shoulder axis; elbow axis at (140, 0)."]))
    # ---------------------------------------------------------------- ARM-003A/B shoulder brackets (L bend)
    zc = A.Z_FL[1] + A.R_IN                      # bend tangent on the upright
    v_t = -(A.Z_SH - zc)                         # -39.8
    v_b = v_t - A.BA                             # other end of the bend zone
    v_end = v_b - (A.BR_FL_LEN - A.R_IN)         # flange tip
    v_fl = v_b - (A.BR_FL_LEN - A.R_IN) / 2      # flange hole row
    w = A.BR_HALF_W
    s, m, e = _arc_pts(0, 0, w, 0, 180)
    br = cq.Face.makeFromWires(cq.Workplane("XY").moveTo(w, v_end).lineTo(*s).threePointArc(m, e)
                               .lineTo(-w, v_end).close().val())
    bend = [(-w, (v_t + v_b) / 2, w, (v_t + v_b) / 2)]
    flh = [(x, round(v_fl, 3), A.HOLE_M3, "flange screw to turntable") for (x, _) in A.FL_HOLES_A]
    bnote = (f"Bend 90 deg, inner radius 3, bend line (centre of the bend zone) at y = {(v_t + v_b) / 2:.3f}; "
             f"bend zone {v_b:.3f} to {v_t:.3f}. Formed height: flange underside to shoulder axis = "
             f"{A.Z_SH - A.Z_FL[0]:.1f}.")
    F.append(Flat("ARM-003A", "Shoulder bracket A (servo side)", br,
                  [(0, 0, A.HORN_CLEAR, "shoulder servo boss / horn clearance")] +
                  [(x, u, A.HOLE_M3, "shoulder servo standoff") for (u, x) in A.SERVO_HOLES] + flh,
                  bends=bend, notes=["Origin = shoulder axis.", bnote,
                                     "Flange bends towards the OUTSIDE (the face the servo stands off)."]))
    F.append(Flat("ARM-003B", "Shoulder bracket B (bearing side)", br,
                  [(0, 0, A.SEAT_F604, "F604 bearing seat: ream to 12 H7 or fix with retaining compound")] + flh,
                  bends=bend, notes=["Origin = shoulder axis.", bnote,
                                     "Flange bends towards the OUTSIDE (the face the bearing flange sits on)."]))
    # ---------------------------------------------------------------- ARM-005A/B forearm (end flange)
    xb = A.FA_XB                                 # 131, bend tangent on the plate
    u_b = xb + A.BA
    fl_flat = (A.Y_FORE[0] - A.R_IN) - (A.Y_FORE[1] - A.FL_LEN)     # 14.5 - 5.5 = 9
    u_end = u_b + fl_flat
    u_fl = u_b + ((A.Y_FORE[0] - A.R_IN) - 10.0)                   # hole 10 from the arm centreline
    h, hf = A.FA_HALF_W, A.FA_FL_HALF
    s, m, e = _arc_pts(0, 0, h, 90, 270)
    fa = cq.Face.makeFromWires(cq.Workplane("XY").moveTo(0, h).threePointArc(m, e).lineTo(xb - 1.0, -h)
                               .lineTo(xb - 1.0, -hf).lineTo(u_end, -hf).lineTo(u_end, hf).lineTo(xb - 1.0, hf)
                               .lineTo(xb - 1.0, h).close().val())
    fsp = [(x, 0, A.HOLE_M3, "spacer") for x in A.FA_SPACERS]
    ffl = [(round(u_fl, 3), dz, A.HOLE_M3, "end plate screw") for dz in (-6.0, 6.0)]
    fbend = [((xb + u_b) / 2, -hf, (xb + u_b) / 2, hf)]
    fnote = (f"Bend 90 deg, inner radius 3, bend line at x = {(xb + u_b) / 2:.3f}; bend zone {xb:.3f} to {u_b:.3f}. "
             f"Formed: flange outer face {A.L2 - A.T:.1f} from the elbow axis (end plate face at {A.L2:.0f}).")
    F.append(Flat("ARM-005A", "Forearm A (servo side)", fa, horn_holes("elbow ") + fsp + ffl, bends=fbend,
                  notes=["Origin = elbow axis; +X towards the tool.", fnote,
                         "Flange bends towards the INSIDE of the arm (towards forearm B)."]))
    F.append(Flat("ARM-005B", "Forearm B (bearing side)", fa,
                  [(0, 0, A.HOLE_SHOULDER, "elbow shoulder screw (4 mm shoulder)")] + fsp + ffl, bends=fbend,
                  notes=["Origin = elbow axis; +X towards the tool.", fnote,
                         "Flange bends towards the INSIDE of the arm (towards forearm A)."]))
    # ---------------------------------------------------------------- ARM-006 end plate
    F.append(Flat("ARM-006", "End plate", square(50, 50),
                  [(y, z, A.HOLE_M3, "forearm flange screw, countersunk 90 deg x 6.3 on the FRONT face")
                   for (y, z) in A.FA_FL_HOLES] +
                  [(y, z, A.HOLE_M3, "tool / gripper mounting, 30 mm square") for (y, z) in A.TOOL_HOLES],
                  notes=["Origin = tool point (centre of the front face)."]))
    return F


def bent_volume_check(fl, solid):
    """Volume of a bent part = T * (flat area + (mid-plane arc length - BA) * bend width)."""
    mid = math.pi / 2 * (arm.R_IN + arm.T / 2)
    extra = sum(math.hypot(b[2] - b[0], b[3] - b[1]) for b in fl.bends) * (mid - arm.BA)
    return arm.T * (fl.face().Area() + extra), solid.Volume()


if __name__ == "__main__":
    P = {p["pno"]: p for p in arm.build() if p["pno"].startswith("ARM")}
    for fl in flats():
        f = fl.face()
        bb = f.BoundingBox()
        thick = 2.0 if fl.pno == "ARM-008" else arm.T
        expect, vol = bent_volume_check(fl, P[fl.pno]["solid"]) if fl.bends else (thick * f.Area(), P[fl.pno]["solid"].Volume())
        print(f"{fl.pno:9s} {fl.name:34s} flat {bb.xlen:7.2f} x {bb.ylen:7.2f}  holes {len(fl.holes):2d}  "
              f"vol check {expect:9.1f} vs 3D {vol:9.1f}  ({(vol - expect) / vol * 100:+.2f}%)")
