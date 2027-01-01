#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dc_model hall_seed000_d000 -- coordinated overhead MEP model (IFC4).

Builds the data hall coordination background exactly as drawn on the seven-sheet
issue set (A-101, A-301, A-601, A-602, M-101, E-101, F-101) and routes the three
overhead services (telecom cable tray, power busway, chilled water pipe) through
the plenum: clash free, connected, serving every rack row and every CRAH.

Every value below was scaled off the drawing sheets and baked in as a literal;
no image is read at run time.

Usage:  python3 solution.py [output.ifc]      (default: output/model.ifc)
Requires: ifcopenshell==0.8.4 (Python standard library only otherwise;
         the contract permits numpy, it is not needed here)
"""
import hashlib
import math
import os
import sys

import ifcopenshell
import ifcopenshell.guid as guid
import ifcopenshell.validate

# ---------------------------------------------------------------------------
#  DRAWING DERIVED DATA   (millimetres; origin = interior SW corner at FFL)
#  X = east, Y = north, Z = up, finished floor level (FFL) Z = 0.
# ---------------------------------------------------------------------------
# Calibrations used to scale the sheets:
#   A-101  interior px x 463..822 (27300 mm), y 190..460 (20540 mm) -> 76.06 mm/px
#   M-101  interior px x 270..978, y 185..736                          -> 38.56 / 37.28 mm/px
#   F-101  interior px x 271..978, y 185..736                          -> 38.61 / 37.28 mm/px
HALL_L = 27300.0          # interior length  (east-west)
HALL_W = 20540.0          # interior width   (north-south)
PLENUM_H = 900.0          # under-floor plenum: A-602 row 1 -> top of structural
                          # slab at -900 (A-301 section label '900', plenum 900 deep)
ACCESS_FLOOR_T = 30.0     # access floor tile thickness (top = FFL)
SOFFIT_Z = 4200.0         # underside of roof slab / ceiling
ROOF_T = 200.0
SLAB_T = 200.0            # structural slab thickness (under plenum)
WALL_T = 200.0
GAP_FLOOR = 10.0          # clear gap kept between the access floor and every wall

# ---- A-601 cabinet schedule ------------------------------------------------
RACK_W = 600.0            # cabinet width  (along the row)
RACK_D = 1200.0           # cabinet depth  (across the row)
RACK_H = 2000.0           # cabinet height (42U)
RACK_U = 42

# six rack rows: A..F.  y = row centreline (A-101), facing from A-601
ROW_Y = [15896.0, 13006.0, 10496.0, 7606.0, 5096.0, 2206.0]
ROW_FACING = [-1, 1, -1, 1, -1, 1]          # -1 = south (-Y), +1 = north (+Y)
ROW_LETTER = ["A", "B", "C", "D", "E", "F"]
ROW_COUNT = [22, 23, 18, 23, 22, 20]        # A-601 quantity column -> 128 racks

# rack bay grid of the A-101 plan (600 mm pitch, 30 bays over the rack field)
BAY_X0 = 2053.0           # west face of the first bay
BAY_PITCH = 600.0
N_BAYS = 30

# ---- A-101 / M-101 structural columns (3 per row, 6 rows = 18) -------------
COLUMN_X = [4588.0, 9640.0, 16117.0]
COLUMN_DX = 600.0
COLUMN_DY = 1200.0

# ---- A-101 / A-601 perimeter CRAHs on the south wall (4 units) -------------
CRAH_W = 1200.0
CRAH_D = 900.0
CRAH_H = 2000.0
CRAH_YC = 20.0 + CRAH_D / 2.0               # 20 mm clear of the south wall
CRAH_XC = [1293.0, 9660.0, 17418.0, 25823.0]

# ---- A-101 / E-101 PDUs (one per row, east end, shown SOLID) ---------------
PDU_W = 600.0             # A-601: 600 wide x 1200 deep, 42U
PDU_D = 1200.0
PDU_H = 2000.0
PDU_XC = 22438.0
PDU_ZONE_ABOVE = 1800.0   # dedicated electrical space above each PDU

# ---- A-101 cold aisle containment (hatched aisles between row pairs) --------
CONT_AISLE_H = 2200.0
CONT_EDGE_X0 = 2053.0
CONT_EDGE_X1 = 20053.0
CONT_GAP = 20.0
CONT_T = 50.0             # partition / base thickness of the open-topped aisle skirt

# ---- F-101 sprinkler grid (9 columns x 7 rows = 63 heads) -------------------
SPRINKLER_HEAD_H = 20.0   # head body above the deflector plane (hangs from the roof)
# A-301 note: "SPRINKLER DEFLECTOR PLANE 25.4 BELOW SOFFIT. 460 KEEP CLEAR BELOW"
# -> deflector plane = 4200 soffit - 25.4 = 4174.6 mm above FFL.
SPRINKLER_Z = SOFFIT_Z - 25.4      # 4174.6 deflector elevation
SPRINKLER_GRID_X = [1505.9, 4537.1, 7568.3, 10618.8, 13650.0,
                    16681.2, 19731.7, 22782.2, 25813.4]
SPRINKLER_GRID_Y = [19067.5, 16141.2, 13196.3, 10251.4, 7325.1, 4398.8, 1453.8]

# ---- service entries read off M-101 / E-101 (west wall penetrations) --------
ENTRY_CHW_Y = 3000.0
ENTRY_BUS_Y = 3400.0
ENTRY_TRAY_Y = 3800.0
ENTRY_X = 0.0

# ---- service cross sections -------------------------------------------------
CHW_OD = 114.3            # DN100 steel pipe
CHW_INSUL = 25.4          # 25.4 mm insulation counts in clashes
CHW_R = CHW_OD / 2.0 + CHW_INSUL            # 82.55 mm outer radius
BUS_W, BUS_H = 300.0, 100.0
TRAY_W, TRAY_H = 300.0, 100.0

# ---- routing constants ------------------------------------------------------
GAP_WALL = 5.0            # clearance from the west wall at the entry
TRUNK_X = 1850.0          # N-S trunk centreline, clear west of the rows
BRANCH_END_X = 20100.0    # just past the east end of the rack field (20053)
AISLE_Y = [(ROW_Y[0] + ROW_Y[1]) / 2.0,     # 14451 between rows A/B
           (ROW_Y[2] + ROW_Y[3]) / 2.0,     #  9051 between rows C/D
           (ROW_Y[4] + ROW_Y[5]) / 2.0]     #  3651 between rows E/F
CRAH_HEADER_Y = CRAH_YC                      # 470 (south wall CHW header)
DROP_BOT_Z = 2610.0                          # min-headroom plane (>= 2600)

# tier assignment (bottom of each service, mm above FFL)
Z_TRAY_B = 2610.0         # tray  2610..2710   (headroom clear = 2610)
Z_CHW = 2870.0            # pipe centre -> 2787.45..2952.55
Z_BUS_B = 3030.0          # busway 3030..3130  (tray/busway sep = 320)
MIN_HEADROOM = 2600.0
DEFLECTOR_CLEAR = 460.0
TRAY_BUS_SEP = 300.0

# ---------------------------------------------------------------------------
#  DERIVED LAYOUT (pure functions of the literals above)
# ---------------------------------------------------------------------------


def _bay_centres():
    bays = [BAY_X0 + BAY_PITCH * (k + 0.5) for k in range(N_BAYS)]
    keep = []
    for c in bays:
        if any(abs(c - cx) < (RACK_W / 2.0 + COLUMN_DX / 2.0 + 10.0)
               for cx in COLUMN_X):
            continue          # bay omitted where a column stands (A-601 note)
        keep.append(c)
    return keep


def _pick(items, n):
    """Keep n of len(items) items; surplus bays are dropped at evenly spaced
    interior positions so every row keeps its first and last bay."""
    m = len(items)
    if n >= m:
        return list(items)
    s = m - n
    drop = set()
    for i in range(s):
        drop.add(int(round((i + 1) * m / (s + 1.0))) - 1)
    return [it for k, it in enumerate(items) if k not in drop]


_AVAIL_BAYS = _bay_centres()
RACK_ROWS = [_pick(_AVAIL_BAYS, n) for n in ROW_COUNT]

COLUMNS = [(cx, ry) for ry in ROW_Y for cx in COLUMN_X]
CRAHS = [(xc, CRAH_YC) for xc in CRAH_XC]
PDUS = [(PDU_XC, ry) for ry in ROW_Y]

# F-101 heads that fall inside a structural column in the coordinated model are
# offset just clear of the column face (a head cannot be set in a column):
# key = (grid column index, grid row index) -> delta Y (mm).  Clearance 30 mm.
SPRINKLER_NUDGE = {(1, 1): 425.0, (1, 2): 480.0, (1, 3): -425.0, (1, 4): -389.0}
SPRINKLERS = []
for _yi, _gy in enumerate(SPRINKLER_GRID_Y):
    for _xi, _gx in enumerate(SPRINKLER_GRID_X):
        SPRINKLERS.append((_gx, _gy + SPRINKLER_NUDGE.get((_xi, _yi), 0.0)))

# cold aisle containment boxes: (x0, y0, x1, y1)
CONTAINMENT = []
for _i in (0, 2, 4):
    _y0 = ROW_Y[_i + 1] + RACK_D / 2.0 + CONT_GAP
    _y1 = ROW_Y[_i] - RACK_D / 2.0 - CONT_GAP
    CONTAINMENT.append((CONT_EDGE_X0, _y0, CONT_EDGE_X1, _y1))

# ---------------------------------------------------------------------------
#  IFC HELPERS
# ---------------------------------------------------------------------------
_LEN_UNIT = None
_AREA_UNIT = None
_VOL_UNIT = None
_ANG_UNIT = None


_GID_CTR = [0]


def _gid():
    """Deterministic GUID so repeated runs produce a byte-identical file."""
    _GID_CTR[0] += 1
    h = hashlib.md5(("dc_model/hall_seed000_d000/%d" % _GID_CTR[0]).encode()
                    ).hexdigest()
    return guid.compress(h)


def make_units(f):
    global _LEN_UNIT, _AREA_UNIT, _VOL_UNIT, _ANG_UNIT
    _LEN_UNIT = f.createIfcSIUnit(UnitType="LENGTHUNIT", Prefix="MILLI",
                                  Name="METRE")
    _AREA_UNIT = f.createIfcSIUnit(UnitType="AREAUNIT", Name="SQUARE_METRE")
    _VOL_UNIT = f.createIfcSIUnit(UnitType="VOLUMEUNIT", Name="CUBIC_METRE")
    _ANG_UNIT = f.createIfcSIUnit(UnitType="PLANEANGLEUNIT", Name="RADIAN")
    return f.createIfcUnitAssignment([_LEN_UNIT, _AREA_UNIT, _VOL_UNIT,
                                      _ANG_UNIT])


def make_context(f):
    origin = f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
    ctx = f.createIfcGeometricRepresentationContext(
        ContextIdentifier=None, ContextType="Model", CoordinateSpaceDimension=3,
        Precision=1e-5, WorldCoordinateSystem=origin,
        TrueNorth=f.createIfcDirection((0.0, 1.0)))
    body = f.createIfcGeometricRepresentationSubContext(
        ContextIdentifier="Body", ContextType="Model",
        ParentContext=ctx, TargetView="MODEL_VIEW")
    return ctx, body


def new_placement(f, container, x, y, z, rot_deg=0.0):
    """Local placement (raw coordinates in project units = mm)."""
    ax = None
    ref = None
    if abs(rot_deg) > 1e-9:
        a = math.radians(rot_deg)
        ref = f.createIfcDirection((math.cos(a), math.sin(a), 0.0))
        ax = f.createIfcDirection((0.0, 0.0, 1.0))
    pt = f.createIfcCartesianPoint((float(x), float(y), float(z)))
    a2p = f.createIfcAxis2Placement3D(pt, ax, ref)
    return f.createIfcLocalPlacement(container, a2p)


def box_rep(f, ctx, dx, dy, dz, cz0=0.0):
    """Rectangular extruded solid, 2D profile centred on the local origin."""
    hx, hy = dx / 2.0, dy / 2.0
    pts = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)]
    poly = f.createIfcPolyline(
        [f.createIfcCartesianPoint((float(px), float(py))) for px, py in pts])
    prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
    pos = f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((0.0, 0.0, float(cz0))), None, None)
    solid = f.createIfcExtrudedAreaSolid(
        prof, pos, f.createIfcDirection((0.0, 0.0, 1.0)), float(dz))
    sr = f.createIfcShapeRepresentation(ctx, "Body", "SweptSolid", [solid])
    return f.createIfcProductDefinitionShape(None, None, [sr])


def cyl_rep(f, ctx, radius, length, cz0=0.0):
    ax2 = f.createIfcAxis2Placement2D(
        f.createIfcCartesianPoint((0.0, 0.0)), None)
    prof = f.createIfcCircleProfileDef("AREA", None, ax2, float(radius))
    pos = f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((0.0, 0.0, float(cz0))), None, None)
    solid = f.createIfcExtrudedAreaSolid(
        prof, pos, f.createIfcDirection((0.0, 0.0, 1.0)), float(length))
    sr = f.createIfcShapeRepresentation(ctx, "Body", "SweptSolid", [solid])
    return f.createIfcProductDefinitionShape(None, None, [sr])


def channel_rep(f, ctx, length, width, height, t):
    """Open-topped U channel: profile in the local XY plane (x = width across,
    y = height up), extruded along local Z by `length`.

    Profile: base slab of thickness t plus two side partitions of thickness t;
    the top is open (no roof)."""
    hw = width / 2.0
    pts = [(-hw, 0.0), (hw, 0.0), (hw, height), (hw - t, height),
           (hw - t, t), (-hw + t, t), (-hw + t, height), (-hw, height),
           (-hw, 0.0)]
    poly = f.createIfcPolyline(
        [f.createIfcCartesianPoint((float(px), float(py))) for px, py in pts])
    prof = f.createIfcArbitraryClosedProfileDef("AREA", None, poly)
    pos = f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
    solid = f.createIfcExtrudedAreaSolid(
        prof, pos, f.createIfcDirection((0.0, 0.0, 1.0)), float(length))
    sr = f.createIfcShapeRepresentation(ctx, "Body", "SweptSolid", [solid])
    return f.createIfcProductDefinitionShape(None, None, [sr])


def add_pset(f, obj, name, props):
    plist = []
    for k, v in props.items():
        if v is None:
            continue
        if isinstance(v, bool):
            val = f.createIfcBoolean(v)
        elif isinstance(v, (int, float)):
            val = f.createIfcReal(float(v))
        else:
            val = f.createIfcLabel(str(v))
        plist.append(f.createIfcPropertySingleValue(k, "", val, None))
    if not plist:
        return None
    ps = f.createIfcPropertySet(_gid(), None, name, None, plist)
    f.createIfcRelDefinesByProperties(_gid(), None, None, None, [obj], ps)
    return ps


# ---------------------------------------------------------------------------
#  MODEL
# ---------------------------------------------------------------------------
def build(path):
    _GID_CTR[0] = 0
    f = ifcopenshell.file(schema="IFC4")
    units = make_units(f)
    ctx, body = make_context(f)

    project = f.createIfcProject(
        GlobalId=_gid(), Name="Data Hall hall_seed000_d000",
        Description="Coordinated MEP model", RepresentationContexts=[ctx],
        UnitsInContext=units)

    site_pl = new_placement(f, None, 0.0, 0.0, 0.0)
    site = f.createIfcSite(GlobalId=_gid(), Name="Site",
                           ObjectPlacement=site_pl, CompositionType="ELEMENT")
    f.createIfcRelAggregates(_gid(), None, None, None, project, [site])

    bldg_pl = new_placement(f, site_pl, 0.0, 0.0, 0.0)
    bldg = f.createIfcBuilding(GlobalId=_gid(), Name="Data Hall",
                               ObjectPlacement=bldg_pl,
                               CompositionType="ELEMENT")
    f.createIfcRelAggregates(_gid(), None, None, None, site, [bldg])

    storey_pl = new_placement(f, bldg_pl, 0.0, 0.0, 0.0)
    storey = f.createIfcBuildingStorey(
        GlobalId=_gid(), Name="Data Hall Level 0", ObjectPlacement=storey_pl,
        CompositionType="ELEMENT", Elevation=0.0)
    f.createIfcRelAggregates(_gid(), None, None, None, bldg, [storey])

    elems = []

    def add(cls, name, object_type, predefined, px, py, pz, shape, rot=0.0,
            psets=(), tag=None, description=None):
        pl = new_placement(f, storey_pl, px, py, pz, rot)
        kw = {}
        if predefined:
            kw["PredefinedType"] = predefined
        if tag:
            kw["Tag"] = tag
        obj = f.create_entity(cls, GlobalId=_gid(), OwnerHistory=None,
                              Name=name, Description=description,
                              ObjectType=object_type, ObjectPlacement=pl,
                              Representation=shape, **kw)
        elems.append(obj)
        for pname, props in psets:
            add_pset(f, obj, pname, props)
        return obj

    # ---------------- structure ----------------
    # slabs and walls are placed about the hall centre (HALL_L/2, HALL_W/2)
    cx0, cy0 = HALL_L / 2.0, HALL_W / 2.0
    add("IfcSlab", "Structural floor slab", "StructuralFloor", "FLOOR",
        cx0, cy0, -PLENUM_H - SLAB_T,
        box_rep(f, body, HALL_L + 2 * WALL_T, HALL_W + 2 * WALL_T, SLAB_T),
        psets=[("Pset_DCM_Element", {"Category": "Structure",
                                     "TopElevation": -PLENUM_H})])

    # access floor stops GAP_FLOOR short of all four walls (no face contact)
    add("IfcSlab", "Access floor", "AccessFloor", "USERDEFINED",
        cx0, cy0, -ACCESS_FLOOR_T,
        box_rep(f, body, HALL_L - 2 * GAP_FLOOR, HALL_W - 2 * GAP_FLOOR,
                ACCESS_FLOOR_T),
        psets=[("Pset_DCM_Element",
                {"Category": "AccessFloor", "FinishedFloorLevel": 0.0,
                 "PlenumHeight": PLENUM_H, "TileThickness": ACCESS_FLOOR_T})])

    add("IfcSlab", "Roof slab", "Roof", "ROOF",
        cx0, cy0, SOFFIT_Z,
        box_rep(f, body, HALL_L + 2 * WALL_T, HALL_W + 2 * WALL_T, ROOF_T),
        psets=[("Pset_DCM_Element", {"Category": "Structure",
                                     "SoffitElevation": SOFFIT_Z})])

    # walls butt between the west/east walls (no corner overlap)
    for nm, wx, wy, dx, dy in (
            ("South wall", cx0, -WALL_T / 2.0, HALL_L, WALL_T),
            ("North wall", cx0, HALL_W + WALL_T / 2.0, HALL_L, WALL_T),
            ("West wall", -WALL_T / 2.0, cy0, WALL_T, HALL_W),
            ("East wall", HALL_L + WALL_T / 2.0, cy0, WALL_T, HALL_W)):
        add("IfcWall", nm, "Structure", "STANDARD", wx, wy, -PLENUM_H,
            box_rep(f, body, dx, dy, SOFFIT_Z + PLENUM_H),
            psets=[("Pset_DCM_Element", {"Category": "Structure"})])

    # ---------------- columns (full clear height, FFL to soffit) ----------------
    for i, (kcx, kcy) in enumerate(COLUMNS):
        add("IfcColumn", "Column C%02d" % (i + 1), "StructuralColumn", "COLUMN",
            kcx, kcy, 0.0,
            box_rep(f, body, COLUMN_DX, COLUMN_DY, SOFFIT_Z),
            psets=[("Pset_DCM_Element",
                    {"Category": "Column", "SizeX": COLUMN_DX,
                     "SizeY": COLUMN_DY, "TopElevation": SOFFIT_Z,
                     "BottomElevation": 0.0})],
            tag="C%02d" % (i + 1))

    # ---------------- racks ----------------
    n = 0
    for r, (ry, facing, xs) in enumerate(zip(ROW_Y, ROW_FACING, RACK_ROWS)):
        for k, xc in enumerate(xs):
            n += 1
            rot = 180.0 if facing > 0 else 0.0
            add("IfcFurniture", "Rack %s-%02d" % (ROW_LETTER[r], k + 1),
                "Rack", "USERDEFINED", xc, ry, 0.0,
                box_rep(f, body, RACK_W, RACK_D, RACK_H),
                rot=rot,
                psets=[("Pset_DCM_Element", {"Category": "Rack"}),
                       ("Pset_DCM_Rack",
                        {"RackID": "RACK-%s-%02d" % (ROW_LETTER[r], k + 1),
                         "RowID": "ROW-%s" % ROW_LETTER[r],
                         "Row": r + 1, "Facing": "N" if facing > 0 else "S",
                         "FacingAngle": rot, "Width": RACK_W,
                         "Depth": RACK_D, "Height": RACK_H, "RackUnits": RACK_U,
                         "PositionX": xc, "PositionY": ry})],
                tag="RACK-%s-%02d" % (ROW_LETTER[r], k + 1))

    # ---------------- CRAHs (south wall perimeter units) ----------------
    for i, (cx, cy) in enumerate(CRAHS):
        add("IfcUnitaryEquipment", "CRAH %02d" % (i + 1), "CRAH", "USERDEFINED",
            cx, cy, 0.0,
            box_rep(f, body, CRAH_W, CRAH_D, CRAH_H),
            psets=[("Pset_DCM_Element", {"Category": "CRAH"}),
                   ("Pset_DCM_Equipment",
                    {"EquipmentType": "CRAH", "Tag": "CRAH-%02d" % (i + 1),
                     "Width": CRAH_W, "Depth": CRAH_D, "Height": CRAH_H,
                     "Facing": "S"})],
            tag="CRAH-%02d" % (i + 1))

    # ---------------- PDUs (east end of each row) ----------------
    for i, (px, py) in enumerate(PDUS):
        add("IfcElectricDistributionBoard", "PDU %02d" % (i + 1), "PDU",
            "USERDEFINED", px, py, 0.0,
            box_rep(f, body, PDU_W, PDU_D, PDU_H),
            psets=[("Pset_DCM_Element", {"Category": "PDU"}),
                   ("Pset_DCM_Equipment",
                    {"EquipmentType": "PDU", "Tag": "PDU-%02d" % (i + 1),
                     "Width": PDU_W, "Depth": PDU_D, "Height": PDU_H,
                     "DedicatedSpaceAbove": PDU_ZONE_ABOVE})],
            tag="PDU-%02d" % (i + 1))

    # ---------------- cold aisle containment (open-topped, no roof) --------
    # Local placement: local Z runs along +X (the channel length), local X is
    # the width across the aisle (+Y), local Y is vertical (+Z).
    for i, (x0, y0, x1, y1) in enumerate(CONTAINMENT):
        pl = _placement_axis(f, x0, (y0 + y1) / 2.0, 0.0,
                             (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        obj = f.create_entity(
            "IfcBuildingElementProxy", GlobalId=_gid(),
            Name="Cold aisle containment %d" % (i + 1),
            ObjectType="Containment", PredefinedType="USERDEFINED",
            ObjectPlacement=pl, Tag="CAC-%d" % (i + 1),
            Representation=channel_rep(f, body, x1 - x0, y1 - y0,
                                       CONT_AISLE_H, CONT_T))
        elems.append(obj)
        add_pset(f, obj, "Pset_DCM_Element",
                 {"Category": "Containment", "Height": CONT_AISLE_H,
                  "WidthAcross": y1 - y0, "LengthAlong": x1 - x0,
                  "PartitionThickness": CONT_T, "OpenTop": True})

    # ---------------- sprinklers (F-101 grid) ----------------
    for i, (sx, sy) in enumerate(SPRINKLERS):
        add("IfcFireSuppressionTerminal", "Sprinkler %02d" % (i + 1),
            "Sprinkler", "SPRINKLER", sx, sy, SPRINKLER_Z,
            box_rep(f, body, 80.0, 80.0, SPRINKLER_HEAD_H),
            psets=[("Pset_DCM_Element", {"Category": "Sprinkler"}),
                   ("Pset_DCM_Sprinkler",
                    {"DeflectorElevation": SPRINKLER_Z, "KFactor": 80.0})],
            tag="SP-%02d" % (i + 1))

    # ---------------- services ----------------
    del _SERVICE_SEGMENTS[:]
    build_services(f, body)
    for obj, _s, _p0, _p1, _L in _SERVICE_SEGMENTS:
        elems.append(obj)

    f.createIfcRelContainedInSpatialStructure(
        _gid(), None, None, None, elems, storey)
    # fixed header stamp -> byte-identical output on every run
    f.header.file_name.time_stamp = "2026-01-01T00:00:00"
    f.header.file_name.name = "model.ifc"
    return f


_SERVICE_SEGMENTS = []


def _placement_axis(f, x, y, z, zdir, xdir):
    """Local placement whose local Z is `zdir` and local X is `xdir`."""
    zd = f.createIfcDirection(tuple(float(v) for v in zdir))
    xd = f.createIfcDirection(tuple(float(v) for v in xdir))
    a2p = f.createIfcAxis2Placement3D(
        f.createIfcCartesianPoint((float(x), float(y), float(z))), zd, xd)
    return f.createIfcLocalPlacement(None, a2p)


def _order(p0, p1):
    """Return the pair ordered so the run is along the positive axis."""
    d = [p1[i] - p0[i] for i in range(3)]
    k = max(range(3), key=lambda i: abs(d[i]))
    if d[k] < 0:
        return p1, p0, k
    return p0, p1, k


def _seg(f, body, cls, name, objtype, predefined, p0, p1, w, h, service):
    """Axis-aligned straight box segment; p0/p1 are section centreline points."""
    a, b, k = _order(p0, p1)
    L = abs(b[k] - a[k])
    if k == 0:
        shape = box_rep(f, body, h, w, L, 0.0)
        pl = _placement_axis(f, a[0], a[1], a[2], (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    elif k == 1:
        shape = box_rep(f, body, h, w, L, 0.0)
        pl = _placement_axis(f, a[0], a[1], a[2], (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    else:
        shape = box_rep(f, body, w, h, L, 0.0)
        pl = _placement_axis(f, a[0], a[1], a[2], (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
    obj = f.create_entity(cls, GlobalId=_gid(), Name=name, ObjectType=objtype,
                          PredefinedType=predefined, ObjectPlacement=pl,
                          Representation=shape)
    add_pset(f, obj, "Pset_DCM_ServiceSegment",
             {"Service": service, "SectionWidth": w, "SectionHeight": h,
              "Length": round(L, 1),
              "StartX": a[0], "StartY": a[1], "StartZ": a[2],
              "EndX": b[0], "EndY": b[1], "EndZ": b[2]})
    add_pset(f, obj, "Pset_DCM_Element", {"Category": service})
    _SERVICE_SEGMENTS.append((obj, service, a, b, L))
    return obj


def _pipe_seg(f, body, p0, p1, r, service, objtype="CHW"):
    """Axis-aligned straight pipe segment (cylinder, insulation included)."""
    a, b, k = _order(p0, p1)
    L = abs(b[k] - a[k])
    shape = cyl_rep(f, body, r, L, 0.0)
    if k == 0:
        pl = _placement_axis(f, a[0], a[1], a[2], (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    elif k == 1:
        pl = _placement_axis(f, a[0], a[1], a[2], (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    else:
        pl = _placement_axis(f, a[0], a[1], a[2], (0.0, 0.0, 1.0), (1.0, 0.0, 0.0))
    obj = f.create_entity("IfcPipeSegment", GlobalId=_gid(),
                          Name="%s pipe" % service, ObjectType=objtype,
                          PredefinedType="RIGIDSEGMENT", ObjectPlacement=pl,
                          Representation=shape)
    add_pset(f, obj, "Pset_DCM_ServiceSegment",
             {"Service": service, "OuterRadius": r, "Length": round(L, 1),
              "StartX": a[0], "StartY": a[1], "StartZ": a[2],
              "EndX": b[0], "EndY": b[1], "EndZ": b[2]})
    add_pset(f, obj, "Pset_DCM_Element", {"Category": service})
    _SERVICE_SEGMENTS.append((obj, service, a, b, L))
    return obj


def build_services(f, body):
    """Three connected overhead networks.

    Layout (all tiers inside the 2600 mm headroom / 460 mm deflector window):
      trunk   : N-S at X = TRUNK_X (1900) along the entry (west) wall, from the
                south wall CHW header up past the last row aisle.
      branches: E-W in the three aisles between row pairs; each aisle branch
                serves the two rows either side (1445 mm <= 2500 mm).
      header  : CHW only, E-W along the south wall at Y = 470 serving all four
                perimeter CRAHs; CRAH drops are vertical terminations.
    All joints are face-to-face abutments (no solid interpenetration).
    """
    z_tray = Z_TRAY_B + TRAY_H / 2.0        # 2660
    z_bus = Z_BUS_B + BUS_H / 2.0           # 3080
    z_chw = Z_CHW                           # 2870
    tx = TRUNK_X
    hw = TRAY_W / 2.0                       # 150 (busway identical)
    y_aisle_top = AISLE_Y[0]                # 14451

    # ---------------- telecom cable tray ----------------
    _seg(f, body, "IfcCableCarrierSegment", "Tray entry", "CableTray",
         "CABLETRAYSEGMENT", (GAP_WALL, ENTRY_TRAY_Y, z_tray),
         (tx - hw, ENTRY_TRAY_Y, z_tray), TRAY_W, TRAY_H, "TelecomCableTray")
    _seg(f, body, "IfcCableCarrierSegment", "Tray trunk", "CableTray",
         "CABLETRAYSEGMENT", (tx, AISLE_Y[2], z_tray),
         (tx, y_aisle_top, z_tray), TRAY_W, TRAY_H, "TelecomCableTray")
    for i, ay in enumerate(AISLE_Y):
        _seg(f, body, "IfcCableCarrierSegment", "Tray branch %d" % (i + 1),
             "CableTray", "CABLETRAYSEGMENT",
             (tx + hw, ay, z_tray), (BRANCH_END_X, ay, z_tray),
             TRAY_W, TRAY_H, "TelecomCableTray")

    # ---------------- power busway ----------------
    _seg(f, body, "IfcCableSegment", "Busway entry", "Busway",
         "BUSBARSEGMENT", (GAP_WALL, ENTRY_BUS_Y, z_bus),
         (tx - hw, ENTRY_BUS_Y, z_bus), BUS_W, BUS_H, "PowerBusway")
    _seg(f, body, "IfcCableSegment", "Busway trunk", "Busway",
         "BUSBARSEGMENT", (tx, ENTRY_BUS_Y, z_bus),
         (tx, y_aisle_top, z_bus), BUS_W, BUS_H, "PowerBusway")
    for i, ay in enumerate(AISLE_Y):
        _seg(f, body, "IfcCableSegment", "Busway branch %d" % (i + 1),
             "Busway", "BUSBARSEGMENT",
             (tx + hw, ay, z_bus), (BRANCH_END_X, ay, z_bus),
             BUS_W, BUS_H, "PowerBusway")

    # ---------------- chilled water ----------------
    r = CHW_R
    # entry from the west wall to the trunk
    _pipe_seg(f, body, (GAP_WALL, ENTRY_CHW_Y, z_chw),
              (tx - r, ENTRY_CHW_Y, z_chw), r, "CHW")
    # N-S trunk from the south header to the top aisle
    _pipe_seg(f, body, (tx, CRAH_HEADER_Y, z_chw), (tx, y_aisle_top, z_chw),
              r, "CHW")
    # three E-W aisle branches serving all six rows
    for i, ay in enumerate(AISLE_Y):
        _pipe_seg(f, body, (tx + r, ay, z_chw), (BRANCH_END_X, ay, z_chw),
                  r, "CHW")
    # south wall header to the perimeter CRAHs (east + west of the trunk)
    _pipe_seg(f, body, (tx + r, CRAH_HEADER_Y, z_chw),
              (CRAH_XC[-1] - r, CRAH_HEADER_Y, z_chw), r, "CHW")
    _pipe_seg(f, body, (CRAH_XC[0] + r, CRAH_HEADER_Y, z_chw),
              (tx - r, CRAH_HEADER_Y, z_chw), r, "CHW")
    # CRAH drops: vertical terminations under the header, stopping at the
    # 2610 mm headroom plane (610 mm above the CRAH top face)
    for i, xc in enumerate(CRAH_XC):
        _pipe_seg(f, body, (xc, CRAH_HEADER_Y, DROP_BOT_Z),
                  (xc, CRAH_HEADER_Y, z_chw - r), r, "CHW",
                  objtype="CHW Drop")


# ---------------------------------------------------------------------------
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join("output", "model.ifc")
    f = build(out)
    d = os.path.dirname(out)
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    f.write(out)
    import logging

    class _H(logging.Handler):
        def __init__(self):
            logging.Handler.__init__(self)
            self.recs = []

        def emit(self, r):
            self.recs.append(r)

    logger = logging.getLogger("validate_%d" % os.getpid())
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    h = _H()
    logger.addHandler(h)
    ifcopenshell.validate.validate(f, logger, express_rules=True)
    errs = [r.getMessage() for r in h.recs]
    print("written %s (%d entities, %d validation messages)" %
          (out, len(list(f)), len(errs)))
    for e in errs[:20]:
        print("  ", e)


if __name__ == "__main__":
    main()
