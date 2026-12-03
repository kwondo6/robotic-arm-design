"""Export the CAD: assembly STEP (one sub-assembly per moving group), one STEP per custom part,
and a DXF flat pattern per sheet part.

Run:  python export.py <output folder>
"""
import math
import os
import sys
import cadquery as cq
import ezdxf
import arm
import flats

GROUP_NAMES = {"base": "Base (fixed)", "turn": "Turntable (base joint)", "upper": "Upper arm (shoulder joint)",
               "fore": "Forearm (elbow joint)"}


def slug(s):
    return "".join(c if c.isalnum() else "-" for c in s).strip("-").replace("--", "-").lower()


def export_step(P, out):
    os.makedirs(os.path.join(out, "cad", "step", "parts"), exist_ok=True)
    top = cq.Assembly(name="robotic-arm")
    subs = {}
    for g in ("base", "turn", "upper", "fore"):
        subs[g] = cq.Assembly(name=GROUP_NAMES[g])
    for p in P:
        subs[p["group"]].add(p["solid"], name=f'{p["pno"]} {p["name"]}', color=cq.Color(*p["col"]))
    for g in ("base", "turn", "upper", "fore"):
        top.add(subs[g], name=GROUP_NAMES[g])
    path = os.path.join(out, "cad", "step", "robotic-arm-assembly.step")
    top.save(path)
    files = [path]
    for p in P:
        if p["pno"].startswith("ARM"):
            f = os.path.join(out, "cad", "step", "parts", f'{p["pno"]}-{slug(p["name"].split(" (")[0])}.step')
            cq.exporters.export(p["solid"], f)
            files.append(f)
    return files


def _arc_angles(edge):
    c = edge.arcCenter()
    p0, p1, pm = edge.startPoint(), edge.endPoint(), edge.positionAt(0.5)
    ang = lambda p: math.degrees(math.atan2(p.y - c.y, p.x - c.x)) % 360
    a0, a1, am = ang(p0), ang(p1), ang(pm)
    ccw_has_mid = ((am - a0) % 360) < ((a1 - a0) % 360)
    return (c, edge.radius(), a0, a1) if ccw_has_mid else (c, edge.radius(), a1, a0)


def export_dxf(fl, path):
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 4          # mm
    doc.layers.add("CUT", color=7)
    doc.layers.add("BEND", color=1, linetype="DASHED")
    doc.layers.add("NOTES", color=3)
    msp = doc.modelspace()
    for e in fl.face().Edges():
        t = e.geomType()
        if t == "LINE":
            a, b = e.startPoint(), e.endPoint()
            msp.add_line((a.x, a.y), (b.x, b.y), dxfattribs={"layer": "CUT"})
        elif t == "CIRCLE":
            if e.IsClosed():
                c = e.arcCenter()
                msp.add_circle((c.x, c.y), e.radius(), dxfattribs={"layer": "CUT"})
            else:
                c, r, a0, a1 = _arc_angles(e)
                msp.add_arc((c.x, c.y), r, a0, a1, dxfattribs={"layer": "CUT"})
        else:
            raise ValueError(f"{fl.pno}: unexpected edge type {t}")
    for (x0, y0, x1, y1) in fl.bends:
        msp.add_line((x0, y0), (x1, y1), dxfattribs={"layer": "BEND"})
    bb = fl.face().BoundingBox()
    lines = [f"{fl.pno} {fl.name}", f"{fl.material}, qty {fl.qty}"] + fl.notes
    y = bb.ymin - 8
    for s in lines:
        msp.add_text(s, height=2.5, dxfattribs={"layer": "NOTES"}).set_placement((bb.xmin, y))
        y -= 4.5
    doc.saveas(path)
    return path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    P = arm.build()
    files = export_step(P, out)
    os.makedirs(os.path.join(out, "dxf"), exist_ok=True)
    for fl in flats.flats():
        files.append(export_dxf(fl, os.path.join(out, "dxf", f"{fl.pno}-{slug(fl.name.split(' (')[0])}.dxf")))
    for f in files:
        print(f"{os.path.getsize(f):9d}  {f}")
