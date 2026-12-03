"""ArmJoints: makes the imported robotic-arm STEP move in Fusion.

Run it with the arm design open (Utilities > Add-Ins > Scripts and Add-Ins > ArmJoints > Run).
It finds the four groups that came in from cad/step/robotic-arm-assembly.step, then:
  1. locks each group's parts together with a rigid group,
  2. grounds the base,
  3. adds as-built revolute joints at the base, shoulder and elbow,
  4. sets each joint's limits from the CAD clash check (cad/python/verify_report.txt).

Fusion's API works in cm and radians, so the 102 mm shoulder height is 10.2 here.
Written with Claude (AI-assisted) for Project 1.
"""
import math
import traceback

import adsk.core
import adsk.fusion

# Joint axes in the reference pose (shoulder 90 deg, elbow -90 deg), cm
Z_SHOULDER = 10.2
Z_ELBOW = 24.2
X_TOOL = 14.0

# Component names in the STEP file
GROUPS = {
    "base": "Base (fixed)",
    "turn": "Turntable (base joint)",
    "upper": "Upper arm (shoulder joint)",
    "fore": "Forearm (elbow joint)",
}

# Clash-free ranges from the CAD check, degrees, in the CAD's sign convention:
# shoulder + = upper arm leans forward (towards +X); elbow + = forearm folds down.
LIMITS = {
    "Base": (-135.0, 135.0),      # the servo's 270 deg travel
    "Shoulder": (-120.0, 115.0),
    "Elbow": (-180.0, 70.0),
}

TOL = 0.01  # cm


def size(items):
    """Number of items in a Fusion collection. Some (like allAsBuiltJoints) are plain vectors with no .count."""
    try:
        return len(items)
    except TypeError:
        return items.count


def find_group(root, key):
    """The occurrence of one of the four groups, wherever it sits in the browser."""
    want = GROUPS[key]
    word = want.split(" (")[0]
    exact, loose = [], []
    for occ in root.allOccurrences:
        name = occ.component.name
        if name == want:
            exact.append(occ)
        elif name.startswith(word) and "(" in name:
            loose.append(occ)
    hits = exact or loose
    if len(hits) != 1:
        raise RuntimeError(f'Expected one component called "{want}" but found {len(hits)}. '
                           'Run this in the design made from robotic-arm-assembly.step.')
    return hits[0]


def find_part(root, prefix):
    """The first occurrence whose component name starts with a part number, e.g. "FST-001"."""
    for occ in root.allOccurrences:
        if occ.component.name.startswith(prefix):
            return occ
    raise RuntimeError(f'No part starting with "{prefix}" was found.')


def axis_circle(occ, on_axis, axis_dir):
    """Largest circular edge of a part whose centre lies on the joint axis and whose normal is along it."""
    best, best_r = None, 0.0
    for body in occ.bRepBodies:          # bodies of a root-context occurrence report root coordinates
        for edge in body.edges:
            circle = adsk.core.Circle3D.cast(edge.geometry)
            if circle is None:
                continue
            if abs(circle.normal.dotProduct(axis_dir)) < 0.999 or not on_axis(circle.center):
                continue
            if circle.radius > best_r:
                best, best_r = edge, circle.radius
    if best is None:
        raise RuntimeError(f"Couldn't find a circular edge on the joint axis in {occ.component.name}. "
                           "Has the model been moved since it was imported?")
    return best


def lock_group(root, occ, label):
    """Rigid group of the group occurrence and everything inside it."""
    coll = adsk.core.ObjectCollection.create()
    coll.add(occ)
    try:
        group = root.rigidGroups.add(coll, True)
    except Exception:
        coll = adsk.core.ObjectCollection.create()
        for child in occ.childOccurrences:
            coll.add(child)
        group = root.rigidGroups.add(coll, True)
    try:
        group.name = label
    except Exception:
        pass
    return group


def add_joint(root, name, moving, fixed, edge):
    geo = adsk.fusion.JointGeometry.createByCurve(edge, adsk.fusion.JointKeyPointTypes.CenterKeyPoint)
    joint_input = root.asBuiltJoints.createInput(moving, fixed, geo)
    joint_input.setAsRevoluteJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    joint = root.asBuiltJoints.add(joint_input)
    joint.name = name
    return joint


def transform_of(occ):
    t = getattr(occ, "transform2", None)
    return (t if t is not None else occ.transform).copy()


def follow_point(world_pt, moving, ref, t_moving0, t_ref0):
    """Where a point fixed to `moving` has gone, seen from where `ref` was at the start."""
    p = world_pt.copy()
    inv = t_moving0.copy()
    inv.invert()
    p.transformBy(inv)
    p.transformBy(transform_of(moving))
    inv_ref = transform_of(ref)
    inv_ref.invert()
    p.transformBy(inv_ref)
    p.transformBy(t_ref0)
    return p


def same_sign_as_cad(joint, moving, ref, world_pt, check):
    """Turn the joint +10 deg and see which way the arm went. True if Fusion's + matches the CAD convention."""
    rev = adsk.fusion.RevoluteJointMotion.cast(joint.jointMotion)
    t_moving0, t_ref0 = transform_of(moving), transform_of(ref)
    rev.rotationValue = math.radians(10)
    adsk.doEvents()
    p = follow_point(world_pt, moving, ref, t_moving0, t_ref0)
    rev.rotationValue = 0.0
    adsk.doEvents()
    result = check(p)
    if result is None:                    # the test didn't move anything: fall back to the joint's axis
        result = joint.geometry.primaryAxisVector.y > 0
    return result


def set_limits(joint, lo_deg, hi_deg, same_sign):
    if not same_sign:
        lo_deg, hi_deg = -hi_deg, -lo_deg
    limits = adsk.fusion.RevoluteJointMotion.cast(joint.jointMotion).rotationLimits
    limits.minimumValue = math.radians(lo_deg)
    limits.isMinimumValueEnabled = True
    limits.maximumValue = math.radians(hi_deg)
    limits.isMaximumValueEnabled = True
    return lo_deg, hi_deg


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            ui.messageBox("Open the robotic arm design first (the one made from robotic-arm-assembly.step).")
            return
        root = design.rootComponent
        if size(root.allAsBuiltJoints) or size(root.allJoints):
            ui.messageBox("This design already has joints. Delete them (or undo the last run), then run ArmJoints again.")
            return

        occ = {key: find_group(root, key) for key in GROUPS}
        report = []

        # 1. Rigid groups: each group's parts move as one
        failed = []
        for key, label in (("base", "Base"), ("turn", "Turntable"), ("upper", "Upper arm"), ("fore", "Forearm")):
            try:
                lock_group(root, occ[key], label)
            except Exception:
                failed.append(label)
        if failed:
            report.append("Couldn't lock these groups: " + ", ".join(failed) + ". Use Assemble > Rigid Group with "
                          "Include Children for them.")
        else:
            report.append("Locked each group's parts together (4 rigid groups).")

        # 2. Ground the base
        occ["base"].isGrounded = True
        report.append("Grounded the base.")

        # 3. Joints
        y_axis = adsk.core.Vector3D.create(0, 1, 0)
        z_axis = adsk.core.Vector3D.create(0, 0, 1)

        edge = axis_circle(find_part(root, "ARM-002"), lambda p: abs(p.x) < TOL and abs(p.y) < TOL, z_axis)
        base = add_joint(root, "Base", occ["turn"], occ["base"], edge)
        lo, hi = set_limits(base, *LIMITS["Base"], True)
        report.append(f"Base joint: {lo:+.0f} to {hi:+.0f} deg.")

        edge = axis_circle(find_part(root, "FST-001"),
                           lambda p: abs(p.x) < TOL and abs(p.z - Z_SHOULDER) < TOL, y_axis)
        shoulder = add_joint(root, "Shoulder", occ["upper"], occ["turn"], edge)
        elbow_pt = adsk.core.Point3D.create(0, 0, Z_ELBOW)
        same = same_sign_as_cad(shoulder, occ["upper"], occ["turn"], elbow_pt,
                                lambda p: True if p.x > 0.5 else False if p.x < -0.5 else None)
        lo, hi = set_limits(shoulder, *LIMITS["Shoulder"], same)
        report.append(f"Shoulder joint: {lo:+.0f} to {hi:+.0f} deg (+ leans the arm "
                      f"{'forward' if same else 'backward'}).")

        edge = axis_circle(find_part(root, "FST-002"),
                           lambda p: abs(p.x) < TOL and abs(p.z - Z_ELBOW) < TOL, y_axis)
        elbow = add_joint(root, "Elbow", occ["fore"], occ["upper"], edge)
        tool_pt = adsk.core.Point3D.create(X_TOOL, 0, Z_ELBOW)
        same = same_sign_as_cad(elbow, occ["fore"], occ["upper"], tool_pt,
                                lambda p: True if p.z < Z_ELBOW - 0.5 else False if p.z > Z_ELBOW + 0.5 else None)
        lo, hi = set_limits(elbow, *LIMITS["Elbow"], same)
        report.append(f"Elbow joint: {lo:+.0f} to {hi:+.0f} deg (+ folds the forearm "
                      f"{'down' if same else 'up'}).")

        report.append("\nAngles are measured from the pose the arm is in now. Drag the arm to try it, then save.")
        ui.messageBox("\n".join(report), "ArmJoints")
    except Exception:
        if ui:
            ui.messageBox("ArmJoints stopped:\n" + traceback.format_exc(), "ArmJoints")
