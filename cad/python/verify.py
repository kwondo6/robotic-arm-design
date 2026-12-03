"""Design checks on the CAD model: interferences, joint-range sweeps (R5), reach (R1), masses and torques (R3).

Run:  python verify.py   (writes verify_report.txt next to this file)
"""
import itertools
import math
import sys
import cadquery as cq
from cadquery import Vector as V
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
import arm

DENS = {"5052 Al": 2.68e-3, "6061 Al": 2.70e-3, "PTFE": 2.2e-3, "Steel": 7.85e-3, "Brass": 8.5e-3}   # g/mm^3
SERVO_MASS = {"SRV-001": 60.0, "SRV-002": 60.0, "SRV-003": 60.0}   # g, datasheets
PAYLOAD = 200.0                                                    # g (R2)
STALL = {"shoulder": 29.0, "elbow": 18.0}                          # kg.cm at 5 V (DS3235, DS3218MG)

out = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    out.append(s)


def common_vol(a, b):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(BRepAlgoAPI_Common(a.wrapped, b.wrapped).Shape(), g)
    return g.Mass()


def bb_overlap(a, b, tol=0.01):
    A, B = a.BoundingBox(), b.BoundingBox()
    return not (A.xmax < B.xmin - tol or B.xmax < A.xmin - tol or A.ymax < B.ymin - tol or
                B.ymax < A.ymin - tol or A.zmax < B.zmin - tol or B.zmax < A.zmin - tol)


def rot_y(shape, centre, ang):
    return shape.rotate(V(*centre), V(centre[0], centre[1] + 1, centre[2]), ang)


P = arm.build()
say(f"Model: {len(P)} solids")

# ---------------------------------------------------------------- 1. static interferences
clashes = []
for a, b in itertools.combinations(P, 2):
    if bb_overlap(a["solid"], b["solid"]):
        v = common_vol(a["solid"], b["solid"])
        if v > 0.01:
            clashes.append((round(v, 2), a["name"], b["name"]))
say(f"\n1. Interferences in the reference pose: {len(clashes)}")
for c in sorted(clashes, reverse=True):
    say("   ", c)

# ---------------------------------------------------------------- 2. joint sweeps
G = {}
for p in P:
    G.setdefault(p["group"], []).append(p["solid"])
C = {k: cq.Compound.makeCompound(v) for k, v in G.items()}
SH, EL = (0, 0, arm.Z_SH), (0, 0, arm.Z_EL)
fixed = cq.Compound.makeCompound([C["base"], C["turn"]])


def free_ranges(angles, clash):
    """Contiguous clash-free ranges containing 0."""
    ok = [a for a, c in zip(angles, clash) if c < 0.01]
    lo = hi = 0
    while lo - 5 in ok:
        lo -= 5
    while hi + 5 in ok:
        hi += 5
    return lo, hi


angles = list(range(-180, 181, 5))
sh = [common_vol(rot_y(cq.Compound.makeCompound([C["upper"], C["fore"]]), SH, a), fixed) for a in angles]
lo, hi = free_ranges(angles, sh)
say(f"\n2a. Shoulder (rotation about +Y from upper arm vertical, + = leaning forward): clash-free {lo} to {hi} deg "
    f"({hi - lo} deg)")
el = [common_vol(rot_y(C["fore"], EL, b), C["upper"]) for b in angles]
lo, hi = free_ranges(angles, el)
say(f"2b. Elbow (rotation about +Y from forearm horizontal, + = folding down): clash-free {lo} to {hi} deg "
    f"({hi - lo} deg)")
say("    (servo travel is 270 deg; R5 needs >= 120 deg at shoulder and elbow, >= 180 deg at the base)")

# ---------------------------------------------------------------- 3. reach pose (R1)
# planar IK, tool point at (x, z); theta1 = upper arm angle from +X, theta2 = elbow angle (DH-style)
def ik(x, z, elbow_up=True):
    dx, dz = x, z - arm.Z_SH
    c2 = (dx * dx + dz * dz - arm.L1 ** 2 - arm.L2 ** 2) / (2 * arm.L1 * arm.L2)
    t2 = -math.acos(c2) if elbow_up else math.acos(c2)
    t1 = math.atan2(dz, dx) - math.atan2(arm.L2 * math.sin(t2), arm.L1 + arm.L2 * math.cos(t2))
    return math.degrees(t1), math.degrees(t2)


def pose(t1, t2):
    """Rotate the model from the reference pose (t1 = 90, t2 = -90) to (t1, t2)."""
    b = -(t2 - (-90.0))       # model elbow rotation about +Y (rotation about +Y turns +X towards -Z)
    a = -(t1 - 90.0)
    fore = rot_y(C["fore"], EL, b)
    moving = rot_y(cq.Compound.makeCompound([C["upper"], fore]), SH, a)
    return moving


for (x, z) in ((250.0, 0.0), (250.0, 25.0)):
    t1, t2 = ik(x, z)
    m = pose(t1, t2)
    bb = m.BoundingBox()
    v = common_vol(m, fixed)
    say(f"\n3. R1 reach: tool point ({x:.0f}, {z:.0f}) -> shoulder {t1:.1f} deg, elbow {t2:.1f} deg "
        f"(not straight); lowest point of the arm z = {bb.zmin:.1f} mm; clash with base {v:.2f} mm^3")

# ---------------------------------------------------------------- 4. masses and torques
def props(shape):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, g)
    c = g.CentreOfMass()
    return g.Mass(), (c.X(), c.Y(), c.Z())


rows = []
for p in P:
    vol, com = props(p["solid"])
    m = SERVO_MASS.get(p["pno"]) if p["mat"] == "Servo" else vol * DENS[p["mat"]]
    if p["name"].startswith(("Shoulder screw", "Elbow screw")):
        pass
    rows.append((p["name"], p["pno"], m, com, p["group"]))
# screws: shanks are not modelled for most fasteners; add a nominal 0.4 g per M3 screw for the shank
for p in P:
    if p["pno"] in ("FST-005", "FST-008"):
        rows.append((p["name"] + " shank", p["pno"], 0.4, p["solid"].Center().toTuple(), p["group"]))

say("\n4. Masses (g) of the custom parts")
for name, pno, m, com, g in rows:
    if pno.startswith("ARM"):
        say(f"   {pno:9s} {name:36s} {m:7.1f}")
tot = {}
for _, _, m, _, g in rows:
    tot[g] = tot.get(g, 0) + m
say("   group totals:", {k: round(v, 1) for k, v in tot.items()}, "  whole arm:", round(sum(tot.values()), 1))


def stretched_x(com, g):
    """x of a point after posing the arm straight out horizontally (shoulder 0 deg, elbow 0 deg)."""
    x, y, z = com
    if g == "fore":                         # elbow: forearm from horizontal to in line with the upper arm
        dx, dz = x, z - arm.Z_EL
        x, z = -dz, arm.Z_EL + dx
    if g in ("fore", "upper"):              # shoulder: upper arm from vertical to horizontal (+X)
        dx, dz = x, z - arm.Z_SH
        x, z = dz, arm.Z_SH - dx
    return x


gN = 9.81e-3
reach = arm.L1 + arm.L2
Ts = (sum(m * stretched_x(c, g) for _, _, m, c, g in rows if g in ("upper", "fore")) + PAYLOAD * reach) * gN / 1000
Te = (sum(m * (stretched_x(c, g) - arm.L1) for _, _, m, c, g in rows if g == "fore") + PAYLOAD * arm.L2) * gN / 1000
kgcm = lambda t: t / 0.0981
say(f"\n5. Worst-case static torque (arm straight out, 200 g at the tool point)")
say(f"   shoulder {Ts:.3f} N.m = {kgcm(Ts):.2f} kg.cm; DS3235 stall {STALL['shoulder']} kg.cm -> "
    f"margin {STALL['shoulder'] / kgcm(Ts):.2f}x (R3 needs >= 3)")
say(f"   elbow    {Te:.3f} N.m = {kgcm(Te):.2f} kg.cm; DS3218MG stall {STALL['elbow']} kg.cm -> "
    f"margin {STALL['elbow'] / kgcm(Te):.2f}x")

# ---------------------------------------------------------------- 6. stability (R6)
M = sum(m for _, _, m, _, _ in rows) + PAYLOAD
mx = sum(m * (stretched_x(c, g) if g in ("upper", "fore") else c[0]) for _, _, m, c, g in rows) + PAYLOAD * reach
say(f"\n6. R6 stability, arm straight out with 200 g: total {M:.0f} g, centre of mass x = {mx / M:.1f} mm "
    f"(base plate edge at 90 mm) -> {'inside' if mx / M < 90 else 'OUTSIDE'} the footprint")

open(__file__.replace("verify.py", "verify_report.txt"), "w").write("\n".join(out) + "\n")
