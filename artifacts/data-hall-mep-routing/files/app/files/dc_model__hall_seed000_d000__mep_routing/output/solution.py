"""Coordinated MEP model builder for data hall dc_model hall_seed000_d000.
Builds an IFC4 model with ifcopenshell 0.8.4 (numpy only).
Run: python3 output/solution.py [out.ifc]
"""
import sys, math, os
import ifcopenshell
import ifcopenshell.api

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"

# ---------------- CONFIG (refined from drawings) ----------------
HALL_X0, HALL_Y0 = 0.0, 0.0
HALL_W, HALL_D = 27000.0, 21000.0
FFL_Z = 0.0
PLENUM_TOP = 600.0          # top of access floor
CEILING_Z = 5200.0
DECK_Z = 5600.0
CLEAR_HEIGHT = CEILING_Z - PLENUM_TOP
WALL_T = 200.0

# ---------------- IFC FILE + UNITS ----------------
f = ifcopenshell.api.run("project.create_file", version="IFC4")
project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name="DCM_DataHall")
ifcopenshell.api.run("unit.assign_unit", f, length={"is_metric": True, "raw": "MILLIMETERS"},
                     area={"is_metric": True, "raw": "METERS"},
                     volume={"is_metric": True, "raw": "METERS"})
ctx = ifcopenshell.api.run("context.add_context", f, context_type="Model")
body = ifcopenshell.api.run("context.add_context", f, context_type="Model",
                            context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
axis = ifcopenshell.api.run("context.add_context", f, context_type="Model",
                            context_identifier="Axis", target_view="GRAPH_VIEW", parent=ctx)

site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite", name="Site")
bldg = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding", name="DataHall")
storey = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="DataHall_Level_0")
ifcopenshell.api.run("aggregate.assign_object", f, products=[site], relating_object=project)
ifcopenshell.api.run("aggregate.assign_object", f, products=[bldg], relating_object=site)
ifcopenshell.api.run("aggregate.assign_object", f, products=[storey], relating_object=bldg)
storey.Elevation = 0.0

def pt(x, y, z=0.0):
    # placement-matrix translations are in metres per modelling contract
    return f.createIfcCartesianPoint((float(x) / 1000.0, float(y) / 1000.0, float(z) / 1000.0))

def placement(x, y, z, rot_deg=0.0):
    a = math.radians(rot_deg)
    ax = f.createIfcAxis2Placement3D(pt(x, y, z),
            f.createIfcDirection((0.0, 0.0, 1.0)),
            f.createIfcDirection((round(math.cos(a), 9), round(math.sin(a), 9), 0.0)))
    return f.createIfcLocalPlacement(None, ax)

def rect_profile(w, d):
    hw, hd = float(w) / 2.0, float(d) / 2.0
    pts = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    poly = f.createIfcPolyline([f.createIfcCartesianPoint((p[0], p[1], 0.0)) for p in pts + [pts[0]]])
    return f.createIfcArbitraryClosedProfileDef("AREA", None, poly)

def circle_profile(r):
    return f.createIfcCircleProfileDef("AREA", None, f.createIfcCircle(f.createIfcAxis2Placement2D(
        f.createIfcCartesianPoint((0.0, 0.0)), None), float(r)))

def solid_from_profile(profile, height):
    return f.createIfcExtrudedAreaSolid(profile,
        f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None),
        f.createIfcDirection((0.0, 0.0, 1.0)), float(height))

def shape(body_solid):
    rep = f.createIfcShapeRepresentation(body, "Body", "SweptSolid", [body_solid])
    return f.createIfcProductDefinitionShape(None, None, [rep])

def add_pset(el, name, props):
    ps = ifcopenshell.api.run("pset.add_pset", f, product=el, name=name)
    vals = {}
    for k, v in props.items():
        if isinstance(v, bool):
            vals[k] = v
        elif isinstance(v, (int, float)):
            vals[k] = v
        else:
            vals[k] = str(v)
    ifcopenshell.api.run("pset.edit_pset", f, pset=ps, properties=vals)

def add_elem(ifc_class, name, obj_type, x, y, z, w, d, h, rot=0.0, predefined=None, props=None):
    el = ifcopenshell.api.run("root.create_entity", f, ifc_class=ifc_class, name=name)
    if predefined is not None:
        try:
            el.PredefinedType = predefined
        except Exception:
            pass
    if obj_type is not None:
        el.ObjectType = obj_type
    if w == d and w > 0:
        prof = circle_profile(w / 2.0)
    else:
        prof = rect_profile(w, d)
    el.ObjectPlacement = placement(x, y, z, rot)
    el.Representation = shape(solid_from_profile(prof, h))
    add_pset(el, "Pset_DCM_Common", {"ElementClass": ifc_class, "ObjectType": obj_type or "",
                                     "X": float(x), "Y": float(y), "Z": float(z),
                                     "Width": float(w), "Depth": float(d), "Height": float(h)})
    if props:
        add_pset(el, "Pset_DCM_Element", props)
    return el

ALL = []
def reg(el):
    ALL.append(el)
    return el

# ---------------- BASELINE HALL GEOMETRY ----------------
def add_box(ifc_class, name, obj_type, x, y, z, w, d, h, rot=0.0, predefined=None, props=None):
    el = ifcopenshell.api.run("root.create_entity", f, ifc_class=ifc_class, name=name)
    if predefined is not None:
        try:
            el.PredefinedType = predefined
        except Exception:
            pass
    if obj_type is not None:
        el.ObjectType = obj_type
    el.ObjectPlacement = placement(x, y, z, rot)
    el.Representation = shape(solid_from_profile(rect_profile(w, d), h))
    add_pset(el, "Pset_DCM_Common", {"ElementClass": ifc_class, "ObjectType": obj_type or "",
                                     "X": float(x), "Y": float(y), "Z": float(z),
                                     "Width": float(w), "Depth": float(d), "Height": float(h)})
    if props:
        add_pset(el, "Pset_DCM_Element", props)
    return reg(el)

def add_pipe(name, obj_type, x, y, z, outer_d, length, rot=0.0, props=None):
    el = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcPipeSegment", name=name)
    el.PredefinedType = "USERDEFINED"
    el.ObjectType = obj_type
    el.ObjectPlacement = placement(x, y, z, rot)
    el.Representation = shape(solid_from_profile(circle_profile(outer_d / 2.0), length))
    add_pset(el, "Pset_DCM_Common", {"ElementClass": "IfcPipeSegment", "ObjectType": obj_type,
                                     "X": float(x), "Y": float(y), "Z": float(z),
                                     "Width": float(outer_d), "Depth": float(outer_d), "Height": float(length)})
    if props:
        add_pset(el, "Pset_DCM_Element", props)
    return reg(el)

# Walls (thin boundary boxes just outside hall)
for nm, x, y, w, d in [("Wall_S", HALL_W/2, -WALL_T/2, HALL_W+2*WALL_T, WALL_T),
                        ("Wall_N", HALL_W/2, HALL_D+WALL_T/2, HALL_W+2*WALL_T, WALL_T),
                        ("Wall_W", -WALL_T/2, HALL_D/2, WALL_T, HALL_D),
                        ("Wall_E", HALL_W+WALL_T/2, HALL_D/2, WALL_T, HALL_D)]:
    add_box("IfcWall", nm, "Wall", x, y, 0.0, w, d, CEILING_Z, props={"System": "Architectural"})

# Structural slab below plenum (z -200..0) and ceiling deck (z 5600..5800)
add_box("IfcSlab", "StructuralSlab", "Slab", HALL_W/2, HALL_D/2, -200.0, HALL_W, HALL_D, 200.0,
        predefined="FLOOR", props={"System": "Structural"})
add_box("IfcSlab", "CeilingDeck", "Slab", HALL_W/2, HALL_D/2, DECK_Z, HALL_W, HALL_D, 200.0,
        predefined="ROOF", props={"System": "Structural"})
# Access floor panels (100 mm thick at top of 600 mm plenum)
add_box("IfcSlab", "AccessFloor", "AccessFloor", HALL_W/2, HALL_D/2, PLENUM_TOP-100.0, HALL_W, HALL_D, 100.0,
        predefined="FLOOR", props={"System": "Architectural", "PlenumHeight": PLENUM_TOP-100.0})

# Columns on a regular grid (baseline)
COL_POS = []
for cx in [4500.0, 13500.0, 22500.0]:
    for cy in [3500.0, 10500.0, 17500.0]:
        COL_POS.append((cx, cy))
for i, (cx, cy) in enumerate(COL_POS):
    add_box("IfcColumn", "Column_%02d" % (i+1), "Column", cx, cy, 0.0, 600.0, 600.0, CEILING_Z,
            props={"System": "Structural"})

# Racks 8 rows x 16 = 128 (baseline guess)
RACK_W, RACK_D, RACK_H = 600.0, 1200.0, 2200.0
ROWS = 8
PER_ROW = 16
row_ys = [2500.0 + r * 2200.0 for r in range(ROWS)]
row_xs = [3000.0 + c * 600.0 + 600.0 for c in range(PER_ROW)]
RACKS = []
k = 0
for r, ry in enumerate(row_ys):
    facing = 0.0 if r % 2 == 0 else 180.0
    for c, rx in enumerate(row_xs):
        k += 1
        el = add_box("IfcFurniture", "Rack_%03d" % k, "Rack", rx, ry, PLENUM_TOP, RACK_W, RACK_D, RACK_H,
                     rot=facing, predefined="USERDEFINED",
                     props={"Row": r+1, "Position": c+1, "Facing": facing, "Service": "Rack"})
        RACKS.append(el)

# CRAHs at perimeter (baseline: 4 units)
for i, (cx, cy, rot) in enumerate([(1500.0, 10500.0, 0.0), (HALL_W-1500.0, 10500.0, 180.0),
                                    (13500.0, 1500.0, 90.0), (13500.0, HALL_D-1500.0, 270.0)]):
    add_box("IfcUnitaryEquipment", "CRAH_%02d" % (i+1), "CRAH", cx, cy, PLENUM_TOP, 1000.0, 1800.0, 2000.0,
            rot=rot, predefined="USERDEFINED", props={"System": "ChilledWater", "Equipment": "CRAH"})

# PDUs at perimeter (baseline: 4 units)
for i, (px, py, rot) in enumerate([(2200.0, 10500.0, 0.0), (HALL_W-2200.0, 10500.0, 180.0),
                                    (13500.0, 2200.0, 90.0), (13500.0, HALL_D-2200.0, 270.0)]):
    add_box("IfcElectricDistributionBoard", "PDU_%02d" % (i+1), "PDU", px, py, PLENUM_TOP, 800.0, 1600.0, 2000.0,
            rot=rot, predefined="USERDEFINED", props={"System": "Power", "Equipment": "PDU"})

# Sprinkler heads on 3 m grid (baseline)
sp_i = 0
for sx in range(3000, int(HALL_W), 3000):
    for sy in range(2500, int(HALL_D), 3000):
        sp_i += 1
        add_box("IfcFireSuppressionTerminal", "Sprinkler_%03d" % sp_i, "SprinklerHead", sx, sy,
                CEILING_Z-120.0, 120.0, 120.0, 120.0, predefined="SPRINKLER",
                props={"System": "Fire", "DeflectorZ": CEILING_Z-120.0})

# ---------------- BASELINE ROUTES ----------------
def add_seg(kind, name, x0, y0, z0, x1, y1, z1, w, h, elevation=None, service=""):
    """Axis-aligned route segment as box/pipe from (x0,y0,z0) to (x1,y1,z1) mm."""
    if abs(x1-x0) >= abs(y1-y0) and abs(x1-x0) > 0:
        cx, cy = (x0+x1)/2.0, y0
        length = abs(x1-x0) + w  # end-to-end overlap handling omitted baseline
        rot = 0.0
    elif abs(y1-y0) > 0:
        cx, cy = x0, (y0+y1)/2.0
        length = abs(y1-y0) + w
        rot = 90.0
    else:
        cx, cy = x0, y0
        length = abs(z1-z0)
        rot = 0.0
    if kind == "pipe":
        el = add_pipe(name, service, cx, cy, z0, w, length, rot,
                      props={"Service": service, "System": "ChilledWater", "Elevation": float(z0),
                             "Size": float(w), "Kind": "Pipe"})
    else:
        cls = "IfcCableCarrierSegment" if kind == "tray" else "IfcCableSegment"
        pre = "CABLETRAYSEGMENT" if kind == "tray" else "BUSBARSEGMENT"
        ot = "CableTray" if kind == "tray" else "Busway"
        el = add_box(cls, name, ot, cx, cy, z0, length, w, h, rot=rot, predefined=pre,
                     props={"Service": service, "System": "Telecom" if kind == "tray" else "Power",
                            "Elevation": float(z0), "Size": float(w), "Kind": kind})
    add_pset(el, "Pset_DCM_Route", {"Service": service or kind, "Kind": kind,
                                    "StartX": float(x0), "StartY": float(y0), "StartZ": float(z0),
                                    "EndX": float(x1), "EndY": float(y1), "EndZ": float(z1),
                                    "Elevation": float(elevation if elevation is not None else z0)})
    return el

# Structured services: each row gets a branch at different height; common west riser/trunk.
for kind, z, w, h, svc in [("tray", 4200.0, 400.0, 100.0, "TELECOM"),
                            ("busway", 3800.0, 300.0, 120.0, "POWER"),
                            ("pipe", 3400.0, 160.0, 160.0, "CHW")]:
    # trunk along west side connecting all row branches
    add_seg(kind, "%s_Trunk_W" % svc, 1200.0, 2000.0, z, 1200.0, 19500.0, z, w, h, z, svc)
    # entry stub to west wall
    add_seg(kind, "%s_Entry" % svc, 0.0, 2000.0, z, 1200.0, 2000.0, z, w, h, z, svc)
    for r, ry in enumerate(row_ys):
        add_seg(kind, "%s_Row_%d" % (svc, r+1), 1200.0, ry, z, 13200.0, ry, z, w, h, z, svc)

# Save + validate
ifcopenshell.api.run("spatial.assign_container", f, products=ALL, relating_structure=storey)
os.makedirs(os.path.dirname(os.path.abspath(OUT_PATH)), exist_ok=True)
f.write(OUT_PATH)
print("wrote", OUT_PATH, "elements", len(ALL))
try:
    import ifcopenshell.validate
    log = ifcopenshell.validate.validate(f, express_rules=True)
    print("validation errors", len(log))
except Exception as e:
    print("validate skipped", e)
