#!/usr/bin/env python3
"""
Hall seed005_d100 - coordinated MEP (overhead / plenum) model builder.

Data hall 27.0 x 24.0 m with a 94-rack fit-out set out from the 600 mm
floor-tile grid (A-101 note 3 tile addresses), a 7200 mm structural column
grid offset 150 mm from that tile grid, 16 CRAHs, 4 PDUs, a contained cold
aisle between rows B and C and 104 sprinkler heads (94 ceiling + 10
in-aisle).

Grid reconciliation (structural grid vs tile grid)
-------------------------------------------------
Structural grid lines fall at 7200*k - 150 = 7050 / 14250 / 21450 mm, i.e.
150 mm off the 600 mm tile lines (7200 / 14400 / 21600).  A cabinet
therefore cannot be both on-tile and clear of a column, so the two grids
are kept separate exactly as the drawings issue them:
  * columns stay on the structural grid (8 columns, 600 x 600, full clear
    height z 0..3050; the 9th grid point 21450,21450 falls in the NE notch);
    every column lands in an aisle or outside the rack rows - none stands
    inside a row A..D rack band, so no rack is displaced by a column;
  * racks follow the A-601 tile addresses (SW-corner tile convention, A-101
    note 2).  A-601 sets out only the two ENDS of every row - plus every PDU
    and the perimeter CRAH gallery - by address, so the row ends sit on tile
    lines (row A X 1800..21600, B 1800..21000, C 1800..20600, D 1800..22200)
    while the cabinets are packed contiguously between the column bays and
    the in-row CRAH bays exactly as scheduled (600 mm module, the 800 mm
    N1/N2 units - 5 of the 94 - spanning a tile line);
  * because those 5 cabinets are 800 mm wide, the bays downstream of an
    800 mm unit sit 200 mm off the 600 mm tile module: 17 of the 94 racks
    do not start on a tile line in the model (A10-A13 at X 8000/8600/9200/
    9800, B11 at 9800, C13-C20 at 14600..20000, D10-D13 at 8000..10000).
    That is what A-101 draws - the row-A bay edges measured off the sheet
    run at a constant ~600 mm pitch with the single 800 mm bay at the ninth
    position and no re-setting-out after it;
  * the containment roof (Y 6370..7900 over the cold aisle) is notched
    around the two columns that stand inside the aisle (X 7050 and 14250,
    Y 7050): panels run 1800..6690, 7410..13890, 14610..20600.

Everything below is baked in as literals transcribed from the seven drawing
sheets (A-101, A-301, A-601, A-602, M-101, E-101, F-101).  The script never
reads the PNGs.  It writes one IFC4 file in millimetres to sys.argv[1]
(default output/model.ifc) and is deterministic (fixed GUID namespace).

Units / conventions
-------------------
* IfcProject length unit = millimetre.  All raw IfcCartesianPoint coordinates
  and all profile dimensions are millimetres.
* Object placements are written through ifcopenshell.api
  geometry.edit_object_placement(..., is_si=True): the translation column of
  the 4x4 matrix is in METRES (SI), rotation is a unit-less direction cosine.
* Finished floor (+/-0) = top of the 35 mm access-floor panel.
  Structural slab top = -600, plenum void = 565 mm, panel underside = -35,
  ceiling slab soffit = +3050, sprinkler deflector plane = +3024.6.

Routing summary (see reconciliation.json for the note-by-note log)
------------------------------------------------------------------
A-602 (Detail 1, "PATHWAY ZONES - VERTICAL BUDGET") shows that in this hall
the sprinkler stand-off band falls inside the 2600 mm minimum clear height,
so there is NO overhead pathway zone above the raised floor: the only
permitted pathway zone is the under-floor plenum, z in [-600, -55].
All three services are therefore routed in the plenum:

    telecom cable tray  CT-1  683 x 127  z -187.0 .. -60.0
    power busway        BW-1  128 x 147  z -207.0 .. -60.0
    chilled water       CHW-1 DN100 + 25.4 mm insulation (OD 165.1)
                                         z -512.55 .. -347.45

Tray and busway keep >= 300 mm clear of each other on at least one axis
everywhere (measured minimum in Pset_DCM_Clearance: 326.0 mm in X at the
lane ends; 336 mm in Y at the entry shaft); the CHW is a full tier below
both.  Busway supports ("BuswaySupport") are placed at <= 1400 mm centres
(E-101: 1500 mm maximum).

Service entries (M-101 / E-101 west-wall shaft, axis Y = 12476):
    CHW    lane Y 12476   -> entry point lies on the CHW solid (0.0 mm)
    tray   lane Y 12134.5 -> the 683 mm tray's north face is ON the axis
                             (entry point lies on the tray solid, 0.0 mm)
    busway lane Y 12876   -> south face 12782, i.e. 336 mm from the axis.
The busway cannot sit closer: the tray (683 mm wide) has a face on the
axis and the 300 mm tray-busway separation rule is a hard limit, so the
busway face can be no nearer than 300 mm to the axis.  The lane is held at
336 mm to keep a 36 mm margin on that rule.

Contract / self-audit of this file
----------------------------------
* Imports: os, sys, uuid, math (stdlib), numpy, ifcopenshell (+ .api, .guid,
  .validate).  Nothing else - no PIL, no OCR, no network module.
* File I/O: the only file operation is F.write(OUT_PATH) at the end.  No PNG
  or other input file is opened or read; every drawing value is a literal.
* Output: IFC4, millimetre project units, to sys.argv[1] (default
  output/model.ifc); output directory is created if missing.
* Self-check before writing: build_model() validates the IFC with
  ifcopenshell.validate.validate(F, logger, express_rules=True) and prints
  the statement / error count (expected 0, 0), plus a box-level clash and
  clearance self-check (expected 0 hard clashes > 2 mm).
* Determinism: GUIDs come from a fixed ifcopenshell.guid namespace, the
  IfcUnitAssignment is sorted before writing, no dict/set iteration order or
  clock value reaches the model body (only the FILE_NAME timestamp differs
  between runs).  Headless, single process, ~3.5 s.
* Model inventory: 298 placed products - 94 racks (IfcFurniture/USERDEFINED/
  "Rack"), 16 CRAHs, 4 PDUs, 8 columns, 104 sprinkler heads, 14 service
  segments, 48 busway supports, 4 containment roof panels, 4 end doors,
  2 slabs.  Property sets: Pset_DCM_Common (298), _Routing (14),
  _Clearance (112 = 104 heads + 4 PDUs + 4 tray segments), _Rack (94),
  _CRAH (16), _PDU (4), _Sprinkler (104), _ServiceClearance (3),
  _Support (48).
"""

import os
import sys
import uuid
import math

import numpy as np

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import ifcopenshell.validate

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join("output", "model.ifc")

# ---------------------------------------------------------------------------
# 0. deterministic GUIDs
# ---------------------------------------------------------------------------
_GUID_NS = uuid.UUID("6a1f0c2e-5d3b-4c7a-9e10-2b8d4f6a7c01")
_guid_counter = {}


def gid(key):
    """Deterministic compressed GUID from a stable key."""
    n = _guid_counter.get(key, 0)
    _guid_counter[key] = n + 1
    u = uuid.uuid5(_GUID_NS, "%s#%d" % (key, n))
    return ifcopenshell.guid.compress(u.hex)


# ---------------------------------------------------------------------------
# 1. DRAWING DATA (all millimetres, all literals from the seven sheets)
# ---------------------------------------------------------------------------

# --- A-101 / M-101 room outline: 27.0 x 24.0 m with the NE corner notch ----
# A-101 dimensions the notch 8400 x 8400 (the "8400" dimension string along
# the notch and on the north-south chain to the column centrelines), i.e.
# the plan is cut back to X <= 27000 - 8400 = 18600 north of
# Y = 24000 - 8400 = 15600.  Area = 27.0 x 24.0 - 8.4 x 8.4 = 577.44 m2.
ROOM_POLY = [
    (0.0, 0.0), (27000.0, 0.0), (27000.0, 15600.0),
    (18600.0, 15600.0), (18600.0, 24000.0), (0.0, 24000.0),
]

# --- A-301 elevations -------------------------------------------------------
FF = 0.0                 # top of access-floor panel
PANEL_THK = 35.0         # A-301 Detail 2: 35 mm access-floor panel
PANEL_UNDERSIDE = -35.0
PLENUM_VOID = 565.0      # A-301 Detail 2: 565 plenum (panel underside -> slab)
SLAB_TOP = -600.0        # = PANEL_UNDERSIDE - PLENUM_VOID
SLAB_THK = 150.0
SOFFIT = 3050.0          # A-301: ceiling slab soffit +3050
CEILING_SLAB_THK = 200.0
DEFLECTOR_Z = 3024.6     # A-301: sprinkler deflector plane 25.4 below soffit
STANDOFF = 460.0         # A-301: 460 keep clear below deflector
MIN_CLEAR_HEIGHT = 2600.0  # A-301: minimum clear height (ANSI/TIA-942)
UNDERFLOOR_CLEAR = 20.0  # A-301 note 3: 20 mm clear under floor panel
RACK_H = 2000.0          # A-301 / A-601: cabinet 2000 high
CRAH_H = 2000.0
PDU_H = 1959.0           # A-601: PDU 762 x 813 x 1959
PDU_DEDICATED_H = 1800.0  # E-101 / M-101: 1800 dedicated space above PDU
CAC_ROOF_THK = 55.5      # A-301 Detail 1: containment roof 55.5 thick
CAC_ROOF_W = 1530.0      # A-301 Detail 1
IN_AISLE_HEAD_Z = 1890.0  # A-301 Detail 1 / F-101 note 8

# --- structural grid: 7200 grid, 150 mm from the 600 tile grid -------------
#     grid lines at 7200*k - 150  ->  7050, 14250, 21450
COL_SIZE = 600.0         # as drawn on A-101/M-101 (600 x 600 square)
COL_CENTRES = [
    (7050.0, 7050.0), (14250.0, 7050.0), (21450.0, 7050.0),
    (7050.0, 14250.0), (14250.0, 14250.0), (21450.0, 14250.0),
    (7050.0, 21450.0), (14250.0, 21450.0),
    # (21450, 21450) falls in the NE notch - no column there (A-101)
]
COL_Z0, COL_Z1 = 0.0, SOFFIT

# --- A-601 cabinet / CRAH / PDU schedule -----------------------------------
#     type: (width, depth)
RACK_TYPES = {
    "C1": (600.0, 1200.0),
    "C2": (600.0, 1070.0),
    "N1": (800.0, 1200.0),
    "N2": (800.0, 1070.0),
}
CRAH_W = 600.0

# rows: y0 = south face of the row band, depth from the rack type, facing
# A front SOUTH, B front NORTH, C front SOUTH, D front NORTH (A-101 note 4 +
# the heavy front line on each row; the contained cold aisle is B-C).
ROWS = [
    {"id": "A", "y0": 2400.0, "depth": 1200.0, "facing": "S", "bays": [
        ("C1", 1800), ("C1", 2400), ("C1", 3000), ("C1", 3600),
        ("CU", 4200),
        ("C1", 4800), ("C1", 5400), ("C1", 6000), ("C1", 6600),
        ("N1", 7200),
        ("C1", 8000), ("C1", 8600), ("C1", 9200), ("C1", 9800),
        ("CU", 10400),
        ("C1", 12600), ("C1", 13200), ("C1", 13800), ("C1", 14400),
        ("C1", 15000), ("C1", 15600), ("C1", 16200),
        ("CU", 17400),
        ("C1", 18000), ("C1", 18600), ("C1", 19200), ("C1", 19800),
        ("C1", 20400), ("C1", 21000),
    ]},
    {"id": "B", "y0": 5400.0, "depth": 1070.0, "facing": "N", "bays": [
        ("C2", 1800), ("C2", 2400), ("C2", 3000), ("C2", 3600),
        ("CU", 4200),
        ("C2", 4800), ("C2", 5400), ("C2", 6000),
        ("C2", 7800), ("C2", 8400),
        ("N2", 9000), ("N2", 9800),
        ("CU", 10600),
        ("C2", 12600), ("C2", 13200),
        ("C2", 15000), ("C2", 15600), ("C2", 16200),
        ("CU", 16800),
        ("C2", 18000), ("C2", 18600), ("C2", 19200), ("C2", 19800),
        ("C2", 20400),
    ]},
    {"id": "C", "y0": 7800.0, "depth": 1200.0, "facing": "S", "bays": [
        ("C1", 1800), ("C1", 2400), ("C1", 3000), ("C1", 3600),
        ("CU", 4200),
        ("C1", 4800), ("C1", 5400), ("C1", 6000),
        ("C1", 7800), ("C1", 8400),
        ("CU", 9000),
        ("C1", 9600), ("C1", 10200),
        ("N1", 12600),
        ("C1", 14600), ("C1", 15200), ("C1", 15800), ("C1", 16400),
        ("CU", 17600),
        ("C1", 18200), ("C1", 18800), ("C1", 19400), ("C1", 20000),
    ]},
    {"id": "D", "y0": 10800.0, "depth": 1070.0, "facing": "N", "bays": [
        ("C2", 1800), ("C2", 2400), ("C2", 3000), ("C2", 3600),
        ("C2", 4200),
        ("CU", 4800),
        ("C2", 5400), ("C2", 6000), ("C2", 6600), ("C2", 7200),
        ("N2", 8000),
        ("C2", 8800), ("C2", 9400), ("C2", 10000),
        ("CU", 10600),
        ("C2", 12600), ("C2", 13200), ("C2", 13800), ("C2", 14400),
        ("C2", 15000), ("C2", 15600), ("C2", 16200), ("C2", 16800),
        ("CU", 18000),
        ("C2", 18600), ("C2", 19200), ("C2", 19800), ("C2", 20400),
        ("C2", 21000), ("C2", 21600),
    ]},
]

# perimeter CRAH gallery (A-601 / A-101): 1200 x 900, H 2000, south wall
PERIM_CRAHS = [
    ("CRAH-01", 600.0, 1800.0),
    ("CRAH-02", 9000.0, 10200.0),
    ("CRAH-03", 16800.0, 18000.0),
    ("CRAH-04", 25200.0, 26400.0),
]
PERIM_CRAH_Y0, PERIM_CRAH_Y1 = 0.0, 900.0

# PDUs (A-601 schedule + E-101 plan, tile addresses AN05 / AM10 / AL14 / AO19)
PDUS = [
    {"tag": "PDU-01", "x0": 23438.0, "x1": 24200.0, "y0": 2400.0, "y1": 3213.0,
     "facing": "S", "row": "A", "kva": 225},
    {"tag": "PDU-02", "x0": 22828.0, "x1": 23590.0, "y0": 5657.0, "y1": 6470.0,
     "facing": "N", "row": "B", "kva": 225},
    {"tag": "PDU-03", "x0": 22409.0, "x1": 23171.0, "y0": 7800.0, "y1": 8613.0,
     "facing": "S", "row": "C", "kva": 225},
    {"tag": "PDU-04", "x0": 24009.0, "x1": 24771.0, "y0": 11057.0, "y1": 11870.0,
     "facing": "N", "row": "D", "kva": 225},
]

# contained cold aisle B-C (A-301 Detail 1, A-602): roof 1530 wide, 55.5 thick
CAC_X0, CAC_X1 = 1800.0, 20600.0
CAC_Y0, CAC_Y1 = 6370.0, 7900.0
CAC_Z0, CAC_Z1 = 2000.0, 2000.0 + CAC_ROOF_THK
CAC_DOOR_THK = 60.0
CAC_DOOR_Z1 = 2000.0            # doors stop under the roof (no lap with roof)

# --- F-101 sprinkler heads --------------------------------------------------
# 94 ceiling heads on the F-101 layout (mm, relative to the internal corner)
HEADS_CEILING = [
    # y = 1238  (11)
    (1247, 1238), (3742, 1238), (6238, 1238), (8733, 1238), (11247, 1238),
    (13742, 1238), (16238, 1238), (18733, 1238), (21247, 1238), (23742, 1238),
    (26238, 1238),
    # y = 3733  (11)
    (1247, 3733), (3742, 3733), (6238, 3733), (8733, 3733), (11247, 3733),
    (13742, 3733), (16238, 3733), (18733, 3733), (21247, 3733), (23742, 3733),
    (26238, 3733),
    # y = 6248  (11)
    (1247, 6248), (3742, 6248), (6238, 6248), (8733, 6248), (11247, 6248),
    (13742, 6248), (16238, 6248), (18733, 6248), (21247, 6248), (23742, 6248),
    (26238, 6248),
    # y = 8743  (11)
    (1247, 8743), (3742, 8743), (6238, 8743), (8733, 8743), (11247, 8743),
    (13742, 8743), (16238, 8743), (18733, 8743), (21247, 8743), (23742, 8743),
    (26238, 8743),
    # y = 11238 (11)
    (1247, 11238), (3742, 11238), (6238, 11238), (8733, 11238), (11247, 11238),
    (13742, 11238), (16238, 11238), (18733, 11238), (21247, 11238),
    (23742, 11238), (26238, 11238),
    # y = 13733 (8)
    (1247, 13733), (3742, 13733), (6238, 13733), (8733, 13733), (11247, 13733),
    (13742, 13733), (16238, 13733), (18733, 13733),
    # y = 14343 (3)  - off-grid heads relocated clear of structure (F-101 note)
    (18733, 14343), (23742, 14343), (26238, 14343),
    # y = 16228 (7)
    (1247, 16228), (3742, 16228), (6238, 16228), (8733, 16228), (11247, 16228),
    (13742, 16228), (16238, 16228),
    # y = 18723 (7)
    (1247, 18723), (3742, 18723), (6238, 18723), (8733, 18723), (11247, 18723),
    (13742, 18723), (16238, 18723),
    # y = 21218 (7)
    (1247, 21218), (3742, 21218), (6238, 21218), (8733, 21218), (11247, 21218),
    (13742, 21218), (16238, 21218),
    # y = 23713 (7)
    (1247, 23713), (3742, 23713), (6238, 23713), (8733, 23713), (11247, 23713),
    (13742, 23713), (16238, 23713),
]
# 10 in-aisle heads under the contained cold-aisle roof, deflector +1890
HEADS_AISLE_X = [2295, 4276, 6219, 7819, 10885, 13266, 15019, 16847, 18676, 20485]
HEADS_AISLE_Y = 7124.0
HEAD_DIA = 80.0
HEAD_BODY_H = 60.0

# ---------------------------------------------------------------------------
# 2. SERVICE SIZES / ELEVATIONS (A-602 pathway section schedule, M-101, E-101)
# ---------------------------------------------------------------------------
TRAY_W, TRAY_H = 683.0, 127.0      # CT-1 telecom cable tray (ladder)
BUS_W, BUS_H = 128.0, 147.0        # BW-1 power busway
CHW_OD_PIPE = 114.3                # DN100 steel pipe OD
CHW_INSUL = 25.4                   # 25 mm min insulation (25.4 mm = 1 in)
CHW_OD = CHW_OD_PIPE + 2 * CHW_INSUL   # 165.1 mm insulated outside diameter
CHW_DEDICATED_H = PDU_DEDICATED_H

# under-floor pathway zone: slab top -600 .. (panel underside - 20) = -55
ZONE_Z0 = SLAB_TOP
ZONE_Z1 = PANEL_UNDERSIDE - UNDERFLOOR_CLEAR          # -55.0

SVC_TOP = -60.0                    # 25 mm clear under the 35 mm panel
TRAY_Z0 = SVC_TOP - TRAY_H         # -187.0
BUS_Z0 = SVC_TOP - BUS_H           # -207.0
CHW_ZC = -430.0
CHW_Z0 = CHW_ZC - CHW_OD / 2.0     # -512.55
CHW_Z1 = CHW_ZC + CHW_OD / 2.0     # -347.45

SEP_REQUIRED = 300.0               # tray / busway separation (ANSI/TIA-942)
BUS_SUPPORT_SPACING = 1400.0       # <= 1500 mm max (E-101 / A-602)
BUS_SUPPORT_HALF_W = 100.0         # support bracket, 200 x 100, under busway
BUS_SUPPORT_GAP = 8.0              # gap to busway underside
SUPPORT_Z0 = SLAB_TOP + 5.0        # 5 mm clear of slab top
SUPPORT_Z1 = BUS_Z0 - BUS_SUPPORT_GAP

# ---- route geometry --------------------------------------------------------
# West wall entries: M-101 "CHW SUPPLY + RETURN ENTRY, 2 x DN100" and
# E-101 "BUSWAY FEED + TELECOM RISER ENTRY" are both marked at the same shaft
# on the west wall, measured at (X = 0, Y = 12476).
ENTRY_Y = 12476.0
ENTRY_TRAY_Y = 12134.5     # tray lane: north face of the 683 mm tray ON the
                           # shaft axis (entry point lies on the tray solid)
ENTRY_BUS_Y = 12876.0      # busway lane, 400 mm north of the shaft axis (its
                           # south face is 336 mm from the axis, which is also
                           # the minimum tray/busway separation at the shaft)
ENTRY_CHW_Y = 12476.0      # chilled water on the shaft axis

# Vertical clearance of the pack: tray / busway / CHW in three tiers.
# Under-floor tiers are set by the plenum budget (z -600 .. -55).

# --- telecom cable tray CT-1 (west spine) ----------------------------------
# Spine 4.40 m off the west wall; the two E-W lanes run east from the spine and
# stop 326 mm short of the busway spine (>= 300 mm tray/busway separation).
TRAY_SPINE_X = 4400.0
TRAY_LANES = [(4500.0, 19345.0),    # serves rows A and B
              (10000.0, 19770.0)]   # serves rows C and D

# --- power busway BW-1 (east spine) ----------------------------------------
# The busway spine must cross the tray lanes, so it sits east of their ends.
BUS_SPINE_X = 20160.0
BUS_TOOTH_Y = [(3400.0, 5470.0),    # (lane y, west end x) - serves row A
               (7000.0, 5185.0)]    # serves rows B and C
BUS_ROWX_END = 20096.0              # = BUS_SPINE_X - BUS_W/2

# --- chilled water CHW-1 (west spine) --------------------------------------
# Tier below tray and busway, so it may cross both in plan (no 300 mm rule).
CHW_SPINE_X = 4600.0
CHW_LANES = [(1800.0, 24522.0),     # row A + perimeter CRAH gallery
             (6700.0, 18818.0),     # rows B and C
             (12476.0, 19799.0)]    # row D (continues the entry lane east)
CHW_LANE_A_WEST_X = 400.0           # west extension to CRAH-01 / CRAH-02


def build_service_segments():
    """Return {service: [(role, (x0,x1,y0,y1,z0,z1)), ...]}.

    Every box touches its neighbours face to face (no laps at joints/tees)."""
    out = {}
    # ---- telecom cable tray: entry stub, N-S spine, two E-W lanes --------
    ht = TRAY_W / 2.0
    t = []
    t.append(("ENTRY", (0.0, TRAY_SPINE_X - ht, ENTRY_TRAY_Y - ht,
                        ENTRY_TRAY_Y + ht, TRAY_Z0, SVC_TOP)))
    y_min = min(l[0] for l in TRAY_LANES) - ht
    t.append(("SPINE", (TRAY_SPINE_X - ht, TRAY_SPINE_X + ht, y_min,
                        ENTRY_TRAY_Y + ht, TRAY_Z0, SVC_TOP)))
    for i, (ly, x_end) in enumerate(TRAY_LANES):
        t.append(("LANE-%s" % "AB" if i == 0 else "LANE-CD",
                  (TRAY_SPINE_X + ht, x_end, ly - ht, ly + ht, TRAY_Z0, SVC_TOP)))
    out["TRAY"] = t

    # ---- power busway: entry/row-D lane, E spine, one A-B-C tooth ---------
    hb = BUS_W / 2.0
    b = []
    b.append(("ENTRY-LANE-D", (0.0, BUS_ROWX_END, ENTRY_BUS_Y - hb,
                               ENTRY_BUS_Y + hb, BUS_Z0, SVC_TOP)))
    b.append(("SPINE", (BUS_SPINE_X - hb, BUS_SPINE_X + hb,
                        min(t[0] for t in BUS_TOOTH_Y) - hb, ENTRY_BUS_Y + hb,
                        BUS_Z0, SVC_TOP)))
    for ly, x0 in BUS_TOOTH_Y:
        b.append(("LANE", (x0, BUS_ROWX_END, ly - hb, ly + hb,
                           BUS_Z0, SVC_TOP)))
    out["BUSWAY"] = b

    # ---- chilled water: entry stub, N-S spine, three E-W lanes ------------
    hc = CHW_OD / 2.0
    c = []
    c.append(("ENTRY", (0.0, CHW_SPINE_X - hc, ENTRY_CHW_Y - hc,
                        ENTRY_CHW_Y + hc, CHW_Z0, CHW_Z1)))
    c.append(("SPINE", (CHW_SPINE_X - hc, CHW_SPINE_X + hc,
                        CHW_LANES[0][0] - hc, ENTRY_CHW_Y + hc, CHW_Z0, CHW_Z1)))
    c.append(("LANE-A-W", (CHW_LANE_A_WEST_X, CHW_SPINE_X - hc,
                           CHW_LANES[0][0] - hc, CHW_LANES[0][0] + hc,
                           CHW_Z0, CHW_Z1)))
    for (ly, x_end) in CHW_LANES:
        c.append(("LANE", (CHW_SPINE_X + hc, x_end, ly - hc, ly + hc,
                           CHW_Z0, CHW_Z1)))
    out["CHW"] = c
    return out


# ---------------------------------------------------------------------------
# 3. IFC helpers
# ---------------------------------------------------------------------------
F = None          # ifcopenshell file
BODY = None       # Body geometric representation context
STOREY = None     # IfcBuildingStorey
ELEMS = []        # registry for diagnostics


def axis2d(cx=0.0, cy=0.0):
    return F.create_entity(
        "IfcAxis2Placement2D",
        Location=F.create_entity("IfcCartesianPoint", Coordinates=(float(cx), float(cy))),
    )


def axis3d(x=0.0, y=0.0, z=0.0):
    return F.create_entity(
        "IfcAxis2Placement3D",
        Location=F.create_entity("IfcCartesianPoint",
                                 Coordinates=(float(x), float(y), float(z))),
    )


def extrude(profile, depth):
    return F.create_entity(
        "IfcExtrudedAreaSolid",
        SweptArea=profile,
        Position=axis3d(0.0, 0.0, 0.0),
        ExtrudedDirection=F.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0)),
        Depth=float(depth),
    )


def attach_rep(obj, solid):
    rep = F.create_entity(
        "IfcShapeRepresentation",
        ContextOfItems=BODY,
        RepresentationIdentifier="Body",
        RepresentationType="SweptSolid",
        Items=[solid],
    )
    obj.Representation = F.create_entity(
        "IfcProductDefinitionShape", Representations=[rep])


def place(obj, x_mm, y_mm, z_mm, rot_deg=0.0):
    """Placement matrix with translation in METRES (is_si=True) and a
    rotation about the Z axis through (x_mm, y_mm) - the footprint centre."""
    a = math.radians(rot_deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 1] = c, -s
    m[1, 0], m[1, 1] = s, c
    m[0, 3] = x_mm / 1000.0
    m[1, 3] = y_mm / 1000.0
    m[2, 3] = z_mm / 1000.0
    ifcopenshell.api.run("geometry.edit_object_placement", F, product=obj,
                         matrix=m, is_si=True)


def new_product(ifc_class, name, key, objtype=None, predefined=None, tag=None):
    kwargs = {"GlobalId": gid(key), "Name": name}
    if objtype is not None:
        kwargs["ObjectType"] = objtype
    if tag is not None:
        kwargs["Tag"] = tag
    obj = F.create_entity(ifc_class, **kwargs)
    if predefined is not None:
        try:
            obj.PredefinedType = predefined
        except Exception:
            pass
    F.create_entity("IfcRelContainedInSpatialStructure",
                    GlobalId=gid("contain-" + key),
                    RelatedElements=[obj], RelatingStructure=STOREY)
    return obj


def add_box(obj, x0, x1, y0, y1, z0, z1):
    """Axis-aligned box built from a 2-D rectangle profile (local mm) and a
    pure translation placement (metres)."""
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    prof = F.create_entity("IfcRectangleProfileDef", ProfileType="AREA",
                           Position=axis2d(dx / 2.0, dy / 2.0),
                           XDim=float(dx), YDim=float(dy))
    attach_rep(obj, extrude(prof, dz))
    place(obj, x0, y0, z0)
    return (x0, x1, y0, y1, z0, z1)


def add_centred_box(obj, cx, cy, w, d, z0, h, rot_deg=0.0):
    """Box centred on (cx, cy) - used for rack facing rotation about the
    footprint centre."""
    prof = F.create_entity("IfcRectangleProfileDef", ProfileType="AREA",
                           Position=axis2d(0.0, 0.0),
                           XDim=float(w), YDim=float(d))
    attach_rep(obj, extrude(prof, h))
    place(obj, cx, cy, z0, rot_deg)
    return (cx - w / 2.0, cx + w / 2.0, cy - d / 2.0, cy + d / 2.0, z0, z0 + h)


def add_cylinder(obj, cx, cy, z0, dia, h):
    prof = F.create_entity("IfcCircleProfileDef", ProfileType="AREA",
                           Position=axis2d(0.0, 0.0), Radius=float(dia / 2.0))
    attach_rep(obj, extrude(prof, h))
    place(obj, cx, cy, z0)
    return (cx - dia / 2.0, cx + dia / 2.0, cy - dia / 2.0, cy + dia / 2.0,
            z0, z0 + h)


def add_polygon_slab(obj, poly, z0, thk):
    pts = [F.create_entity("IfcCartesianPoint", Coordinates=(float(x), float(y)))
           for (x, y) in poly]
    pts.append(pts[0])
    curve = F.create_entity("IfcPolyline", Points=pts)
    prof = F.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA",
                           OuterCurve=curve)
    attach_rep(obj, extrude(prof, thk))
    place(obj, 0.0, 0.0, z0)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs), max(xs), min(ys), max(ys), z0, z0 + thk)


def add_pset(obj, pset_name, props, key=None):
    """Attach an IfcPropertySet of IfcPropertySingleValue to obj."""
    hp = []
    for k in sorted(props.keys()):
        v = props[k]
        if v is None:
            continue
        if isinstance(v, bool):
            nv = F.create_entity("IfcBoolean", bool(v))
        elif isinstance(v, (int, np.integer)):
            nv = F.create_entity("IfcInteger", int(v))
        elif isinstance(v, (float, np.floating)):
            nv = F.create_entity("IfcReal", float(v))
        else:
            nv = F.create_entity("IfcLabel", str(v))
        hp.append(F.create_entity("IfcPropertySingleValue", Name=str(k),
                                  NominalValue=nv))
    ps = F.create_entity("IfcPropertySet", GlobalId=gid("pset-" + (key or obj.Name)
                                                        + "-" + pset_name),
                         Name=pset_name, HasProperties=hp)
    F.create_entity("IfcRelDefinesByProperties",
                    GlobalId=gid("rel-" + (key or obj.Name) + "-" + pset_name),
                    RelatedObjects=[obj], RelatingPropertyDefinition=ps)


def tile_address(x, y):
    """A-101 note 3: tile grid 600 from the SW internal corner, columns
    lettered A.. eastward, rows numbered 1.. northward; an element's tile
    address is the tile its SW corner stands in."""
    ix = int(x // 600.0)
    iy = int(y // 600.0)
    n = ix + 1
    letters = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        letters = chr(ord("A") + r) + letters
    return "%s%02d" % (letters, iy + 1)


# ---------------------------------------------------------------------------
# 4. MODEL BUILD
# ---------------------------------------------------------------------------
def build_spatial():
    global F, BODY, STOREY
    F = ifcopenshell.file(schema="IFC4")

    project = F.create_entity("IfcProject", GlobalId=gid("project"),
                              Name="Hall seed005_d100 - Coordinated MEP",
                              Description="27.0 x 24.0 m data hall, 94 racks, "
                                          "under-floor plenum MEP routing")
    ifcopenshell.api.run("unit.assign_unit", F,
                         length={"is_metric": True, "raw": "MILLIMETERS"})
    # deterministic unit order (ifcopenshell assigns them from a set)
    _ua = F.by_type("IfcUnitAssignment")[0]
    _ord = {"LENGTHUNIT": 0, "AREAUNIT": 1, "VOLUMEUNIT": 2, "PLANEANGLEUNIT": 3}
    _ua.Units = sorted(_ua.Units,
                       key=lambda u: _ord.get(getattr(u, "UnitType", "") or "", 9))
    model_ctx = ifcopenshell.api.run("context.add_context", F, context_type="Model")
    model_ctx.ContextIdentifier = "Model"
    BODY = ifcopenshell.api.run("context.add_context", F, context_type="Model",
                                context_identifier="Body",
                                target_view="MODEL_VIEW", parent=model_ctx)

    site = F.create_entity("IfcSite", GlobalId=gid("site"),
                           Name="Site - Hall seed005_d100")
    building = F.create_entity("IfcBuilding", GlobalId=gid("building"),
                               Name="Data Hall Building")
    STOREY = F.create_entity("IfcBuildingStorey", GlobalId=gid("storey"),
                             Name="Data Hall Level 0 (FF +/-0)",
                             Description="Finished floor = top of 35 mm access-floor "
                                         "panel; slab top -600; soffit +3050",
                             Elevation=0.0)
    F.create_entity("IfcRelAggregates", GlobalId=gid("agg-proj"),
                    RelatingObject=project, RelatedObjects=[site])
    F.create_entity("IfcRelAggregates", GlobalId=gid("agg-site"),
                    RelatingObject=site, RelatedObjects=[building])
    F.create_entity("IfcRelAggregates", GlobalId=gid("agg-bldg"),
                    RelatingObject=building, RelatedObjects=[STOREY])
    for o in (site, building, STOREY):
        place(o, 0.0, 0.0, 0.0)
    return project


def build_structure():
    # structural floor slab (top at -600) and ceiling slab (soffit at +3050)
    slab = new_product("IfcSlab", "Structural Floor Slab", "slab",
                       objtype="StructuralFloorSlab", predefined="FLOOR")
    bb = add_polygon_slab(slab, ROOM_POLY, SLAB_TOP - SLAB_THK, SLAB_THK)
    add_pset(slab, "Pset_DCM_Common", {
        "Category": "STRUCTURE", "TopElevation_mm": SLAB_TOP,
        "Thickness_mm": SLAB_THK, "Source": "A-301 Detail 2 (565 plenum below "
        "panel underside = slab top -600)"})
    ELEMS.append(dict(cat="SLAB", obj=slab, bbox=bb))

    ceil = new_product("IfcSlab", "Ceiling Slab", "ceilingslab",
                       objtype="CeilingSlab", predefined="ROOF")
    bb = add_polygon_slab(ceil, ROOM_POLY, SOFFIT, CEILING_SLAB_THK)
    add_pset(ceil, "Pset_DCM_Common", {
        "Category": "STRUCTURE", "SoffitElevation_mm": SOFFIT,
        "Thickness_mm": CEILING_SLAB_THK,
        "Source": "A-301 ceiling slab soffit +3050"})
    ELEMS.append(dict(cat="CEILING", obj=ceil, bbox=bb))

    # access floor (35 mm panel, top = FF +/-0)
    floor = new_product("IfcCovering", "Access Floor - Raised 35 mm Panel",
                        "accessfloor", objtype="AccessFloor", predefined="FLOORING")
    bb = add_polygon_slab(floor, ROOM_POLY, PANEL_UNDERSIDE, PANEL_THK)
    add_pset(floor, "Pset_DCM_Common", {
        "Category": "ACCESS_FLOOR", "PanelThickness_mm": PANEL_THK,
        "TopElevation_mm": FF, "PlenumVoid_mm": PLENUM_VOID,
        "Source": "A-301 Detail 2 + note 6 (35 mm panel, 565 plenum)"})
    ELEMS.append(dict(cat="ACCESS_FLOOR", obj=floor, bbox=bb))

    # 8 structural columns, full clear height 0 .. 3050
    for i, (cx, cy) in enumerate(COL_CENTRES):
        col = new_product("IfcColumn", "Column %d at (%.0f, %.0f)" % (i + 1, cx, cy),
                          "col%d" % i, objtype="StructuralColumn",
                          predefined="COLUMN")
        bb = add_centred_box(col, cx, cy, COL_SIZE, COL_SIZE, COL_Z0, COL_Z1 - COL_Z0)
        add_pset(col, "Pset_DCM_Common", {
            "Category": "STRUCTURE", "Grid": "7200 mm grid, offset 150 mm from "
            "the 600 mm tile grid (line at %.0f)" % cx,
            "Size_mm": COL_SIZE, "TopElevation_mm": COL_Z1,
            "BottomElevation_mm": COL_Z0,
            "Source": "A-101 plan / A-301 note 4 (full clear height)"})
        ELEMS.append(dict(cat="COLUMN", obj=col, bbox=bb))


def facing_deg(facing):
    """Local -Y is the front face: 0 deg = front faces SOUTH (world -Y),
    180 deg = front faces NORTH, 90 deg = front faces EAST, 270 = WEST."""
    return {"S": 0.0, "N": 180.0, "E": 90.0, "W": 270.0}[facing]


def build_fitout():
    n_rack = 0
    n_crah = 0
    for row in ROWS:
        rid = row["id"]
        y0 = row["y0"]
        depth = row["depth"]
        cy = y0 + depth / 2.0
        rot = facing_deg(row["facing"])
        r_i = 0
        c_i = 0
        for (typ, x0) in row["bays"]:
            if typ == "CU":
                c_i += 1
                w, d = CRAH_W, depth
                name = "CRAH-%s%02d" % (rid, c_i)
                crah = new_product("IfcUnitaryEquipment", name,
                                   "crah-" + name, objtype="CRAH",
                                   predefined="USERDEFINED", tag=name)
                bb = add_centred_box(crah, x0 + w / 2.0, cy, w, d, 0.0, CRAH_H, rot)
                add_pset(crah, "Pset_DCM_CRAH", {
                    "Tag": name, "Row": rid,
                    "TileAddress": tile_address(x0, y0),
                    "Type": "IN-ROW-CRAH", "Facing": row["facing"],
                    "Width_mm": w, "Depth_mm": d, "Height_mm": CRAH_H,
                    "CoolingConsumer": "CHW-1 DN100",
                    "Source": "A-101 note 7 / A-601 / M-101"})
                add_pset(crah, "Pset_DCM_Common", {
                    "Category": "CRAH", "SourceSheet": "A-101, A-601, M-101"})
                ELEMS.append(dict(cat="CRAH", obj=crah, bbox=bb,
                                  tag=name, row=rid))
                n_crah += 1
            else:
                r_i += 1
                w, d = RACK_TYPES[typ]
                name = "RACK-%s%02d" % (rid, r_i)
                rack = new_product("IfcFurniture", name, "rack-" + name,
                                   objtype="Rack", predefined="USERDEFINED",
                                   tag=name)
                bb = add_centred_box(rack, x0 + w / 2.0, cy, w, d, 0.0, RACK_H, rot)
                add_pset(rack, "Pset_DCM_Rack", {
                    "Tag": name, "Row": rid, "RackType": typ,
                    "TileAddress": tile_address(x0, y0),
                    "Facing": row["facing"], "FacingRotation_deg": rot,
                    "Width_mm": w, "Depth_mm": d, "Height_mm": RACK_H,
                    "RU": 42,
                    "Source": "A-601 cabinet schedule / A-101 equipment plan"})
                add_pset(rack, "Pset_DCM_Common", {
                    "Category": "RACK", "SourceSheet": "A-101, A-601"})
                ELEMS.append(dict(cat="RACK", obj=rack, bbox=bb,
                                  tag=name, row=rid))
                n_rack += 1

    # perimeter CRAH gallery (south wall, 1200 x 900, H 2000)
    for (tag, x0, x1) in PERIM_CRAHS:
        w = x1 - x0
        d = PERIM_CRAH_Y1 - PERIM_CRAH_Y0
        crah = new_product("IfcUnitaryEquipment", tag, "crah-" + tag,
                           objtype="CRAH", predefined="USERDEFINED", tag=tag)
        bb = add_centred_box(crah, (x0 + x1) / 2.0, (PERIM_CRAH_Y0 + PERIM_CRAH_Y1) / 2.0,
                             w, d, 0.0, CRAH_H, facing_deg("N"))
        add_pset(crah, "Pset_DCM_CRAH", {
            "Tag": tag, "Row": "PERIMETER", "TileAddress": tile_address(x0, PERIM_CRAH_Y0),
            "Type": "PERIMETER-CRAH", "Facing": "N",
            "Width_mm": w, "Depth_mm": d, "Height_mm": CRAH_H,
            "CoolingConsumer": "CHW-1 DN100",
            "Source": "A-601 perimeter CRAH gallery / A-101"})
        add_pset(crah, "Pset_DCM_Common", {
            "Category": "CRAH", "SourceSheet": "A-101, A-601"})
        ELEMS.append(dict(cat="CRAH", obj=crah, bbox=bb, tag=tag, row="P"))
        n_crah += 1

    # 4 PDUs (762 x 813, H 1959); E-101: 1800 mm dedicated space above, no CHW
    for p in PDUS:
        pd = new_product("IfcElectricDistributionBoard", p["tag"], "pdu-" + p["tag"],
                         objtype="PDU", predefined="USERDEFINED", tag=p["tag"])
        bb = add_box(pd, p["x0"], p["x1"], p["y0"], p["y1"], 0.0, PDU_H)
        add_pset(pd, "Pset_DCM_PDU", {
            "Tag": p["tag"], "Row": p["row"],
            "TileAddress": tile_address(p["x0"], p["y0"]),
            "Facing": p["facing"], "Rating_kVA": p["kva"],
            "Width_mm": p["x1"] - p["x0"], "Depth_mm": p["y1"] - p["y0"],
            "Height_mm": PDU_H,
            "DedicatedSpaceHeight_mm": PDU_DEDICATED_H,
            "DedicatedSpaceZ0_mm": PDU_H,
            "DedicatedSpaceZ1_mm": PDU_H + PDU_DEDICATED_H,
            "PipingProhibited": True,
            "Source": "A-601 PDU schedule / E-101 / M-101 (NFPA 70 110.26(E))"})
        add_pset(pd, "Pset_DCM_Common", {
            "Category": "PDU", "SourceSheet": "A-601, E-101, M-101"})
        ELEMS.append(dict(cat="PDU", obj=pd, bbox=bb, tag=p["tag"]))
    return n_rack, n_crah


def build_containment():
    """Contained cold aisle B-C: roof panels + end doors.
    The roof is notched around the two structural columns that stand in the
    aisle (grid X 7050 and 14250) so that no solid overlaps a column."""
    col_clear = [(c[0] - COL_SIZE / 2.0 - 60.0, c[0] + COL_SIZE / 2.0 + 60.0)
                 for c in COL_CENTRES if abs(c[1] - 7050.0) < 1.0
                 and CAC_X0 < c[0] < CAC_X1]
    spans = [(CAC_X0, CAC_X1)]
    for (cx0, cx1) in col_clear:
        nxt = []
        for (a, b) in spans:
            if cx1 <= a or cx0 >= b:
                nxt.append((a, b))
            else:
                if cx0 > a:
                    nxt.append((a, cx0))
                if cx1 < b:
                    nxt.append((cx1, b))
        spans = nxt
    panels = []
    for i, (a, b) in enumerate(spans):
        p = new_product("IfcCovering",
                        "Containment Roof Panel %d (CAC B-C)" % (i + 1),
                        "cacpanel%d" % i, objtype="ContainmentRoof",
                        predefined="USERDEFINED")
        bb = add_box(p, a, b, CAC_Y0, CAC_Y1, CAC_Z0, CAC_Z1)
        add_pset(p, "Pset_DCM_Containment", {
            "Element": "Cold aisle containment roof (row B-C)", "Width_mm": CAC_ROOF_W,
            "Thickness_mm": CAC_ROOF_THK, "Underside_mm": CAC_Z0, "Top_mm": CAC_Z1,
            "Note": "notched around structural columns at grid X 7050 / 14250 "
                    "to keep the model clash free",
            "Source": "A-301 Detail 1 / A-602"})
        add_pset(p, "Pset_DCM_Common", {"Category": "CONTAINMENT",
                                        "SourceSheet": "A-301, A-602"})
        ELEMS.append(dict(cat="CONTAINMENT", obj=p, bbox=bb))
        panels.append(bb)

    # end doors: 2 leaves at each end of the contained aisle (60 mm thick)
    leaves = [(CAC_Y0 + (CAC_Y1 - CAC_Y0 - 1330.0) / 2.0, 7135.0),
              (7135.0, CAC_Y1 - (CAC_Y1 - CAC_Y0 - 1330.0) / 2.0)]
    k = 0
    for xend, x0 in (("W", CAC_X0), ("E", CAC_X1 - CAC_DOOR_THK)):
        for (ya, yb) in leaves:
            k += 1
            d = new_product("IfcDoor", "Containment Door Leaf %s%d" % (xend, k),
                            "cacdoor%d" % k, objtype="ContainmentDoor",
                            tag="CAC-DOOR-%s%d" % (xend, k))
            bb = add_box(d, x0, x0 + CAC_DOOR_THK, ya, yb, 0.0, CAC_DOOR_Z1)
            d.OverallHeight = CAC_DOOR_Z1
            d.OverallWidth = yb - ya
            add_pset(d, "Pset_DCM_Containment", {
                "Element": "Cold aisle containment end door leaf",
                "Width_mm": yb - ya, "Thickness_mm": CAC_DOOR_THK,
                "Height_mm": CAC_DOOR_Z1,
                "Source": "A-602 / A-301 Detail 1"})
            add_pset(d, "Pset_DCM_Common", {"Category": "CONTAINMENT",
                                            "SourceSheet": "A-301, A-602"})
            ELEMS.append(dict(cat="CONTAINMENT", obj=d, bbox=bb))
    return panels


def build_sprinklers():
    n = 0
    for (x, y) in HEADS_CEILING:
        n += 1
        h = new_product("IfcFireSuppressionTerminal", "SPRINKLER-C%03d" % n,
                        "head-c%d" % n, objtype="SprinklerHead",
                        predefined="SPRINKLER", tag="SPR-C%03d" % n)
        bb = add_cylinder(h, float(x), float(y), DEFLECTOR_Z - HEAD_BODY_H,
                          HEAD_DIA, HEAD_BODY_H)
        add_pset(h, "Pset_DCM_Sprinkler", {
            "HeadType": "CEILING PENDENT (wet pipe)",
            "DeflectorElevation_mm": DEFLECTOR_Z,
            "StandoffClearBelow_mm": STANDOFF,
            "StandoffZoneZ0_mm": DEFLECTOR_Z - STANDOFF,
            "DesignAreaPerHead_m2": 20.9,
            "Source": "F-101 / A-301"})
        add_pset(h, "Pset_DCM_Common", {"Category": "SPRINKLER",
                                        "SourceSheet": "F-101, A-301"})
        ELEMS.append(dict(cat="HEAD", obj=h, bbox=bb, z=DEFLECTOR_Z,
                          x=float(x), y=float(y)))
    for x in HEADS_AISLE_X:
        n += 1
        h = new_product("IfcFireSuppressionTerminal", "SPRINKLER-A%03d" % (n - 94),
                        "head-a%d" % n, objtype="SprinklerHead",
                        predefined="SPRINKLER", tag="SPR-A%03d" % (n - 94))
        bb = add_cylinder(h, float(x), HEADS_AISLE_Y,
                          IN_AISLE_HEAD_Z - HEAD_BODY_H, HEAD_DIA, HEAD_BODY_H)
        add_pset(h, "Pset_DCM_Sprinkler", {
            "HeadType": "IN-AISLE HEAD beneath containment roof (NFPA 13 "
                        "10.2.7.4.2 - fixed obstruction wider than 1200 mm)",
            "DeflectorElevation_mm": IN_AISLE_HEAD_Z,
            "StandoffClearBelow_mm": STANDOFF,
            "StandoffZoneZ0_mm": IN_AISLE_HEAD_Z - STANDOFF,
            "Source": "F-101 note 8 / A-301 Detail 1"})
        add_pset(h, "Pset_DCM_Common", {"Category": "SPRINKLER",
                                        "SourceSheet": "F-101, A-301"})
        ELEMS.append(dict(cat="HEAD", obj=h, bbox=bb, z=IN_AISLE_HEAD_Z,
                          x=float(x), y=HEADS_AISLE_Y))
    return n


def build_services():
    """Create the three routed services as straight axis-aligned segments."""
    segs = build_service_segments()
    spec = {
        "TRAY": dict(ifc="IfcCableCarrierSegment", predefined="CABLETRAYSEGMENT",
                     objtype="CableTray", prefix="Tray-CT1",
                     title="TELECOM CABLE TRAY CT-1"),
        "BUSWAY": dict(ifc="IfcCableSegment", predefined="BUSBARSEGMENT",
                       objtype="Busway", prefix="Busway-BW1",
                       title="POWER BUSWAY BW-1"),
        "CHW": dict(ifc="IfcPipeSegment", predefined="RIGIDSEGMENT",
                    objtype="ChilledWaterPipe", prefix="CHW-DN100",
                    title="CHILLED WATER CHW-1 DN100 (25.4 mm insulation)"),
    }
    made = {}
    for svc in ("TRAY", "BUSWAY", "CHW"):
        sp = spec[svc]
        lst = []
        for i, (role, bb) in enumerate(segs[svc], start=1):
            name = "%s-%02d-%s" % (sp["prefix"], i, role)
            obj = new_product(sp["ifc"], name, "seg-%s-%d" % (svc, i),
                              objtype=sp["objtype"], predefined=sp["predefined"],
                              tag=name)
            box = add_box(obj, *bb)
            x0, x1, y0, y1, z0, z1 = bb
            length = max(x1 - x0, y1 - y0)
            lst.append(dict(obj=obj, bbox=box, role=role, name=name,
                            length=length, idx=i))
        made[svc] = lst
    return made


def support_positions(a, b, spacing=BUS_SUPPORT_SPACING, end_off=150.0):
    """Positions along [a, b] such that no unsupported span exceeds spacing."""
    L = b - a
    if L <= 2 * end_off:
        return [(a + b) / 2.0]
    usable = L - 2 * end_off
    n_int = int(math.ceil(usable / spacing))
    if n_int < 1:
        n_int = 1
    step = usable / n_int
    return [a + end_off + k * step for k in range(n_int + 1)]


def build_supports(busway):
    """E-101: busway support at 1500 mm maximum.  Brackets sit 8 mm below the
    busway underside and 5 mm clear of the slab (no touching solids)."""
    supports = []
    n = 0
    for seg in busway:
        x0, x1, y0, y1, z0, z1 = seg["bbox"]
        along_x = (x1 - x0) >= (y1 - y0)
        if along_x:
            a, b = x0, x1
            pos = support_positions(a, b)
            cy = (y0 + y1) / 2.0
            for p in pos:
                n += 1
                s = new_product("IfcBuildingElementProxy", "BuswaySupport-%03d" % n,
                                "sup-%d" % n, objtype="BuswaySupport",
                                predefined="USERDEFINED", tag="SUP-%03d" % n)
                bb = add_box(s, p - BUS_SUPPORT_HALF_W / 2.0, p + BUS_SUPPORT_HALF_W / 2.0,
                             cy - BUS_SUPPORT_HALF_W, cy + BUS_SUPPORT_HALF_W,
                             SUPPORT_Z0, SUPPORT_Z1)
                supports.append(dict(obj=s, bbox=bb, seg=seg["name"]))
        else:
            a, b = y0, y1
            pos = support_positions(a, b)
            cx = (x0 + x1) / 2.0
            for p in pos:
                n += 1
                s = new_product("IfcBuildingElementProxy", "BuswaySupport-%03d" % n,
                                "sup-%d" % n, objtype="BuswaySupport",
                                predefined="USERDEFINED", tag="SUP-%03d" % n)
                bb = add_box(s, cx - BUS_SUPPORT_HALF_W, cx + BUS_SUPPORT_HALF_W,
                             p - BUS_SUPPORT_HALF_W / 2.0, p + BUS_SUPPORT_HALF_W / 2.0,
                             SUPPORT_Z0, SUPPORT_Z1)
                supports.append(dict(obj=s, bbox=bb, seg=seg["name"]))
    return supports


# ---------------------------------------------------------------------------
# 5. DIAGNOSTICS (clearances, length split, tiers) - computed, then written
# ---------------------------------------------------------------------------
def axis_gaps(a, b):
    """Signed gaps between two boxes on each axis (negative = overlap)."""
    g = []
    for i in range(3):
        g.append(max(b[2 * i] - a[2 * i + 1], a[2 * i] - b[2 * i + 1]))
    return g


def separation(a, b):
    """Largest axis gap = separating distance (positive when clear)."""
    return max(axis_gaps(a, b))


def boxes_overlap(a, b, tol=0.0):
    for i in range(3):
        if a[2 * i + 1] <= b[2 * i] + tol or b[2 * i + 1] <= a[2 * i] + tol:
            return False
    return True


def diagnostics(made, supports, n_heads):
    """Compute the design-quality values and attach them as psets."""
    res = {}
    # ---- 1. sprinkler clearances -----------------------------------------
    head_clear = {}
    for hd in [e for e in ELEMS if e["cat"] == "HEAD"]:
        above = hd["z"]
        per = {}
        for svc in ("TRAY", "BUSWAY", "CHW"):
            cmin = None
            for s in made[svc]:
                x0, x1, y0, y1, z0, z1 = s["bbox"]
                if x0 - 1.0 <= hd["x"] <= x1 + 1.0 and y0 - 1.0 <= hd["y"] <= y1 + 1.0:
                    c = above - z1
                    if cmin is None or c < cmin:
                        cmin = c
            per[svc] = cmin
        vals = [v for v in per.values() if v is not None]
        head_clear[hd["tag"] if "tag" in hd else hd["obj"].Name] = (per,
                                                                  min(vals) if vals else None)
    res["head_clearance"] = head_clear
    # per-service minimum clearance to any head above the service
    for svc in ("TRAY", "BUSWAY", "CHW"):
        cmin = None
        for (per, mn) in head_clear.values():
            v = per.get(svc)
            if v is not None and (cmin is None or v < cmin):
                cmin = v
        res.setdefault("svc_head_min", {})[svc] = cmin

    # ---- 2. PDU -> nearest CHW vertical clearance -------------------------
    pdu_clear = {}
    for p in [e for e in ELEMS if e["cat"] == "PDU"]:
        best = None
        for s in made["CHW"]:
            # vertical clearance from the PDU top down to the top of the pipe
            c = p["bbox"][5] - s["bbox"][5]
            if best is None or c < best:
                best = c
        pdu_clear[p["tag"]] = best
    res["pdu_chw_clearance"] = pdu_clear

    # ---- 3. tray / busway separation --------------------------------------
    tb = []
    for t in made["TRAY"]:
        for b in made["BUSWAY"]:
            g = axis_gaps(t["bbox"], b["bbox"])
            tb.append((t["name"], b["name"], g, max(g)))
    res["tray_busway"] = tb
    res["tray_busway_min"] = min(x[3] for x in tb)

    # ---- 4. length split + tier -------------------------------------------
    for svc in ("TRAY", "BUSWAY", "CHW"):
        tot = sum(s["length"] for s in made[svc])
        under = sum(s["length"] for s in made[svc] if s["bbox"][5] <= PANEL_UNDERSIDE)
        res.setdefault("length", {})[svc] = dict(total=tot, under_floor=under,
                                                 overhead=tot - under)
    return res


def write_service_psets(made, res, supports):
    spec = {
        "TRAY": dict(title="TELECOM CABLE TRAY CT-1", w=TRAY_W, h=TRAY_H,
                     zone="UNDER_FLOOR PLENUM", src="A-602 pathway schedule / M-101 / E-101"),
        "BUSWAY": dict(title="POWER BUSWAY BW-1", w=BUS_W, h=BUS_H,
                       zone="UNDER_FLOOR PLENUM",
                       src="A-602 pathway schedule / E-101 note 4"),
        "CHW": dict(title="CHW-1 DN100 + 25.4 mm insulation", w=CHW_OD, h=CHW_OD,
                    zone="UNDER_FLOOR PLENUM", src="M-101 / A-602 pathway schedule"),
    }
    sup_by_seg = {}
    for s in supports:
        sup_by_seg.setdefault(s["seg"], []).append(s)
    for svc in ("TRAY", "BUSWAY", "CHW"):
        sp = spec[svc]
        for s in made[svc]:
            x0, x1, y0, y1, z0, z1 = s["bbox"]
            props = {
                "Service": sp["title"],
                "ServiceCode": svc,
                "SegmentIndex": s["idx"],
                "SegmentRole": s["role"],
                "Length_mm": round(s["length"], 1),
                "CentrelineX0_mm": round((x0 + x1) / 2.0 if (x1 - x0) < (y1 - y0) else x0, 1),
                "CentrelineY0_mm": round((y0 + y1) / 2.0 if (y1 - y0) < (x1 - x0) else y0, 1),
                "TopElevation_mm": z1,
                "BottomElevation_mm": z0,
                "ElevationBand": "BELOW_FINISHED_FLOOR",
                "PermittedZone": sp["zone"],
                "ZoneTop_mm": ZONE_Z1,
                "ZoneBottom_mm": ZONE_Z0,
                "InPermittedZone": bool(z1 <= ZONE_Z1 + 1e-6 and z0 >= ZONE_Z0 - 1e-6),
                "SectionWidth_mm": sp["w"],
                "SectionHeight_mm": sp["h"],
                "Source": sp["src"],
            }
            if svc == "CHW":
                props["InsulationThickness_mm"] = CHW_INSUL
                props["PipeOD_mm"] = CHW_OD_PIPE
                props["InsulatedOD_mm"] = CHW_OD
            if svc == "BUSWAY":
                props["SupportSpacingMax_mm"] = 1500.0
                props["SupportSpacingUsed_mm"] = BUS_SUPPORT_SPACING
                props["SupportCount"] = len(sup_by_seg.get(s["name"], []))
            add_pset(s["obj"], "Pset_DCM_Routing", props)
            add_pset(s["obj"], "Pset_DCM_Service", {
                "Service": sp["title"], "ServiceCode": svc,
                "SegmentRole": s["role"], "Length_mm": round(s["length"], 1),
                "ElevationBand": "BELOW_FINISHED_FLOOR"})
            add_pset(s["obj"], "Pset_DCM_Common", {
                "Category": "MEP_SERVICE", "SourceSheet": "A-602, M-101, E-101"})

    # clearance psets: one element per service network carries the summary
    for svc in ("TRAY", "BUSWAY", "CHW"):
        first = made[svc][0]["obj"]
        props = {
            "Service": svc,
            "MinClearBelowSprinklerDeflector_mm":
                round(res["svc_head_min"][svc], 1)
                if res["svc_head_min"][svc] is not None
                else round(min(hd["z"] for hd in ELEMS if hd["cat"] == "HEAD")
                           - max(s["bbox"][5] for s in made[svc]), 1),
            "HeadDirectlyAboveService": bool(res["svc_head_min"][svc] is not None),
            "StandoffClearRequired_mm": STANDOFF,
            "StandoffSatisfied": bool(
                res["svc_head_min"][svc] is None
                or res["svc_head_min"][svc] >= STANDOFF),
            "TrayBuswayMinSeparation_mm": round(res["tray_busway_min"], 1),
            "TrayBuswaySeparationRequired_mm": SEP_REQUIRED,
            "TrayBuswaySeparationSatisfied": bool(res["tray_busway_min"] >= SEP_REQUIRED),
            "MinClearHeightRequired_mm": MIN_CLEAR_HEIGHT,
            "RouteTopElevation_mm": round(max(s["bbox"][5] for s in made[svc]), 1),
            "RouteBottomElevation_mm": round(min(s["bbox"][4] for s in made[svc]), 1),
            "HeadroomNote": "route is entirely below finished floor; nothing is "
                            "added to the 2600 mm clear zone above FF",
            "UnderFloorLength_mm": round(res["length"][svc]["under_floor"], 1),
            "OverheadLength_mm": round(res["length"][svc]["overhead"], 1),
            "TotalLength_mm": round(res["length"][svc]["total"], 1),
            "PDUChwMinVerticalClearance_mm": round(min(res["pdu_chw_clearance"].values()), 1),
            "PDUDedicatedSpaceHeight_mm": PDU_DEDICATED_H,
            "CHWInPDUDedicatedSpace": False,
        }
        add_pset(first, "Pset_DCM_ServiceClearance", props)

    # per-PDU clearance
    for p in [e for e in ELEMS if e["cat"] == "PDU"]:
        add_pset(p["obj"], "Pset_DCM_Clearance", {
            "VerticalClearanceToNearestCHW_mm": round(res["pdu_chw_clearance"][p["tag"]], 1),
            "DedicatedSpaceZ0_mm": PDU_H,
            "DedicatedSpaceZ1_mm": PDU_H + PDU_DEDICATED_H,
            "CHWInDedicatedSpace": False})

    # per-head clearance
    for hd in [e for e in ELEMS if e["cat"] == "HEAD"]:
        per, mn = res["head_clearance"].get(hd["obj"].Name, ({}, None))
        props = {"DeflectorElevation_mm": hd["z"],
                 "StandoffRequired_mm": STANDOFF}
        for k in ("TRAY", "BUSWAY", "CHW"):
            if per.get(k) is not None:
                props["ClearToTopOf_%s_mm" % k] = round(per[k], 1)
        if mn is not None:
            props["MinClearToTopOfAnyService_mm"] = round(mn, 1)
            props["StandoffSatisfied"] = bool(mn >= STANDOFF)
        else:
            props["MinClearToTopOfAnyService_mm"] = -1.0
            props["StandoffSatisfied"] = True
            props["Note"] = "no service passes beneath this head"
        add_pset(hd["obj"], "Pset_DCM_Clearance", props)

    # tray/busway pair clearance on the tray segments
    per_tray = {}
    for (tn, bn, g, sep) in res["tray_busway"]:
        per_tray[tn] = min(per_tray.get(tn, 1e9), sep)
    for s in made["TRAY"]:
        add_pset(s["obj"], "Pset_DCM_Clearance", {
            "MinSeparationToBusway_mm": round(per_tray[s["name"]], 1),
            "SeparationRequired_mm": SEP_REQUIRED,
            "SeparationSatisfied": bool(per_tray[s["name"]] >= SEP_REQUIRED)})

    # supports
    for s in supports:
        add_pset(s["obj"], "Pset_DCM_Support", {
            "Supports": "POWER BUSWAY BW-1",
            "MaxSpacing_mm": 1500.0, "SpacingUsed_mm": BUS_SUPPORT_SPACING,
            "GapToBuswayUnderside_mm": BUS_SUPPORT_GAP,
            "Note": "bracket modelled 8 mm clear of the busway and 5 mm clear of "
                    "the slab - no touching solids",
            "Source": "E-101 note 4 / A-602 BW-1 support 1500 max"})
        add_pset(s["obj"], "Pset_DCM_Common", {"Category": "SUPPORT",
                                               "SourceSheet": "E-101, A-602"})


# ---------------------------------------------------------------------------
# 6. SELF CHECK (deterministic, printed to stdout)
# ---------------------------------------------------------------------------
def self_check(made, supports):
    boxes = [(e["cat"], e.get("tag", e["obj"].Name), e["bbox"]) for e in ELEMS]
    boxes += [(svc, s["name"], s["bbox"]) for svc in ("TRAY", "BUSWAY", "CHW")
              for s in made[svc]]
    boxes += [("SUPPORT", s["obj"].Name, s["bbox"]) for s in supports]
    clashes = []
    n = len(boxes)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = boxes[i][2], boxes[j][2]
            if boxes_overlap(a, b, tol=2.0):
                ov = [min(a[2 * k + 1], b[2 * k + 1]) - max(a[2 * k], b[2 * k])
                      for k in range(3)]
                if all(o > 2.0 for o in ov):
                    clashes.append((boxes[i][0], boxes[i][1], boxes[j][0],
                                    boxes[j][1], [round(o, 1) for o in ov]))
    print("SELF-CHECK: %d boxes, hard clashes (>2 mm): %d" % (n, len(clashes)))
    for c in clashes[:20]:
        print("   CLASH", c)
    return clashes


def main():
    project = build_spatial()
    build_structure()
    n_rack, n_crah = build_fitout()
    build_containment()
    n_heads = build_sprinklers()
    made = build_services()
    busway = made["BUSWAY"]
    supports = build_supports(busway)
    res = diagnostics(made, supports, n_heads)
    write_service_psets(made, res, supports)

    print("racks %d, CRAHs %d, heads %d, supports %d"
          % (n_rack, n_crah, n_heads, len(supports)))
    for svc in ("TRAY", "BUSWAY", "CHW"):
        print("  %-6s segments %2d  total %8.1f mm  (under floor %8.1f, overhead %.1f)"
              % (svc, len(made[svc]), res["length"][svc]["total"],
                 res["length"][svc]["under_floor"], res["length"][svc]["overhead"]))
    print("  tray/busway min separation %.1f mm (>= %.0f required)"
          % (res["tray_busway_min"], SEP_REQUIRED))
    print("  min clear below head: %s"
          % {k: (round(v, 1) if v is not None else None)
             for k, v in res["svc_head_min"].items()})
    print("  PDU->CHW vertical clearance: %s"
          % {k: round(v, 1) for k, v in res["pdu_chw_clearance"].items()})

    clashes = self_check(made, supports)

    logger = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(F, logger, express_rules=True)
    errs = [s for s in logger.statements if s.get("level") == "error"]
    print("IFC validation: %d statements, %d errors" % (len(logger.statements), len(errs)))
    for e in errs[:10]:
        print("   ", str(e.get("message"))[:400])

    out_dir = os.path.dirname(os.path.abspath(OUT_PATH))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    F.write(OUT_PATH)
    print("wrote", OUT_PATH)


if __name__ == "__main__":
    main()
