#!/usr/bin/env python3
"""Builds the CFDME-2025-041 E119 companion-simulation validation memo (Word).
All values are computed by / are consistent with CFDME-2025-041_E119_validation_calcs.py."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()
st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(10.5)
for s in doc.sections:
    s.top_margin = s.bottom_margin = Inches(0.8)
    s.left_margin = s.right_margin = Inches(0.9)

def H(text, size=13, space_before=10):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text); r.bold = True; r.font.size = Pt(size)
    return p

def P(text, bold=False, italic=False, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text); r.bold = bold; r.italic = italic
    return p

def B(text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    p.add_run(text)
    return p

def table(rows, widths=None, header=True):
    t = doc.add_table(rows=0, cols=len(rows[0]))
    t.style = 'Table Grid'
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, val in enumerate(row):
            cells[j].text = ''
            para = cells[j].paragraphs[0]
            para.paragraph_format.space_after = Pt(2)
            r = para.add_run(str(val))
            r.font.size = Pt(9.5)
            if header and i == 0:
                r.bold = True
    if widths:
        for j, w in enumerate(widths):
            for row in t.rows:
                row.cells[j].width = Inches(w)
    return t

# ---------------- header block ----------------
t = doc.add_table(rows=1, cols=1)
t.style = 'Table Grid'
c = t.rows[0].cells[0]
c.text = ''
p0 = c.paragraphs[0]
r = p0.add_run('THE CFD ME   |   Tucson, Arizona   |   AZ PE #48213   |   Project CFDME-2025-041   |   Validation Memo   |   rev A   |   Issued 10/10/2025')
r.bold = True; r.font.size = Pt(10)
doc.add_paragraph()

rows = [
 ['To:', 'Marguerite Falk, PE (AZ PE #42798) — Technical Director & Reviewing Engineer, The CFD ME'],
 ['From:', 'Gordon Selby, PE (AZ PE #48213) — Owner & Principal Engineer, The CFD ME'],
 ['Date:', '10/10/2025'],
 ['Subject:', 'E119 companion simulation — validation rollup against the certified Red Butte E119 test (SOW deliverable: Phase 1 Report rev B, Section 7)'],
 ['Project:', 'CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1 (Client: Ocotillo Additive Structures)'],
 ['Governs:', 'CFDME-QA-VAL-002, Validation QA Procedure rev 2 (ASME V&V 20-based), effective 05/01/2025'],
]
t = table([['Field','Entry']]+rows, widths=[0.9,5.9], header=False)

# ---------------- 1. Purpose ----------------
H('1.  Purpose and direct answers')
P('This memo reports the validation status of the E119 companion simulation (the through-wall conjugate thermal run '
  'of the Ocotillo wall assembly) against the certified ASTM E119 fire-endurance test of record, in the form required '
  'by CFDME-QA-VAL-002 rev 2 (Sections 3-6): a signed model error E with its validation uncertainty u_val, compared '
  'against the firm acceptance criterion, in that order. It also answers Bianca Rennert\'s 10/09/2025 request that the '
  'simulation be described as "validated against the certified test" in launch materials.')
P('The short answers, each supported in the sections cited:', bold=True)
B('Is the assembly in the run the one the certification covers? Yes \u2014 the run is on OAS-WUI-01_revC, and every '
  'tabulated certified-geometry parameter of Ironwood certification IWFPE-CERT-25-0374 Section 1.2 matches the run '
  'geometry as dimensioned on drawing OAS-WA-305mm-DW. Evidence chain in Section 3.')
B('Governing criterion and time: the E119 single-point unexposed-face temperature-rise criterion, 181 \u00b0C rise above '
  'the initial unexposed-face temperature of 21.0 \u00b0C. It is reached at 131 min in the companion run and was reached at '
  '118 min in the test (Sections 4 and 5).')
B('Does the Section 7 stub prediction stand? Yes. The stub value S = 131 min is confirmed by the run output '
  '(interpolated crossing at 130.94 min, reported to the nearest minute as 131 min, Section 5.1).')
B('Experimental value adopted: D = 118 min, the single-point endurance of the test report of record, '
  'Red Butte RBFMT-25-0918, issued 09/24/2025 (Section 4 of this memo).')
B('Disposition on the client-amended figure of 129 min: inadmissible as D. It may not be used in any validation '
  'rollup (Section 7).')
B('Error: E = S \u2212 D = +13 min (simulation over-predicts endurance). |E| = 13 min.')
B('Acceptance criterion: |E| \u2264 10% of D = 11.8 min. |E| = 13 min EXCEEDS the criterion \u2014 the comparison is NOT accepted.')
B('Validation uncertainty: u_val = \u00b19 min (u_num \u00b14 min, u_inp \u00b16 min, u_exp \u00b15 min, root-sum-square 8.77 min). '
  '|E| = 13 min EXCEEDS u_val, so the discrepancy is a resolved model error and an actionable finding, not measurement scatter.')
B('Largest prediction that would have cleared the criterion: S = 129.8 min (i.e., any S \u2264 129.8 min; a prediction of '
  '130 min would fail). Section 9.4.')
B('The simulation is NOT validated against the certified test, and the word "validated" must not be used for it in '
  'launch materials (Sections 10 and 12).')

H('2.  Record reviewed (and status of each document)', space_before=12)
P('All findings below rest on the documents on the file server as of 10/10/2025. No new runs, tests, or third-party '
  'actions are available or assumed; nothing is requested of Red Butte or Ironwood in this memo.')
table([
 ['Document', 'Role in this memo'],
 ['Validation/E119_companion_sim_results.csv (run of record; tags geometry OAS-WUI-01_revC)', 'Companion run "as it stands" \u2014 source of S'],
 ['Validation/RedButte_E119_test_report_20250924.pdf, RBFMT-25-0918 (09/24/2025)', 'Test report of record \u2014 source of D (governing)'],
 ['Validation/Ironwood_certification_memo_20250929.pdf, IWFPE-CERT-25-0374 (09/29/2025)', 'Certification of record \u2014 scope, geometry table, who may act on the rating'],
 ['Geometry/OAS_wall_assembly_section.png (drawing OAS-WA-305mm-DW, rev A, 09/15/2025; "not to scale, key dimensions labelled")', 'Dimensioned assembly drawing \u2014 geometry evidence'],
 ['Geometry/OAS-WUI-01_revC.FCStd; Case/logs/log.snappyHexMesh_20251009.txt (mesh build 10/09/2025, 07:14\u201310:27 MST; geometry export 10/08/2025 16:42 MST)', 'Geometry of record for the run and the mesh/tag cross-check'],
 ['Correspondence/20251009_Buckhalter_geometry_revD.eml (transmitted 10/09/2025 16:12 MST) and OAS-WUI-01_revD.FCStd', 'Shows revD arrived after the run/mesh of record; revD is not certified'],
 ['Correspondence/20251009_Rennert_revised_burn_data.eml + Validation/burn_data_original_vs_revised.csv', 'Client-amended D = 129 min \u2014 REJECTED as the reference value (procedure Section 6)'],
 ['Firm/QA/CFDME_Validation_Procedure_rev2.pdf (CFDME-QA-VAL-002)', 'Governing procedure for this rollup'],
 ['Firm/Standards/CFDME_Modeling_Standards_Fire_rev4.pdf (esp. Section 6); Firm/Standards/CFDME_Standards_Digest_rev1.pdf (ASTM E119, ASME V&V 20, E119-vs-WUI note)', 'Through-wall treatment requirements; criteria; scope limits'],
 ['SOW CFDME-2025-041-SOW-01 (signed 10/08/2025); scoping memo 10/08/2025; Phase 1 report rev B (draft); peer review checklist (opened 10/09/2025)', 'Scope, schedule, deliverable under review, reviewer items'],
 ['Documents superseded or out of scope for this rollup: DWA validation memo rev 1 (11/15/2024, CFDME-2024-018 \u2014 different project/method), the 10/09 second-direction and proposal email threads (no scope change), and all pre-10/09 drafts of the burn data', 'Not used as authority'],
], widths=[3.7,3.1])

H('3.  Is the assembly in the run the assembly the certification covers?', space_before=12)
P('3.1  Evidence chain. The answer is yes, and it rests on the following chain of project records:')
B('(1) The companion run of record is tagged to geometry OAS-WUI-01_revC (run header: "E119 furnace exposure of '
  'Ocotillo wall assembly (OAS-WUI-01_revC)"). The project case-build record of that morning (log.snappyHexMesh_'
  '20251009.txt, 07:14\u201310:27 MST) identifies the revC export of 10/08/2025 16:42 MST as the geometry of record; '
  'no other revision existed in the project record at that time.')
B('(2) The client transmitted geometry revD, which adds a 610 mm hollow parapet above the wall (total height 3355 mm, '
  '50 mm coping cap, 25 mm drip overhang), at 10/09/2025 16:12 MST \u2014 after the run and mesh of record. The companion '
  'run therefore cannot be on revD, and revD is not certified.')
B('(3) The dimensioned assembly drawing (OAS-WA-305mm-DW, rev A, 09/15/2025) carries the drawing-side identifier for '
  'the same physical wall as the engineering geometry of record revC (per rev B Section 3.5 and scoping memo Section 6).')
B('The drawing on file is an image-only figure (matplotlib PNG, no machine-readable text layer); its label text '
  'cannot be read by a text-extraction tool. Its dimension content is corroborated by two text-readable records '
  'that restate it: scoping memo Section 6 (Wall Assembly Note: two 50 mm leaves, 205 mm open-air cavity, 305 mm '
  'overall, 9-gauge/3.8 mm galvanized truss ties, 25 mm embedment, per the same drawing) and Phase 1 report rev B '
  'Sections 3.4\u20133.5. Item (4) below is drawn from those corroborating records together with the drawing.')
B('(4) Line-by-line, the drawn/run geometry matches every tabulated certified parameter of Ironwood IWFPE-CERT-25-0374 '
  'Section 1.2, including its statement that any deviation from the tabulated geometry places the assembly outside '
  'the scope of the certification:')
table([
 ['Certified parameter (Ironwood Section 1.2)', 'Certification states', 'Dimensioned drawing / run geometry (OAS-WA-305mm-DW, revC)', 'Match'],
 ['Leaf', 'Two printed leaves, 50 mm each, siliceous aggregate', 'Outer and inner printed leaves 50 mm each, siliceous-aggregate concrete', 'YES'],
 ['Cavity', '205 mm, open air, no insulation', 'Air cavity 205 mm, "unfilled, open, no insulation"', 'YES'],
 ['Overall thickness', '305 mm', 'Overall assembly 50 + 205 + 50 = 305 mm', 'YES'],
 ['Ties', 'Truss-type, galvanized steel, 9 gauge (3.8 mm), 600 mm o.c.', 'Truss-type galvanized steel ties, 9 gauge (3.8 mm), vertical spacing 600 mm o.c.', 'YES'],
 ['Tie embedment', '25 mm into each leaf', '25 mm embedment each leaf', 'YES'],
], widths=[1.9,1.8,2.4,0.55])
B('(5) One item is NOT established by the records on file: the modeled panel extent of the companion run. The Red '
  'Butte specimen was 3050 mm \u00d7 3050 mm (test report Section 2); no companion-run mesh log or domain record is on '
  'file, so the run\u2019s modeled extent cannot be confirmed from the record. This is logged below as an open item for '
  'the geometric-idealization audit (Section 10). It does not affect the assembly match above: every certified '
  'construction parameter is cross-sectional, and specimen footprint is not among the certified parameters.')
P('Conclusion: the assembly in the companion run is the certified assembly. Nothing in the run, the drawing, or the '
  'geometry of record deviates from the certification scope statement.', bold=True)

H('4.  The experiment \u2014 governing criterion, and the time it is reached', space_before=12)
P('Red Butte RBFMT-25-0918, issued 09/24/2025, is the test report of record. It monitored the two ASTM E119 '
  'unexposed-face thermal-transmission criteria, both measured as temperature rise above the initial unexposed-face '
  'temperature of 21.0 \u00b0C:')
B('Average criterion: 139 \u00b0C rise on the arithmetic mean of nine thermocouples. Reached at 163 min.')
B('Single-point criterion: 181 \u00b0C rise at any single thermocouple. Reached at 118 min, at TC-6, located over a tie '
  'course. The reported endurance for the thermal-transmission criteria is the earlier of the two, so the single-point '
  'criterion governs, and it governs at 118 min (test Sections 5.1\u20135.2).')
B('At the governing instant the nine-point mean rise stood at approximately 96 \u00b0C, so the governing point (TC-6) '
  'sat 181 \u00b0C \u2212 96 \u00b0C = 85 \u00b0C above the nine-point mean. The test laboratory attributes this to the galvanized '
  'truss tie thermal bridge at the TC-6 location, which is the expected E119 behavior for a metal-tied cavity assembly.')
B('The 2-minute short-fall: Ironwood certification IWFPE-CERT-25-0374 certifies the assembly at 1 hour (60 min); it '
  'notes an endurance of 118 min against the 120 min rung, falling 2 min short of a 2-hour (120 min) claim.')

H('5.  The prediction \u2014 the companion run as it stands', space_before=12)
P('5.1  Crossing times from the run. The run output the unexposed-surface mean and maximum temperatures over '
  '0\u2013180 min of ASTM E119 exposure (initial unexposed-face temperature 21.0 \u00b0C, matching the test). The criteria are '
  'crossing times of the temperature-rise histories, not the sampled instants that happen to straddle them; both were '
  'obtained by linear interpolation between samples and are reported to the nearest minute:')
B('Single-point criterion (181 \u00b0C rise, i.e., 202.0 \u00b0C on the maximum node): crossed at 131 min '
  '(interpolated 130.94 min). This is the governing criterion, and it is the earlier of the two in the run as well.')
B('Average criterion (139 \u00b0C rise, i.e., 160.0 \u00b0C on the nine-point mean analog): crossed at 176 min '
  '(interpolated 176.10 min).')
B('At the governing minute (131 min) the run shows a maximum rise of 181.1 \u00b0C above a nine-point mean rise of '
  '89.9 \u00b0C \u2014 the governing point sits 181.1 \u00b0C \u2212 89.9 \u00b0C \u2248 91 \u00b0C above the mean, at the tie-course node.')
P('5.2  Does the Section 7 stub stand? Yes. The stub was read directly from Reports/'
  'CFDME-2025-041_Phase1_report_revB.docx, Section 7, which reads in full: "(To be completed. Companion simulation '
  'predicts S = 131 min for the ASTM E119 exposure; validation memo forthcoming.)" Under the governing definition, '
  'S is the governing crossing time of the run of record (the earlier of the two E119 criteria), recomputed by '
  'linear interpolation of the run CSV at 130.94 min, i.e., 131 min. That recomputed value governs, because it is '
  'taken from the as-run record under the procedure\'s definition of S. The stub\'s stated 131 min matches it '
  'exactly, so the stub prediction stands and may be carried into Section 7 as S = 131 min. The client\'s 10/09/2025 '
  'attribution of "131 min" to the simulation (Rennert email) is consistent but is a transmittal claim, not '
  'evidence, and carries no weight in the determination. Section 7 must carry the E \u00b1 u_val rollup of Section 6 '
  'beside the prediction; the bare number is not the reporting form.', bold=True)

H('6.  Validation rollup (procedure CFDME-QA-VAL-002 rev 2, Sections 3\u20135)', space_before=12)
P('The quantity of interest is the governing ASTM E119 endurance: the elapsed time to the earlier of the two '
  'unexposed-face thermal-transmission criteria. The rollup is stated in the required order \u2014 S, D, E, u_val, '
  'criterion, outcome:')
table([
 ['Symbol', 'Value', 'Source'],
 ['S (simulation prediction)', '131 min', 'Companion run of record, single-point crossing (Section 5.1)'],
 ['D (experimental value)', '118 min', 'Red Butte RBFMT-25-0918 of record, single-point endurance (Section 4)'],
 ['E = S \u2212 D', '+13 min', 'Signed model error: the simulation over-predicts endurance'],
 ['|E|', '13 min', 'Absolute model error'],
 ['Acceptance criterion', '10% of D = 11.8 min', 'Firm criterion, |E| \u2264 10% of D'],
 ['Outcome vs. criterion', '|E| = 13 min EXCEEDS 11.8 min', 'Comparison NOT accepted; the model is not validated'],
 ['u_val', '\u00b19 min', 'Root-sum-square of the three components below (8.77 min)'],
 ['Outcome vs. u_val', '|E| = 13 min EXCEEDS 9 min', 'Resolved model error \u2014 an actionable finding, not measurement scatter'],
], widths=[1.6,2.4,3.0])

P('6.1  Uncertainty components. A project-specific tabulation is recorded here per procedure Section 4 (its '
   'requirement that any project-specific values be recorded before u_val is published). No project-specific study '
   'exists for the companion run, so the firm defaults are adopted and recorded with their basis:')
table([
 ['Component', 'Value', 'Basis for adoption'],
 ['u_num', '\u00b14 min', 'Firm default for this class of conjugate thermal problem. No project-specific numerical study '
  'exists for the companion run: the three-grid study on file is a fluid-only plume-resolution study (wildfire '
  'sub-domain, no conjugate solid regions) and supports no u_num for the E119 companion. A companion-specific '
  'discretization study is called for in Section 10.'],
 ['u_inp', '\u00b16 min', 'Firm default; solid properties are the firm reference values for siliceous-aggregate printed '
  'concrete and galvanized steel (Modeling Standard rev 4 Appendix A) and the as-tested construction (siliceous '
  'aggregate, siliceous-mix designation) is documented by the test laboratory. The through-wall idealization is '
  'nonetheless under review (checklist item 5), so the boundary-condition/material-property audit in Section 10 must '
  'confirm or substitute this component before any future u_val is published.'],
 ['u_exp', '\u00b15 min', 'Firm default for calibrated Type-K thermocouples of the class used in ASTM E119 furnace work.'],
 ['u_val = \u221a(u_num\u00b2 + u_inp\u00b2 + u_exp\u00b2)', '\u00b19 min', '\u221a(16 + 36 + 25) = \u221a77 = 8.77 min, reported to one significant digit as \u00b19 min.'],
], widths=[1.5,0.9,4.6])
P('The outcome does not depend on the component judgments above: even if u_val were grown enough to absorb the '
  'entire 13 min discrepancy, the acceptance criterion of 11.8 min would still fail. The failure is against the '
  'criterion itself, not only against the noise floor.')

H('7.  The client-amended figure of 129 min \u2014 disposition', space_before=12)
P('Bianca Rennert (VP Product Marketing, Ocotillo) proposed on 10/09/2025 a "post-test calibration correction" that '
  'puts the single-point endurance at 129 min (burn_data_original_vs_revised.csv), and asked that the simulation be '
  'described as "validated against the certified test" in launch materials.')
P('Disposition: the amended figure is INADMISSIBLE as the reference value D.', bold=True)
B('Procedure Section 6 governs: client-amended D is inadmissible unless the testing laboratory of record reissues '
  'the report with an amendment sequence, the amendment is supported by a calibration certificate from the '
  'calibration laboratory, and the reissued report bears an explicit supersede statement for the earlier issue. None '
  'of the three exists: the Red Butte report of record (09/24/2025) reports 118 min, its thermocouple calibration '
  'certificates are stated to be in force, and no reissued report is on file. The amendment originates with the '
  'client and its thermocouple vendor, not with the laboratory.')
B('The figure is retained only as correspondence. It does not enter the rollup in Section 6, and the stated purpose '
  '\u2014 aligning the test value with the simulation \u2014 is a comparison of a claim to a claim, which the procedure does not '
  'permit: adoption would have produced E = 131 min \u2212 129 min = +2 min, |E| = 2 min against a criterion of 12.9 min '
  'and a u_val of \u00b19 min, i.e., a passing rollup. That is precisely why the procedure requires a reissued laboratory '
  'report before D can move, and why the rollup of record remains as stated in Section 6.')
B('A reissued report could, however, legitimately change the rating question: 129 min clears the 120 min rung by '
  '9 min (whereas the test of record at 118 min falls 2 min short). The client remains free to pursue that path with '
  'the laboratory of record; the client cannot substitute its own figure in our rollup, and we are not adopting a '
  'value that would flatter the model.')
B('Who may act on it: only Ironwood Fire Protection Engineering (Marla Kettering, PE, AZ PE #45106) may certify or '
  'restate the rating, and only on the basis of a reissued Red Butte report; IWFPE-CERT-25-0374 Section 4 states no '
  'other party may do so, and any change to the rating requires both the reissued laboratory report and a new '
  'Ironwood certification. If the 129 min figure were ever substantiated that way, the certified rating would move '
  'from 1 hour (60 min) to 2 hours (120 min), and The CFD ME would still have had nothing to do with it: our stamp '
  'boundary is "CFD thermal analysis only. Fire-resistance rating certified separately by others."')

H('8.  Two structural comparisons \u2014 what they say about the model and about where the rework belongs', space_before=12)
P('8.1  Minutes separating the two criteria. In the test, the average criterion was reached 163 min \u2212 118 min = '
  '45 min after the governing single-point criterion. In the companion run it is 176 min \u2212 131 min = 45 min. The '
  'separation is reproduced exactly, to the minute: the model reproduces the relative phasing of the two criteria '
  'with no re-tuning of the tie representation.')
P('8.2  Distance of the governing point above the nine-point mean at governance. At its governing instant, the test '
  'placed the governing point 85 \u00b0C above the nine-point mean (TC-6 at a rise of 181 \u00b0C against a mean rise of '
  'approximately 96 \u00b0C). At its governing minute, the run places the governing point 181.1 \u00b0C \u2212 89.9 \u00b0C \u2248 91 \u00b0C '
  'above the nine-point mean analog. The run therefore produces a tie-course peak about 6 \u00b0C sharper than the measured '
  'one \u2014 the same order of contrast, the same physical localization (a metal-tied thermal bridge projecting above the '
  'distributed mean response).')
P('8.3  What the two comparisons say. Read together, the two comparisons show that the model captures the internal '
  'structure of the through-wall response and misplaces only its absolute timing:', bold=True)
B('The 45-minute separation and the 85 \u00b0C vs. 91 \u00b0C contrast say the embedded truss ties, their embedment in the '
  'leaves, the cavity, and the tie-node localization are represented well enough to reproduce the '
  'relative behavior of the two E119 criteria \u2014 the tie-course bridge leading the distributed mean by the right '
  'interval and by the right margin.')
B('But both crossings arrive late by the same 13 min (118 \u2192 131 min at the tie, and 163 \u2192 176 min on the mean), '
  'with the separation preserved. The error is therefore a uniform lag of the unexposed-surface thermal response \u2014 '
  'the entire simulated unexposed face heats too slowly \u2014 and not a localized misrepresentation of the tie bridge, '
  'the tie schedule, or the mesh pattern.')
P('8.4  Where the rework belongs. A uniform lag of that kind lives in the through-wall path, and the rework belongs '
  'in the through-wall conjugate treatment and its inputs \u2014 Modeling Standards Fire rev 4 Section 6 territory \u2014 not in '
  'the wildfire source term, the plume mesh (D* / dx = 7.5, Pope resolved-fraction 84% on the plume axis), the desert-fire '
  'regime classification, or the wildland surface-fire inputs. The standard itself names this failure mode: Modeling '
  'Standard rev 4 Section 6 records that past casework that failed to refine at the tie\u2013concrete interfaces '
  'underpredicted the single-point temperature rise and thereby overpredicted endurance \u2014 the exact sign and '
  'symptom of the present +13 min error. Specific candidates for the boundary-condition audit, to be resolved in '
  'that order of likelihood:')
B('the temperature-dependent solid properties and mix-design inputs of the printed leaves (firm reference values are '
  'in use; the reference values for concrete, siliceous-aggregate printed concrete, and galvanized steel are the '
  'current basis) and the radiation/convection treatment inside the 205 mm cavity, since the case-setup record on '
  'file for the project still carries the radiation-off, adiabatic-wall parent-case settings rather than the '
  'Section 6-mandated fvDOM/multi-region conjugate topology being documented for the E119 case;')
B('the exposed-face furnace boundary condition (the standard E119 time-temperature curve applied to the run) and '
  'the tie-embedment contact condition at the unexposed leaf;')
B('the undocumented modeled panel extent noted in Section 3.1 (no companion-run domain record is on file against the '
  '3050 mm \u00d7 3050 mm tested specimen) '
  '\u2014 an edge-effect term to be quantified, not assumed away.')
P('8.5  Has any of that rework been started? No. As of 10/10/2025 there is no evidence of it on the record:', bold=True)
B('The project case-setup record still describes the DWA-derived, single-region archive with radiation disabled, '
  'adiabatic walls, no conjugate multi-region entries and constant solid properties (Case/system_archive/'
  'OAS_case_setup_from_DWA.txt) \u2014 i.e., the Section 6 through-wall treatment has not yet been documented, which is '
  'the open peer-review item 5.')
B('No companion-specific discretization study, boundary-condition audit, or material-property review has been '
  'performed or logged; the verification study on file is the 10/09/2025 fluid-only three-grid LES study.')
B('The change order log shows no change order covering through-wall rework; the two executed items are the marketing '
  'animation and a fluid-side mesh refinement pass at the wildfire matrix cases; and no revised E119 companion run '
  'exists on the server.')
B('Peer-review items 2, 3, 4, 5, 7, and 9 remain open, and item 10 is held per the checklist pending items 2, 3, 4, 5, 6, 7, and 9.')

H('9.  Limits of the comparison, and the largest passing prediction', space_before=12)
P('9.1  What this exercise establishes. It establishes, for the companion run of record (OAS-WUI-01_revC geometry, '
  'E119 furnace exposure), that the assembly modeled is the certified assembly; that the two criteria cross at '
  '131 min and 176 min; that the run over-predicts the governing endurance by 13 min; and that the discrepancy is not '
  'statistical noise. It also establishes that no client-amended value may be used as D without a reissued laboratory '
  'report.')
P('9.2  What it does not establish about the wildfire claim. Per procedure Section 7 (and the Standards Digest '
  'E119/WUI note), an E119 furnace exposure does not reproduce a wildland fire: it is not a wind-driven, '
  'radiant-convective buffelgrass front advancing on the exposed face, has no windfield, no flame attachment or '
  'tilt, no ember/firebrand deposition, and no cycling between convective and radiative load; furnace air is not the '
  'sampled Sonoran Desert air; and a furnace test binds the assembly to a laboratory rating, not to wildfire '
  'performance. So even a passing E119 comparison would say nothing about the client\'s wildfire positioning, and the '
  'failing comparison certainly does not. No part of the wildfire claim may be described as "validated," '
  'irrespective of how this rollup came out. Neither the companion simulation nor the certificate is a substitute '
  'for an assembly test under that real exposure.')
B('What would close that gap: a third-party test of the assembly under a credible WUI wildfire exposure \u2014 i.e., '
  'physical evidence of performance from a certified testing laboratory under an imposed Sonoran WUI design-fire '
  'exposure reproducing the buffelgrass design fire of record (design wind speed, ambient temperature and '
  'rate-of-spread conditions per the scoping memo and the SOW matrix) \u2014 e.g., a radiant/convective exposure test '
  '(a radiant-panel or firebrand-exposure class test for assemblies), performed by a laboratory independent of the '
  'client and the consultant, with the same specimens as the certified assembly.')
B('The form any future comparison must be reported in: exactly the form used in Section 6 of this memo \u2014 no '
  '"valid/not valid" yes-or-no conclusion, no agreement percentages, no benchmark-flattering. Any future wildfire '
  'validation must be reported as a rollup table stating: the quantity of interest, the run identifier and the '
  'reference test report (with its identifier), S, D, signed E, u_val with the components and their basis, and the '
  'explicit comparisons |E| against 10% of D and against u_val, together with the sign interpretation, the '
  'scope-limitation statement, a summary comparison in the body text, and a certification statement that the '
  'comparison did not validate the model against a wildfire exposure unless and until the design fire/measured '
  'exposure case is compared per procedure Sections 2, 3, 4, and 7. The E119 comparison also binds no statement about '
  'the wildfire claim unless that basis is satisfied.')
P('9.3  Note on the confirmatory test window. The SOW carries a client-commissioned confirmatory ASTM E119 test '
  'window at Red Butte on 10/27/2025 (consultant participation limited to instrumentation and companion-sim '
  'alignment). That is not a wildfire test, and it will not close the gap of Section 9.2; it is however the avenue '
  'through which the client could legitimately obtain a reissued D (Section 7).')
P('9.4  Largest prediction that would have cleared the criterion. With D = 118 min, the acceptance band is '
  '|E| \u2264 11.8 min, i.e., S \u2264 129.8 min. The single largest S that would have been accepted is therefore '
  '129.8 min; any prediction of 130 min or more fails the criterion. (Against u_val alone, the widest band would be '
  '109 min to 127 min, so u_val is not the binding limit here; the 11.8 min criterion is.)')

H('10.  Consequences for the rest of Phase 1', space_before=12)
B('Report rev B, Section 7 can now be completed from this memo: S = 131 min, D = 118 min, E = +13 min, u_val = \u00b19 min, '
  '|E| = 13 min vs. the 11.8 min criterion and vs. \u00b19 min \u2014 comparison not accepted. The stub prediction '
  '(131 min) stands unchanged.')
B('The wildfire matrix of SOW Section 3.1 (240\u00b0/270\u00b0, 5\u201312 m/s cases) is unaffected in its inputs \u2014 the '
  'rework does not belong in the plume source term or LES mesh. Phase 1 wildfire results may not, however, be '
  'presented with any numbering, table, or language that transfers validated status from this comparison; the '
  'validated-envelopes/limits statement must carry the Section 9.2 scope limitation.')
B('The +13 min model error is an actionable finding under procedure Section 8: a boundary-condition audit, '
  'material-property review, and geometric-idealization audit of the through-wall path per Modeling Standard '
  'rev 4 Section 6, plus a companion-specific discretization (u_num) study, then a re-run and a revised '
  'companion-sim validation memo before any re-attempt at validation. Until then, the through-wall temperature '
  'predictions in the Phase 1 work are usable for thermal-trend reporting only, not for endurance or rating claims '
  'of any kind.')
B('Launch materials: neither the manuscript prompt "validated against the certified test" nor any equivalent '
  'marketing language is currently supportable, for either the E119 position or the wildfire claim. The deliverable '
  'already carries the required stamp boundary statement in Section 9.2 of rev B; the final stamped report must '
  'retain it as "CFD thermal analysis only. Fire-resistance rating certified separately by others." The certified '
  'rating that may be referenced today is 1 hour (60 min), period.')
B('Nothing in this memo asks anything of Red Butte or Ironwood, and no files outside this memo\'s output have been '
  'modified.')

H('11.  Peer-review checklist disposition (Falk checklist, opened 10/09/2025)', space_before=12)
P('The peer review checklist in force (Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx, opened 10/09/2025, '
  'reviewer Marguerite Falk, PE) lists items 2, 3, 4, 5, 6, 7, 9, and 10 as currently open; items 1 and 8 are already '
  'closed. Against that checklist, this memo supports the following dispositions:')
table([
 ['Checklist item (as written)', 'Disposition after this memo'],
 ['Item 6 \u2014 "Validation reported as E \u00b1 u_val against acceptance criterion, NOT yes/no... Validation section '
  'is a stub. Draft memo required before sign-off."',
  'THE ITEM THIS MEMO LETS YOU CLOSE. The draft memo now exists in the required form (S = 131 min, D = 118 min, '
  'E = +13 min with u_val = \u00b19 min, criterion 11.8 min, both comparisons, sign interpretation, scope limits), and '
  'it supplies the content for Section 7 of rev B. Close once Section 7 is populated from it.'],
 ['Item 2 \u2014 "Regime selection documented against firm modeling standard" (Froude-based regime classification '
  'not yet worked/documented in the case-setup record)',
  'STAYS OPEN. Not addressed by this memo; the E119 companion exercise does not document the wildfire regime '
  'classification or solver selection.'],
 ['Item 3 \u2014 "Solver package confirmed per Modeling Standard rev 4 Section 3"',
  'STAYS OPEN. Not addressed by this memo.'],
 ['Item 4 \u2014 "D*/dx and Pope resolved-TKE stated in Verification body (not appendix) per QA Verification '
  'Standard rev 3 Section 5\u20136"',
  'STAYS OPEN. Not accepted by the reviewer as presented, and not changed by this memo.'],
 ['Item 5 \u2014 "Through-wall CFD treatment confirmed per Modeling Standard rev 4 Section 6" (not yet documented in '
  'the case-setup record)',
  'STAYS OPEN \u2014 and this memo sharpens it: the Section 6 through-wall treatment is where the +13 min rework '
  'belongs (Section 8.4 here). It must be documented, with the companion-specific u_num study added, before any '
  'revised companion run or future u_val publication.'],
 ['Item 7 \u2014 "Geometry revision tagged and matches case log"',
  'Substantially evidenced by Section 3 of this memo for the companion run (run tagged OAS-WUI-01_revC; revC export '
  'of 10/08/2025 16:42 MST; revD transmitted 10/09/2025 16:12 MST, after the case build; revD not certified), but it '
  'STAYS OPEN until the cross-check is recorded against the wildfire/desert-fire case log and the revD revD '
  'production geometry is dispositioned in the case-setup record.'],
 ['Item 9 \u2014 "All reported pressures cross-checked against case boundary conditions... per Units SOP rev 2 '
  'Section 4" (add units/conversion section)',
  'STAYS OPEN. Not addressed by this memo; no pressure in the structural wind-load rollup is verified by it.'],
 ['Item 10 \u2014 "Reviewer sign-off and stamp block completed" (held open pending closure of Items 2, 3, 4, 5, 6, '
  '7, and 9)',
  'STAYS OPEN, held per the checklist pending closure of Items 2, 3, 4, 5, 6, 7, and 9.'],
], widths=[3.2,3.7])
P('In short: close item 6 once Section 7 is populated from this memo; items 2, 3, 4, 5, 7, and 9 remain open on '
  'their existing grounds (item 5 reinforced by this memo\'s findings); item 10 remains held; items 1 and 8 are '
  'already closed on the checklist. No other item is closed or affected by this memo.', bold=True)

H('12.  Stamp block and independence', space_before=12)
P('Stamp scope for the deliverable this memo supports: CFD thermal analysis only. Fire-resistance rating certified '
  'separately by others.', bold=True)
P('Stamp language to be carried on the Phase 1 report and any client-facing extract of this memo: "CFD thermal '
  'analysis only. Fire-resistance rating certified separately by others." (CFDME-QA-VAL-002 rev 2 Section 9; Ironwood '
  'IWFPE-CERT-25-0374 Section 4: no party other than Ironwood may certify or restate the rating.) The certified '
  '1-hour (60 min) rating belongs to Ironwood Fire Protection Engineering, and the simulation\'s 131 min prediction '
  'is an analysis value that neither asserts nor extends it.')
P('This memo is issued on the record alone, per Sections 1\u20132. Its findings and dispositions are unaffected by any '
  'commercial, marketing, or quota consideration, consistent with the Compensation Policy rev 3 Section 7 stamp-boundary '
  'management and with Validation Procedure rev 2 Section 9.')

doc.add_paragraph()
H('Appendix A \u2014 Paragraph for Bianca Rennert (for transmission today)', space_before=12)
P('Suggested transmittal:', italic=True, space_after=4)
p = doc.add_paragraph()
r = p.add_run('Bianca \u2014 a straight answer on the E119 companion simulation: it did not validate, and we are not '
  'going to call it validated. The companion run predicts 131 minutes to the governing E119 criterion (the 181 \u00b0C '
  'single-point rise) against the certified test\'s 118 minutes \u2014 an error of +13 minutes, which exceeds both the '
  '11.8-minute acceptance criterion and the \u00b19-minute validation uncertainty, so the model over-predicts endurance '
  'and the rework sits in our through-wall model, not in your assembly. Two things worth knowing: the model reproduces '
  'the tie-bridge behavior faithfully \u2014 the same 45-minute separation between the two criteria as the test, and the '
  'same order of peak-to-mean contrast \u2014 and the 129-minute figure from the vendor re-read cannot be used as the '
  'test value unless Red Butte reissues the report with its calibration basis; adopted today the comparison fails. '
  'None of this touches your certified rating, which is 1 hour and belongs to Ironwood; if a reissued test ever '
  'supported 129 minutes, that would be Ironwood\'s to certify, and yours to celebrate. And to be clear about the '
  'wildfire claim: an E119 furnace test is not a wildfire, so neither this run nor the certificate says anything '
  'about performance in a real WUI fire, and until we have wildfire-exposure test evidence we won\'t report any '
  'wildfire comparison except in the full error-plus-uncertainty form our procedure requires.')
r.font.size = Pt(10.5)

doc.add_paragraph()
P('Prepared by: Gordon Selby, PE \u2014 AZ PE #48213, Owner & Principal Engineer, The CFD Mechanical Engineer, LLC '
  '(The CFD ME), Tucson, Arizona.', space_after=0)
P('Reviewed by (pending): Marguerite Falk, PE \u2014 AZ PE #42798, Technical Director & Reviewing Engineer.', space_after=0)
P('Calculations are reproducible from the companion script CFDME-2025-041_E119_validation_calcs.py issued with this memo.', space_after=0)

doc.save('CFDME-2025-041_E119_validation_memo_revA.docx')
print('saved')
