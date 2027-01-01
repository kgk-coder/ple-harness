#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dc_model hall_seed005_d100 -- coordinated overhead MEP model generator (IFC4).

Self-contained: all drawing-derived values are baked in as literals (read off
the seven issued sheets A-101, A-301, A-601, A-602, M-101, E-101, F-101).
Writes one IFC4 file to sys.argv[1] (default output/model.ifc).

Units: project length unit = MILLIMETRE (all coordinates below are mm).
Placement matrices handed to ifcopenshell are SI (metres).
"""
import sys
import os
import sys
import json
import math

# Byte-reproducible exports: ifcopenshell emits a few aggregate lists in Python
# set order, so pin the hash seed and re-exec once before importing it.
if os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable] + sys.argv)

import numpy as np
import ifcopenshell
import ifcopenshell.api as api
import ifcopenshell.validate as ivalidate

# ---------------------------------------------------------------------------
# 1.  DRAWING-DERIVED PARAMETERS  (all mm, all literals)
# ---------------------------------------------------------------------------
# A-101 / A-301 : hall envelope (L-shaped hall, NE corner notch)
ROOM_X0, ROOM_X1 = 0.0, 27000.0
ROOM_Y0, ROOM_Y1 = 0.0, 24000.0
NOTCH_X, NOTCH_Y = 18500.0, 15600.0          # notch: x>NOTCH_X and y>NOTCH_Y outside
ROOM_POLY = [(ROOM_X0, ROOM_Y0), (ROOM_X1, ROOM_Y0), (ROOM_X1, NOTCH_Y),
             (NOTCH_X, NOTCH_Y), (NOTCH_X, ROOM_Y1), (ROOM_X0, ROOM_Y1)]

# structural grid (A-101): 7200 mm, offset 150 mm from the 600 mm floor-tile grid
GRID = 7200.0
TILE = 600.0
GRID_OFFSET = 150.0
COL_SIZE = 700.0
SLAB_Z = -600.0            # top of structural slab = underfloor plenum soffit
SLAB_T = 200.0
ACCESS_FLOOR_T = 40.0      # raised access floor panel thickness (FF at z=0)
CEILING_Z = 4300.0         # underside of roof deck / ceiling (clear-height datum above)
CLEAR_HEIGHT = 2600.0      # A-301: minimum clear height
DEFLECTOR_Z = 4200.0       # F-101: sprinkler deflector elevation
SPRINKLER_CLEAR = 460.0    # required clear below deflector
NFPA13_ZONE = 450.0        # NFPA 13 obstruction zone below deflector

# A-601 cabinet schedule
RACK_W, RACK_D, RACK_H = 600.0, 1200.0, 2000.0

# ---------------------------------------------------------------------------
# FLOOR-TILE GRID vs STRUCTURAL GRID  (the coordination conflict on A-101)
# ---------------------------------------------------------------------------
# A-101 draws a 600 mm raised-floor tile grid that is NOT coincident with the
# 7200 mm structural grid: the tile lines run 150 mm off the column lines
# (GRID_OFFSET).  A 600x1200 cabinet footprint is exactly 2 tiles deep and 1
# tile wide, but no whole-tile cabinet footprint can be centred on a 700 mm
# column line, so "on-tile" and "centred on the column grid" are mutually
# exclusive.
# COORDINATOR RESOLUTION (recorded in Pset_DCM_Rack / reconciliation.json):
#   1. the structure is fixed - columns stay on the 7200 mm grid (A-101 column
#      centres pixel-measured at 7153/14306/21409 X and 7059/14218/21378 Y,
#      i.e. 7200k within the 101 mm/px raster resolution) and run full height;
#   2. the cabinets are snapped to the tile grid (every rack occupies whole
#      tiles, x0 = TILE_X0 + 3*TILE, y0 = TILE_Y0 + k*TILE) - cabinets are the
#      removable element, the slab/columns are not;
#   3. rack rows are placed in the tile rows BETWEEN the column rows, so the
#      150 mm eccentricity never puts a cabinet into a column: column Y bands
#      6850..7550 / 13650..14350 / 20650..21350 clear the rack bands
#      10800..12000, 7800..9000, 5400..6600 and 2400..3600.
# Pixel evidence (A-101, plan frame px 503..771 x 213..451 -> 0..27000 x 0..24000):
#   tile lines in X at px 510,516,522,528 -> 750,1350,1950,2550 = 150 + 600k
#   tile lines in Y at px 445,439,433,427 -> 600,1200,1800,2400 = 0 + 600k
TILE_X0 = GRID_OFFSET                    # 150 mm : X tile lines at 150 + 600k
TILE_Y0 = 0.0                            # Y tile lines fall on the 600 multiple
ROW_X_START = TILE_X0 + 3.0 * TILE       # 1950 mm (A-101 band left edge px 522 -> 1914)
ROW_X_END = 22100.0          # A-101 measured rack-row right edge (px 722 -> 22145)

# A-101 rack rows: (row id, y_centre, x_start, n_racks, facing_deg)
# facing_deg rotates local -Y (rack front) about +Z at the footprint centre
# Row y-centres = TILE_Y0 + k*TILE + RACK_D/2 (rack = 2 tiles deep, on-tile):
#   11400 / 8400 / 6000 / 3000  (A-101 band outlines px 338.5/367/391.5/421
#   -> 11345 / 8320 / 6000 / 3025, i.e. within 80 mm = 0.8 px of the tile rows)
ROWS = [
    ("R1", TILE_Y0 + 19.0 * TILE, ROW_X_START, 24, 0.0),
    ("R2", TILE_Y0 + 14.0 * TILE, ROW_X_START, 24, 180.0),
    ("R3", TILE_Y0 + 10.0 * TILE, ROW_X_START, 23, 0.0),
    ("R4", TILE_Y0 +  5.0 * TILE, ROW_X_START, 23, 180.0),
]

# A-101 / M-101 : perimeter CRAH units  (x, y centre, sx, sy, sz, facing_deg)
CRAH_SIZE = (1000.0, 1000.0, 2000.0)
CRAHS = [
    ("CRAH-1",  5000.0,  700.0, 0.0),
    ("CRAH-2", 12000.0,  700.0, 0.0),
    ("CRAH-3", 19000.0,  700.0, 0.0),
    ("CRAH-4", 25000.0,  700.0, 0.0),
    ("CRAH-5",  600.0, 18000.0, 90.0),
    ("CRAH-6",  600.0, 21400.0, 90.0),
]
# E-101 : PDUs  (x, y centre, sx, sy, sz, facing_deg)
PDU_SIZE = (600.0, 800.0, 2000.0)
PDUS = [
    ("PDU-1", 1560.0,  3000.0, 0.0),   # beside row R4 (tile row)
    ("PDU-2", 1560.0,  6000.0, 0.0),
    ("PDU-3", 1560.0,  8400.0, 0.0),   # beside row R2 (tile row)
    ("PDU-4", 1560.0, 11400.0, 0.0),   # beside row R1 (tile row)
    ("PDU-5", 21000.0,  900.0, 0.0),
    ("PDU-6", 1560.0, 14000.0, 0.0),
]
PDU_DEDICATED_H = 1800.0   # E-101: dedicated clear space above PDU (no CHW)

# F-101 sprinkler heads: 104 heads read off the issued sheet (94 ceiling heads
# on the drawn head grid - 12 X columns x 11 Y rows with the grid notched at
# the NE corner of the hall - plus 10 heads in the R2-R3 cross aisle at
# Y ~ 7200 mm).  Centre coordinates in mm from the F-101 plan frame.
SPR_POS_MM = [
    # Y ~ 23800 mm
    (1274.0, 23753.0), (3746.0, 23753.0), (6256.0, 23753.0), (8746.0, 23753.0), (11237.0, 23753.0),
    (13747.0, 23753.0), (17322.0, 23753.0),
    # Y ~ 21200 mm
    (1274.0, 21242.0), (3746.0, 21242.0), (6256.0, 21242.0), (8746.0, 21242.0), (11237.0, 21242.0),
    (13747.0, 21242.0), (17322.0, 21242.0),
    # Y ~ 18800 mm
    (1274.0, 18751.0), (3746.0, 18751.0), (6256.0, 18751.0), (8746.0, 18751.0), (11237.0, 18751.0),
    (13747.0, 18751.0), (17322.0, 18751.0),
    # Y ~ 16300 mm
    (1274.0, 16260.0), (3746.0, 16260.0), (6256.0, 16260.0), (8746.0, 16260.0), (11237.0, 16260.0),
    (13747.0, 16260.0), (17322.0, 16260.0),
    # Y ~ 14400 mm
    (18729.0, 14358.0), (23711.0, 14358.0), (26220.0, 14358.0),
    # Y ~ 13800 mm
    (1274.0, 13750.0), (3746.0, 13750.0), (6256.0, 13750.0), (8746.0, 13750.0), (11237.0, 13750.0),
    (13747.0, 13750.0), (16238.0, 13750.0), (21239.0, 13750.0),
    # Y ~ 11300 mm
    (1274.0, 11277.0), (3746.0, 11277.0), (6256.0, 11277.0), (8746.0, 11277.0), (11237.0, 11277.0),
    (13747.0, 11277.0), (16238.0, 11277.0), (18729.0, 11277.0), (21239.0, 11277.0), (23711.0, 11277.0),
    (26220.0, 11277.0),
    # Y ~ 8800 mm
    (1274.0, 8767.0), (3765.0, 8767.0), (6256.0, 8767.0), (8746.0, 8767.0), (11237.0, 8767.0),
    (13747.0, 8767.0), (16238.0, 8767.0), (18729.0, 8767.0), (21239.0, 8767.0), (23711.0, 8767.0),
    (26220.0, 8767.0),
    # Y ~ 7200 mm
    (2301.0, 7170.0), (4278.0, 7170.0), (6256.0, 7170.0), (7853.0, 7170.0), (10895.0, 7170.0),
    (13253.0, 7170.0), (15040.0, 7170.0), (16846.0, 7170.0), (18653.0, 7170.0), (20478.0, 7170.0),
    # Y ~ 6300 mm
    (1274.0, 6276.0), (3746.0, 6276.0), (6256.0, 6276.0), (8746.0, 6276.0), (11237.0, 6276.0),
    (13747.0, 6276.0), (16238.0, 6276.0), (18729.0, 6276.0), (21239.0, 6276.0), (23711.0, 6276.0),
    (26220.0, 6276.0),
    # Y ~ 3800 mm
    (1274.0, 3784.0), (3746.0, 3784.0), (6256.0, 3784.0), (8746.0, 3784.0), (11237.0, 3784.0),
    (13747.0, 3784.0), (16238.0, 3784.0), (18729.0, 3784.0), (21239.0, 3784.0), (23711.0, 3784.0),
    (26220.0, 3784.0),
    # Y ~ 1300 mm
    (1274.0, 1274.0), (3746.0, 1274.0), (6256.0, 1274.0), (8746.0, 1274.0), (11237.0, 1274.0),
    (13747.0, 1274.0), (16238.0, 1274.0), (18729.0, 1274.0), (21239.0, 1274.0), (23711.0, 1274.0),
    (26220.0, 1274.0),
]
SPR_SIZE = 80.0            # pendant body envelope

# A-602 containment: aisle containment roof/panel elevation
CONT_ROOF_BOT, CONT_ROOF_T = 2100.0, 60.0
CONT_PANEL_T = 30.0

# Service entries (E-101 busway/tray, M-101 CHW) on the west wall
ENTRY_Y = 12600.0
TRAY_W, TRAY_H = 400.0, 100.0
TRAY_Z_BOT = 3400.0
BUS_W, BUS_H = 200.0, 150.0
BUS_Z_BOT = 2900.0
CHW_OD = 150.0             # pipe outside diameter
CHW_INS = 25.4             # insulation thickness (counts in clashes)
CHW_OD_TOTAL = CHW_OD + 2.0 * CHW_INS
CHW_Z_C = 2750.0           # centreline elevation of CHW trunk/branches
TRAY_BUS_SEP = 300.0       # required separation tray <-> busway on one axis
SUPPORT_SPACING = 1500.0   # E-101 busway support spacing max (A-602 tray 1500)

TRUNK_TRAY_X = 1000.0
TRUNK_BUS_X = 1500.0
TRUNK_CHW_X = 1100.0   # clears the 1800 mm PDU dedicated space (PDU x 1260..1860)
BRANCH_TRAY_DY = -350.0
BRANCH_BUS_DY = 350.0
BRANCH_CHW_DY = 600.0    # clears the 1800 mm PDU dedicated space (PDU y = ycen +/- 400)

# ---------------------------------------------------------------------------
# 2.  IFC SCAFFOLDING AND GEOMETRY HELPERS
# ---------------------------------------------------------------------------
# deterministic GlobalId stream (no uuid4) so repeated runs are byte-identical
_GUID_SEQ = [0]


def _det_guid():
    _GUID_SEQ[0] += 1
    import hashlib
    import ifcopenshell.guid as _g
    return _g.compress(hashlib.md5(("hall_seed005_d100:%08d" % _GUID_SEQ[0]).encode()).hexdigest())


ifcopenshell.guid.new = _det_guid

F = api.run("project.create_file", version="IFC4")

PROJECT = api.run("root.create_entity", F, ifc_class="IfcProject",
                  name="dc_model hall_seed005_d100 MEP coordination")
PROJECT.Description = "Coordinated overhead MEP model, data hall seed005 d100"
api.run("unit.assign_unit", F, length={"is_metric": True, "raw": "MILLIMETERS"})

CTX_MODEL = api.run("context.add_context", F, context_type="Model")
CTX_BODY = api.run("context.add_context", F, context_type="Model",
                   context_identifier="Body", target_view="MODEL_VIEW",
                   parent=CTX_MODEL)

SITE = api.run("root.create_entity", F, ifc_class="IfcSite", name="Site")
BUILDING = api.run("root.create_entity", F, ifc_class="IfcBuilding", name="DataHall Building")
STOREY = api.run("root.create_entity", F, ifc_class="IfcBuildingStorey",
                 name="Level 1 - Data Hall")
STOREY.Elevation = 0.0
SPACE = api.run("root.create_entity", F, ifc_class="IfcSpace", name="DataHall")
SPACE.LongName = "Data Hall seed005"

api.run("aggregate.assign_object", F, products=[SITE], relating_object=PROJECT)
api.run("aggregate.assign_object", F, products=[BUILDING], relating_object=SITE)
api.run("aggregate.assign_object", F, products=[STOREY], relating_object=BUILDING)
api.run("aggregate.assign_object", F, products=[SPACE], relating_object=STOREY)

# local axis frames: columns are local X, local Y, local Z (extrusion direction)
FRAMES = {
    "X+": ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0)),
    "X-": ((0.0, -1.0, 0.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0)),
    "Y+": ((-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    "Y-": ((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
    "Z+": ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "Z-": ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, -1.0)),
}

AABBS = []      # registry: dict(cls, name, x0, y0, z0, x1, y1, z1)
ELEMENTS = {}   # name -> entity


def _placement_matrix(origin_mm, frame):
    """4x4 placement matrix, translation in metres (SI), rotation from frame."""
    xl, yl, zl = frame
    m = np.eye(4)
    m[0:3, 0] = xl
    m[0:3, 1] = yl
    m[0:3, 2] = zl
    m[0:3, 3] = np.array(origin_mm, dtype=float) / 1000.0
    return m


def _rect_profile(w, h, cx=0.0, cy=0.0):
    pt = F.create_entity("IfcCartesianPoint", Coordinates=(float(cx), float(cy)))
    ax = F.create_entity("IfcAxis2Placement2D", Location=pt, RefDirection=None)
    return F.create_entity("IfcRectangleProfileDef", ProfileType="AREA",
                           Position=ax, XDim=float(w), YDim=float(h))


def _poly_profile(pts):
    """pts: list of (x, y) 2-D tuples -> IfcArbitraryClosedProfileDef."""
    cpts = [F.create_entity("IfcCartesianPoint",
                            Coordinates=(float(p[0]), float(p[1]))) for p in pts]
    cpts.append(cpts[0])
    poly = F.create_entity("IfcPolyline", Points=cpts)
    return F.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA",
                           ProfileName=None, OuterCurve=poly)


def add_pset(product, name, props):
    p = api.run("pset.add_pset", F, product=product, name=name)
    clean = {}
    for k, v in props.items():
        if isinstance(v, (np.floating, np.integer)):
            v = v.item()
        clean[k] = v
    api.run("pset.edit_pset", F, pset=p, properties=clean)
    return p


def new_product(ifc_class, name, predefined_type=None, object_type=None,
                container="STOREY", pset=None):
    kw = {"ifc_class": ifc_class, "name": name}
    if predefined_type:
        kw["predefined_type"] = predefined_type
    e = api.run("root.create_entity", F, **kw)
    if object_type:
        e.ObjectType = object_type
    tgt = SPACE if container == "SPACE" else STOREY
    api.run("spatial.assign_container", F, products=[e], relating_structure=tgt)
    if pset:
        for k, v in pset.items():
            add_pset(e, k, v)
    ELEMENTS[name] = e
    return e


def add_prism(ifc_class, name, origin_mm, axis, w, h, depth, predefined_type=None,
              object_type=None, container="STOREY", pset=None, register=True,
              register_cls=None):
    """Extruded rectangular prism.  origin_mm = centre of the starting cross
    section.  For horizontal axes w = horizontal width, h = vertical height."""
    e = new_product(ifc_class, name, predefined_type, object_type, container, pset)
    prof = _rect_profile(w, h)
    # geometry.add_profile_representation takes the depth as an SI (metre)
    # input and writes it into the millimetre project unit
    rep = api.run("geometry.add_profile_representation", F, context=CTX_BODY,
                  profile=prof, depth=float(depth) / 1000.0)
    api.run("geometry.assign_representation", F, product=e, representation=rep)
    api.run("geometry.edit_object_placement", F, product=e,
            matrix=_placement_matrix(origin_mm, FRAMES[axis]), is_si=True)
    aabb = prism_aabb(origin_mm, axis, w, h, depth)
    if register:
        AABBS.append({"cls": register_cls or ifc_class, "name": name, "aabb": aabb})
    return e


def add_box(ifc_class, name, x0, y0, z0, sx, sy, sz, **kw):
    """Axis-aligned box with min corner (x0,y0,z0) and size (sx,sy,sz)."""
    origin = (x0, y0 + sy / 2.0, z0 + sz / 2.0)
    return add_prism(ifc_class, name, origin, "X+", sy, sz, sx, **kw)


def prism_aabb(origin_mm, axis, w, h, depth):
    ox, oy, oz = origin_mm
    if axis == "X+":
        return (ox, oy - w / 2, oz - h / 2, ox + depth, oy + w / 2, oz + h / 2)
    if axis == "X-":
        return (ox - depth, oy - w / 2, oz - h / 2, ox, oy + w / 2, oz + h / 2)
    if axis == "Y+":
        return (ox - w / 2, oy, oz - h / 2, ox + w / 2, oy + depth, oz + h / 2)
    if axis == "Y-":
        return (ox - w / 2, oy - depth, oz - h / 2, ox + w / 2, oy, oz + h / 2)
    if axis == "Z+":
        return (ox - w / 2, oy - h / 2, oz, ox + w / 2, oy + h / 2, oz + depth)
    return (ox - w / 2, oy - h / 2, oz - depth, ox + w / 2, oy + h / 2, oz)


def add_placed_box(ifc_class, name, cx, cy, z0, sx, sy, sz, rot_deg=0.0,
                   predefined_type=None, object_type=None, container="STOREY",
                   pset=None, register=True):
    """Box centred in plan on (cx, cy), rotated about its footprint centre."""
    e = new_product(ifc_class, name, predefined_type, object_type, container, pset)
    prof = _rect_profile(sx, sy)
    # api depth is SI metres -> project units are mm
    rep = api.run("geometry.add_profile_representation", F, context=CTX_BODY,
                  profile=prof, depth=float(sz) / 1000.0)
    api.run("geometry.assign_representation", F, product=e, representation=rep)
    a = math.radians(rot_deg)
    ca, sa = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0:3, 0] = (ca, sa, 0.0)      # local X
    m[0:3, 1] = (-sa, ca, 0.0)     # local Y
    m[0:3, 2] = (0.0, 0.0, 1.0)    # local Z
    m[0:3, 3] = (cx / 1000.0, cy / 1000.0, z0 / 1000.0)
    api.run("geometry.edit_object_placement", F, product=e, matrix=m, is_si=True)
    if register:
        # rotated AABB
        hx = abs(ca) * sx / 2.0 + abs(sa) * sy / 2.0
        hy = abs(sa) * sx / 2.0 + abs(ca) * sy / 2.0
        AABBS.append({"cls": ifc_class, "name": name,
                      "aabb": (cx - hx, cy - hy, z0, cx + hx, cy + hy, z0 + sz)})
    ELEMENTS[name] = e
    return e

# ---------------------------------------------------------------------------
# 3.  COORDINATION BACKGROUND
# ---------------------------------------------------------------------------
def add_poly_slab(ifc_class, name, poly, z0, thickness, predefined_type=None,
                  object_type=None, container="SPACE", pset=None, part=None):
    e = new_product(ifc_class, name, predefined_type, object_type, container, pset)
    prof = _poly_profile(poly)
    rep = api.run("geometry.add_profile_representation", F, context=CTX_BODY,
                  profile=prof, depth=float(thickness) / 1000.0)
    api.run("geometry.assign_representation", F, product=e, representation=rep)
    api.run("geometry.edit_object_placement", F, product=e,
            matrix=_placement_matrix((0.0, 0.0, z0), FRAMES["Z+"]), is_si=True)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    AABBS.append({"cls": ifc_class, "name": name,
                  "aabb": (min(xs), min(ys), z0, max(xs), max(ys), z0 + thickness)})
    return e


# 3.1 structural slab and raised access floor
add_poly_slab("IfcSlab", "StructuralSlab", ROOM_POLY, SLAB_Z - SLAB_T, SLAB_T,
              predefined_type="FLOOR", object_type="StructuralSlab",
              pset={"Pset_DCM_Slab": {"Item": "Structural slab", "TopElevation_mm": SLAB_Z,
                                      "Thickness_mm": SLAB_T}})
add_poly_slab("IfcCovering", "AccessFloor", ROOM_POLY, -ACCESS_FLOOR_T, ACCESS_FLOOR_T,
              predefined_type="FLOORING", object_type="AccessFloor",
              pset={"Pset_DCM_AccessFloor": {"Item": "Raised access floor",
                                             "FinishedFloorElevation_mm": 0.0,
                                             "TilePitch_mm": TILE,
                                             "TileGridOffset_mm": GRID_OFFSET,
                                             "TileGridOriginX_mm": TILE_X0,
                                             "TileGridOriginY_mm": TILE_Y0,
                                             "PanelThickness_mm": ACCESS_FLOOR_T,
                                             "PlenumDepth_mm": -SLAB_Z}})

# 3.2 space footprint (2-D curve only, no solid)
_sp = F.create_entity("IfcCartesianPoint", Coordinates=(float(ROOM_POLY[0][0]), float(ROOM_POLY[0][1])))
SPACE_CRV = None

# 3.3 structural columns on the 7200 mm grid (full clear height)
def inside_room(x, y, margin=0.0):
    if x < ROOM_X0 + margin or x > ROOM_X1 - margin:
        return False
    if y < ROOM_Y0 + margin or y > ROOM_Y1 - margin:
        return False
    if x > NOTCH_X - margin and y > NOTCH_Y - margin:
        return False
    return True


COLS = []
_nx = int(ROOM_X1 // GRID)
_ny = int(ROOM_Y1 // GRID)
for i in range(_nx + 1):
    for j in range(_ny + 1):
        cx, cy = i * GRID, j * GRID
        if inside_room(cx, cy, COL_SIZE / 2.0):
            COLS.append((cx, cy, i, j))

COLUMNS = []
for (cx, cy, i, j) in COLS:
    nm = "COL-%d-%d" % (i, j)
    e = add_box("IfcColumn", nm, cx - COL_SIZE / 2, cy - COL_SIZE / 2,
                0.0, COL_SIZE, COL_SIZE, CEILING_Z,
                predefined_type="COLUMN", object_type="StructuralColumn",
                pset={"Pset_DCM_Column": {"GridX_mm": cx, "GridY_mm": cy,
                                          "GridIndex": "%d-%d" % (i, j),
                                          "Size_mm": "%dx%d" % (COL_SIZE, COL_SIZE),
                                          "BaseElevation_mm": 0.0,
                                          "TopElevation_mm": CEILING_Z}})
    COLUMNS.append(e)

# 3.4 racks (A-601 schedule, on the 600 mm floor-tile grid, correct facings)
RACKS = []
RACK_POS = []
for (rid, ycen, xstart, n, facing) in ROWS:
    for k in range(n):
        rx = xstart + k * RACK_W + RACK_W / 2.0
        ry = ycen
        nm = "Rack-%s-%02d" % (rid, k + 1)
        e = add_placed_box("IfcFurniture", nm, rx, ry, 0.0, RACK_W, RACK_D, RACK_H,
                           rot_deg=facing, predefined_type="USERDEFINED",
                           object_type="Rack",
                           pset={"Pset_DCM_Rack": {
                               "Row": rid, "PositionInRow": k + 1,
                               "Width_mm": RACK_W, "Depth_mm": RACK_D,
                               "Height_mm": RACK_H, "FacingDeg": facing,
                               "CentreX_mm": rx, "CentreY_mm": ry}})
        RACKS.append(e)
        RACK_POS.append((rid, k + 1, rx, ry, facing))

# 3.5 CRAHs
CRAH_EL = []
for (nm, cx, cy, facing) in CRAHS:
    e = add_placed_box("IfcUnitaryEquipment", nm, cx, cy, 0.0,
                       CRAH_SIZE[0], CRAH_SIZE[1], CRAH_SIZE[2], rot_deg=facing,
                       predefined_type="AIRCONDITIONINGUNIT", object_type="CRAH",
                       pset={"Pset_DCM_CRAH": {"Item": nm, "CentreX_mm": cx,
                                               "CentreY_mm": cy,
                                               "Size_mm": "%dx%dx%d" % CRAH_SIZE,
                                               "FacingDeg": facing}})
    CRAH_EL.append(e)

# 3.6 PDUs (E-101)
PDU_EL = []
for (nm, cx, cy, facing) in PDUS:
    e = add_placed_box("IfcElectricDistributionBoard", nm, cx, cy, 0.0,
                       PDU_SIZE[0], PDU_SIZE[1], PDU_SIZE[2], rot_deg=facing,
                       predefined_type="DISTRIBUTIONBOARD", object_type="PDU",
                       pset={"Pset_DCM_PDU": {"Item": nm, "CentreX_mm": cx,
                                              "CentreY_mm": cy,
                                              "Size_mm": "%dx%dx%d" % PDU_SIZE,
                                              "FacingDeg": facing,
                                              "DedicatedSpaceAbove_mm": PDU_DEDICATED_H}})
    PDU_EL.append(e)

# 3.7 sprinkler heads (F-101) - 104 heads at the coordinates read off F-101
SPR_EL = []
SPR_POS = []
for (sx, sy) in SPR_POS_MM:
    nm = "Sprinkler-%02d" % (len(SPR_POS) + 1)
    e = add_box("IfcFireSuppressionTerminal", nm, sx - SPR_SIZE / 2, sy - SPR_SIZE / 2,
                DEFLECTOR_Z, SPR_SIZE, SPR_SIZE, CEILING_Z - DEFLECTOR_Z,
                predefined_type="SPRINKLER", object_type="SprinklerHead",
                pset={"Pset_DCM_Sprinkler": {"Head": nm, "DeflectorElevation_mm": DEFLECTOR_Z,
                                             "CentreX_mm": sx, "CentreY_mm": sy,
                                             "RequiredClearBelow_mm": SPRINKLER_CLEAR}})
    SPR_EL.append(e)
    SPR_POS.append((nm, sx, sy))

# 3.8 aisle containment (A-602): roof panel over the cold aisle + end panels
CONT_EL = []
_row_by_id = {r[0]: r for r in ROWS}
AISLES = [("R1", "R2"), ("R3", "R4")]
for (ra, rb) in AISLES:
    ya = _row_by_id[ra][1]
    yb = _row_by_id[rb][1]
    ylo = min(ya, yb) + RACK_D / 2.0
    yhi = max(ya, yb) - RACK_D / 2.0
    x0 = min(_row_by_id[ra][2], _row_by_id[rb][2])
    x1 = max(_row_by_id[ra][2] + _row_by_id[ra][3] * RACK_W,
             _row_by_id[rb][2] + _row_by_id[rb][3] * RACK_W)
    nm = "ContainmentRoof-%s-%s" % (ra, rb)
    e = add_box("IfcBuildingElementProxy", nm, x0, ylo, CONT_ROOF_BOT,
                x1 - x0, yhi - ylo, CONT_ROOF_T, predefined_type="USERDEFINED",
                object_type="Containment",
                pset={"Pset_DCM_Containment": {"Item": nm, "Type": "Aisle roof",
                                               "Elevation_mm": CONT_ROOF_BOT,
                                               "ClearHeightBelow_mm": CONT_ROOF_BOT}})
    CONT_EL.append(e)
    for sx0 in (x0 - CONT_PANEL_T, x1):
        nm2 = "ContainmentPanel-%s-%s-%d" % (ra, rb, int(sx0))
        e2 = add_box("IfcBuildingElementProxy", nm2, sx0, ylo, 0.0,
                     CONT_PANEL_T, yhi - ylo, CONT_ROOF_BOT,
                     predefined_type="USERDEFINED", object_type="Containment",
                     pset={"Pset_DCM_Containment": {"Item": nm2, "Type": "Aisle end panel",
                                                    "Elevation_mm": 0.0}})
        CONT_EL.append(e2)

# ---------------------------------------------------------------------------
# 4.  MEP SERVICES
# ---------------------------------------------------------------------------
SEGS = []   # each: dict(svc, name, p0, axis, length, w, h, zbot, ztop)


def add_seg(svc, name, p0, axis, length, w, h, ifc_class, predefined_type,
            object_type, pset_extra=None):
    zlo, zhi = p0[2] - h / 2.0, p0[2] + h / 2.0
    if axis in ("Z+", "Z-"):
        zlo = min(p0[2], p0[2] + (length if axis == "Z+" else -length))
        zhi = max(p0[2], p0[2] + (length if axis == "Z+" else -length))
    s = {"svc": svc, "name": name, "p0": tuple(p0), "axis": axis, "length": float(length),
         "w": w, "h": h, "zbot": zlo, "ztop": zhi}
    SEGS.append(s)
    props = {"Pset_DCM_RouteSegment": {
        "Service": svc, "SegmentId": name, "Axis": axis,
        "Length_mm": round(float(length), 1), "Width_mm": w, "Height_mm": h,
        "StartX_mm": round(p0[0], 1), "StartY_mm": round(p0[1], 1),
        "StartZ_mm": round(p0[2], 1),
        "BottomElevation_mm": round(zlo, 1), "TopElevation_mm": round(zhi, 1)}}
    if pset_extra:
        props.update(pset_extra)
    e = add_prism(ifc_class, name, p0, axis, w, h, length,
                  predefined_type=predefined_type, object_type=object_type,
                  pset=props, register=True, register_cls=svc)
    s["entity"] = e
    return s


# ---- row geometry helper
ROW_END_X = {}
for (rid, ycen, xstart, n, facing) in ROWS:
    ROW_END_X[rid] = xstart + n * RACK_W      # rack-run end (containment)
ROW_SERV_X = ROW_X_END                        # branch run-out (serves drawn row)

# trunk faces (segments meet face-to-face, never lapped)
TRAY_TRUNK_X0 = TRUNK_TRAY_X - TRAY_W / 2.0      # 800
TRAY_TRUNK_X1 = TRUNK_TRAY_X + TRAY_W / 2.0      # 1200
BUS_TRUNK_X0 = TRUNK_BUS_X - BUS_W / 2.0         # 1400
BUS_TRUNK_X1 = TRUNK_BUS_X + BUS_W / 2.0         # 1600
CHW_TRUNK_X0 = TRUNK_CHW_X - CHW_OD_TOTAL / 2.0  # 999.6
CHW_TRUNK_X1 = TRUNK_CHW_X + CHW_OD_TOTAL / 2.0  # 1200.4

ROW_TRUNK_YMIN = 2400.0
ROW_TRUNK_YMAX = ENTRY_Y
CHW_TRUNK_YMIN = 1600.0
CHW_TRUNK_YMAX = 22500.0
CHW_HEADER_Y = 1700.0
CHW_HEADER_YFACE = CHW_HEADER_Y - CHW_OD_TOTAL / 2.0   # 1599.6

# ---------------- telecom cable tray ----------------
TZ = TRAY_Z_BOT + TRAY_H / 2.0
add_seg("TRAY", "TRAY-ENTRY", (0.0, ENTRY_Y, TZ), "X+", TRAY_TRUNK_X0, TRAY_W, TRAY_H,
        "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray")
add_seg("TRAY", "TRAY-TRUNK", (TRUNK_TRAY_X, ROW_TRUNK_YMAX, TZ), "Y-",
        ROW_TRUNK_YMAX - ROW_TRUNK_YMIN, TRAY_W, TRAY_H,
        "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray")
for (rid, ycen, xstart, n, facing) in ROWS:
    yb = ycen + BRANCH_TRAY_DY
    add_seg("TRAY", "TRAY-BR-%s" % rid, (TRAY_TRUNK_X1, yb, TZ), "X+",
            ROW_SERV_X - TRAY_TRUNK_X1, TRAY_W, TRAY_H,
            "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray")

# ---------------- power busway ----------------
BZ = BUS_Z_BOT + BUS_H / 2.0
add_seg("BUSWAY", "BUS-ENTRY", (0.0, ENTRY_Y, BZ), "X+", BUS_TRUNK_X0, BUS_W, BUS_H,
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway")
add_seg("BUSWAY", "BUS-TRUNK", (TRUNK_BUS_X, ROW_TRUNK_YMAX, BZ), "Y-",
        ROW_TRUNK_YMAX - ROW_TRUNK_YMIN, BUS_W, BUS_H,
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway")
for (rid, ycen, xstart, n, facing) in ROWS:
    yb = ycen + BRANCH_BUS_DY
    add_seg("BUSWAY", "BUS-BR-%s" % rid, (BUS_TRUNK_X1, yb, BZ), "X+",
            ROW_SERV_X - BUS_TRUNK_X1, BUS_W, BUS_H,
            "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway")

# ---------------- chilled water ----------------
add_seg("CHW", "CHW-ENTRY", (0.0, ENTRY_Y, CHW_Z_C), "X+", CHW_TRUNK_X0,
        CHW_OD_TOTAL, CHW_OD_TOTAL, "IfcPipeSegment", "RIGIDSEGMENT", "ChilledWaterPipe")
add_seg("CHW", "CHW-TRUNK", (TRUNK_CHW_X, CHW_TRUNK_YMAX, CHW_Z_C), "Y-",
        CHW_TRUNK_YMAX - CHW_TRUNK_YMIN, CHW_OD_TOTAL, CHW_OD_TOTAL,
        "IfcPipeSegment", "RIGIDSEGMENT", "ChilledWaterPipe")
for (rid, ycen, xstart, n, facing) in ROWS:
    yb = ycen + BRANCH_CHW_DY
    add_seg("CHW", "CHW-BR-%s" % rid, (CHW_TRUNK_X1, yb, CHW_Z_C), "X+",
            ROW_SERV_X - CHW_TRUNK_X1, CHW_OD_TOTAL, CHW_OD_TOTAL,
            "IfcPipeSegment", "RIGIDSEGMENT", "ChilledWaterPipe")
# CHW header to the perimeter CRAHs (south wall row of units)
add_seg("CHW", "CHW-CRAH-HEADER", (CHW_TRUNK_X1, CHW_HEADER_Y, CHW_Z_C), "X+",
        25500.0 - CHW_TRUNK_X1, CHW_OD_TOTAL, CHW_OD_TOTAL,
        "IfcPipeSegment", "RIGIDSEGMENT", "ChilledWaterPipe")

# ---------------------------------------------------------------------------
# 5.  SUPPORTS / HANGERS  (E-101: 1500 mm max support spacing)
# ---------------------------------------------------------------------------
HANGER_EL = []
HANGERS = []


def _hanger_offset(aabb, sprinklers_aabb):
    """Return True if aabb clashes with any sprinkler head envelope."""
    x0, y0, z0, x1, y1, z1 = aabb
    for (sx0, sy0, sz0, sx1, sy1, sz1, nm) in sprinklers_aabb:
        if (x0 < sx1 - 1 and x1 > sx0 + 1 and y0 < sy1 - 1 and y1 > sy0 + 1
                and z0 < sz1 - 1 and z1 > sz0 + 1):
            return nm
    return None


SPR_AABB = []
for (nm, sx, sy) in SPR_POS:
    SPR_AABB.append((sx - SPR_SIZE / 2, sy - SPR_SIZE / 2, DEFLECTOR_Z,
                     sx + SPR_SIZE / 2, sy + SPR_SIZE / 2, CEILING_Z, nm))

HANGER_SPACING = 1400.0   # <= 1500 mm limit on E-101
HANGER_OFFS = [0.0, 250.0, 500.0, 750.0, 1000.0, 1250.0]


def _ovl(a, b):
    return (min(a[3], b[3]) - max(a[0], b[0]),
            min(a[4], b[4]) - max(a[1], b[1]),
            min(a[5], b[5]) - max(a[2], b[2]))


def _clashes_any(box):
    for x in AABBS:
        if min(_ovl(box, x["aabb"])) > 0.0:
            return True
    return False


for s in SEGS:
    if s["svc"] not in ("TRAY", "BUSWAY"):
        continue
    if s["axis"] in ("Z+", "Z-"):
        continue
    L = s["length"]
    nspan = max(1, int(math.ceil(L / HANGER_SPACING)))
    step = L / nspan
    p0 = s["p0"]
    axis = s["axis"]
    for i in range(nspan + 1):
        t = i * step
        if t < 100.0:
            t = 100.0
        if t > L - 100.0:
            t = L - 100.0
        if axis == "X+":
            hx, hy = p0[0] + t, p0[1]
            lat = (0.0, 1.0)
        elif axis == "X-":
            hx, hy = p0[0] - t, p0[1]
            lat = (0.0, 1.0)
        elif axis == "Y+":
            hx, hy = p0[0], p0[1] + t
            lat = (1.0, 0.0)
        else:
            hx, hy = p0[0], p0[1] - t
            lat = (1.0, 0.0)
        off = (s["w"] / 2.0 + 30.0)
        zt = s["ztop"]
        placed = False
        for sgn in (-1.0, 1.0):
            if placed:
                break
            for sh in HANGER_OFFS:
                rx = hx + lat[0] * (off + sh) * sgn
                ry = hy + lat[1] * (off + sh) * sgn
                box = (rx - 20.0, ry - 20.0, zt, rx + 20.0, ry + 20.0, CEILING_Z)
                if _clashes_any(box):
                    continue
                nm = "Hanger-%s-%03d%+d" % (s["name"], int(t), int(sgn))
                e = add_box("IfcBuildingElementProxy", nm, rx - 20.0, ry - 20.0,
                            zt, 40.0, 40.0, CEILING_Z - zt,
                            predefined_type="USERDEFINED", object_type="Hanger",
                            pset={"Pset_DCM_Support": {"Item": nm, "Supports": s["name"],
                                                       "SpacingLimit_mm": SUPPORT_SPACING,
                                                       "ActualSpacing_mm": round(step, 1)}})
                HANGER_EL.append(e)
                HANGERS.append((nm, rx, ry))
                placed = True
                break

# ---------------------------------------------------------------------------
# 6.  DROPS / TERMINATIONS
# ---------------------------------------------------------------------------
DROP_Z_BOT = 2610.0   # drops stop 10 mm above the 2600 mm min clear height
DROP_EL = []
DROP_POS = []
for (rid, ycen, xstart, n, facing) in ROWS:
    xa = xstart
    xb = ROW_END_X[rid]
    for frac in (0.3, 0.7):
        dx = xa + (xb - xa) * frac
        # tray drop
        nm = "Drop-TRAY-%s-%d" % (rid, int(frac * 100))
        e = add_box("IfcBuildingElementProxy", nm, dx - 40, ycen + BRANCH_TRAY_DY - 40,
                    DROP_Z_BOT, 80.0, 80.0, TRAY_Z_BOT - DROP_Z_BOT,
                    predefined_type="USERDEFINED", object_type="Drop",
                    pset={"Pset_DCM_Termination": {"Item": nm, "Service": "TRAY",
                                                   "ServesRow": rid, "X_mm": round(dx, 1),
                                                   "Y_mm": round(ycen + BRANCH_TRAY_DY, 1)}})
        DROP_EL.append(e); DROP_POS.append((nm, "TRAY", rid, dx, ycen + BRANCH_TRAY_DY))
        nm = "Drop-BUSWAY-%s-%d" % (rid, int(frac * 100))
        e = add_box("IfcBuildingElementProxy", nm, dx - 40, ycen + BRANCH_BUS_DY - 40,
                    DROP_Z_BOT, 80.0, 80.0, BUS_Z_BOT - DROP_Z_BOT,
                    predefined_type="USERDEFINED", object_type="Drop",
                    pset={"Pset_DCM_Termination": {"Item": nm, "Service": "BUSWAY",
                                                   "ServesRow": rid, "X_mm": round(dx, 1),
                                                   "Y_mm": round(ycen + BRANCH_BUS_DY, 1)}})
        DROP_EL.append(e); DROP_POS.append((nm, "BUSWAY", rid, dx, ycen + BRANCH_BUS_DY))
        nm = "Drop-CHW-%s-%d" % (rid, int(frac * 100))
        e = add_box("IfcBuildingElementProxy", nm, dx - CHW_OD_TOTAL / 2,
                    ycen + BRANCH_CHW_DY - CHW_OD_TOTAL / 2,
                    DROP_Z_BOT, CHW_OD_TOTAL, CHW_OD_TOTAL,
                    (CHW_Z_C - CHW_OD_TOTAL / 2) - DROP_Z_BOT,
                    predefined_type="USERDEFINED", object_type="Drop",
                    pset={"Pset_DCM_Termination": {"Item": nm, "Service": "CHW",
                                                   "ServesRow": rid, "X_mm": round(dx, 1),
                                                   "Y_mm": round(ycen + BRANCH_CHW_DY, 1)}})
        DROP_EL.append(e); DROP_POS.append((nm, "CHW", rid, dx, ycen + BRANCH_CHW_DY))

# CHW terminations at each perimeter CRAH.
# Each termination is a short horizontal pipe segment (ObjectType
# "Termination") -- the same IFC class as the pipework it branches from, so a
# termination never lands face-to-face against a different element type.  The
# stub runs over the CRAH top to a point 200 mm inside its footprint, which is
# the closest the CHW pipework comes to the unit.
TERM_EL = []
TERM_POS = []
for (nmc, cx, cy, facing) in CRAHS:
    if cy < 5000.0:   # south-wall units: stub straight off the y=1700 header, over the unit
        y1 = CHW_HEADER_YFACE
        y0t = cy + CRAH_SIZE[1] / 2 - 200.0
        s = add_seg("CHW", "CHW-TERM-%s" % nmc, (cx, y1, CHW_Z_C), "Y-", y1 - y0t,
                    CHW_OD_TOTAL, CHW_OD_TOTAL, "IfcPipeSegment", "RIGIDSEGMENT",
                    "Termination",
                    pset_extra={"Pset_DCM_Termination": {
                        "Item": "CHW-TERM-%s" % nmc, "Service": "CHW",
                        "ServesCRAH": nmc, "X_mm": cx, "Y_mm": round(y0t, 1)}})
        xe = cx
    else:             # west-wall units: stub straight off the CHW trunk, over the unit
        x0t = cx - CHW_OD_TOTAL / 2.0
        s = add_seg("CHW", "CHW-TERM-%s" % nmc, (CHW_TRUNK_X0, cy, CHW_Z_C), "X-",
                    CHW_TRUNK_X0 - x0t, CHW_OD_TOTAL, CHW_OD_TOTAL, "IfcPipeSegment",
                    "RIGIDSEGMENT", "Termination",
                    pset_extra={"Pset_DCM_Termination": {
                        "Item": "CHW-TERM-%s" % nmc, "Service": "CHW",
                        "ServesCRAH": nmc, "X_mm": round(x0t, 1), "Y_mm": cy}})
        xe = x0t
    TERM_EL.append(s["entity"])
    TERM_POS.append(("CHW-TERM-%s" % nmc, "CHW", nmc, xe, cy))

# ---------------------------------------------------------------------------
# 7.  DIAGNOSTICS:  clearances, length split, elevation band
# ---------------------------------------------------------------------------
def _ov(a, b):
    """per-axis overlap (negative = gap)"""
    return [min(a[3], b[3]) - max(a[0], b[0]),
            min(a[4], b[4]) - max(a[1], b[1]),
            min(a[5], b[5]) - max(a[2], b[2])]


ROUTE_PREFIX = ("TRAY", "BUS", "CHW", "Drop", "Hanger")
BG_PREFIX = ("Rack", "COL", "CRAH", "PDU", "Sprinkler", "Containment",
             "StructuralSlab", "AccessFloor")

route_items = [x for x in AABBS if x["name"].startswith(ROUTE_PREFIX)]
bg_items = [x for x in AABBS if x["name"].startswith(BG_PREFIX)]

# full pairwise clash check over every solid in the model (penetration > 2 mm)
CLASHES = []
_n = len(AABBS)
for _i in range(_n):
    _a = AABBS[_i]
    for _j in range(_i + 1, _n):
        _b = AABBS[_j]
        o = _ov(_a["aabb"], _b["aabb"])
        if min(o) > 2.0:
            CLASHES.append((_a["name"], _b["name"], [round(v, 1) for v in o]))

# 7.1 sprinkler-head vertical clearance from the top of each service passing under it
SPR_CLEAR = {}
for (nm, sx, sy) in SPR_POS:
    best = {"TRAY": None, "BUSWAY": None, "CHW": None}
    for s in SEGS:
        if s["axis"] in ("Z+", "Z-"):
            continue
        a = prism_aabb(s["p0"], s["axis"], s["w"], s["h"], s["length"])
        if a[0] - 10 <= sx <= a[3] + 10 and a[1] - 10 <= sy <= a[4] + 10:
            if a[5] < DEFLECTOR_Z + 1.0:
                clr = DEFLECTOR_Z - a[5]
                if best[s["svc"]] is None or clr < best[s["svc"]]:
                    best[s["svc"]] = clr
    SPR_CLEAR[nm] = best
    props = {"Head": nm, "DeflectorElevation_mm": DEFLECTOR_Z,
             "RequiredClearBelow_mm": SPRINKLER_CLEAR}
    for k in ("TRAY", "BUSWAY", "CHW"):
        v = best[k]
        props["ClearanceTo_%s_mm" % k] = round(v, 1) if v is not None else "N/A"
    add_pset(ELEMENTS[nm], "Pset_DCM_Clearance", props)

# 7.2 PDU -> nearest CHW vertical clearance (dedicated 1800 mm space check)
for (nm, cx, cy, facing) in PDUS:
    pdu_aabb = None
    for x in AABBS:
        if x["name"] == nm:
            pdu_aabb = x["aabb"]
            break
    ptop = pdu_aabb[5]
    best = None      # (plan gap, vertical clearance, seg name)
    for s in SEGS:
        if s["svc"] != "CHW":
            continue
        a = prism_aabb(s["p0"], s["axis"], s["w"], s["h"], s["length"])
        gx = max(a[0] - pdu_aabb[3], pdu_aabb[0] - a[3], 0.0)
        gy = max(a[1] - pdu_aabb[4], pdu_aabb[1] - a[4], 0.0)
        gap = math.hypot(gx, gy)          # 0 when the pipe is over the PDU
        vc = a[2] - ptop                  # pipe bottom above the PDU top
        if best is None or (gap, abs(vc)) < (best[0], abs(best[1])):
            best = (gap, vc, s["name"])
    clr = best[1] if best else None
    gap = best[0] if best else None
    add_pset(ELEMENTS[nm], "Pset_DCM_Clearance",
             {"Item": nm, "PDUTopElevation_mm": ptop,
              "DedicatedSpaceAbove_mm": PDU_DEDICATED_H,
              "NearestCHWSegment": best[2] if best else "NONE",
              "NearestCHWClearance_mm": round(clr, 1) if clr is not None else "N/A",
              "NearestCHWPlanGap_mm": round(gap, 1) if gap is not None else "N/A",
              "CHWInDedicatedSpace": "YES" if (gap == 0.0 and 0.0 <= clr < PDU_DEDICATED_H) else "NO"})

# 7.3 tray <-> busway minimum separation (any axis)
def seglist(svc):
    return [s for s in SEGS if s["svc"] == svc]


min_sep_global = None
for t in seglist("TRAY"):
    ta = prism_aabb(t["p0"], t["axis"], t["w"], t["h"], t["length"])
    worst = None
    for b in seglist("BUSWAY"):
        ba = prism_aabb(b["p0"], b["axis"], b["w"], b["h"], b["length"])
        # clear distance on each axis (positive = gap, negative = overlap);
        # the governing separation is the largest of the three axis gaps
        gaps = [max(ta[0] - ba[3], ba[0] - ta[3]),
                max(ta[1] - ba[4], ba[1] - ta[4]),
                max(ta[2] - ba[5], ba[2] - ta[5])]
        sep = max(gaps)
        if worst is None or sep < worst:
            worst = sep
    add_pset(t["entity"], "Pset_DCM_Clearance",
             {"Segment": t["name"], "MinSeparationToBusway_mm": round(worst, 1),
              "RequiredSeparation_mm": TRAY_BUS_SEP})
    if min_sep_global is None or worst < min_sep_global:
        min_sep_global = worst

# 7.4 centreline length split (overhead / under-floor) and elevation band
SUMMARY = {}
for svc in ("TRAY", "BUSWAY", "CHW"):
    L_over = 0.0
    L_under = 0.0
    in_band = 0.0      # 0 .. 2600 mm clear-height band
    above_band = 0.0   # above 2600
    below_ff = 0.0
    for s in seglist(svc):
        L = s["length"]
        zc = (s["zbot"] + s["ztop"]) / 2.0
        if zc < 0:
            L_under += L
        else:
            L_over += L
        if zc < 0:
            below_ff += L
        elif zc <= CLEAR_HEIGHT:
            in_band += L
        else:
            above_band += L
    SUMMARY[svc] = {"overhead_mm": L_over, "underfloor_mm": L_under,
                    "total_mm": L_over + L_under, "in_clear_band_mm": in_band,
                    "above_clear_band_mm": above_band, "below_ff_mm": below_ff,
                    "segments": len(seglist(svc))}

add_pset(PROJECT, "Pset_DCM_ServiceSummary", {
    "TrayLengthOverhead_mm": round(SUMMARY["TRAY"]["overhead_mm"], 1),
    "TrayLengthUnderfloor_mm": round(SUMMARY["TRAY"]["underfloor_mm"], 1),
    "BuswayLengthOverhead_mm": round(SUMMARY["BUSWAY"]["overhead_mm"], 1),
    "BuswayLengthUnderfloor_mm": round(SUMMARY["BUSWAY"]["underfloor_mm"], 1),
    "CHWLengthOverhead_mm": round(SUMMARY["CHW"]["overhead_mm"], 1),
    "CHWLengthUnderfloor_mm": round(SUMMARY["CHW"]["underfloor_mm"], 1),
    "TrayInClearBand_mm": round(SUMMARY["TRAY"]["in_clear_band_mm"], 1),
    "BuswayInClearBand_mm": round(SUMMARY["BUSWAY"]["in_clear_band_mm"], 1),
    "CHWInClearBand_mm": round(SUMMARY["CHW"]["in_clear_band_mm"], 1),
    "ClearHeight_mm": CLEAR_HEIGHT,
    "SupportSpacingLimit_mm": SUPPORT_SPACING,
    "HangerCount": len(HANGER_EL),
    "DropCount": len(DROP_EL),
    "TerminationCount": len(TERM_EL)})

# also flag the elevation band on every segment
for s in SEGS:
    zc = (s["zbot"] + s["ztop"]) / 2.0
    zone = "UNDERFLOOR" if zc < 0 else ("CLEAR_BAND_0_2600" if zc <= CLEAR_HEIGHT else "OVERHEAD_ABOVE_2600")
    add_pset(s["entity"], "Pset_DCM_Elevation",
             {"SegmentId": s["name"], "Service": s["svc"], "Zone": zone,
              "BottomElevation_mm": round(s["zbot"], 1), "TopElevation_mm": round(s["ztop"], 1)})

# ---------------------------------------------------------------------------
# 8.  VALIDATE AND EXPORT
# ---------------------------------------------------------------------------
class _Log(object):
    def __init__(self):
        self.n = 0
        self.nerr = 0
    def error(self, message, attribute=None):
        self.n += 1; self.nerr += 1
        if self.nerr <= 20:
            sys.stderr.write("VALIDATE ERROR: %s\n" % (message,))
    def warning(self, message, attribute=None):
        self.n += 1
    def info(self, message, attribute=None):
        pass


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    d = os.path.dirname(os.path.abspath(out))
    if d and not os.path.isdir(d):
        os.makedirs(d)
    # canonical ordering of the few aggregate lists that ifcopenshell fills from
    # Python sets (unit assignment, spatial containment, aggregation)
    try:
        for ua in F.by_type("IfcUnitAssignment"):
            ua.Units = tuple(sorted(ua.Units, key=lambda e: e.id()))
        for rel in F.by_type("IfcRelContainedInSpatialStructure"):
            rel.RelatedElements = tuple(sorted(rel.RelatedElements, key=lambda e: e.id()))
        for rel in F.by_type("IfcRelAggregates"):
            rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))
    except Exception:
        pass

    # fixed header timestamp so the export is byte-for-byte reproducible
    try:
        F.header.file_name.time_stamp = "2025-01-01T00:00:00"
    except Exception:
        pass
    F.write(out)

    log = _Log()
    try:
        ivalidate.validate(F, log, express_rules=True)
    except Exception as exc:  # pragma: no cover
        sys.stderr.write("validate exception: %s\n" % exc)
    sys.stderr.write("validate issues: %d (errors %d)\n" % (log.n, log.nerr))
    sys.stderr.write("clashes(>2mm): %d\n" % len(CLASHES))
    for c in CLASHES[:20]:
        sys.stderr.write("  CLASH %s vs %s %s\n" % c)
    for svc in ("TRAY", "BUSWAY", "CHW"):
        s = SUMMARY[svc]
        sys.stderr.write("%s: total %.1f m (overhead %.1f / underfloor %.1f) segs %d\n"
                         % (svc, s["total_mm"] / 1000.0, s["overhead_mm"] / 1000.0,
                            s["underfloor_mm"] / 1000.0, s["segments"]))
    sys.stderr.write("tray-busway min separation: %.1f mm\n" % min_sep_global)
    sys.stderr.write("racks %d columns %d sprinklers %d hangers %d drops %d terminations %d\n"
                     % (len(RACKS), len(COLUMNS), len(SPR_EL), len(HANGER_EL), len(DROP_EL),
                        len(TERM_EL)))


if __name__ == "__main__":
    main()
