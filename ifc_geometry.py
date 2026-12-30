"""IfcOpenShell world-geometry helpers embedded in task-container scripts."""

PROBE_SCRIPT = r"""
def ifc_world_pair(elements):
    import ifcopenshell.geom
    import numpy as np

    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    settings.set("convert-back-units", False)
    boxes = []
    for element in elements:
        shape = ifcopenshell.geom.create_shape(settings, element)
        vertices = np.asarray(shape.geometry.verts, dtype=float).reshape(-1, 3)
        if not vertices.size or not np.isfinite(vertices).all():
            raise ValueError(f"element #{element.id()} has no finite mesh vertices")
        lo, hi = vertices.min(axis=0), vertices.max(axis=0)
        boxes.append((lo, hi))
    (lo_a, hi_a), (lo_b, hi_b) = boxes
    delta = ((lo_b - lo_a) + (hi_b - hi_a)) / 2
    overlap = np.minimum(hi_a, hi_b) - np.maximum(lo_a, lo_b)
    return {
        "elements": [{
            "name": element.Name, "global_id": element.GlobalId,
            "min_xyz": lo.tolist(), "max_xyz": hi.tolist(), "size_xyz": (hi - lo).tolist(),
        } for element, (lo, hi) in zip(elements, boxes)],
        "box_center_delta_xyz": delta.tolist(),
        "signed_box_overlap_xyz": overlap.tolist(),
    }

def ifc_box_relationship(overlap):
    minimum = min(overlap)
    if minimum < -1e-6:
        return "bounds are separated; no solid penetration"
    if minimum <= 1e-6:
        return "bounds touch within 1 micrometre; no material penetration established"
    return "bounds overlap; inspect the solids before declaring a clash"
"""
