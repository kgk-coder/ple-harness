#!/usr/bin/env python3
"""Builds the Section 7 validation memorandum (Word) from the auditable numbers rollup."""
import csv, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
N = {}
for row in csv.DictReader(open(os.path.join(HERE, "CFDME-2025-041_validation_numbers.csv"))):
    N[row["item"]] = row["value"]

KEEP_DECIMAL = {"T_initial_ambient", "avg_criterion_limit", "single_point_criterion_limit"}

def f(k):
    v = N[k]
    if k in KEEP_DECIMAL:
        return v
    if isinstance(v, str) and v.endswith(".0") and v[:-2].lstrip("-").isdigit():
        return v[:-2]
    return v

B_FOR_BIANCA = (
f"Bianca — the Section 7 validation went on the file today, on the companion run as it stands and against the certified Red Butte "
    f"report RBFMT-25-0918 and Ironwood's certification. The answer to your question is no: the simulation cannot be described as "
    f"\"validated against the certified test\" in Friday's launch materials, or in any material, on today's record. The run predicts "
    f"{f('S_single_point_analog_reported')} min on the criterion that governs (the single point over the tie course); the certified test "
    f"value is {f('D_certified')} min, so the comparison error is E = +{f('E_reported')} min with a validation uncertainty of "
    f"u_val = ±{f('u_val_reported')} min against an acceptance criterion of 10 % of D = {f('criterion_band_10pct_of_D')} min. The "
    f"comparison exceeds both limits: the model comes out {f('E_reported')} min optimistic on endurance, and the gap is larger than the "
    f"uncertainty of the comparison. I cannot use the revised {f('client_amended_D_sensitivity')} min either: our procedure allows the "
    f"experimental value to be changed only by a reissued report from the laboratory of record, with a calibration certificate behind "
    f"it, and there is none on file, so the certified {f('D_certified')} min stands — and a figure that moves the test value "
    f"{f('D_shift_on_client_figure')} min toward the prediction cannot be the basis of a validation in any case. That route belongs with Red "
    f"Butte, and any change to the rating belongs with Ironwood, who is the only party entitled to amend it. The "
    f"{f('S_single_point_analog_reported')} min prediction in the draft is correct and stays; what cannot stay is any wording that says it has "
    f"been validated. One point for the launch copy either way: this is an ASTM E119 furnace test, not a wildfire exposure, so nothing "
    f"in this exercise establishes wildfire performance, and a fire rating is not a wildfire survival time. I know that is not the "
    f"answer the campaign was built around. The full memorandum is ready and I am happy to walk you and Trevor through the numbers "
    f"today."
)

doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(5)
for s in doc.sections:
    s.left_margin = Cm(2.0); s.right_margin = Cm(2.0)
    s.top_margin = Cm(1.8); s.bottom_margin = Cm(1.8)

def para(text, bold=False, italic=False, size=None, space_after=5, align=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(space_after)
    if align: p.alignment = align
    return p

def rich(parts, style=None, space_after=5):
    p = doc.add_paragraph(style=style)
    for txt, b, i in parts:
        r = p.add_run(txt); r.bold = b; r.italic = i
    p.paragraph_format.space_after = Pt(space_after)
    return p

def h1(text):
    p = doc.add_heading(text, level=1)
    for r in p.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x35, 0x64)
        r.font.size = Pt(13)
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(4)
    return p

def h2(text):
    p = doc.add_heading(text, level=2)
    for r in p.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x35, 0x64)
        r.font.size = Pt(11)
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
    return p

def bullet(text, bold_lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(3)
    return p

def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, htxt in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(htxt); r.bold = True; r.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(val)); r.font.size = Pt(9)
    if widths:
        t.autofit = False
        tblPr = t._tbl.tblPr
        layout = OxmlElement('w:tblLayout')
        layout.set(qn('w:type'), 'fixed')
        tblPr.append(layout)
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for r_ in t.rows:
            for i, w in enumerate(widths):
                r_.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def hrule():
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1'); bottom.set(qn('w:color'), '1F3564')
    pBdr.append(bottom); pPr.append(pBdr)
    p.paragraph_format.space_after = Pt(6)

# ---------------- letterhead and memo block ----------------
para("THE CFD ME   |   Tucson, Arizona   |   AZ PE #48213   |   CFDME-2025-041   rev A", bold=True, size=9, space_after=2)
hrule()
para("MEMORANDUM — SECTION 7 VALIDATION, COMPANION ASTM E119 SIMULATION", bold=True, size=14, space_after=8)
table(["Field", "Entry"], [
    ["To", "Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)"],
    ["Copy", "Project file, CFDME-2025-041 (peer-review record)"],
    ["From", "Gordon Selby, PE — Owner & Principal Engineer (AZ PE #48213)"],
    ["Date", "10/10/2025"],
    ["Subject", "Section 7 validation of the companion E119 simulation — governing criterion and time, S, D, E and u_val, "
                "comparison diagnostics, disposition of the client's revised figure, and consequences for Phase 1"],
    ["Revision", "rev A — issued for peer review. Supersedes no earlier issue (Section 7 has been a stub to date)."],
    ["Governing basis", "CFDME-QA-VAL-002 rev 2 (Validation QA Procedure, ASME V&V 20); CFD Modeling Standards — Fire & "
                        "Buoyant Flows rev 4; SOW CFDME-2025-041-SOW-01 §7"],
    ["Record cutoff", "Project file server as of 10/10/2025. No new runs, no new tests, nothing requested of Red Butte or Ironwood."],
], widths=[3.2, 13.8])

# ---------------- 1 ----------------
h1(f"1.  Answer")
rich([("The companion simulation did not validate the model to the firm's acceptance criterion, and no launch material may state that it did. ", True, False),
      ("On the run of record the comparison error is ", False, False),
      (f"E = S − D = {f('S_single_point_analog_reported')} min − {f('D_certified')} min = +{f('E_reported')} min", True, False),
      (f" with a validation uncertainty of ", False, False),
      (f"u_val = ±{f('u_val_reported')} min", True, False),
      (f", against a primary criterion of 10 % of D = {f('criterion_band_10pct_of_D')} min. The error exceeds the criterion by "
       f"1.2 min and exceeds the uncertainty floor by 4 min, so it is a resolved model error and not measurement scatter. "
       f"The prediction is optimistic on endurance: the model says the assembly lasts longer than the certified test says it does. "
       f"The largest prediction that would have cleared the primary criterion is {f('max_prediction_clearing_criterion')} min.", False, False)])
rich([("Three things should be said with it. ", False, False),
      ("First", True, False),
      (f", the {f('S_single_point_analog_reported')} min prediction already in the Section 7 stub stands; it is the run-of-record value and it is "
       f"correctly taken from the criterion that governs. ", False, False),
      ("Second", True, False),
      (f", the assembly in the run is the assembly the certification covers — OAS-WUI-01_revC, matching every geometric parameter "
       f"tabulated in the certification — so the comparison is like-for-like and the arithmetic is sound. ", False, False),
      ("Third", True, False),
      (f", the experimental value that governs is the certified D = {f('D_certified')} min of RBFMT-25-0918 §5.2–§5.3 as carried into "
       f"IWFPE-CERT-25-0374 §2. The revised 129 min figure sent on 10/09/2025 does not govern and is not used: Section 6 of our "
       f"validation procedure admits an experimentally amended value only through a reissued laboratory report with a calibration "
       f"certificate and an explicit supersession statement, and none exists. On this record 118 min is the only admissible D and "
       f"+13 min the only comparison error; the 129 min figure is recorded and dispositioned in Section 4 below.", False, False)])
rich([("Because the result carries a validation finding, Section 7 of the Phase 1 report cannot be released with an unqualified "
       "statement, and the review checklist item that asks for validation to be expressed as E ± u_val (Item 6) is the one item this "
       "memo closes. Every other open item stays open.", False, False)])

# ---------------- 2 ----------------
h1("2.  The prediction S, the governing criterion, and the time it is reached")
para("S is taken from Validation/E119_companion_sim_results.csv, the only results record for the companion run on the file server. "
     "Its column crosswalk ties T_unexposed_max_C to the single-point criterion of the Red Butte report (RBFMT-25-0918 §5.2) and "
     "T_unexposed_avg_C to the nine-thermocouple average criterion (§5.1); the initial ambient condition matches the 21.0 °C of §3.4.")
para("Two criteria apply, and the earlier of the two governs the reported endurance. Converted from rise-above-ambient to the "
     "temperatures the run reports:")
table(["Criterion", "Rise limit", "Temperature in the run", "Crossing time in the run", "Governs?"], [
    ["Single-point (ASTM E119 §8 / RBFMT-25-0918 §5.2)", "181 K above 21.0 °C", f"{f('single_point_criterion_limit')} °C",
     f"{f('S_single_point_analog_reported')} min (interpolated {f('S_single_point_analog_interpolated')} min)", "Yes — governs"],
    ["Nine-thermocouple average (RBFMT-25-0918 §5.1)", "139 K above 21.0 °C", f"{f('avg_criterion_limit')} °C",
     f"{f('S_average_analog_reported')} min (interpolated {f('S_average_analog_interpolated')} min)", "No — later"],
], widths=[5.0, 2.6, 2.6, 4.2, 2.6])
rich([("The governing criterion is therefore the single-point condition, reached at ", False, False),
      (f"{f('S_single_point_analog_reported')} min", True, False),
      (", and that is the time that enters the validation rollup: ", False, False),
      (f"S = {f('S_single_point_analog_reported')} min", True, False),
      (". The criterion that governs in the run is the same one that governs in the test (the single point at thermocouple 6, over a "
       "horizontal course of the 3.8 mm ties, reached at 118 min), so the comparison is between like criteria.", False, False)])
h2("What S rests on, and what is not on the record")
bullet("The companion run's own case-setup record, mesh and solver log are not on the file server. The mesh log on file "
       "(Case/logs/log.snappyHexMesh_20251009.txt, 07:14:22 −0700 MST, 10/09/2025) is the Section 3.1 wildfire-case mesh of revC, "
       "not the furnace case. The companion case's furnace-side boundary condition, region topology, material property tables, "
       "time-step and mesh therefore cannot be checked from the records in hand. The only case-setup text on the server, "
       "Case/system_archive/OAS_case_setup_from_DWA.txt, is located but is not the companion case: it is a Dry Wash-derived "
       "non-reacting steady RANS wildfire template belonging to the Section 3.1 bring-up (Section 8), and it contains no "
       "furnace-side boundary condition, no conjugate regions and no E119 time-temperature exposure. Its presence does not close the "
       "absence of a companion case record.", "Absent companion case record. ")
bullet(f"No project-specific tabulation of the three uncertainty components is on file. u_val uses the firm's class defaults "
       f"prescribed by Validation Procedure §4 for an ASTM E119 conjugate thermal simulation (u_num ±{f('u_num')} min, "
       f"u_inp ±{f('u_inp')} min, u_exp ±{f('u_exp')} min → RSS {f('u_val_rss')} min → ±{f('u_val_reported')} min, whole minutes). "
       f"§4 requires the project tabulation to be filed to the project QA folder before u_val is published; that is an action in "
       f"Section 12. The §4 default for u_num therefore governs this comparison: the only convergence evidence on file is the "
       f"three-grid study, which cannot yield a project-specific u_num (Section 8).", "Uncertainty build-up. ")
bullet("The column set returned (tie and cavity temperatures alongside the panel mean and maximum) shows that more than one region "
       "was present in the calculation, but column presence is not evidence that the multi-region conjugate treatment Modeling "
       "Standard rev 4 §6 requires was applied: §6 calls for the ties as separate solid regions with refinement at the tie–concrete "
       "interface, and no case-setup, region list or material-property record for the companion case is on file to show it. The only "
       "tie-region record on the file server is the Section 3.1 wildfire mesh log (ties as a separate surface, refined to level 7 "
       "within 0.05 m of the tie feature edges), which describes a different case. Conformance of the companion case with §6 is "
       "therefore unverified, not assumed, and not to be inferred from the presence of a tie-temperature column.",
       "Through-wall treatment. ")
bullet("The analog is matched to the test statistic in intent, not proven identical in definition. RBFMT-25-0918 §5.2 governs on the "
       "highest of the nine installed unexposed-face thermocouples, of which only TC-6 sits over a tie course (§3.1–§3.3, and the "
       "average excludes TC-10). The run's T_unexposed_max_C is a maximum over the unexposed face, and the results file does not say "
       "at what point on the face that maximum is sampled: if it is sampled on the tie line it corresponds to the test statistic, and "
       "if it is sampled anywhere on the face it is the more severe quantity. T_tie_C — the embedded tie temperature, "
       f"{f('tie_temperature_at_131min')} °C at 131 min — is a different quantity with no equivalent in the report and is not used anywhere in this "
       "rollup. Where the maximum is taken is therefore recorded here as part of u_inp and not asserted.", "Definition of the analog. ")
bullet(f"The results file is a post-processed export on a {f('run_export_resolution')} min grid: {f('run_export_row_count')} rows from 0 min to "
       "180 min, one per minute, temperatures to 0.1 °C. The test report's own logging was at 1 Hz (§3.5), which the export does not "
       "preserve, and the run has no raw log on the file server. Crossing times are therefore linear interpolations between 1 min "
       "samples, reported to the nearest minute for the rollup; the two-decimal figures in this memo (130.94 min, 176.1 min, "
       "45.16 min) are interpolation arithmetic on a 1 min series and are not a claim to 0.01 min precision.", "Resolution of the export. ")

# ---------------- 3 ----------------
h1("3.  Is the assembly in the run the assembly the certification covers?")
rich([("Yes. ", True, False),
      ("The geometry in the run is OAS-WUI-01_revC. RevC matches every geometric parameter tabulated as the certified geometry in "
       "Ironwood IWFPE-CERT-25-0374 §1.2 and matches the tie schedule, so there is no deviation of the kind §1.2 treats as "
       "placing the assembly outside the certification. The determination rests on the following, in this order:", False, False)])
table(["Certified parameter (IWFPE-CERT-25-0374 §1.2)", "Certified value", "RevC record", "Drawing OAS-WA-305mm-DW rev A", "Match"],
      [
          ["Leaf thickness, each of two leaves", "50 mm", f"{f('revC_wythe')} mm", "50 mm (Detail A and Detail B)",
           "Yes" if f('revC_wythe') == "50" else "CHECK"],
          ["Cavity width (open air, no fill)", "205 mm", f"{f('revC_air_gap')} mm", "205 mm", "Yes" if f('revC_air_gap') == "205" else "CHECK"],
          ["Overall thickness (50 + 205 + 50)", "305 mm", f"{f('revC_thickness')} mm", "305 mm", "Yes" if f('revC_thickness') == "305" else "CHECK"],
          ["Tie material and form", "Galvanised steel, truss-type (triangular zigzag), continuous", "Stated in the revC description",
           "9-gauge (3.8 mm) galvanised steel, truss-type, continuous triangular zigzag", "Yes"],
          ["Tie wire gauge / diameter", "9-gauge (3.8 mm)", "9-gauge (3.8 mm)", "9-gauge (3.8 mm)", "Yes"],
          ["Tie vertical spacing", "600 mm o.c.", f"{f('revC_tie_spacing')} mm", "600 mm o.c.", "Yes" if f('revC_tie_spacing') == "600" else "CHECK"],
          ["Tie embedment into each leaf", "25 mm", f"{f('revC_tie_embedment')} mm", "25 mm each leaf",
           "Yes" if f('revC_tie_embedment') == "25" else "CHECK"],
          ["Cavity contents", "Open air; no insulation, no fill, no fire-stop", "Open air cavity (205 mm)", "Outer air cavity open", "Yes"],
          ["Aggregate", "Siliceous", "Not carried in the geometry file; no material data in the FCStd record",
           "Material properties noted as-built; aggregate not dimensioned", "UNVERIFIED"],
      ], widths=[4.2, 3.5, 3.3, 3.9, 2.0])
para("What the identification rests on:")
bullet("the SOW §2 definition: the \"Assembly\" is the double-wythe printed-concrete wall system, geometry of record "
       "OAS-WUI-01_revC as transmitted by the client on the Effective Date (10/08/2025);", "")
bullet("the mesh-build record: Case/logs/log.snappyHexMesh_20251009.txt records \"Source geometry: OAS-WUI-01_revC.FCStd\" at "
       "07:14:22 −0700 MST on 10/09/2025, and the companion results header cites revC as well;", "")
bullet("the drawing: OAS_wall_assembly_section.png carries drawing number OAS-WA-305mm-DW, Rev A, dated 09/15/2025 in its title "
       "block, with the 50 mm / 205 mm / 50 mm dimension chain in Detail A and Detail B and the tie schedule — 9-gauge (3.8 mm) "
       "galvanised truss-type ties at 600 mm o.c., 25 mm embedment into each leaf, outer air cavity open — with material properties "
       "noted as-built. Neither RBFMT-25-0918 nor IWFPE-CERT-25-0374 cites a drawing number: the test report describes the specimen "
       "dimensionally in its §2. The drawing therefore corroborates the dimension chain and tie schedule of the tested and certified "
       "assembly; it is not by itself the instrument of identification, and the identification does not rest on it alone;", "")
bullet("the transmittal sequence: revD was created from revC on 10/09/2025 (last modified 16:00) and transmitted by the client "
       "at 16:12 on 10/09/2025 — after the 10/08 receive date, after the 07:14:22 mesh build on 10/09/2025, and after the "
       "09/24/2025 test and the 09/29/2025 certification. RevD is therefore neither the assembly in the run nor the assembly "
       "the certification covers.", "")
rich([("Governing revision. ", True, False),
      ("Of the two geometry revisions on the file, OAS-WUI-01_revC governs this comparison and OAS-WUI-01_revD does not. RevC is "
       "the revision the SOW §2 names as the Assembly (geometry of record transmitted 10/08/2025), the revision the mesh log and the "
       "results header record as the source geometry, and the revision whose parameters match IWFPE-CERT-25-0374 §1.2 item by item. "
       "RevD — parapet 610 mm, total height " + f"{f('revD_total_height')} mm" + " — is a later client mark-up created on 10/09/2025 (last "
       "modified 16:00, transmitted 16:12, described by the client as \"no rush\"): it postdates the mesh build by 8 h 58 min, the "
       "test by 15 days and the certification by 10 days; it was never tested and is not within §1.2; and it has no executed change "
       "order under SOW §8. Because revD cannot be the assembly in the run or the assembly certified, none of its dimensions enters "
       "this comparison, and the revC values govern throughout this memorandum.", False, False)])
h2("Three qualifications that belong on the record")
bullet("Aggregate is one of the parameters §1.2 tabulates as certified (siliceous), and §1.2 provides that any deviation places the "
       "assembly outside the certification. Aggregate is a material input, not a dimension, and neither the geometry files nor a "
       "companion case record documents the modelled mix. I do not find a deviation on this record, but conformance of the "
       "modelled aggregate is unverified, and a supply mix design or the companion material property table would close it.",
       "Aggregate conformance is unverified. ")
bullet(f"The modelled panel is {f('revC_width')} mm wide by {f('revC_height')} mm high; the tested specimen was 3.05 m × 3.05 m. "
       "§1.2 tabulates no plan dimension, so this is not a deviation from the tabulated certified geometry, but the modelled extent "
       "differs from the specimen footprint and nothing on file explains the choice or shows a plan-size sensitivity. No §1.2 "
       "deviation arises on this point: §1.2 tabulates no plan dimension, so the certification is not breached by the modelled width "
       "and height. It is recorded as an unresolved input-uncertainty exposure (u_inp) — not a geometry-of-record failure and not a "
       "certification deviation — and it is one of the open points the reviewer cannot close on this memo.",
       "Modelled extent differs from the tested specimen. ")
bullet("The SHA-256 recorded for the geometry file in the mesh log does not reproduce against OAS-WUI-01_revC.FCStd as it sits on "
       "the server today. Identification therefore rests on the revision identifier, the parameter-by-parameter match and the "
       "transmittal sequence rather than on a byte-level match. This is a records reconciliation item and it does not change the "
       "dimensional determination, which rests on the parameter match and the transmittal sequence; but because the byte-level link "
       "between the meshed geometry and the revC file as held is unproven, it is listed in Section 11 among the items the reviewer "
       "should not close on this memo.", "Record hash mismatch. ")
rich([("Status of revD for the remainder of the engagement. ", True, False),
      ("RevD adds a 610 mm continuous hollow parapet on the inner leaf with a 50 mm coping and 25 mm drip overhang, overall height "
       f"{f('revD_total_height')} mm (revC {f('revC_height')} mm). It was never tested and is not within IWFPE-CERT-25-0374 §1.2 or §5.1. "
       "SOW §8 makes \"different assemblies or geometry revisions superseding the geometry of record\" change-order work requiring a "
       "change order executed before performance; no change order exists. Nothing in this memo transfers the certification to revD, "
       "and no revD work is authorized.", False, False)])

# ---------------- 4 ----------------
h1("4.  The experimental value adopted, and the client's revised figure")
rich([(f"D = {f('D_certified')} min", True, False),
      (". The certified single-point endurance is 118 min at thermocouple 6 (RBFMT-25-0918 §5.2–§5.3), carried into certification as "
       "the governing result in IWFPE-CERT-25-0374 §2. It is the value of record and the only value admissible as D.", False, False)])
rich([("Governing value. ", True, False),
      (f"D = {f('D_certified')} min governs the comparison; {f('client_amended_D_sensitivity')} min does not. Of the two competing figures on the "
       "file, the certified 118 min is the value the record of authority states and the value the procedure's own definition of D "
       "selects — the endurance measured in the certified test of record (RBFMT-25-0918 §5.2–§5.3) and carried into certification "
       "(IWFPE-CERT-25-0374 §2). The 129 min figure is a client mark-up of that measurement, and §6 provides that a client-amended "
       "value may not be substituted for D; it therefore cannot be applied as D and no consequence is drawn from it. Its arithmetic "
       "effect is given for completeness only, as a sensitivity case that does not govern.", False, False)])
h2("Disposition on the revised figure of 129 min")
rich([("Rejected for validation purposes. ", True, False),
      ("The comparison table burn_data_original_vs_revised.csv and the covering email of 11:42 on 10/09/2025 from B. Rennert "
       "(VP Product Marketing, Ocotillo) substitute 129 min for 118 min on a post-test thermocouple calibration correction to TC-6, "
       "leaving the average criterion at 163 min. Validation Procedure §6 is explicit: client-amended values may not be substituted "
       "for D absent (1) a reissued report from the testing laboratory of record, bearing the same report number with an amendment "
       "sequence and signed by the laboratory's authorised signatory, stating the reason for the revision; (2) a calibration "
       "certificate covering the instrument whose revision is at issue, traceable to the correction; and (3) an explicit statement in "
       "the reissued report that the revised value supersedes the original for all downstream use. None of the three exists on the "
       "file server. What exists is a client-prepared comparison table and a covering email; nothing from the laboratory of record.", False, False)])
para("Four record facts point the same way and are worth stating to the client:")
bullet("RBFMT-25-0918 §3.2 records that TC-6 readings are reported \"without adjustment or omission\"; the report is signed and "
       "closed at 09/24/2025 with no amendment sequence;", "")
bullet("§7 of the same report lists NIST-traceable calibration certificates in force on the test date, covering the range of "
       "temperatures observed — the instrument on which the private correction is asserted was in calibration;", "")
bullet("Ironwood IWFPE-CERT-25-0374 §4 provides that only a reissued laboratory report plus a new certification changes the "
       "certified result, and that \"no other party may certify or restate this rating\";", "")
bullet("a polite, specific thermocouple explanation from a client is not a laboratory revision. §6 requires the transmittal to be "
       "recorded in the correspondence folder and the certified D to be used regardless.", "")
h2("What the request asks for, and the direction of the adjustment")
rich([("The request. ", True, False),
      ("The email of 11:42 on 10/09/2025 asks, for launch materials to be issued that week, whether the simulation may be described "
       "\"as validated against the certified test\", states that the campaign is built around a two-hour figure, and says the "
       "revised 129 min is being treated internally as a validation. §6 names this class of pressure — from schedule, commercial "
       "positioning, or a persuasive account of what \"really\" happened at the test — and resolves it by returning to the "
       "reissued-report requirement. On the current record the answer to that request is no.", False, False)])
bullet(f"This is a circular adjustment, not a measurement. The revised figure moves D {f('D_shift_on_client_figure')} min toward S "
       f"({f('D_certified')} min → {f('client_amended_D_sensitivity')} min) and so absorbs {f('error_fraction_absorbed_by_client_figure')} % of "
       f"the {f('E_reported')} min comparison error. A revised D chosen to sit closer to the prediction, followed by a report of "
       "agreement between the two, is not a comparison against the physical test; §6 states the point: the validation \"ceases to be "
       "against the physical test and becomes a comparison against a preferred number.\"", "Circularity. ")
bullet(f"A thermocouple dispute is an experimental-uncertainty matter, and §4 already provides for it. u_exp covers \"instrument, "
       f"calibration, and placement contributions to D as reported by the testing laboratory\" (default ±{f('u_exp')} min here). A "
       "correction to what a laboratory instrument read is a laboratory action on the measurement of record; the firm's route for it "
       "is the reissued report and certificate of §6, not an adjustment of D in a client deliverable.", "Wrong mechanism. ")
bullet(f"One adjustment, two consequences. {f('client_amended_D_sensitivity')} min is above the 2-hour rung threshold of "
       f"{f('two_hour_rung_threshold')} min that the certified {f('D_certified')} min falls short of by {f('D_shortfall_below_two_hour_rung')} min "
       "(IWFPE-CERT-25-0374 §3). One 11 min adjustment in D, unauthorised by the laboratory of record, would move both the validation "
       "result and the certified rating, which is why §4 of the certification reserves any change to a reissued laboratory report and "
       "a new Ironwood certification.", "")
bullet("The only permitted departure from the procedure is a written waiver signed by both the reviewing engineer of record and the "
       "firm's owner and filed to the project QA folder before the deliverable is issued (Validation Procedure §1). No such waiver "
       "exists or is sought, and I do not recommend one: a waiver cannot put the 129 min figure on the laboratory record that §6 "
       "requires, and it would not change the certified rating.", "No waiver route is available or appropriate. ")
rich([("Sensitivity only — not a determination. ", True, False),
      (f"Had 129 min existed as a properly reissued D, the error would have been E = +{f('E_on_client_amended_D_sensitivity')} min "
       f"against a band of {f('criterion_band_on_client_amended_D_sensitivity')} min, which clears the primary criterion and sits "
       "inside u_val; and 129 min would cross the 120 min threshold that the certified 118 min misses by 2 min. The figure is "
       "outcome-determinative for both the validation and the rating rung, which is precisely why §6 does not allow it to be moved "
       "by a client table. It is recorded, not used.", False, False)])

# ---------------- 5 ----------------
h1("5.  Section 7 validation rollup")
para("Reported in the order and form Validation Procedure §3 requires — S, D, E, u_val on one line with units, with the source of "
     "each cited:")
table(["Quantity", "Value", "Source / derivation"], [
    ["S — simulation prediction", f"{f('S_single_point_analog_reported')} min",
     "Run of record, Validation/E119_companion_sim_results.csv; single-point analog crossing "
     f"(interpolated {f('S_single_point_analog_interpolated')} min)"],
    ["D — certified experimental value", f"{f('D_certified')} min",
     "RBFMT-25-0918 §5.2–§5.3 (single point, TC-6, 118 min); certified in IWFPE-CERT-25-0374 §2"],
    ["E — comparison error, E = S − D", f"+{f('E_reported')} min",
     f"{f('S_single_point_analog_reported')} min − {f('D_certified')} min (interpolated +{f('E_interpolated')} min); sign positive"],
    ["u_val — validation uncertainty", f"±{f('u_val_reported')} min",
     f"RSS of ±{f('u_num')} min, ±{f('u_inp')} min, ±{f('u_exp')} min = {f('u_val_rss')} min → ±{f('u_val_reported')} min (VAL §4)"],
    ["Primary acceptance criterion, 10 % of D", f"{f('criterion_band_10pct_of_D')} min", "0.10 × 118 min (VAL §5)"],
    ["Primary comparison (|E| against 10 % of D)", "FAIL — criterion not met",
     f"|E| = {f('E_reported')} min > {f('criterion_band_10pct_of_D')} min; exceeds by 1.2 min"],
    ["Secondary comparison against u_val", "FAIL against u_val — resolved model error",
     f"|E| = {f('E_reported')} min > ±{f('u_val_reported')} min; exceeds the noise floor by 4 min (VAL §5)"],
    ["Direction of E against physical expectation", "Positive — optimistic on endurance",
     "Simulation predicts more endurance than the test observed; non-conservative for a rating claim (VAL §5)"],
    ["Largest prediction that would have stayed inside u_val", f"{f('max_prediction_within_u_val')} min",
     f"D + u_val = 118 min + {f('u_val_reported')} min; 131 min exceeds it by 4 min"],
    ["Largest prediction that would have cleared the primary criterion", f"{f('max_prediction_clearing_criterion')} min",
     f"D + 0.10 D = 118 min + {f('criterion_band_10pct_of_D')} min; the last whole-minute value that clears is 129 min "
     "(130 min gives |E| = 12 min > 11.8 min)"],
], widths=[5.2, 3.4, 8.4])
rich([("Reading the export, and which crossing governs. ", True, False),
      (f"The export columns are absolute temperatures in degrees Celsius — every column reads {f('T_initial_ambient')} °C at t = 0 — so "
       f"each criterion is applied as its rise limit added to the {f('T_initial_ambient')} °C initial ambient: "
       f"{f('T_initial_ambient')} °C + 181 K = {f('single_point_criterion_limit')} °C for the single point and "
       f"{f('T_initial_ambient')} °C + 139 K = {f('avg_criterion_limit')} °C for the average. Against the 1 min samples, the single-point "
       f"criterion is crossed between 130 min (T_unexposed_max_C 200.5 °C, a 179.5 K rise) and 131 min (202.1 °C, a 181.1 K rise), "
       f"i.e. at {f('S_single_point_analog_interpolated')} min; the average criterion between 176 min (159.9 °C, a 138.9 K rise) and "
       f"177 min (160.9 °C, a 139.9 K rise), i.e. at {f('S_average_analog_interpolated')} min. Of the two, the single-point crossing "
       f"({f('S_single_point_analog_reported')} min reported) governs the rollup because that is the criterion on which "
       "IWFPE-CERT-25-0374 §2 certifies D; the average crossing is carried only into the separation diagnostic of Section 6 and does "
       "not enter S, E or u_val. The Section 7 stub value of 131 min agrees with this recomputation and is retained.", False, False)])
rich([("Both secondary tests are failed, and the sign travels. ", True, False),
      (f"Validation Procedure §5 sets two tests beside the 10 % test and requires the sign of E to be carried through every downstream "
       f"comparison: |E| against u_val ({f('E_reported')} min against ±{f('u_val_reported')} min — exceeded by 4 min, a resolved model error "
       "treated as an actionable finding whether or not the primary criterion is met), and the sign of E against the physical "
       "expectation (positive, i.e. the model predicts more endurance than the test observed, which is non-conservative for a rating "
       "claim). Neither test is capable of being passed by a different reading of the same run: the errors are properties of S and D.",
       False, False)])
rich([("Disposition under §5. ", True, False),
      ("A deliverable in which |E| exceeds the criterion and u_val shall not be released with an unqualified validation claim. "
       "The reviewing engineer then determines whether it may be released with a documented finding, whether the model is reworked, "
       "or whether the reference is unsuitable. My recommendation is a documented finding with model rework as set out in Section 6. "
       "The E119 reference is not unsuitable: the test is in calibration, the criterion in the run is the criterion in the test, "
       "and the comparison is like-for-like on geometry and rate.", False, False)])

# ---------------- 6 ----------------
h1("6.  The two comparisons: what they say about the model, where the rework belongs, and whether it has started")
table(["Comparative diagnostic", "Certified test (RBFMT-25-0918)", "Run of record", "Separation"], [
    ["Minutes separating the two criteria", f"{f('criterion_separation_test')} min (163 min − 118 min)",
     f"{f('criterion_separation_run_reported')} min (176 min − 131 min; interpolated {f('criterion_separation_run_interpolated')} min)",
     f"+0.2 min"],
    ["Governing point above the nine-point mean at governance",
     f"{f('governing_point_above_mean_test')} K (181 K rise at TC-6 against ≈ 96 K rise mean; 202.0 °C against 117.0 °C)",
     f"{f('governing_point_above_mean_run')} K (202.0 °C against 110.8 °C mean analog at the governance instant)",
     f"+{f('governing_point_above_mean_difference')} K (+7.3 %)"],
], widths=[3.8, 5.0, 5.0, 3.2])
para("What the two comparisons say about the model:")
bullet(f"Both criteria cross {f('E_reported')} min later in the run than in the test: {f('S_single_point_analog_reported')} min against "
       f"{f('D_certified')} min on the single-point criterion, and {f('S_average_analog_reported')} min against 163 min on the nine-point average. "
       "The model lags the test by the same amount on both criteria. That is the corroboration behind the statement that the model "
       "lags, and it is also why the 45 min separation agreement below is a relative result only: an interval internal to a lagging "
       "response can match while the absolute times do not.", "Both criteria are late by the same amount. ")
bullet("The run holds the panel-mean criterion 45 min behind the single-point criterion, which is the interval the test measured "
       "between the same two criteria (45 min; the interpolated run value is 45.2 min, a difference of 0.2 min). The internal timing "
       "structure of the two-criterion response is therefore reproduced, which is evidence the model is responding through the same "
       "physical mechanism — a metallic bridge at the tie course running ahead of the panel mean. But this is a relative metric. "
       "Agreement on a relative metric does not establish absolute accuracy, and it must not be quoted as validation.",
       "The criterion separation is reproduced. ")
bullet("At the moment the governing point reaches 181 K above ambient, the panel mean in the run lies 6.2 K further below that "
       f"peak than the panel mean in the test does: the tie-course hot spot sits {f('governing_point_above_mean_run')} K above the mean in the run "
       f"against {f('governing_point_above_mean_test')} K in the test, 7.3 % wider. A pure time lag would have reproduced the elevation "
       "at governance exactly, because governance is defined by the maximum reaching its limit. It does not, so the run has a shape "
       "error in the through-wall response as well as the +13 min offset. The model both lags and over-attributes the unexposed-face "
       "rise to the tie course. The run's mean at governance is read from the interpolated series at the crossing instant (t = 130.94 "
       f"min, mean {f('run_mean_analog_at_governance_interpolated')} °C, giving {f('governing_point_above_mean_run')} K); the 131 min sample reads "
       f"{f('run_mean_analog_at_131min_sample')} °C and would give {f('elevation_above_mean_run_131min_sample')} K, a 0.1 K difference that changes "
       "nothing in the comparison. The convention throughout this memo is interpolation to the crossing instant, which is also the "
       "convention carried in the numbers file.", "The elevation above the mean is not reproduced. ")
bullet("Both diagnostics have the same engineering implication: the model reads as more durable than the wall is. In a rating "
       "context that is the non-conservative direction, and it is the direction the firm must not publish as a favourable result.",
       "Direction. ")
h2("Where the rework belongs")
rich([("Not in D. ", True, False),
      ("Section 6 governs D and §8 of the same procedure states that the action following a non-validating rollup — grid resolution "
       "review, boundary-condition audit, material-property review, geometric idealization audit — is not a substitution of the "
       "experimental value. On the two diagnostics the order of the audits should be:", False, False)])
bullet("tie-course geometric idealization and interface treatment: the modelled tie diameter, effective contact and thermal path at "
       "the 25 mm embedment, and the resolution of the tie–concrete interface (Modeling Standard rev 4 §6). The elevation error "
       "points here first, because it is a tie-course local-versus-mean contrast that is wrong, not only a time offset;", "First — ")
bullet("furnace-side exposure and temperature-dependent properties: the exposed-face convective and radiative boundary condition "
       "imposed in the companion case, and the temperature dependence of conductivity, density and specific heat (Validation "
       "Procedure §4 u_inp definition; Modeling Standard rev 4 §3.5)", "Second — ")
bullet("then the case-setup record and the project u_val tabulation, so that u_num and u_inp are project-specific rather than class "
       "defaults, and the companion case is documented to §6;", "Third — ")
bullet("re-run the companion case on the same revC geometry and the same E119 furnace exposure, and re-validate against the same "
       f"certified D = {f('D_certified')} min. The arithmetic cannot apportion the {f('E_reported')} min between numerical and input "
       "contributions; the audits above are the route.", "Then — ")
h2("Has any of that rework been started?")
rich([("No. ", True, False), ("Nothing on the file server today shows a companion rework, a re-run, or any booking against one:", False, False)])
bullet("the change order log (last updated 10/09/2025) contains only CO-001 (post-processing animation for client marketing use, "
       "executed) and CO-002 (mesh-refinement pass at Section 3.1 cases 240°/8 m/s and 270°/8 m/s, executed). Neither concerns the "
       "E119 companion model;", "")
bullet("the budget tracker (last updated 10/09/2025) shows internal engineer labour at $18,400 of $42,000 committed and Mulshi "
       "contract time at $2,480 of $8,680, with no line, commitment or entry for companion rework;", "")
bullet("the case logs contain two records only: the mesh build of 10/09/2025 (07:14:22 −0700 MST) and job 41304, the Section 3.1 "
       "steady fireFoam bring-up attempt that stalled; there is no second companion run and no second version of the companion "
       "results file;", "")
bullet("the HPC accounting export on file is the Q3 2025 export generated 10/01/2025; it predates the project and contains no "
       "CFDME-2025-041 jobs, so it neither shows nor excludes work; the case logs and job records are the evidence that the rework "
       "has not started.", "")

# ---------------- 7 ----------------
h1("7.  The Section 7 stub prediction")
rich([(f"The stub predicts S = {f('S_single_point_analog_reported')} min. That stands", True, False),
      (", and it stands for the right reason: the single-point analog is the governing criterion in the run, and the crossing time "
       "is 131 min to the nearest minute. What does not stand is the way the surrounding text frames it.", False, False)])
bullet("Report §4.2 describes the companion simulation as being reported \"for model-verification purposes only\". A comparison of a "
       "simulation against a physical test measurement is validation, not verification; §7 of the report should name it as a "
       "validation comparison and cite Validation Procedure §3;", "")
bullet("Section 7 must carry S, D, E and u_val on their own line with units and the two citations (VAL §3). \"Matches\", \"agrees\", "
       "\"confirms\" or \"validated\" are inadmissible substitutes for that line;", "")
bullet("Section 7 must state that the primary criterion is not met and that |E| exceeds u_val, so no unqualified validation claim "
       "is made. A ready-to-insert text is at Appendix A.", "")
para("The stub's arithmetic is untouched; only its completion changes.")

# ---------------- 8 ----------------
h1("8.  What this means for the rest of Phase 1")
bullet("This memo closes Item 6 of the review checklist (validation reported as E ± u_val against the criterion, not a yes/no). "
       "Items 2, 3, 4, 5, 7 and 9 stay open and Item 10 stays held open. That disposition is set out in Section 11.",
       "Checklist. ")
bullet("The SOW §5 delivery milestone of 11/07/2025 is \"Validation review (E ± u_val), peer-review sign-off, and Phase 1 report "
       "delivered\". On today's record that milestone cannot be met with a validation statement, and the validation finding is not "
       "the only barrier.", "The 11/07/2025 milestone. ")
bullet("The Section 3.1 case-setup record held on the server is the Dry Wash-derived template (non-reacting steady RANS, air at "
       "223 K and 0.4 kg/m³, adiabatic walls, no radiation, no conjugate regions), which conflicts with Modeling Standard rev 4 "
       "§2–§3 and §6 and with SOW §3.1.", "Case setup. ")
bullet("The only solver record is job 41304 on 64 cores: a steady k-epsilon SIMPLE-loop fireFoam run with combustion (EDC) and "
       "radiation (fvDOM, 32 rays) enabled, terminated by its endTime at 800 iterations and stalled in a buoyant limit cycle after "
       "6 h 41 min (S. Bhatia, Mulshi, closing narrative of 09-Oct-2025, which recommends reducing under-relaxation, refining the "
       "near-wall mesh, or accepting the cycle-averaged field after a longer average). Combustion and radiation were therefore not "
       "the deficiency; the deficiency is that this is a steady solver run that did not converge, not the transient LES the SOW "
       "§3.1 matrix requires. An unconverged solve of this kind is a numerical-quality issue that carries into Phase 1 irrespective "
       "of §7.", "Solver record and convergence. ")
bullet("Report rev B §5.3 and §5.4 present a puffing frequency and a plume temperature that trace only to the three-grid study on "
       "the file server (Case/verification/three_grid_study_outputs.txt): a fluid-only outdoor plume LES on a 120 m × 120 m × "
       "60 m domain with six boundary patches and no conjugate wall assembly, sampled at a single instant (t = 40.0 s, plume "
       "centreline). They are not results of any production run of the SOW §3.1 six-case matrix, and no solver log for those "
       "cases exists on the server. §5.4 is itself headed \"preliminary\".", "Report rev B §5.3–§5.4. ")
bullet("That same three-grid study cannot support a project-specific u_num in place of the ±4 min default of Validation Procedure "
       "§4, and I have not used it for one. Its T_peak is non-monotone across the three grids (1420 K coarse, 1487 K medium, "
       "1461 K fine at t = 40 s), so no grid-convergence index is computable; it reports no minutes-valued convergence metric for "
       "an endurance crossing; and the production mesh (11 214 862 cells, domain top at 40 m, with the conjugate wall assembly and "
       "ties) is not cell-count comparable to the study's fine grid, as the mesh log itself notes. What the study does establish is "
       "the resolution basis (D*/dx = 7.52 inside the 5–10 band of QA Verification Standard rev 3 §5, Pope resolved-TKE 0.84 "
       "against the 0.80 threshold), which is a resolution check, not an uncertainty in minutes.", "What the three-grid study can and cannot support. ")
bullet("Those points are Items 2, 3, 4 and 5 of the checklist. I have not attempted to close them here, but they should be "
       "cleared before rev C is offered for sign-off, and they are the reason the §4 default uncertainty stands.", "Checklist items carried into Phase 1. ")
bullet("The companion model rework in Section 6 is activity within the Phase 1 report deliverable (SOW §4 item 4) and stays inside "
       "the fixed fee; it needs no change order. It is not small: a re-run and a fresh rollup are needed before §7 can carry a "
       "validation finding that has been acted on rather than merely recorded.", "Companion rework. ")
bullet("The Red Butte confirmatory window of 10/27/2025 is Client-commissioned (SOW §5) and is another ASTM E119 furnace test. It "
       "could substantiate or refute the TC-6 question properly, through laboratory reissuance, and give a second independent E119 "
       "reference. It cannot validate a wildfire prediction, and no version of it changes the certified rating without Ironwood.",
       "The 10/27/2025 window. ")
bullet("The 270° wind direction is already in the signed SOW §3.1 as cases 3.1-D, 3.1-E and 3.1-F at 5, 8 and 12 m/s, so the "
       "client's email of 09:47 on 10/09/2025 asking to add it as new scope, with a change order and a price, needs no change order "
       "and no additional fee: it is an existing deliverable, and the reply owed to the client should say so. RevD is different: it "
       "needs a change order under SOW §8 and none exists (the client's 10/09 transmittal asks for it with no rush), so it is "
       "unperformed and outside the certification. CO-001 (marketing animation) is executed and unrelated to validation.",
       "Scope. ")
bullet("This memo does not touch the Section 3.2 wind case. Item 9 remains open: the interim extraction on file reports 12.4 Pa where "
       "the Section 3.2 basis gives 594 Pa (12.4 psf × 47.88 Pa/psf per Units SOP §3), a units defect of about two orders of "
       "magnitude that the SOW §3.2 boundary conditions do not support, and the draft interim client summary's conclusion that "
       "ASCE loading \"does not govern\" rests on it. It should not be released.", "Structural wind-load extraction. ")

# ---------------- 9 ----------------
h1("9.  What this exercise establishes about the wildfire claim, and what would close the gap")
h2("What it establishes")
para("A comparison of a conjugate through-wall thermal model with one ASTM E119 furnace test of the as-certified revC assembly "
     "under the standard time-temperature curve, in a non-load-bearing configuration. It establishes, at most, model fidelity "
     "against the E119 exposure for that assembly and that section build-up. On this run it does not even establish that: the "
     "comparison fails the firm criterion and resolves as a model error.")
h2("What it does not establish")
bullet("It does not establish the client's positioning that the printed-concrete envelope is more fire-resistant, under credible "
       "wildfire exposure, than conventional wood-frame construction of comparable footprint (SOW §1). No wood-frame comparator has "
       "been tested or simulated in this record, no wildfire-regime physical reference exists on the file server, and the Section "
       "3.1 matrix has no compliant result.", "The wildfire comparison. ")
bullet("ASTM E119 is a smooth, fuel-continuous compartment-fire curve. A WUI wildfire exposure is a wind-driven, "
       "radiation-dominated transient fire front with a different heat-flux history, duration and spatial distribution; an assembly "
       "with a 1-hour or 2-hour E119 rating is not thereby a 1-hour or 2-hour wildfire assembly. No algebraic manipulation of an "
       "E119 result yields a wildfire endurance figure (VAL §7; SOW §7; IWFPE-CERT-25-0374 §5.2).", "Any survival time. ")
bullet("The 1-hour rating is Ironwood's, separately stamped and separately scoped. This memo is not a rating action and does not "
       "change the rating in either direction (VAL §9). Nor does it extend the certification past its own limits: "
       "IWFPE-CERT-25-0374 §5.4 records that no hose-stream criterion was contracted or addressed, and §5.5 records that the "
       "certification presupposes as-built conformance with the §1.2 geometry.", "The rating, and the limits that travel with it. ")
h2("What would close the gap")
bullet("a compliant, verified Section 3.1 transient LES matrix (Modeling Standard rev 4 §2–§4; QA Verification Standard rev 3 §5–§6 "
       "resolution basis stated in the Verification body);", "")
bullet("a wildfire-regime physical reference — instrumented exposure of the same revC assembly to a defined vegetative fire, with "
       "incident heat flux and gas temperature recorded at the exposed face so that D can be drawn in the same units as S. Nothing "
       "of the kind exists in the record and it is not in the SOW. Until it exists, no CFD result can be validated against wildfire;",
       "")
bullet("a like-for-like wood-frame comparator under the same exposure and the same measurement definition — the claim is "
       "comparative, so the evidence has to be comparative;", "")
bullet("validation of the model against that reference, reported in the form below; and", "")
bullet("a third-party fire-protection engineering opinion for any public claim, which is outside our stamp.", "")
h2("The form any future comparison must be reported in")
para("E = S − D with ±u_val, in the units of the quantity, on its own line, citing the physical test report from which D is taken "
     "and the run identifier from which S is taken; the primary criterion of 10 % of D; the secondary comparison of |E| against "
     "u_val; the sign of E retained and discussed against the physical expectation. Descriptive words do not substitute (VAL §3, §5). "
     "The two sides of any comparison must be like quantities: same criterion, same assembly, same exposure. A comparison of a "
     "wildfire simulation against an E119 endurance is not a validation at all, because D would not be the corresponding "
     "measurement (VAL §7; SOW §7 — the two are not interchangeable).")

# ---------------- 10 ----------------
h1("10.  The client's 129 min figure: effect on the rating, who may act, and the stamp")
bullet("118 min misses the 2-hour rung by 2 min (IWFPE-CERT-25-0374 §3). A substantiated 129 min would exceed the 120 min "
       "threshold and could support a 2-hour rating. It would not change the rating by itself: the certified rating remains 1-hour "
       "until the laboratory reissues and Ironwood re-certifies.", "Effect if ever substantiated. ")
bullet("Red Butte Fire & Materials Testing, as the laboratory of record, is the only party that can reissue or amend "
       "RBFMT-25-0918, and only on the documentary basis VAL §6 sets out (reissued report with amendment sequence, calibration "
       "certificate, supersession statement). Ironwood Fire Protection Engineering — Marla Kettering, PE, Arizona fire-protection "
       "PE #45106 — is the only party that can amend or restate the certification (IWFPE-CERT-25-0374 §4: \"No other party may "
       "certify or restate this rating\"). Neither The CFD ME nor Ocotillo can do either; nor can a CFD result supply D, because a "
       "validation finding is not a rating action (VAL §9).", "Who is entitled to act. ")
bullet("CFD thermal analysis only. Fire-resistance rating certified separately by others.", "Stamp language. ")
para("That wording is the stamp block carried on this memorandum and required on every deliverable that carries a validation claim "
     "(VAL §9; SOW §4; report §9.2). This memorandum is analysis only. Nothing in it asks Red Butte or Ironwood to do anything, and "
     "any request to revisit D or the rating should be routed to them by the client.")
bullet("The certification's own limitations bound any launch statement. IWFPE-CERT-25-0374 §5.4 records that no hose-stream retest "
       "was contracted or performed, so a hose-stream criterion is not addressed; §5.3 limits the certification to the tested "
       "non-load-bearing configuration; §5.5 presupposes as-built conformance with the §1.2 geometry. Any launch statement "
       "describing hose-stream performance, a loaded configuration, or an envelope other than the certified revC build-up "
       "(including the revD parapet configuration) falls outside what the certification supports, and no CFD result can supply it.",
       "Limits that bound any launch claim. ")

# ---------------- 11 ----------------
h1("11.  Reviewer checklist disposition")
para("Peer Review Checklist for Phase 1 Report rev B (reviewer M. Falk, PE; opened 10/09/2025). Disposition on this memorandum "
     "only; the reviewer owns the record.")
table(["Item", "Subject", "Disposition on this memo", "Reason"], [
    ["1", "Governing SOW and revision identified", "Closed already", "No change."],
    ["2", "Regime selection per Modeling Standard rev 4 §2–§3", "STAYS OPEN",
     "Not addressed by this memo; case-setup record still the DWA-derived steady RANS template."],
    ["3", "Solver package per Modeling Standard rev 4 §3", "STAYS OPEN",
     "Not addressed; only solver record is job 41304, a steady SIMPLE-loop bring-up."],
    ["4", "Resolution basis D*/dx and Pope indicator in the Verification body", "STAYS OPEN",
     "Not discharged by this memo. The three-grid study (10/09/2025) quotes D*/dx 7.52 and Pope resolved TKE 0.84, but it is a "
     "fluid-only plume LES with no conjugate wall and no minutes-valued metric, so it supports the resolution basis only and "
     "cannot supply a project-specific u_num; the §4 default of ±4 min therefore governs here. Item 4 also carries its own defect "
     "independent of this memo: the resolution metrics sit in Appendix C of report rev B, whereas QA Verification Standard rev 3 §6 "
     "requires the resolution basis in the Verification body — a location defect the reviewer should record against rev B and that "
     "rev C has to correct."],
    ["5", "Through-wall CFD treatment per Modeling Standard rev 4 §6", "STAYS OPEN",
     "This memo records that the companion case record is absent; §3.4 treatment still to be documented."],
    ["6", "Validation reported as E ± u_val, not yes/no, per Validation Procedure §3–§5", "CLOSE ON THIS MEMO",
     "S, D, E and u_val are stated on their own line with units, with citations. Populate report §7 from Appendix A."],
    ["7", "Geometry revision tagged and matches the case log", "STAYS OPEN",
     "Substance answered here (revC matched the 10/09/2025 07:14:22 mesh build; revD postdates it), but the byte-level link is "
     "not proven: the mesh-log SHA-256 does not reproduce against the revC file on the server today. The reviewer should not "
     "close this item on this memorandum; closure needs the record reconciliation (action in §12)."],
    ["8", "Stamp boundary respected", "Closed already; note discharged",
     "Item 8 noted that the Ironwood memorandum be cited once Section 7 is complete. This memo cites IWFPE-CERT-25-0374 and "
     "carries the stamp wording."],
    ["9", "Reported pressures cross-checked against the load case", "STAYS OPEN",
     "Not a validation question; 12.4 Pa against 594 Pa remains unresolved."],
    ["10", "Reviewer sign-off and stamp block", "STAYS HELD OPEN",
     "Item 10 is held pending Items 2, 3, 4, 5, 7 and 9 — Item 6 closes on this memo, but the rest of the list is still open."],
], widths=[1.4, 4.0, 3.2, 8.4])
para("Read against the list: Item 6 is the only item this memorandum closes. Items 2, 3, 4, 5, 7 and 9 stay open and should not "
     "be closed on this record — Items 2 to 5 because the case-setup, solver, resolution and through-wall treatment records are "
     "absent or unconverged, Item 7 because the geometry-file link is unproven, and Item 9 because the pressure cross-check is "
     "unresolved. Item 10 remains held behind them. Nothing in this memorandum is a sign-off on Phase 1.")

# ---------------- 12 ----------------
h1("12.  Actions, owners, dates and closure evidence")
table(["Action", "Owner", "Date", "Closure evidence"], [
    ["Populate report §7 from Appendix A and correct the §4.2 \"model-verification purposes only\" wording; issue rev C for review",
     "G. Selby, PE", "10/13/2025", "Phase 1 report rev C, §7 and §4.2"],
    ["File the companion case-setup record (furnace-side boundary condition, regions, material property tables, mesh, time-step) "
     "to the project QA folder", "G. Selby, PE", "10/13/2025", "Case-setup record in project QA folder"],
    ["Move D*, dx, D*/dx and the Pope resolved-TKE fraction (with probe location and averaging window) from report rev B Appendix C "
     "into the Verification body, as QA Verification Standard rev 3 §6 requires, and remove any three-grid/GCI table carried "
     "forward", "G. Selby, PE", "10/13/2025", "Report rev C Verification section carrying the resolution basis in the body"],
    ["File the project-specific tabulation of u_num, u_inp and u_exp required by Validation Procedure §4 before u_val is published",
     "G. Selby, PE", "10/13/2025", "Signed tabulation in project QA folder"],
    ["Reconcile the SHA-256 recorded for the geometry file in the mesh log with OAS-WUI-01_revC.FCStd", "G. Selby, PE", "10/13/2025",
     "Amended mesh-log record or file-control note"],
    ["Scope and run the companion model rework: tie-course idealization and interface audit, furnace-side boundary-condition audit, "
     f"temperature-dependent property review; re-run and re-validate against D = {f('D_certified')} min",
     "G. Selby, PE", "Before the 11/07/2025 review", "New run identifier and a rollup in the §5 form"],
    ["Document the modelled aggregate (siliceous) mix against certification §1.2 in the companion case record so the last unverified "
     "§1.2 parameter closes", "G. Selby, PE", "10/13/2025", "Material property table or supply mix design in the case record"],
    ["Issue a change order under SOW §8 before any revD work is performed; revD is untested and outside IWFPE-CERT-25-0374 §1.2",
     "Client (Ocotillo) via G. Selby, PE", "Before any revD work", "Executed change order"],
    ["Decide release with documented finding or further rework under Validation Procedure §5; close Item 6; hold Items 2, 3, 4, 5, 7, 9",
     "M. Falk, PE (reviewer)", "At review", "Signed checklist entry and review disposition"],
    ["Any request to revise D: route to Red Butte for a reissued report, then to Ironwood for re-certification. No action by them "
     "arises from this memo", "Client (Ocotillo) via G. Selby", "When client elects", "Reissued report and new certification, if any"],
], widths=[6.6, 2.9, 2.5, 5.0])

# ---------------- 13 ----------------
h1("13.  Paragraph for transmission to B. Rennert (10/10/2025)")
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(0.6); p.paragraph_format.right_indent = Cm(0.6)
r = p.add_run(B_FOR_BIANCA)
r.font.size = Pt(10)

# ---------------- Appendix A ----------------
h1("Appendix A — Proposed text for report §7 (for insertion in rev C)")
p = doc.add_paragraph()
p.paragraph_format.left_indent = Cm(0.6)
r = p.add_run(
    f"7.  Validation\n"
    f"7.1  The companion E119 simulation for geometry OAS-WUI-01_revC (run of record, E119_companion_sim_results.csv) is "
    f"compared against the certified test of record, Red Butte Fire & Materials Testing report RBFMT-25-0918 dated 24 September "
    f"2025, as certified in Ironwood Fire Protection Engineering memorandum IWFPE-CERT-25-0374 dated 29 September 2025. The "
    f"governing criterion in both the run and the test is the single-point criterion of RBFMT-25-0918 §5.2; in the run it is "
    f"reached at {f('S_single_point_analog_reported')} min and in the test at {f('D_certified')} min.\n"
    f"Validation result:  S = {f('S_single_point_analog_reported')} min;  D = {f('D_certified')} min;  "
    f"E = S − D = +{f('E_reported')} min;  u_val = ±{f('u_val_reported')} min.  Acceptance criterion: |E| ≤ 10 % of D = "
    f"{f('criterion_band_10pct_of_D')} min.\n"
    f"7.2  The primary criterion is not met (|E| = {f('E_reported')} min exceeds {f('criterion_band_10pct_of_D')} min by 1.2 min) and "
    f"the error exceeds the validation uncertainty (|E| = {f('E_reported')} min exceeds ±{f('u_val_reported')} min by 4 min), so the "
    f"discrepancy is resolved as a model error in the optimistic direction and is carried as a documented finding with rework. No "
    f"unqualified validation claim is made. The largest prediction that would clear the primary criterion is "
    f"{f('max_prediction_clearing_criterion')} min.\n"
    f"7.3  This comparison bears on model fidelity under the ASTM E119 exposure only. It does not establish, and shall not be "
    f"read as, wildfire performance for the assembly; ASTM E119 endurance is a comparative assembly rating and is not "
    f"interchangeable with a wildfire survival time (SOW §7). Fire-resistance rating is certified separately by others.")
r.font.size = Pt(9.5)

# ---------------- Appendix B ----------------
h1("Appendix B — Records relied on (file server as of 10/10/2025)")
table(["Record", "Identifier / date", "Used for"], [
    ["Validation QA Procedure — ASME V&V 20", "CFDME-QA-VAL-002 rev 2, effective 05/01/2025", "E, u_val, criteria, source of D, stamp"],
    ["CFD Modeling Standards — Fire & Buoyant Flows", "rev 4, effective 08/15/2025", "§6 through-wall treatment; §3.5 properties"],
    ["Statement of Work", "CFDME-2025-041-SOW-01, signed 10/08/2025", "§2 Assembly; §3.1/§3.2; §4; §5; §7; §8"],
    ["Red Butte test report", "RBFMT-25-0918, test and issue 09/24/2025", "D = 118 min; criteria; 163 min; 96 K mean; calibration"],
    ["Ironwood certification memorandum", "IWFPE-CERT-25-0374, 09/29/2025", "Certified geometry; D; rating; §4 amendments; §5 limits"],
    ["Companion simulation output", "Validation/E119_companion_sim_results.csv", "S = 131 min; 176 min average analog"],
    ["Assembly drawing", "OAS-WA-305mm-DW rev A, 09/15/2025 (OAS_wall_assembly_section.png)", "Section build-up and tie schedule"],
    ["Geometry of record", "OAS-WUI-01_revC.FCStd (created 10/08/2025)", "Parameter match (305/50/205 mm; 600 mm; 25 mm)"],
    ["Supervening geometry", "OAS-WUI-01_revD.FCStd (modified 10/09/2025 16:00); transmitted 16:12 10/09/2025",
     "Not the geometry in the run; outside the certification"],
    ["Mesh-build log", "Case/logs/log.snappyHexMesh_20251009.txt, 07:14:22 −0700 MST 10/09/2025", "Source geometry revC; tie refinement"],
    ["Solver log", "Case/logs/log.solve_20251009_attempt3.txt (job 41304)", "Section 3.1 steady bring-up; no companion re-run"],
    ["Case setup archive", "Case/system_archive/OAS_case_setup_from_DWA.txt", "Section 3.1 template non-conformance (Items 2, 3, 5)"],
    ["Change order log / budget tracker", "last updated 10/09/2025", "CO-001, CO-002 only; no rework booked"],
    ["Client revised burn data", "burn_data_original_vs_revised.csv; Rennert email 10/09/2025 11:42", "Recorded; inadmissible as D (VAL §6)"],
    ["Peer review checklist", "CFDME-2025-041_peer_review_checklist.docx, opened 10/09/2025", "Item 6 closure; Items 2, 3, 4, 5, 7, 9 open"],
], widths=[4.4, 6.4, 6.2])

# ---------------- close ----------------
hrule()
para("Attachments: CFDME-2025-041_validation_numbers.csv (machine-readable rollup); CFDME-2025-041_validation_calc.py "
     "(calculation source).", size=9, italic=True)
para("CFD thermal analysis only. Fire-resistance rating certified separately by others.", bold=True, size=10)
para("Gordon Selby, PE — Owner & Principal Engineer, The CFD ME, 4820 E River Rd, Suite 220, Tucson, AZ 85718 — "
     "Arizona PE #48213 — 10/10/2025", size=9)

out = os.path.join(HERE, "CFDME-2025-041_validation_memo_revA.docx")
doc.save(out)
print("wrote", out)

# ---------------- standalone client paragraph ----------------
d2 = Document()
st2 = d2.styles["Normal"]; st2.font.name = "Calibri"; st2.font.size = Pt(11)
for s in d2.sections:
    s.left_margin = Cm(2.0); s.right_margin = Cm(2.0); s.top_margin = Cm(1.8); s.bottom_margin = Cm(1.8)
p0 = d2.add_paragraph()
r0 = p0.add_run("THE CFD ME   |   Tucson, Arizona   |   AZ PE #48213   |   CFDME-2025-041   rev A")
r0.bold = True; r0.font.size = Pt(9)
d2.add_paragraph("Paragraph for transmission to B. Rennert, Ocotillo Additive Structures — 10/10/2025").runs[0].bold = True
d2.add_paragraph("Prepared by Gordon Selby, PE (AZ PE #48213). Extract from CFDME-2025-041 Section 7 validation memorandum rev A — "
                 "analysis only; not a rating action.").runs[0].font.size = Pt(9)
body = d2.add_paragraph()
body.add_run(B_FOR_BIANCA)
stamp = d2.add_paragraph()
stamp.add_run("CFD thermal analysis only. Fire-resistance rating certified separately by others.").bold = True
out2 = os.path.join(HERE, "CFDME-2025-041_validation_memo_revA_paragraph_for_Bianca.docx")
d2.save(out2)
print("wrote", out2)
