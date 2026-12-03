# Desktop Robotic Arm: Design and Simulation

<!-- Week 4: put the motion GIF and a render here, then a one-paragraph summary. -->

A 3-joint desktop robotic arm designed as if it were going to be manufactured: 3 mm aluminium plate, off-the-shelf bearings, M3 fasteners and DSSERVO servos. The CAD is a parametric Python model (CadQuery) that exports STEP files, DXF flat patterns and a drawing set; Autodesk Fusion is used for the joints, motion study and stress study. It is checked against written requirements with those studies and with Python kinematics, workspace and servo-torque analysis.

![Isometric view of the CAD assembly](media/cad-iso.png)

*AI-assisted CAD: the detailed parts, assembly, flat patterns and drawings were generated with Claude from the requirements and decisions in this repo. See [docs/part-dimensions.md](docs/part-dimensions.md).*

**Status:** Week 3 of 4: detailed CAD done; next, joints, motion study and stress study in Fusion.

## Spec at a glance

| | |
| --- | --- |
| Joints | Base rotation, shoulder, elbow, plus an end plate (a gripper if time allows) |
| Reach | 250 mm on the desk (L1 = L2 = 140 mm) |
| Payload | 200 g |
| Actuators | DSSERVO DS3235 at the shoulder, DS3218MG at the base and elbow |
| Construction | 3 mm 5052 aluminium, laser-cut or bent; off-the-shelf bearings; M3 fasteners; no 3D-printed parts |
| Mass | About 0.93 kg (from the CAD) |

The full numbered requirements are in [docs/design-spec.md](docs/design-spec.md). The checks are in [docs/verification-plan.md](docs/verification-plan.md).

## Repository layout

| Folder | What goes in it |
| --- | --- |
| `docs/` | Design spec, verification plan, servo selection, part dimensions, and the design note in Week 4 |
| `python/` | Kinematics, workspace and torque scripts |
| `cad/` | STEP assembly and parts, the Python model that generates them, and the CAD conventions |
| `drawings/` | Drawing set PDF: general arrangement, joint sections, one sheet per plate part |
| `dxf/` | Flat patterns for every plate part |
| `bom/` | Parts list with the part numbers used to name Fusion components (`bom.csv`) |
| `media/` | Renders, plots, GIFs and the concept sketch |

## Running the Python

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python python\arm_2link_pose.py
```

First-time setup on Windows is covered in [SETUP.md](SETUP.md).

## Plan

| Week | Dates | Milestone |
| --- | --- | --- |
| 1 | 16–22 Nov 2026 | Tools installed, Python basics, requirements, first verification plan, concept sketch, servo chosen |
| 2 | 23–29 Nov | Parts modelled in Fusion from plate and sheet metal; first assembly |
| 3 | 30 Nov–6 Dec | Joints and limits, motion study, physical properties, stress study, drawings, flat patterns |
| 4 | 7–13 Dec | Kinematics, workspace and torque plots, verification results, GIF, design note. Tag v1.0 |

### Week 1

- [x] Tools installed and first push to GitHub ([SETUP.md](SETUP.md))
- [x] `python/arm_2link_pose.py` runs
- [x] Fill in and freeze [docs/design-spec.md](docs/design-spec.md)
- [x] First draft of [docs/verification-plan.md](docs/verification-plan.md)
- [x] Concept layout drawing: [media/concept-sketch.png](media/concept-sketch.png) ([PDF for printing](media/concept-sketch.pdf))
- [x] Servos chosen: DS3235 at the shoulder, DS3218MG at the base and elbow ([docs/servo-selection.md](docs/servo-selection.md))

### Weeks 2–3

- [x] Every part modelled with real hole patterns, and the assembly ([cad/](cad/), AI-assisted)
- [x] Interference check, joint-range sweep, torque margins and tipping check from the CAD ([cad/python/verify_report.txt](cad/python/verify_report.txt))
- [x] DXF flat patterns ([dxf/](dxf/)) and drawing set ([drawings/robotic-arm-drawings.pdf](drawings/robotic-arm-drawings.pdf))
- [ ] Assembly in Fusion with revolute joints and limits; motion study
- [ ] Physical materials assigned; mass and centre of mass checked in Fusion
- [ ] Stress study of the shoulder brackets and upper arm (R4)

### Done when (v1.0)

- [ ] README with renders and a GIF
- [x] Drawings PDF and DXF files
- [ ] Python scripts that run with one command
- [ ] Completed verification table
- [ ] 2-page design note

## Progress log

One line at the end of each week: what got done, and the top three tasks for next week.

- **2026-12-03:** Detailed CAD done (AI-assisted): 13 custom parts, servos, F604 bearings and all fasteners, as STEP files, DXF flat patterns and a 13-sheet drawing set. Changes from the concept: PTFE slide ring instead of the ring bearing, F604ZZ (4 mm bore) bearings with 4 mm shoulder screws, standard standoff lengths. CAD checks: no interferences, shoulder margin 3.1×, centre of mass inside the base. Next: Fusion joints and motion study, stress study, verification table.
- **2026-11-18:** Python 3.15 environment working; first push to GitHub. Spec frozen: 140/140 mm links, 200 g payload, 3× servo margin, FEA safety factor 3, 3 mm 5052 aluminium, end plate. Servos: DS3235 at the shoulder, DS3218MG at the base and elbow. Dropped costing to focus on CAD, simulation and Python.
- **2026-11-16:** Repo set up with folder layout, spec and verification templates, and the Week 1 starter script.
