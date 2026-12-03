"""Drawing set (A4 landscape pages, SVG -> PDF): general arrangement, joint sections, one sheet per sheet-metal part.

Run:  python drawings.py <output folder>     (needs rsvg-convert for the PDF)
"""
import math
import os
import subprocess
import sys
import numpy as np
import cadquery as cq
from cadquery import Vector as V
import arm
import flats
from hlr import project, extents

FONT = "Arial, 'Liberation Sans', 'DejaVu Sans', sans-serif"
VIS_W, THIN, HID_COL = 0.35, 0.18, "#8c8c8c"
PW, PH = 297.0, 210.0
DATE = "2026-12-03"
PROJECT = "Desktop Robotic Arm - Project 1"


class Page:
    def __init__(self):
        self.out = []

    def el(self, s):
        self.out.append(s)

    def polyline(self, pts, w=VIS_W, col="#000", dash=None, fill="none", close=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        p = " ".join(f"{u:.3f},{v:.3f}" for u, v in pts)
        tag = "polygon" if close else "polyline"
        self.el(f'<{tag} points="{p}" fill="{fill}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" '
                f'stroke-linejoin="round"{d}/>')

    def line(self, a, b, w=THIN, col="#000", dash=None):
        self.polyline([a, b], w, col, dash)

    def rect(self, x, y, w, h, sw=THIN, fill="none"):
        self.el(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{fill}" stroke="#000" '
                f'stroke-width="{sw}"/>')

    def circle(self, c, r, w=VIS_W, fill="none", col="#000"):
        self.el(f'<circle cx="{c[0]:.3f}" cy="{c[1]:.3f}" r="{r:.3f}" fill="{fill}" stroke="{col}" stroke-width="{w}"/>')

    def text(self, u, v, s, size=2.5, anchor="start", weight="normal", rot=None, col="#000"):
        t = f' transform="rotate({rot} {u:.3f} {v:.3f})"' if rot is not None else ""
        s = str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.el(f'<text x="{u:.3f}" y="{v:.3f}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" '
                f'font-weight="{weight}" fill="{col}"{t}>{s}</text>')

    def arrow(self, tip, frm, L=2.4, Wd=0.85):
        dx, dy = tip[0] - frm[0], tip[1] - frm[1]
        n = math.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        bx, by = tip[0] - dx * L, tip[1] - dy * L
        px, py = -dy * Wd / 2, dx * Wd / 2
        self.el(f'<polygon points="{tip[0]:.3f},{tip[1]:.3f} {bx + px:.3f},{by + py:.3f} {bx - px:.3f},{by - py:.3f}" '
                f'fill="#000"/>')

    def dim_h(self, x0, x1, y_feat0, y_feat1, y_dim, label):
        """Horizontal dimension between x0 and x1, extension lines from the feature y's to y_dim."""
        for x, yf in ((x0, y_feat0), (x1, y_feat1)):
            self.line((x, yf + math.copysign(1.0, y_dim - yf)), (x, y_dim + math.copysign(1.5, y_dim - yf)))
        self.line((x0, y_dim), (x1, y_dim))
        self.arrow((x0, y_dim), (x1, y_dim))
        self.arrow((x1, y_dim), (x0, y_dim))
        self.text((x0 + x1) / 2, y_dim - 1.0, label, size=2.6, anchor="middle")

    def dim_v(self, y0, y1, x_feat0, x_feat1, x_dim, label):
        for y, xf in ((y0, x_feat0), (y1, x_feat1)):
            self.line((xf + math.copysign(1.0, x_dim - xf), y), (x_dim + math.copysign(1.5, x_dim - xf), y))
        self.line((x_dim, y0), (x_dim, y1))
        self.arrow((x_dim, y0), (x_dim, y1))
        self.arrow((x_dim, y1), (x_dim, y0))
        self.text(x_dim - 1.0, (y0 + y1) / 2, label, size=2.6, anchor="middle", rot=-90)

    def centre_mark(self, c, r):
        e = r + 1.5
        self.line((c[0] - e, c[1]), (c[0] + e, c[1]), dash="4 1 1 1")
        self.line((c[0], c[1] - e), (c[0], c[1] + e), dash="4 1 1 1")

    def frame(self, title_rows, sheet, n_sheets):
        self.rect(8, 8, PW - 16, PH - 16, sw=0.5)
        x0, y0, w = 187.0, 170.0, 102.0
        self.rect(x0, y0, w, 32, sw=0.35)
        self.line((x0, y0 + 9), (x0 + w, y0 + 9))
        self.text(x0 + 2, y0 + 6.3, title_rows[0], size=4.0, weight="bold")
        y = y0 + 13.5
        for r in title_rows[1:]:
            self.text(x0 + 2, y, r, size=2.4)
            y += 3.6
        self.text(x0 + w - 2, y0 + 30, f"Sheet {sheet} of {n_sheets}", size=2.4, anchor="end")
        self.text(x0 + w - 2, y0 + 6.3, "mm", size=2.6, anchor="end")

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}mm" height="{PH}mm" viewBox="0 0 {PW} {PH}">'
                f'<rect width="{PW}" height="{PH}" fill="#fff"/>' + "".join(self.out) + "</svg>")


def title_rows(main, lines):
    return [main] + lines + [f"Drawn {DATE}  D. Kwon  (CAD generated with Claude, AI-assisted)", PROJECT]


# ------------------------------------------------------------------ face / edge drawing helpers
def edge_pts(e, tol=0.05):
    n = max(2, int(e.Length() / 0.6) + 2) if e.geomType() != "LINE" else 2
    return [e.positionAt(i / (n - 1)).toTuple() for i in range(n)]


def wire_pts(w):
    """Ordered points along a wire (edges in wire order, honouring each edge's orientation)."""
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.TopAbs import TopAbs_REVERSED
    pts = []
    ex = BRepTools_WireExplorer(w.wrapped)
    while ex.More():
        e = cq.Edge(ex.Current())
        p = edge_pts(e)
        if ex.Current().Orientation() == TopAbs_REVERSED:
            p = p[::-1]
        pts.extend(p)
        ex.Next()
    return pts


# ------------------------------------------------------------------ part sheet
LETTERS = "abcdefghij"


def part_sheet(fl, solid, sheet, n_sheets):
    pg = Page()
    face = fl.face()
    bb = face.BoundingBox()
    w, h = bb.xlen, bb.ylen
    bent = bool(fl.bends)
    wide = w > 150 and h < 60
    if wide:
        vx0, vy0, vw, vh = 16, 16, 270, 70
    elif bent:
        vx0, vy0, vw, vh = 16, 16, 85, 140
    else:
        vx0, vy0, vw, vh = 16, 16, 165, 140
    scale = next(s for s in (2.0, 1.0, 0.5) if w * s + 30 <= vw and h * s + 30 <= vh)
    cx = vx0 + vw / 2 - (bb.xmin + w / 2) * scale
    cy = vy0 + vh / 2 + (bb.ymin + h / 2) * scale
    S = lambda x, y: (cx + x * scale, cy - y * scale)

    # outline
    for wire in [face.outerWire()] + face.innerWires():
        pg.polyline([S(p[0], p[1]) for p in wire_pts(wire)], w=VIS_W)
    for (x0, y0, x1, y1) in fl.bends:
        pg.line(S(x0, y0), S(x1, y1), w=THIN, col="#c00000", dash="3 1.5")
        a, b = S(x0, y0), S(x1, y1)
        if abs(a[1] - b[1]) < 1e-6:
            pg.text(max(a[0], b[0]) + 2, a[1] + 0.9, "BEND 90  IR3", size=2.2, col="#c00000")
        else:
            pg.text(a[0] + 1.5, min(a[1], b[1]) - 2.0, "BEND 90  IR3", size=2.2, col="#c00000")
    # origin
    o = S(0, 0)
    pg.line((o[0], o[1]), (o[0] + 9, o[1]), w=0.25)
    pg.arrow((o[0] + 9, o[1]), o)
    pg.line((o[0], o[1]), (o[0], o[1] - 9), w=0.25)
    pg.arrow((o[0], o[1] - 9), o)
    pg.text(o[0] + 9.6, o[1] + 0.9, "X", size=2.4, weight="bold")
    pg.text(o[0] - 0.9, o[1] - 10.2, "Y", size=2.4, weight="bold")
    pg.circle(o, 0.7, w=0.25, fill="#000")

    # hole labels and table
    types = []
    for (_, _, _, note) in fl.holes:
        if note not in types:
            types.append(note)
    rows = []
    for i, (x, y, d, note) in enumerate(fl.holes):
        hid = f"H{i + 1}"
        rows.append((hid, x, y, d, LETTERS[types.index(note)]))
        near = [(hx, hy) for (hx, hy, _, _) in fl.holes if 0 < math.hypot(hx - x, hy - y) < 14]
        if near:
            mx, my = np.mean([p[0] for p in near]), np.mean([p[1] for p in near])
            dx, dy = x - mx, y - my
        else:
            dx, dy = 1.0, 1.0
        n = math.hypot(dx, dy) or 1.0
        rr = d / 2 * scale + 2.2
        p = S(x, y)
        lx, ly = p[0] + dx / n * rr, p[1] - dy / n * rr
        pg.text(lx, ly + 0.8, hid, size=1.9 if scale < 2 else 2.2, anchor="middle", col="#1f4e9a")
        if d >= 6:
            pg.centre_mark(p, d / 2 * scale)

    # overall dims
    tl, br = S(bb.xmin, bb.ymax), S(bb.xmax, bb.ymin)
    pg.dim_h(tl[0], br[0], br[1], br[1], br[1] + 8, f"{w:.2f}".rstrip("0").rstrip("."))
    pg.dim_v(tl[1], br[1], tl[0], tl[0], tl[0] - 8, f"{h:.2f}".rstrip("0").rstrip("."))
    pg.text(vx0, vy0 - 2, f"FLAT PATTERN   scale {'%g' % scale}:1" if scale >= 1 else
            f"FLAT PATTERN   scale 1:{'%g' % (1 / scale)}", size=2.8, weight="bold")

    # table
    if wide:
        tx, ty = 16.0, 100.0
    else:
        tx, ty = 187.0, 16.0
    cols = [(0, "ID"), (12, "X"), (30, "Y"), (48, "Dia"), (62, "Type")]
    pg.text(tx, ty - 2, "HOLE TABLE (from the origin shown)", size=2.6, weight="bold")
    pg.rect(tx, ty, 74, 5 + 4.2 * len(rows))
    for dx, s in cols:
        pg.text(tx + dx + 1.5, ty + 3.6, s, size=2.3, weight="bold")
    pg.line((tx, ty + 5), (tx + 74, ty + 5))
    y = ty + 5
    for (hid, x, yy, d, t) in rows:
        y += 4.2
        for (dx, _), s in zip(cols, (hid, f"{x:.3f}".rstrip("0").rstrip("."), f"{yy:.3f}".rstrip("0").rstrip("."),
                                     f"{d:g}", t)):
            pg.text(tx + dx + 1.5, y - 1.0, s, size=2.3)
    y += 5
    for i, t in enumerate(types):
        pg.text(tx, y, f"{LETTERS[i]}  {t}", size=2.2)
        y += 3.4
    if not rows:
        y = ty + 2

    # notes
    nx, ny = (16.0, 166.0) if not wide else (16.0, y + 4)
    if wide:
        nx, ny = 16.0, max(ny, 150.0)
    notes = list(fl.notes) + ["Material: " + fl.material + ". Deburr all edges.",
                              "Holes 3.2 = M3 clearance. Laser-cut holes +/-0.1, outline +/-0.2, bends +/-1 deg."]
    yy = ny
    pg.text(nx, yy, "NOTES", size=2.6, weight="bold")
    for s in notes:
        yy += 3.6
        for chunk in wrap(s, 98 if not wide else 92):
            pg.text(nx, yy, chunk, size=2.25)
            yy += 3.1
        yy -= 3.1

    # formed profile for bent parts
    if bent:
        formed_view(pg, fl, solid, wide)

    pg.frame(title_rows(f"{fl.pno}  {fl.name}", [f"Material: {fl.material}    Qty: {fl.qty}",
                                                  "Flat pattern, K = 0.44, BA = 6.786 per 90 deg bend" if bent
                                                  else "Flat part, no bends"]),
             sheet, n_sheets)
    return pg


def wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > n:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    lines.append(cur)
    return lines


def formed_view(pg, fl, solid, wide):
    if fl.pno.startswith("ARM-003"):
        view = "right"                       # screen x = world Y, y = world Z
        vis, _ = project(solid, view)
        x0, x1, y0, y1 = extents(vis)
        k = 1.0
        ox, oy = (120.0, 166.0) if not wide else (200.0, 160.0)
        ox = 60.0 if not wide else ox
        side = -1 if fl.pno.endswith("A") else 1
        # place so the profile sits in the box x 30..110, y 100..165 (bottom = flange underside)
        bx, by = 148.0, 112.0
        T = lambda sx, sy: (bx + (sx - (x0 + x1) / 2) * k, by - (sy - y0) * k)
        for pl in vis:
            pg.polyline([T(*p) for p in pl], w=VIS_W)
        pg.text(110.0, 14.0 + 0, "FORMED PROFILE (looking along X)  1:1", size=2.6, weight="bold")
        # dims: height to top, axis height, flange length
        ztop, zfl0, zsh = arm.Z_SH + arm.BR_HALF_W, arm.Z_FL[0], arm.Z_SH
        y_out = arm.Y_BR_A[0] if side < 0 else arm.Y_BR_B[1]
        y_in = arm.Y_BR_A[1] if side < 0 else arm.Y_BR_B[0]
        tip = y_out + side * arm.BR_FL_LEN
        xin = T(y_in, 0)[0]
        xd = xin - side * 9
        pg.dim_v(T(0, ztop)[1], T(0, zfl0)[1], xin, T(tip, 0)[0], xd, f"{ztop - zfl0:.1f}")
        pg.dim_v(T(0, zsh)[1], T(0, zfl0)[1], xin, T(tip, 0)[0], xd - side * 7, f"{zsh - zfl0:.1f}")
        pg.line((xin - side * 3, T(0, zsh)[1]), (xin + side * 8, T(0, zsh)[1]), dash="4 1 1 1")
        pg.text(xin + side * 9, T(0, zsh)[1] - 1, "shoulder axis", size=2.0, anchor="start" if side > 0 else "end")
        pg.dim_h(T(y_out, 0)[0], T(tip, 0)[0], T(0, zfl0)[1], T(0, zfl0)[1], T(0, zfl0)[1] + 7,
                 f"{arm.BR_FL_LEN:g}")
        pg.text(T(y_out, 0)[0] + side * 4, T(0, zfl0 + 12)[1], "IR3", size=2.2, anchor="middle")
    else:
        view = "top"                         # screen x = world X, y = world Y
        vis, _ = project(solid, view)
        x0, x1, y0, y1 = extents(vis)
        k = 0.5 if not wide else 1.0
        side = -1 if fl.pno.endswith("A") else 1
        bx, by = (188.0, 118.0) if wide else (150.0, 128.0)
        T = lambda sx, sy: (bx + (sx - 70) * k, by - (sy - (y0 + y1) / 2) * k * (1 if True else 1))
        for pl in vis:
            pg.polyline([T(*p) for p in pl], w=VIS_W)
        pg.text(T(-13, 0)[0], by - 16, "FORMED PROFILE (looking down Z)  1:1", size=2.6, weight="bold")
        y_out = side * arm.Y_FORE[1]
        tip = y_out - side * arm.FL_LEN
        e = T(0, y_out)
        f = T(arm.L2 - arm.T, y_out)
        ydim = T(0, y_out)[1] - side * 7
        pg.line((e[0], e[1] - side * 4), (e[0], ydim - side * 1.5), dash="4 1 1 1")
        pg.text(e[0], ydim - side * 3.5 + 0.8, "elbow axis", size=2.0, anchor="middle")
        pg.line((f[0], f[1] - side * 1), (f[0], ydim - side * 1.5))
        pg.line(e, (e[0], ydim))
        pg.line((e[0], ydim), (f[0], ydim))
        pg.arrow((e[0], ydim), (f[0], ydim))
        pg.arrow((f[0], ydim), (e[0], ydim))
        pg.text((e[0] + f[0]) / 2, ydim - 1.0, f"{arm.L2 - arm.T:g}", size=2.6, anchor="middle")
        a, b = T(arm.L2 - arm.T, y_out), T(arm.L2 - arm.T, tip)
        xd = a[0] + 8
        pg.line((a[0] + 1, a[1]), (xd + 1.5, a[1]))
        pg.line((b[0] + 1, b[1]), (xd + 1.5, b[1]))
        pg.line((xd, a[1]), (xd, b[1]))
        pg.arrow((xd, a[1]), (xd, b[1]))
        pg.arrow((xd, b[1]), (xd, a[1]))
        pg.text(xd + 1.5, (a[1] + b[1]) / 2 + 0.9, f"{arm.FL_LEN:g}", size=2.6)


# ------------------------------------------------------------------ assembly sheets
def ga_sheet(P, sheet, n_sheets):
    pg = Page()
    main = [p["solid"] for p in P if not p["pno"].startswith(("FST-003", "FST-004", "FST-005", "FST-008", "FST-009"))]
    comp = cq.Compound.makeCompound(main)
    # ---- front view, 1:2
    vis, _ = project(comp, "front")
    x0, x1, y0, y1 = extents(vis)
    k, x0p, y0p = 0.5, 24.0, 34.0
    T = lambda sx, sy: (x0p + (sx - x0) * k, y0p + (y1 - sy) * k)
    for pl in vis:
        pg.polyline([T(*p) for p in pl], w=0.22)
    pg.text(16, 18, "FRONT (looking from -Y)  1:2", size=2.8, weight="bold")
    xl = T(-90, 0)[0]
    pg.dim_v(T(0, arm.Z_SH)[1], T(0, 0)[1], T(-16, 0)[0], xl, xl - 7, "102")
    pg.dim_v(T(0, arm.Z_EL)[1], T(0, arm.Z_SH)[1], T(-16, 0)[0], T(-16, 0)[0], T(-34, 0)[0], "L1 140")
    yd = T(0, arm.Z_EL + 34)[1]
    pg.dim_h(T(0, 0)[0], T(arm.X_TOOL, 0)[0], T(0, arm.Z_EL + 24)[1], T(0, arm.Z_EL + 27)[1], yd, "L2 140")
    pg.dim_h(T(-90, 0)[0], T(90, 0)[0], T(0, 0)[1], T(0, 0)[1], T(0, 0)[1] + 7, "180")
    pg.dim_v(T(0, arm.Z_EL + 25)[1], T(0, arm.Z_EL - 25)[1], T(arm.X_TOOL + 1, 0)[0], T(arm.X_TOOL + 1, 0)[0],
             T(arm.X_TOOL, 0)[0] + 8, "50")
    for Z in (arm.Z_SH, arm.Z_EL):
        pg.centre_mark(T(0, Z), 3)
    tp = T(arm.X_TOOL, arm.Z_EL)
    pg.text(tp[0] + 1, tp[1] + 17, "tool point (front face centre)", size=2.1, anchor="end")
    # ---- isometric, fitted
    vis, _ = project(comp, "iso")
    x0, x1, y0, y1 = extents(vis)
    bx, by, bw, bh = 153.0, 24.0, 52.0, 88.0
    k = min(bw / (x1 - x0), bh / (y1 - y0))
    T2 = lambda sx, sy: (bx + (sx - x0) * k, by + (y1 - sy) * k)
    for pl in vis:
        pg.polyline([T2(*p) for p in pl], w=0.18)
    pg.text(bx, 18, "ISOMETRIC (not to scale)", size=2.8, weight="bold")
    pg.text(bx, 120, "Reference pose: shoulder 90 deg (upper arm vertical),", size=2.2)
    pg.text(bx, 123.5, "elbow -90 deg (forearm horizontal).", size=2.2)
    # ---- parts list
    tx, ty = 208.0, 22.0
    rows = [("ARM-001", "Base plate", "1"), ("ARM-002", "Turntable", "1"), ("ARM-003A/B", "Shoulder brackets", "1+1"),
            ("ARM-004A/B", "Upper arm plates", "1+1"), ("ARM-005A/B", "Forearm plates", "1+1"),
            ("ARM-006", "End plate", "1"), ("ARM-007", "Base top plate", "1"), ("ARM-008", "PTFE slide ring", "1"),
            ("ARM-009/010", "Joint sleeves", "1+1"), ("SRV-001..003", "Servos", "3"),
            ("SRV-004", "Disc horns (with servos)", "3"), ("BRG-001", "F604ZZ bearing", "2"),
            ("FST-001..012", "Fasteners", "")]
    pg.text(tx, 18, "PARTS (full list: bom/bom.csv)", size=2.6, weight="bold")
    pg.rect(tx, ty, 81, 4.2 * len(rows) + 1.5)
    y = ty
    for a, b, c in rows:
        y += 4.2
        pg.text(tx + 1.5, y - 0.6, a, size=2.2, weight="bold")
        pg.text(tx + 23, y - 0.6, b, size=2.2)
        pg.text(tx + 79.5, y - 0.6, c, size=2.2, anchor="end")
    y += 9
    for s in ["Axes: X forward, Y left, Z up. Origin on the",
              "base axis at desk level.",
              "Servos on -Y; bearings and shoulder screws on +Y.",
              "",
              "Checked in the CAD model (cad/python/verify.py):",
              "- no interferences in the reference pose",
              "- shoulder clear -120..+115 deg, elbow -180..+70",
              "- reach 250 mm with the elbow bent (R1)",
              "- shoulder torque margin 3.1x, elbow 5.0x (R3)",
              "- mass about 0.93 kg without cables"]:
        pg.text(tx, y, s, size=2.2)
        y += 3.5
    pg.frame(title_rows("General arrangement", ["Assembly: ARM-001..010, servos, bearings, fasteners",
                                                "Scale as shown"]), sheet, n_sheets)
    return pg


def section_faces(P, x_plane=0.0):
    """Cut every solid with the plane x = x_plane; returns [(part, [faces])]."""
    plane = cq.Face.makePlane(2000, 2000, V(x_plane, 0, 0), V(1, 0, 0))
    out = []
    for p in P:
        bb = p["solid"].BoundingBox()
        if not (bb.xmin < x_plane < bb.xmax):
            continue
        sec = p["solid"].intersect(plane)
        fs = sec.Faces()
        if fs:
            out.append((p, fs))
    return out


FILL = {"5052 Al": "#d9dde3", "6061 Al": "#b9c6d6", "PTFE": "#f4f1e0", "Steel": "#8d8f96", "Brass": "#e3c87a",
        "Servo": "#7d9cc9"}


def joint_sheet(P, sheet, n_sheets):
    pg = Page()
    secs = section_faces(P, 0.0)
    zs, ze = arm.Z_SH, arm.Z_EL
    boxes = [("SHOULDER JOINT  section A-A (plane X = 0, looking from +X)  2:1", zs, (-46, 37), 15,
              [("DS3235", -40, zs + 9), ("bracket A", -30.4, zs + 14), ("horn", -27.4, zs + 9.5),
               ("upper arm A", -24.7, zs + 14), ("M3 nut", 20.6, zs + 2.2), ("upper arm B", 23.3, zs + 14),
               ("sleeve", 26.4, zs + 2.4), ("F604ZZ", 29.0, zs + 5.0), ("bracket B", 29.5, zs + 14),
               ("shoulder screw 4x10", 33.5, zs + 2.0)]),
             ("ELBOW JOINT  section B-B (plane X = 0, looking from +X)  2:1", ze, (-46, 37), 109,
              [("DS3218MG", -40, ze + 9), ("upper arm A", -24.7, ze + 14), ("horn", -21.7, ze + 9.5),
               ("forearm A", -19.0, ze + 11), ("M3 nut", 16.3, ze + 2.2), ("forearm B", 19.0, ze + 11),
               ("sleeve", 21.15, ze + 2.4), ("upper arm B", 23.3, ze + 14), ("F604ZZ", 24.0, ze + 5.0),
               ("shoulder screw 4x8", 28.3, ze + 2.0)])]
    for title, zc, (ylo, yhi), ytitle, labels in boxes:
        k, x0p = 2.0, 16.0
        zlo, zhi = zc - 15, zc + 15
        top = ytitle + 26
        T = lambda y, z: (x0p + (y - ylo) * k, top + (zhi - z) * k)
        pg.text(x0p, ytitle, title, size=2.8, weight="bold")
        clip_id = f"c{int(zc)}"
        a, b = T(ylo, zhi), T(yhi, zlo)
        pg.el(f'<clipPath id="{clip_id}"><rect x="{a[0]}" y="{a[1]}" width="{b[0] - a[0]}" height="{b[1] - a[1]}"/></clipPath>')
        pg.el(f'<g clip-path="url(#{clip_id})">')
        for p, fs in secs:
            fill = "#e9a08f" if "horn" in p["name"].lower() and p["pno"] == "SRV-004" else FILL[p["mat"]]
            for f in fs:
                outer = f.outerWire()
                pg.polyline([T(q[1], q[2]) for q in wire_pts(outer)], w=0.18, fill=fill, close=True)
                for iw in f.innerWires():
                    pg.polyline([T(q[1], q[2]) for q in wire_pts(iw)], w=0.18, fill="#fff", close=True)
        pg.el("</g>")
        pg.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], sw=0.25)
        pg.line(T(ylo + 1, zc), T(yhi - 1, zc), dash="5 1 1 1")
        # labels above the window, fanned out to at least 3.4 mm apart
        xs = []
        for (_, y, _) in sorted(labels, key=lambda t: t[1]):
            x = T(y, 0)[0]
            if xs and x < xs[-1] + 3.4:
                x = xs[-1] + 3.4
            xs.append(x)
        for (name, y, z), xl in zip(sorted(labels, key=lambda t: t[1]), xs):
            anchor = T(y, z)
            pg.line((xl, a[1] - 2.0), (xl, a[1] - 0.6))
            pg.line((xl, a[1] - 0.6), anchor, w=0.15)
            pg.circle(anchor, 0.45, w=0.1, fill="#000")
            pg.text(xl + 0.8, a[1] - 2.6, name, size=2.1, rot=-90)
    # stack-up tables
    tx = 187.0
    pg.text(tx, 18, "Y POSITIONS OF FACES (mm)", size=2.6, weight="bold")
    rows = [("Shoulder bracket A", f"{arm.Y_BR_A[0]} .. {arm.Y_BR_A[1]}"),
            ("Upper arm A", f"{arm.Y_UA_A[0]} .. {arm.Y_UA_A[1]}"),
            ("Forearm A", f"{-arm.Y_FORE[1]} .. {-arm.Y_FORE[0]}"),
            ("Forearm B", f"{arm.Y_FORE[0]} .. {arm.Y_FORE[1]}"),
            ("Upper arm B", f"{arm.Y_UA_B[0]} .. {arm.Y_UA_B[1]}"),
            ("Shoulder bracket B", f"{arm.Y_BR_B[0]} .. {arm.Y_BR_B[1]}")]
    y = 22
    for a_, b_ in rows:
        y += 4
        pg.text(tx, y, a_, size=2.3)
        pg.text(tx + 100, y, b_, size=2.3, anchor="end")
    y += 8
    pg.text(tx, y, "SHOULDER, +Y side (outside in)", size=2.6, weight="bold")
    for s in ["Shoulder screw 4 x 10 (head 6 x 3) bears on the",
              "F604 inner ring; bearing flange on bracket B outer face",
              "Inner ring 4 + sleeve 3.2 (6 OD x 4.1 ID) + upper arm 3",
              "= 10.2 > shoulder 10: nut clamps the stack (0.2)",
              "M3 nut + threadlocker inside the upper arm",
              "-Y side: DS3235 on 4 x 10 standoffs off bracket A;",
              "horn passes the 21 hole; upper arm A screws to horn"]:
        y += 3.6
        pg.text(tx, y, s, size=2.2)
    y += 7
    pg.text(tx, y, "ELBOW, +Y side (outside in)", size=2.6, weight="bold")
    for s in ["Shoulder screw 4 x 8 on the F604 inner ring;",
              "bearing flange on upper arm B outer face",
              "Inner ring 4 + sleeve 1.3 + forearm 3 = 8.3 > 8 (0.3)",
              "M3 nut + threadlocker inside the forearm",
              "-Y side: DS3218MG on 4 x 10 standoffs off upper arm A;",
              "forearm A screws to the horn (gap to upper arm A 2.7)"]:
        y += 3.6
        pg.text(tx, y, s, size=2.2)
    y += 7
    pg.text(tx, y, "Sleeve OD 6 so it touches only the bearing inner ring.", size=2.2)
    pg.frame(title_rows("Joint sections", ["Stack-up of the shoulder and elbow joints", "Scale 2:1"]),
             sheet, n_sheets)
    return pg


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(os.path.join(out, "drawings"), exist_ok=True)
    P = arm.build()
    solids = {p["pno"]: p["solid"] for p in P if p["pno"].startswith("ARM")}
    F = flats.flats()
    n = 2 + len(F)
    pages = [ga_sheet(P, 1, n), joint_sheet(P, 2, n)]
    for i, fl in enumerate(F):
        pages.append(part_sheet(fl, solids[fl.pno], 3 + i, n))
    svgs = []
    for i, pg in enumerate(pages):
        f = os.path.join(out, "drawings", f"sheet-{i + 1:02d}.svg")
        open(f, "w").write(pg.svg())
        svgs.append(f)
    # iso picture for the README
    pg = Page()
    main = [p["solid"] for p in P if not p["pno"].startswith(("FST-003", "FST-004", "FST-005", "FST-008", "FST-009"))]
    vis, _ = project(cq.Compound.makeCompound(main), "iso")
    x0, x1, y0, y1 = extents(vis)
    k = min(180 / (x1 - x0), 190 / (y1 - y0))
    for pl in vis:
        pg.polyline([(10 + (sx - x0) * k, 10 + (y1 - sy) * k) for sx, sy in pl], w=0.25)
    wpx, hpx = (x1 - x0) * k + 20, (y1 - y0) * k + 20
    iso = os.path.join(out, "drawings", "cad-iso.svg")
    open(iso, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{wpx}mm" height="{hpx}mm" '
                         f'viewBox="0 0 {wpx} {hpx}"><rect width="{wpx}" height="{hpx}" fill="#fff"/>'
                         + "".join(pg.out) + "</svg>")
    subprocess.run(["rsvg-convert", "-w", "1400", "-b", "white", "-o", iso.replace(".svg", ".png"), iso], check=True)
    pdf = os.path.join(out, "drawings", "robotic-arm-drawings.pdf")
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", pdf] + svgs, check=True)
    print(pdf, os.path.getsize(pdf))
