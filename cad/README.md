# CAD

The detailed CAD is a parametric Python model (CadQuery). Fusion is used on top of it for joints, the motion study and the stress study.

> **AI-assisted CAD.** The parts, assembly, flat patterns and drawings in this repo were generated with Claude, an AI assistant, from the requirements, decisions and concept layout in `docs/` and `media/concept-sketch.png`. Dimensions and design reasons: [docs/part-dimensions.md](../docs/part-dimensions.md).

## Files

| Path | What it is |
| --- | --- |
| `step/robotic-arm-assembly.step` | Whole arm in the reference pose, as four sub-assemblies (base, turntable, upper arm, forearm). Open this in Fusion. |
| `step/parts/ARM-*.step` | Each custom part on its own, in its assembly position (for stress studies) |
| `python/arm.py` | The model: every dimension is a named parameter at the top |
| `python/flats.py` | Flat patterns of the sheet parts |
| `python/verify.py` | Interference check, joint-range sweeps, reach, masses, torque margins, tipping. Output in `python/verify_report.txt` |
| `python/export.py` | Writes the STEP files and the DXFs |
| `python/drawings.py` | Writes `drawings/robotic-arm-drawings.pdf` (uses `hlr.py`) |
| `python/docgen.py` | Writes `docs/part-dimensions.md` |
| `fusion/ArmJoints/` | Fusion script: after importing the STEP, adds rigid groups, grounds the base, and adds the base, shoulder and elbow joints with limits |

Drawing PDFs are in `../drawings/`, DXF flat patterns in `../dxf/`.

## Regenerating after a change

CadQuery needs Python 3.12 (it has no wheels for 3.15 yet), so use a separate venv:

```powershell
py install 3.12
py -V:3.12 -m venv .venv-cad
.\.venv-cad\Scripts\Activate.ps1
python -m pip install cadquery ezdxf
cd cad\python
python verify.py
python export.py ..\..
python docgen.py ..\..\docs\part-dimensions.md
```

`drawings.py` also needs `rsvg-convert` to turn the SVG sheets into a PDF.

## Conventions

- **Units:** mm.
- **One component per physical part**, named with its part number from `bom/bom.csv`, for example `ARM-003A Shoulder bracket A (servo side)`.
- **Origin and axes:** base axis at desk level, X forward (the reach direction), Y left, Z up.
- **Reference pose:** shoulder 90° (upper arm vertical), elbow −90° (forearm horizontal).
- **Layout:** servos on the −Y side ("A" parts); each joint is also supported on the +Y side ("B" parts) by an F604ZZ flanged bearing and an M3 shoulder screw.
- **Bought parts** are simplified solids at their measured dimensions. Don't commit vendor CAD files (DSSERVO's STEP) to this public repo.
- **Physical properties:** in Fusion, assign 5052-H32 aluminium to the plates and set each servo's mass to 60 g, so mass, centre of mass and inertia are right. Project 2 reuses those numbers.
