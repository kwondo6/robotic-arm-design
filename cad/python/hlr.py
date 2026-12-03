"""Hidden-line projection of a CadQuery shape into 2D polylines (projection-plane mm)."""
import numpy as np
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.BRepLib import BRepLib
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS

VIEWS = {
    # name: (N = direction towards the viewer, X = screen right)
    "front": ((0, -1, 0), (1, 0, 0)),   # look from -Y: X right, Z up
    "top": ((0, 0, 1), (1, 0, 0)),      # look from +Z: X right, Y up
    "right": ((1, 0, 0), (0, 1, 0)),    # look from +X: Y right, Z up
    "iso": ((1, -1, 1), (1, 1, 0)),     # from front-right-above
}


def axes(view):
    n, x = VIEWS[view]
    n = np.array(n, float); n /= np.linalg.norm(n)
    x = np.array(x, float); x /= np.linalg.norm(x)
    y = np.cross(n, x)
    return n, x, y


def proj_point(view, p):
    """World point -> 2D screen (same frame as the HLR output)."""
    n, x, y = axes(view)
    p = np.array(p, float)
    return float(p @ x), float(p @ y)


def _edges_to_polylines(shape, deflection=0.05):
    out = []
    exp = TopExp_Explorer(shape, TopAbs_EDGE)
    while exp.More():
        e = TopoDS.Edge_s(exp.Current())
        c = BRepAdaptor_Curve(e)
        d = GCPnts_QuasiUniformDeflection(c, deflection)
        if d.IsDone() and d.NbPoints() >= 2:
            pts = []
            for i in range(1, d.NbPoints() + 1):
                p = d.Value(i)
                pts.append((p.X(), p.Y()))
            out.append(pts)
        exp.Next()
    return out


def project(shape, view):
    n, x, _ = axes(view)
    hlr = HLRBRep_Algo()
    hlr.Add(shape.wrapped)
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*x))
    hlr.Projector(HLRAlgo_Projector(ax))
    hlr.Update()
    hlr.Hide()
    h = HLRBRep_HLRToShape(hlr)
    vis, hid = [], []
    for getter, bucket in ((h.VCompound, vis), (h.OutLineVCompound, vis), (h.Rg1LineVCompound, vis),
                           (h.HCompound, hid), (h.OutLineHCompound, hid)):
        s = getter()
        if not s.IsNull():
            BRepLib.BuildCurves3d_s(s, 1e-6)
            bucket.extend(_edges_to_polylines(s))
    return vis, hid


def extents(polys):
    a = np.array([p for pl in polys for p in pl])
    return a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max()
