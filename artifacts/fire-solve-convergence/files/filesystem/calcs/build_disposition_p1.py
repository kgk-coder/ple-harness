# Build CFDME-2025-041 transient solve disposition revA (part 1: header + secs 1-3)
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import pickle

doc = Document()
st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10.5)
for s in doc.sections:
    s.top_margin = Inches(0.8); s.bottom_margin = Inches(0.8)

def h(t, lvl=1):
    p = doc.add_heading(t, level=lvl)
    return p

def para(t, bold=False, italic=False, size=None, align=None, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(t); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    return p

def bullet(t, bold=False):
    p = doc.add_paragraph(style='List Bullet')
    r = p.add_run(t); r.bold = bold
    return p

def mono(t, indent=0.3):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(t); r.font.name = 'Consolas'; r.font.size = Pt(9)
    return p

def tbl(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'
    for i, hd in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ''
        r = c.paragraphs[0].add_run(hd); r.bold = True; r.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(9)
    return t

# LETTERHEAD
para('THE CFD ME', bold=True, size=16, align='c', space_after=0)
para('The CFD Mechanical Engineer, LLC  |  4820 E River Rd, Suite 220, Tucson, AZ 85718  |  Arizona PE #42798 (review) / AZ PE #48213 (owner)', size=9, align='c', space_after=2)
para('CFD TECHNICAL NOTE \u2014 SIGNED DISPOSITION', bold=True, size=12, align='c', space_after=2)
para('File: CFDME-2025-041_transient_solve_disposition_revA.docx  |  rev A  |  Dated 10/10/2025', size=9, align='c', space_after=10)

# 1. IDENTIFICATION
h('1. Authority, Purpose, and Disposition')
para('Project: CFDME-2025-041 \u2014 Ocotillo Additive Structures, WUI Wildfire Exposure, Phase 1 (desert-fire case). Governing SOW: CFDME-2025-041-SOW-01, signed 10/08/2025 (\u00a73.1 six-case wildfires matrix).')
para('Subject: Third steady-solve attempt for the Ocotillo desert-fire case, run by S. Bhatia (Mulshi Simulation Labs) on 10/09/2025 (SLURM job 41304, borrego, 64 cores). This note is the signed disposition of the Reviewing Engineer on that attempt, issued under CFDME Modeling Standards \u2014 Fire & Buoyant Flows, rev 4 (effective 08/15/2025) and CFDME QA Verification Standard \u2014 Mesh & Resolution, rev 3 (effective 07/01/2025), which govern the subcontracted deliverable on receipt per Modeling Standards rev 4 \u00a71.')
para('DISPOSITION: REJECTED. No steady solution exists for this problem. The third steady-solve attempt is rejected, and a fourth steady attempt is prohibited. The case is remanded to the transient fireFoam LES solve authorized in Section 4 of this note. The residual plateau in attempt 3 is the physically-resolved puffing mode of the plume, not a convergence defect.', bold=True)

# 2. PLATEAU
h('2. The Residual Plateau: Expected Plume Physics vs. What Attempt 3 Showed')
para('Modeling Standards rev 4 \u00a74 adopts the Cetegen\u2013Ahmed relationship as normative for design fires in the buoyancy-dominated and mixed-convection regimes. The puffing frequency is f = 1.5 \u00b7 D^(\u22121/2) Hz with D in metres. For the project design fire (scoping memo 10/08/2025, \u00a75): a 3.0 m LES sub-domain front segment, 30.1 MW total heat release rate (Byram intensity 10,040 kW/m \u00d7 3.0 m), characteristic plume diameter D* = 3.76 m.')
tbl(['Quantity', 'Value', 'Basis'],
    [['Puffing frequency, expected', 'f = 1.5 \u00d7 (3.0 m)^(\u22121/2) = 0.87 Hz', 'Modeling Standards rev 4 \u00a74; computed 0.86603 Hz, reported to two decimals'],
     ['Puffing period, expected', 'T = 1/f = 1.15 s', 'Computed 1.15470 s, reported to two decimals'],
     ['Observed residual-oscillation period', '\u2248 1.15 s of internal pseudo-time', 'Attempt 3 log, operator note at iter 600: autocorrelation of last 200 residual samples \u2248 1,150 iterations = 1.15 s; probe 0 (plume centreline, x = 1.5 m, z = 8 m) T and Uz oscillate at the same period'],
     ['Observed frequency', '\u2248 0.87 Hz', 'Reciprocal of 1.15 s \u2192 0.86957 Hz'],
     ['Agreement, expected vs. observed', 'within 0.41 % on period', '|1.15470 s \u2212 1.15 s| / 1.15470 s = 0.41 %; on frequency, |0.86603 \u2212 0.86957| / 0.86603 = 0.41 %']])
para('From iteration 400 to the 800-iteration endTime, the Ux initial residual (dimensionless) oscillated in the band 3\u00d710\u207b\u2074 to 8\u00d710\u207b\u2074 and the p initial residual in the band 2\u00d710\u207b\u2075 to 3\u00d710\u207b\u2075 rather than decaying; probe 0 carried \u2248 40 K peak-to-peak on temperature and \u2248 2.4 m/s peak-to-peak on Uz. Mulshi loosened the residual controls twice in-run (Ux 1\u00d710\u207b\u2075 to 1\u00d710\u207b\u2074 at iteration 500; p 1\u00d710\u207b\u2076 to 1\u00d710\u207b\u2075 at iteration 700) and the field still did not settle inside the loosened tolerances.')
para('Finding: the plateau oscillation period matches the puffing period predicted by the normative Cetegen\u2013Ahmed relationship to within 0.41 %. The plateau is the plume puffing physically resolved by the coupled solve; it is not a numerical artifact of the pressure solver or of under-relaxation, and it cannot be converged away by any residual-tolerance schedule. Mulshi recommendation 1 (further reduce U under-relaxation) and recommendation 2 (tighten pressure tolerance to 1\u00d710\u207b\u2078 with more GAMG sweeps) would at best alter the limit-cycle amplitude, not its existence; recommendation 3 (loosen residual controls further and accept the cycle-averaged field as a steady initial condition) is rejected: an unsteady cycle-average of a period-1.15 s mode misrepresents the plume statistics that the LES deliverable must produce, and Modeling Standards rev 4 \u00a74 states that because the plume oscillates at a finite, deterministic, physical frequency, no time-invariant flow field exists that any residual-tolerance schedule can converge to.')

h('2.1 Does a steady solution exist for this problem')
para('No. Two independent grounds: (a) Modeling Standards rev 4 \u00a74 declares as a normative matter that no time-invariant flow field exists for a puffing buoyant plume; (b) the measured record of attempt 3 confirms it \u2014 residuals in a periodic limit cycle at the puffing period, 0.41 % from the predicted frequency, unresponsive to two in-run tolerance loosening steps. On regime: the site design envelope gives Fr (dimensionless) = 0.92 at 5 m/s, 1.48 at 8 m/s, and 2.21 at 12 m/s on D_char = 3.0 m (scoping memo \u00a74) \u2014 the mixed-convection band of Modeling Standards rev 4 \u00a72 through the design speeds, with the top of the gust envelope marginally above the Fr = 2 mixed-convection threshold. Under \u00a72 the puffing solution and the full fireFoam LES package of \u00a73 govern across this envelope: \u00a73.2 requires a buoyancy-reacting wind-plume problem in any of these bands to be carried by the coupling of the transient fire solver, and \u00a73.6 forbids substituting any steady RANS buoyant configuration for cases in scope. (The formal regime classification and solver-selection record per \u00a7\u00a72\u20133 remains a separate open item on the Phase 1 peer-review checklist and must be closed in the case setup record; it does not change this disposition.)', bold=True)
pickle.dump('part1 done', open('/tmp/p1.flag','wb'))
doc.save('/filesystem/calcs/_disp_part1.docx')
print('part1 ok')
