"""Write docs/part-dimensions.md from the model parameters, the flat patterns and the verification report."""
import sys
import arm
import flats

A = arm
out = sys.argv[1]


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


L = []
w = L.append

w("""# Part dimensions and design notes

Every custom part of the arm with its exact dimensions, the bought parts it is designed around, the fasteners, and why each choice was made. The numbers come straight from the CAD model (`cad/python/arm.py`), so this file, the STEP files, the DXFs and the drawing PDF all agree.

> **AI-assisted CAD.** The detailed CAD (parts, assembly, flat patterns, drawings) was generated with Claude, an AI assistant, as a parametric Python model in CadQuery, from the requirements, decisions and concept layout Daniel set in this repo. Daniel uses it in Fusion for the joints, motion study and stress study.

## How to use the files in Fusion

1. **Open the assembly.** Upload `cad/step/robotic-arm-assembly.step` to a Fusion project with the Data Panel's Upload button, then open it. It comes in as four sub-assemblies that match the moving groups: *Base (fixed)*, *Turntable (base joint)*, *Upper arm (shoulder joint)* and *Forearm (elbow joint)*. Every component is named with its part number, for example `ARM-003A Shoulder bracket A (servo side)`.
2. **Add the joints with the script.** In Fusion go to Utilities > Add-Ins > Scripts and Add-Ins, click **+** > *Script or add-in from device*, pick the `cad/fusion/ArmJoints` folder, then select ArmJoints and click Run. It locks each group's parts together (rigid groups), grounds the base, adds revolute joints at the base, shoulder and elbow, and sets the joint limits from [Checks](#checks-done-in-the-cad-model). A STEP file can't carry joints, so this is needed after every fresh import.
3. **Or add them by hand:** Assemble > Rigid Group with *Include Children* on each of the four groups; ground *Base (fixed)*; then Assemble > As-built Joint, type Revolute, between turntable and base (circle edge of the turntable), upper arm and turntable (edge of the shoulder screw head), forearm and upper arm (edge of the elbow screw head). Save it as a Fusion design afterwards.
4. **Assign materials** (Physical Material): 5052-H32 aluminium for the `ARM` plates, PTFE for ARM-008, brass for the sleeves, steel for the fasteners and bearings. The servo blocks are simplified solids: override their mass to 60 g each.
5. **Stress study (R4):** use `cad/step/parts/` for single parts. ARM-003A/B and ARM-004A/B are the most loaded.

To regenerate everything after changing a parameter, see [cad/README.md](../cad/README.md).

## Axes and reference pose

- Origin on the base axis at desk level. **X** forward (the reach direction), **Y** left, **Z** up.
- Reference pose (how the STEP is posed): shoulder 90° (upper arm vertical), elbow −90° (forearm horizontal, pointing +X).
- Servos sit on the **−Y** side ("A" parts). Each joint is also supported on the **+Y** side ("B" parts) by an F604ZZ flanged bearing and a shoulder screw.
""")

w(f"""## Key dimensions

| | mm |
| --- | --- |
| Shoulder axis above the desk | {f(A.Z_SH)} |
| L1, shoulder axis to elbow axis | {f(A.L1)} |
| L2, elbow axis to the tool point (end plate front face centre) | {f(A.L2)} |
| Base plate | 180 × 180 |
| Base legs (standoffs) | {f(A.LEG)} |
| Turntable diameter | 110 |
| Upper arm plates, width × length | {f(2 * A.UA_HALF_W)} × {f(A.UA_TOP_C - A.Z_SH + 2 * A.UA_HALF_W)} |
| Forearm plates, width | {f(2 * A.FA_HALF_W)} |
| End plate | 50 × 50, tool holes 4 × M3 on a 30 mm square |
| Sheet thickness | {f(A.T)} |

### Z stack at the base (heights above the desk)

| Item | Z from | Z to |
| --- | --- | --- |
| Base plate ARM-001 | {f(A.Z_BASE[0])} | {f(A.Z_BASE[1])} |
| Legs, 4 × M3 × {f(A.LEG)} standoffs | {f(A.Z_BASE[1])} | {f(A.Z_TOP[0])} |
| Base top plate ARM-007 | {f(A.Z_TOP[0])} | {f(A.Z_TOP[1])} |
| Base servo (hangs under the top plate), bottom → case top | {f(A.SERVO_BASE_Z0)} | {f(A.SERVO_BASE_Z0 + 40.4)} |
| PTFE slide ring ARM-008 | {f(A.Z_RING[0])} | {f(A.Z_RING[1])} |
| Turntable ARM-002 (sits on the base servo horn) | {f(A.Z_TT[0])} | {f(A.Z_TT[1])} |
| Bracket flanges | {f(A.Z_FL[0])} | {f(A.Z_FL[1])} |

Gap between the PTFE ring and the turntable: {f(A.Z_TT[0] - A.Z_RING[1])} mm. The base servo carries the turntable; the ring only takes over when the arm's moment tips the turntable, so the servo output shaft is not left carrying the whole bending moment.

### Y stack across the joints (plate faces)

| Plate | Y from | Y to |
| --- | --- | --- |
| Shoulder bracket A (servo side) | {f(A.Y_BR_A[0])} | {f(A.Y_BR_A[1])} |
| Upper arm A | {f(A.Y_UA_A[0])} | {f(A.Y_UA_A[1])} |
| Forearm A | {f(-A.Y_FORE[1])} | {f(-A.Y_FORE[0])} |
| Forearm B | {f(A.Y_FORE[0])} | {f(A.Y_FORE[1])} |
| Upper arm B | {f(A.Y_UA_B[0])} | {f(A.Y_UA_B[1])} |
| Shoulder bracket B (bearing side) | {f(A.Y_BR_B[0])} | {f(A.Y_BR_B[1])} |

Spacers: upper arm plates 45 apart (M3 × 45 standoffs), forearm plates 35 apart (M3 × 35 standoffs).

**Shoulder, servo side:** DS3235 on 4 × M3 × 10 standoffs off the outside of bracket A (case top 0.4 mm from the plate). Its boss and horn pass through the Ø21 hole; upper arm A screws to the horn face with 4 × M3 × 6 button heads. Gap from bracket A to upper arm A: {f(A.Y_UA_A[0] - A.Y_BR_A[1])}.

**Shoulder, bearing side (outside in):** shoulder screw 4 × 10 → F604ZZ inner ring (bearing seated in bracket B, flange on the outside face) → sleeve 6 OD × 4.1 ID × {f(A.Y_BR_B[0] - A.Y_UA_B[1])} → upper arm B → M3 nut with threadlocker. The clamped stack is 4 + {f(A.Y_BR_B[0] - A.Y_UA_B[1])} + 3 = {f(4 + A.Y_BR_B[0] - A.Y_UA_B[1] + 3)} against a 10 mm shoulder, so the nut clamps the stack with 0.2 mm to spare.

**Elbow, servo side:** DS3218MG on 4 × M3 × 10 standoffs off the outside of upper arm A; forearm A screws to its horn. Gap from upper arm A to forearm A: {f(-A.Y_FORE[1] - A.Y_UA_A[1])}.

**Elbow, bearing side:** shoulder screw 4 × 8 → F604ZZ inner ring (seated in upper arm B) → sleeve × {f(A.Y_UA_B[0] - A.Y_FORE[1])} → forearm B → M3 nut with threadlocker. Stack 4 + {f(A.Y_UA_B[0] - A.Y_FORE[1])} + 3 = {f(4 + A.Y_UA_B[0] - A.Y_FORE[1] + 3)} against an 8 mm shoulder.

The sleeves are 6 mm OD so they touch only the bearing's inner ring (an F604's inner-ring land is about Ø6.1); a bigger washer would rub on the shield and outer ring. Sheet 2 of the drawing PDF shows both joints in section.
""")

w("""## Custom parts

Hole positions are from the origin named for each part, in the flat pattern (the same coordinates as the DXF). All holes Ø3.2 are M3 clearance. Bent parts: inner radius 3, K-factor 0.44, bend allowance 6.786 per 90° bend.
""")

for fl in flats.flats():
    face = fl.face()
    bb = face.BoundingBox()
    w(f"### {fl.pno} {fl.name}\n")
    w(f"- **Material:** {fl.material}, qty {fl.qty}")
    w(f"- **Flat size:** {f(bb.xlen)} × {f(bb.ylen)}")
    for n in fl.notes:
        w(f"- {n}")
    if fl.holes:
        w("\n| Hole | X | Y | Ø | What it's for |\n| --- | --- | --- | --- | --- |")
        for i, (x, y, d, note) in enumerate(fl.holes):
            w(f"| H{i + 1} | {f(x)} | {f(y)} | {f(d)} | {note} |")
    w("")

w("""### ARM-009 Shoulder sleeve and ARM-010 Elbow sleeve

- 6 OD × 4.1 ID, lengths 3.2 (shoulder) and 1.3 (elbow). Cut from 6 × 1 brass or aluminium tube and open the bore to 4.1, or turn from rod. Lengths are set by the stack-ups above.

## Bought parts and the dimensions designed around

| Part | Dimensions used | Source |
| --- | --- | --- |
| DS3218MG servo (base, elbow) | Case 40 × 20 × 40.4 high; output shaft 10 mm from the case centre; tabs 54.4 long, 3.2 thick, underside 27.6 from the bottom; 4 × Ø4.5 tab holes on 49.5 × 10; boss Ø11.8 × 1.1; 25T spline | Measured from DSSERVO's official STEP model and drawing |
| DS3235 servo (shoulder) | Same as the DS3218MG above the tabs; case 37.2 high, tab underside 24.4 from the bottom | DSSERVO drawing |
| 25T aluminium disc horn (comes with each servo) | Disc Ø20 × 2.5, top face 6.1 above the case top; 4 × M3 tapped holes on a 14 mm circle; centre screw | Measured from the STEP model |
| F604ZZ flanged bearing | 4 bore × 12 OD × 4 wide; flange Ø13.5 × 1.0 | Standard size |
| M3 shoulder screw | 4 mm shoulder; head Ø6 × 3; M3 thread 4 long; shoulders 10 and 8 | Standard catalogue item |
| M3 hex standoffs | 5.5 across flats, female-female; 45, 35 and 10 long | Standard sizes |

The servo blocks in the STEP are simplified (box, tabs, boss, spline). For renders you can swap in DSSERVO's own STEP model: its shaft axis and tab holes line up with these.

## Fasteners

| Part no. | Item | Qty | Where |
| --- | --- | --- | --- |
| FST-001 | M3 shoulder screw, 4 mm shoulder × 10 | 1 | Shoulder joint, +Y |
| FST-002 | M3 shoulder screw, 4 mm shoulder × 8 | 1 | Elbow joint, +Y |
| FST-003 | M3 hex nut ISO 4032 | 6 | Joint screws (2, with threadlocker), PTFE ring locators (4) |
| FST-004 | M3 nyloc nut ISO 10511 | 8 | Bracket flanges to turntable (4), end plate to forearm flanges (4) |
| FST-005 | M3 × 6 button head ISO 7380 | 36 | Plates to standoffs, plates to servo horns, PTFE ring locators |
| FST-006 | M3 × 8 countersunk ISO 10642 | 8 | Base plate to legs (from below), top plate to base-servo standoffs (from above) |
| FST-007 | M3 × 12 countersunk ISO 10642 | 8 | Turntable to bracket flanges (from below), end plate to forearm flanges (from the front) |
| FST-008 | M3 × 8 socket head ISO 4762 | 12 | Servo tabs to their standoffs |
| FST-009 | M3 washer DIN 125, 0.5 thick | 4 | Between each base-servo tab and its standoff |
| FST-010 | M3 × 45 hex standoff F-F | 6 | Base legs (4), upper arm spacers (2) |
| FST-011 | M3 × 35 hex standoff F-F | 2 | Forearm spacers |
| FST-012 | M3 × 10 hex standoff F-F | 12 | Servo mounts (4 per servo) |

Countersunk screws are used wherever a head would rub or stand proud: under the turntable (only 0.2 mm above the PTFE ring), on the base plate's underside (it sits on the desk), and on the end plate's tool face. Everything else uses low button heads (1.65 high), which keeps at least 1 mm between heads and the next moving plate.

## Design reasons

- **Servo on standoffs, horn through the plate.** Each joint servo stands 10 mm off its plate so the horn passes through a Ø21 hole and the moving plate bolts straight to the horn face. The torque path is servo → horn → plate, with no extra couplers.
- **Bearing on the opposite side.** The servo's own output bearing is not built for the bending moment of a 140 mm link. The +Y bearing and shoulder screw carry the arm as a simply supported beam, so the servo mainly supplies torque.
- **Paired plates with spacers.** Two thin plates 35–45 mm apart are much stiffer in twist than one thick plate of the same mass, and the space between them holds the joint hardware.
- **PTFE ring under the turntable.** The base servo positions the turntable; the ring stops the turntable from tipping into the servo shaft. It floats between the plates and is kept centred by four button heads.
- **Washer under the base servo tabs.** With standard 10 mm standoffs, the 0.5 mm washer sets the turntable 0.2 mm above a standard 2 mm PTFE sheet. If your servo sits differently, change the washer.
- **End flanges on the forearm.** Bending the forearm ends inward gives the end plate a 21 mm wide mounting face on each side without another bracket. Bend reliefs keep the flange clear of the tool-mounting holes.
- **Upper arm 28 wide.** This leaves 3.5 mm of metal each side of the Ø21 elbow hole.

## Checks done in the CAD model

From `cad/python/verify.py` (full output in `cad/python/verify_report.txt`):
""")
for line in open("verify_report.txt").read().splitlines():
    if line.strip():
        w("    " + line)
w("""
What the numbers mean for the requirements:

- **R1 reach:** the tool point reaches (250, 0) with the elbow bent 31°, so the kinematics pass. With only the plain end plate, its lower edge would go 20 mm into the desk in that pose; the end plate centre can get to 25 mm above the desk. A gripper moves the tool point to its fingertips, which is what touches the desk.
- **R3 torque:** shoulder margin 3.1× with the real CAD masses (needs 3), elbow 5.0×. The shoulder is close to the limit, so don't add mass to the upper arm or forearm without rechecking.
- **R5 range:** the shoulder is clear from −120° to +115° (235°) and the elbow from −180° to +70° (250°) relative to the reference pose. The base turns freely. Use these as the Fusion joint limits.
- **R6 stability:** with the arm straight out and 200 g, the centre of mass is about 82 mm from the base axis, inside the 90 mm base half-width. The base can still be clamped through the four corner holes.
- **R4 strength:** not done here. That's the Fusion stress study.

## Things to confirm before making parts

- Measure a real servo's tab thickness (3.0–3.2 on the model) and horn height: they set the PTFE gap and the joint gaps.
- The lower servo holes in bracket A are 3.5 mm from the bend. If they distort in bending, drill them after bending.
- Laser-cut Ø12 bearing seats vary: ream to 12 H7, or use retaining compound.
""")
open(out, "w").write("\n".join(L) + "\n")
print("wrote", out, len("\n".join(L)))
