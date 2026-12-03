# Part dimensions and design notes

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

## Key dimensions

| | mm |
| --- | --- |
| Shoulder axis above the desk | 102 |
| L1, shoulder axis to elbow axis | 140 |
| L2, elbow axis to the tool point (end plate front face centre) | 140 |
| Base plate | 180 × 180 |
| Base legs (standoffs) | 45 |
| Turntable diameter | 110 |
| Upper arm plates, width × length | 28 × 175 |
| Forearm plates, width | 26 |
| End plate | 50 × 50, tool holes 4 × M3 on a 30 mm square |
| Sheet thickness | 3 |

### Z stack at the base (heights above the desk)

| Item | Z from | Z to |
| --- | --- | --- |
| Base plate ARM-001 | 0 | 3 |
| Legs, 4 × M3 × 45 standoffs | 3 | 48 |
| Base top plate ARM-007 | 48 | 51 |
| Base servo (hangs under the top plate), bottom → case top | 6.7 | 47.1 |
| PTFE slide ring ARM-008 | 51 | 53 |
| Turntable ARM-002 (sits on the base servo horn) | 53.2 | 56.2 |
| Bracket flanges | 56.2 | 59.2 |

Gap between the PTFE ring and the turntable: 0.2 mm. The base servo carries the turntable; the ring only takes over when the arm's moment tips the turntable, so the servo output shaft is not left carrying the whole bending moment.

### Y stack across the joints (plate faces)

| Plate | Y from | Y to |
| --- | --- | --- |
| Shoulder bracket A (servo side) | -31.9 | -28.9 |
| Upper arm A | -26.2 | -23.2 |
| Forearm A | -20.5 | -17.5 |
| Forearm B | 17.5 | 20.5 |
| Upper arm B | 21.8 | 24.8 |
| Shoulder bracket B (bearing side) | 28 | 31 |

Spacers: upper arm plates 45 apart (M3 × 45 standoffs), forearm plates 35 apart (M3 × 35 standoffs).

**Shoulder, servo side:** DS3235 on 4 × M3 × 10 standoffs off the outside of bracket A (case top 0.4 mm from the plate). Its boss and horn pass through the Ø21 hole; upper arm A screws to the horn face with 4 × M3 × 6 button heads. Gap from bracket A to upper arm A: 2.7.

**Shoulder, bearing side (outside in):** shoulder screw 4 × 10 → F604ZZ inner ring (bearing seated in bracket B, flange on the outside face) → sleeve 6 OD × 4.1 ID × 3.2 → upper arm B → M3 nut with threadlocker. The clamped stack is 4 + 3.2 + 3 = 10.2 against a 10 mm shoulder, so the nut clamps the stack with 0.2 mm to spare.

**Elbow, servo side:** DS3218MG on 4 × M3 × 10 standoffs off the outside of upper arm A; forearm A screws to its horn. Gap from upper arm A to forearm A: 2.7.

**Elbow, bearing side:** shoulder screw 4 × 8 → F604ZZ inner ring (seated in upper arm B) → sleeve × 1.3 → forearm B → M3 nut with threadlocker. Stack 4 + 1.3 + 3 = 8.3 against an 8 mm shoulder.

The sleeves are 6 mm OD so they touch only the bearing's inner ring (an F604's inner-ring land is about Ø6.1); a bigger washer would rub on the shield and outer ring. Sheet 2 of the drawing PDF shows both joints in section.

## Custom parts

Hole positions are from the origin named for each part, in the flat pattern (the same coordinates as the DXF). All holes Ø3.2 are M3 clearance. Bent parts: inner radius 3, K-factor 0.44, bend allowance 6.786 per 90° bend.

### ARM-001 Base plate

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 180 × 180
- Origin = base axis. +X = front of the arm.

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 50 | 50 | 3.2 | leg screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H2 | 50 | -50 | 3.2 | leg screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H3 | -50 | 50 | 3.2 | leg screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H4 | -50 | -50 | 3.2 | leg screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H5 | 80 | 80 | 3.2 | desk fixing / clamp hole |
| H6 | 80 | -80 | 3.2 | desk fixing / clamp hole |
| H7 | -80 | 80 | 3.2 | desk fixing / clamp hole |
| H8 | -80 | -80 | 3.2 | desk fixing / clamp hole |

### ARM-007 Base top plate

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 120 × 120
- Origin = base axis (servo shaft). +X = front: the servo body sits towards -X.
- Engrave or mark +X: the servo holes are not symmetric front-to-back.

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 50 | 50 | 3.2 | leg screw |
| H2 | 50 | -50 | 3.2 | leg screw |
| H3 | -50 | 50 | 3.2 | leg screw |
| H4 | -50 | -50 | 3.2 | leg screw |
| H5 | -34.75 | -5 | 3.2 | base servo standoff, countersunk 90 deg x 6.3 on the TOP face |
| H6 | -34.75 | 5 | 3.2 | base servo standoff, countersunk 90 deg x 6.3 on the TOP face |
| H7 | 14.75 | -5 | 3.2 | base servo standoff, countersunk 90 deg x 6.3 on the TOP face |
| H8 | 14.75 | 5 | 3.2 | base servo standoff, countersunk 90 deg x 6.3 on the TOP face |
| H9 | 41.3 | 41.3 | 3.2 | PTFE ring locator screw |
| H10 | -41.3 | 41.3 | 3.2 | PTFE ring locator screw |
| H11 | -41.3 | -41.3 | 3.2 | PTFE ring locator screw |
| H12 | 41.3 | -41.3 | 3.2 | PTFE ring locator screw |
| H13 | 0 | 0 | 21 | base servo boss / horn clearance |

### ARM-008 PTFE slide ring

- **Material:** 2 mm PTFE sheet, qty 1
- **Flat size:** 110 × 110
- Floats between the top plate and the turntable (0.2 mm gap under the turntable).
- Kept centred by the 4 locator screw heads on the top plate.

### ARM-002 Turntable

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 110 × 110
- Origin = base axis. +Y side holes (y = +40.5) take bracket B; -Y side (y = -41.4) bracket A.

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 7 | 0 | 3.2 | horn screw |
| H2 | -7 | 0 | 3.2 | horn screw |
| H3 | 0 | 7 | 3.2 | horn screw |
| H4 | 0 | -7 | 3.2 | horn screw |
| H5 | 0 | 0 | 8 | clearance for the horn's centre screw |
| H6 | 14 | -41.4 | 3.2 | bracket flange screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H7 | -14 | -41.4 | 3.2 | bracket flange screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H8 | 14 | 40.5 | 3.2 | bracket flange screw, countersunk 90 deg x 6.3 on the BOTTOM face |
| H9 | -14 | 40.5 | 3.2 | bracket flange screw, countersunk 90 deg x 6.3 on the BOTTOM face |

### ARM-004A Upper arm A (servo side)

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 175 × 28
- Origin = shoulder axis; elbow axis at (140, 0).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 7 | 0 | 3.2 | shoulder horn screw |
| H2 | -7 | 0 | 3.2 | shoulder horn screw |
| H3 | 0 | 7 | 3.2 | shoulder horn screw |
| H4 | 0 | -7 | 3.2 | shoulder horn screw |
| H5 | 0 | 0 | 8 | clearance for the horn's centre screw |
| H6 | 48 | 0 | 3.2 | spacer |
| H7 | 93 | 0 | 3.2 | spacer |
| H8 | 140 | 0 | 21 | elbow servo boss / horn clearance |
| H9 | 105.25 | -5 | 3.2 | elbow servo standoff |
| H10 | 105.25 | 5 | 3.2 | elbow servo standoff |
| H11 | 154.75 | -5 | 3.2 | elbow servo standoff |
| H12 | 154.75 | 5 | 3.2 | elbow servo standoff |

### ARM-004B Upper arm B (bearing side)

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 175 × 28
- Origin = shoulder axis; elbow axis at (140, 0).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 0 | 0 | 4.1 | shoulder screw (4 mm shoulder) |
| H2 | 48 | 0 | 3.2 | spacer |
| H3 | 93 | 0 | 3.2 | spacer |
| H4 | 140 | 0 | 12 | F604 bearing seat: ream to 12 H7 or fix with retaining compound |

### ARM-003A Shoulder bracket A (servo side)

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 44 × 81.586
- Origin = shoulder axis.
- Bend 90 deg, inner radius 3, bend line (centre of the bend zone) at y = -43.193; bend zone -46.586 to -39.800. Formed height: flange underside to shoulder axis = 45.8.
- Flange bends towards the OUTSIDE (the face the servo stands off).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 0 | 0 | 21 | shoulder servo boss / horn clearance |
| H2 | -5 | -34.75 | 3.2 | shoulder servo standoff |
| H3 | 5 | -34.75 | 3.2 | shoulder servo standoff |
| H4 | -5 | 14.75 | 3.2 | shoulder servo standoff |
| H5 | 5 | 14.75 | 3.2 | shoulder servo standoff |
| H6 | 14 | -53.086 | 3.2 | flange screw to turntable |
| H7 | -14 | -53.086 | 3.2 | flange screw to turntable |

### ARM-003B Shoulder bracket B (bearing side)

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 44 × 81.586
- Origin = shoulder axis.
- Bend 90 deg, inner radius 3, bend line (centre of the bend zone) at y = -43.193; bend zone -46.586 to -39.800. Formed height: flange underside to shoulder axis = 45.8.
- Flange bends towards the OUTSIDE (the face the bearing flange sits on).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 0 | 0 | 12 | F604 bearing seat: ream to 12 H7 or fix with retaining compound |
| H2 | 14 | -53.086 | 3.2 | flange screw to turntable |
| H3 | -14 | -53.086 | 3.2 | flange screw to turntable |

### ARM-005A Forearm A (servo side)

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 159.786 × 26
- Origin = elbow axis; +X towards the tool.
- Bend 90 deg, inner radius 3, bend line at x = 134.393; bend zone 131.000 to 137.786. Formed: flange outer face 137.0 from the elbow axis (end plate face at 140).
- Flange bends towards the INSIDE of the arm (towards forearm B).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 7 | 0 | 3.2 | elbow horn screw |
| H2 | -7 | 0 | 3.2 | elbow horn screw |
| H3 | 0 | 7 | 3.2 | elbow horn screw |
| H4 | 0 | -7 | 3.2 | elbow horn screw |
| H5 | 0 | 0 | 8 | clearance for the horn's centre screw |
| H6 | 50 | 0 | 3.2 | spacer |
| H7 | 100 | 0 | 3.2 | spacer |
| H8 | 142.286 | -6 | 3.2 | end plate screw |
| H9 | 142.286 | 6 | 3.2 | end plate screw |

### ARM-005B Forearm B (bearing side)

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 159.786 × 26
- Origin = elbow axis; +X towards the tool.
- Bend 90 deg, inner radius 3, bend line at x = 134.393; bend zone 131.000 to 137.786. Formed: flange outer face 137.0 from the elbow axis (end plate face at 140).
- Flange bends towards the INSIDE of the arm (towards forearm A).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | 0 | 0 | 4.1 | elbow shoulder screw (4 mm shoulder) |
| H2 | 50 | 0 | 3.2 | spacer |
| H3 | 100 | 0 | 3.2 | spacer |
| H4 | 142.286 | -6 | 3.2 | end plate screw |
| H5 | 142.286 | 6 | 3.2 | end plate screw |

### ARM-006 End plate

- **Material:** 3 mm 5052-H32 aluminium, qty 1
- **Flat size:** 50 × 50
- Origin = tool point (centre of the front face).

| Hole | X | Y | Ø | What it's for |
| --- | --- | --- | --- | --- |
| H1 | -10 | -6 | 3.2 | forearm flange screw, countersunk 90 deg x 6.3 on the FRONT face |
| H2 | -10 | 6 | 3.2 | forearm flange screw, countersunk 90 deg x 6.3 on the FRONT face |
| H3 | 10 | -6 | 3.2 | forearm flange screw, countersunk 90 deg x 6.3 on the FRONT face |
| H4 | 10 | 6 | 3.2 | forearm flange screw, countersunk 90 deg x 6.3 on the FRONT face |
| H5 | -15 | -15 | 3.2 | tool / gripper mounting, 30 mm square |
| H6 | -15 | 15 | 3.2 | tool / gripper mounting, 30 mm square |
| H7 | 15 | -15 | 3.2 | tool / gripper mounting, 30 mm square |
| H8 | 15 | 15 | 3.2 | tool / gripper mounting, 30 mm square |

### ARM-009 Shoulder sleeve and ARM-010 Elbow sleeve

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

    Model: 109 solids
    1. Interferences in the reference pose: 0
    2a. Shoulder (rotation about +Y from upper arm vertical, + = leaning forward): clash-free -120 to 115 deg (235 deg)
    2b. Elbow (rotation about +Y from forearm horizontal, + = folding down): clash-free -180 to 70 deg (250 deg)
        (servo travel is 270 deg; R5 needs >= 120 deg at shoulder and elbow, >= 180 deg at the base)
    3. R1 reach: tool point (250, 0) -> shoulder -6.8 deg, elbow -30.7 deg (not straight); lowest point of the arm z = -19.8 mm; clash with base 0.00 mm^3
    3. R1 reach: tool point (250, 25) -> shoulder 3.8 deg, elbow -41.8 deg (not straight); lowest point of the arm z = 5.3 mm; clash with base 0.00 mm^3
    4. Masses (g) of the custom parts
       ARM-001   Base plate                             259.8
       ARM-007   Base top plate                         112.0
       ARM-008   PTFE slide ring                         10.0
       ARM-002   Turntable                               75.3
       ARM-003A  Shoulder bracket A (servo side)         24.1
       ARM-003B  Shoulder bracket B (bearing side)       26.3
       ARM-004A  Upper arm A (servo side)                34.2
       ARM-004B  Upper arm B (bearing side)              36.9
       ARM-009   Shoulder sleeve                          0.4
       ARM-005A  Forearm A (servo side)                  31.3
       ARM-005B  Forearm B (bearing side)                31.8
       ARM-010   Elbow sleeve                             0.2
       ARM-006   End plate                               19.4
       group totals: {'base': 465.6, 'turn': 205.0, 'upper': 158.7, 'fore': 99.0}   whole arm: 928.2
    5. Worst-case static torque (arm straight out, 200 g at the tool point)
       shoulder 0.908 N.m = 9.26 kg.cm; DS3235 stall 29.0 kg.cm -> margin 3.13x (R3 needs >= 3)
       elbow    0.351 N.m = 3.58 kg.cm; DS3218MG stall 18.0 kg.cm -> margin 5.03x
    6. R6 stability, arm straight out with 200 g: total 1128 g, centre of mass x = 81.5 mm (base plate edge at 90 mm) -> inside the footprint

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

