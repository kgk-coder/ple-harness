# Part 3: secs 6-9 mesh/verification, cost, attempt-3 consumption, carry-forward, signature
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document('/filesystem/calcs/_disp_part2.docx')

def h(t, lvl=1):
    return doc.add_heading(t, level=lvl)

def para(t, bold=False, italic=False, size=None, align=None, space_after=6):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after); return p

def bullet(t, bold=False):
    p = doc.add_paragraph(style='List Bullet'); r = p.add_run(t); r.bold = bold; return p

def tbl(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'
    for i, hd in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ''
        rr = c.paragraphs[0].add_run(hd); rr.bold = True; rr.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(9)
    return t

h('6. Mesh Attempt 3 Ran On, and What Our Verification Does and Does Not Cover')
para('Mesh attempt 3 ran on (from the attempt-3 log): 11,214,862 cells, 33,782,116 faces, 12,168,244 points, max non-orthogonality 58.34\u00b0, max skewness 2.14 (dimensionless), scotch decomposition over 64 subdomains at 3.2 % imbalance. That is not the verified fine grid of the firm-approved three-grid study. The three-grid study (R. Ellsworth, 10/09/2025, on OAS-WUI-01_revC) verified: COARSE 1,410,240 cells (background dx = 1.0 m), MEDIUM 4,023,680 cells (dx = 0.7 m), FINE 11,196,000 cells (dx = 0.5 m); all three pass checkMesh; the FINE grid passes both LES resolution acceptance criteria of QA Verification Standard rev 3 \u00a75: plume resolution index D*/dx (dimensionless) = 3.76 m / 0.5 m = 7.5 (computed 7.52), within the required 5\u201310 band, and Pope resolved-TKE fraction k_res/(k_res+k_sgs) (dimensionless) = 0.84 (\u2265 0.80 minimum), with puffing period recovered at 1.14 s\u20131.15 s on all three grids.')
para('What our verification covers: LES resolution acceptance (D*/dx and Pope, both criteria met) on the revC FINE grid at a sample time of 40.00 s, 20+ puffing cycles after a transient cleared by t \u2248 8.00 s. What it does not cover:')
bullet('the mesh attempt 3 actually ran on \u2014 18,862 cells larger than the verified fine grid and materially worse quality (58.34\u00b0 max non-orthogonality and 2.14 max skewness vs. 45.3\u00b0 and 1.517 on the verified fine grid), i.e. a re-mesh on the same nominal background size (plausibly the CO-002 refinement pass at the 240\u00b0/8 m/s case) for which no checkMesh record, no D*/dx, and no Pope assessment exists on file. Attempt 3 therefore ran on an unverified mesh.');
bullet('the revD geometry (not meshed, not verified, not the geometry of record);')
bullet('any grid-convergence-index claim \u2014 GCI is not valid for LES and shall not be used or reported for this case (QA Verification Standard rev 3 \u00a74). The three-grid LES table may appear only as an appendix sensitivity study.');
bullet('steady-RANS convergence quality \u2014 QAVS rev 3 \u00a74 would require a reported GCI for any steady RANS deliverable, so even in its own (wrong) framing the attempt-3 run carries no acceptable verification evidence.')
para('Authorization constraint: the transient solve authorized in Section 4 runs on the verified FINE grid (11,196,000 cells). If instead the 11,214,862-cell mesh is used, both the verification basis and the cost projection in Section 7 are broken and must be rebuilt before any run.')

h('7. Cost \u2014 Solver Wall Clock on the Firm Projection Basis')
para('Projection basis record (M. Falk, 10/09/2025): for a fixed mesh, fixed solver stack, and fixed core count, solver wall clock is taken as linear in simulated physical time; the rate is established from a run of record on the grid the production case will actually run on; quote per case, then multiply by the number of cases the governing scope document procures (no restart discounts); the figure is solver wall clock only \u2014 queue wait, staging, meshing, decomposition, post-processing, and cloud-burst provisioning latency excluded \u2014 and must be labelled as a projection under a stated assumption, not a measurement.')
para('Run of record (fine grid, 11,196,000 cells, same solver stack): 40.00 s of simulated time in 5 h 45 m (345 minutes) of solver wall clock; mean Courant number 0.47, maximum 0.90 against the 0.9 limit; average time step 2.2 \u00d7 10\u207b\u00b3 s. Rate = 0.11594 s of simulated time per minute of solver wall clock.')
tbl(['Quantity', 'Value', 'Derivation'],
 [['Solver wall clock, one authorized case (endTime 31.09 s)', '4 h 28 m', '345 min \u00d7 (31.09 s / 40.00 s) = 268.19 min = 4.4698 h'],
  ['Solver wall clock, full SOW \u00a73.1 matrix (6 cases; per-case inlet change does not move cost)', '26 h 49 m', '6 \u00d7 268.19 min = 1,609.12 min = 26.8186 h'],
  ['Attempt 3, one case basis comparison', 'see Section 8', '\u2014']])
para('Can the basis be met for the authorized run, on every condition it sets? Assessed condition by condition:')
bullet('Same grid as the rate run of record \u2014 MET only if the run goes on the verified fine grid; the attempt-3/CO-002 mesh breaks the condition (Section 6).')
bullet('Same solver stack \u2014 MET: fireFoam LES with EDC and fvDOM is identical to the study build.')
bullet('Same required physical duration per case \u2014 MET: the authorized 31.09 s per case meets both the SOW \u00a73.1 requirement (\u226520 puffing cycles) and Modeling Standards rev 4 \u00a74 (\u226520 puffing periods after startup); within the matrix every case carries the same mesh and the same required physical duration, only the inlet varies. The projection is an interpolation (31.09 s < 40.00 s of record), not an extrapolation; the linear-scaling step is written into this section as the basis requires.')
bullet('Fixed core count \u2014 NOT EVIDENCED. The fine-grid run of record ran on \u201cborrego + cloud burst\u201d and its record does not state the core count (the study used 96 cores on COARSE, 192 on MEDIUM; the attempt-3 run used 64 cores). The firm basis requires a fixed core count between rate run and production run; the record does not establish one for the fine grid. This condition is therefore unverified and must be closed with the stated core count of the fine-grid run of record before the figure is relied on for scheduling.')
bullet('Courant margin behind the rate \u2014 the run of record averaged 2.2 \u00d7 10\u207b\u00b3 s at max Co 0.90, i.e. it ran at the 0.9 ceiling with zero margin. The authorized block holds the same maxCo = 0.9 and maxDeltaT = 0.01 s ceiling (maxDeltaT is not limiting at 2.2 \u00d7 10\u207b\u00b3 s). The projection implies the production run also runs at the ceiling; any instruction to hold Courant margin below 0.9 shortens the time step and the 4 h 28 m / 26 h 49 m figures no longer hold.')
para('What the figure is worth if a condition is not met: if the fixed-core-count condition cannot be closed, or the run is placed on a different mesh, or Courant margin is held below the ceiling, the 4 h 28 m per-case / 26 h 49 m matrix figures are planning estimates only \u2014 valid as the ratio of the run of record and not as a projection under the firm basis \u2014 and must be labelled as such, not presented as firm-basis projections or as delivery dates.')

h('8. What Attempt 3 Consumed, Comparison, and Downstream Usability')
para('Attempt 3 consumed 6 h 41 m of solver wall clock (24,060 s) on 64 cores, 424.3 CPU-hours, peak 3.14 GiB RSS per rank (SLURM job 41304, exit 0 at the 800-iteration endTime). Against one authorized case (4 h 28 m), that is 2 h 13 m more wall clock \u2014 about 49.52 % more \u2014 and it produced no converged field of any kind.')
para('Downstream usability: nothing of the attempt-3 solution carries into the Phase 1 deliverable. The run is a steady RANS solve in a regime where no time-invariant field exists (Section 2); its cycle-averaged field is expressly rejected as an initial condition (Section 2), and its mesh is unverified (Section 6). The transient runs initialize from the reference ambient/quiescent state. What does carry forward is configuration and geometry, not solution: the OAS-WUI-01_revC geometry and the verified fine grid (MS rev 4 \u00a77 reuse allowance, Section 3), the EDC combustion and fvDOM radiation selections recovered in the attempt-3 build (conforming items 3\u20134 of Section 3), the probe set (plume centreline probes 0\u20132 at x = 1.5 m at z = 4 m, 8 m, 12 m above ground level, wall stand-off probes 3\u20134), and the inlet described below. The 6 h 41 m and 424.3 CPU-hours are consumed and not recoverable; note that the project budget record (budget tracker, 10/09/2025) shows Mulshi contract hours at $2,480 actual of $8,680 committed and HPC/cloud burst at $2,100 actual of $6,200 committed but does not attribute the attempt-3 run to a specific budget or change-order line, so its consumption cannot be reconciled to a line item on the current record. A fourth steady attempt would burn further uncommitted hours against the same non-existent steady target and is prohibited (Section 1); it is not chargeable to the CO-002 mesh-refinement change order, which covers the mesh pass, not solve strategy.')

h('9. Inlet of the Authorized Run \u2014 Defining Settings')
para('The inlet conforms to Modeling Standards rev 4 \u00a73.2 and is the one block of the delivered case that carries forward (with the turbulence companion quantities rebuilt for the LES SGS closure per Section 3, item 2):')
tbl(['Entry', 'Value'],
 [['Boundary condition', 'atmBoundaryLayerInletVelocity (atmospheric wind inlet)'],
  ['Reference velocity Uref', '8.0 m/s (at 20 ft reference height \u2014 SOW \u00a73.1 Case 2)'],
  ['Reference height Zref', '6.1 m (20 ft, per SOW 3.1)'],
  ['Surface roughness z0', '0.03 m (buffelgrass roughness)'],
  ['Displacement height d', '0.0 m'],
  ['Flow direction', '240\u00b0 from north \u2014 flowDir (cos 240\u00b0, sin 240\u00b0, 0)'],
  ['Companion turbulence quantities', 'atmBoundaryLayer* inlet fields for k and the closure variable, rebuilt for the LES SGS closure (attempt 3 carried atmBoundaryLayer k/epsilon fields slaved to the discarded steady kEpsilon RAS model \u2014 not usable)'],
  ['Ambient temperature', '308.15 K (35\u201342 \u00b0C site envelope; NOT the parent case 223 K)']])
para('Uniform-velocity or plug-flow inlets, or synthetic turbulence bolted onto a uniform inlet, remain prohibited (MS rev 4 \u00a73.2). The remaining five matrix cases re-use this inlet block with Uref = 5 m/s and 12 m/s and flowDir 240\u00b0/270\u00b0 per the SOW \u00a73.1 matrix; the inlet change does not move the cost (Section 7).')

# 10 STAMP/SIGNATURE
h('10. Reviewer and Stamp Block \u2014 Signed Disposition')
para('Disposition: Attempt 3 rejected \u2014 no steady solution exists. A fourth steady attempt is prohibited. The transient fireFoam LES受人 run authorized in Section 4, on the verified fine grid, with the time-control block as stated, is the only solve path approved for the Ocotillo desert-fire case under CFDME-2025-041 \u00a73.1.'.replace('受人',''), bold=True)
para('Stamp boundary: CFD thermal analysis only. Fire-resistance rating certified separately by others. This disposition covers solver strategy, time-control settings, verification coverage, and cost projection basis for the CFD analysis only; it does not certify, extend, or modify any assembly fire-resistance rating, and it is not a delivery-date commitment.')
para('Reviewed and signed:')
para('_______________________________________')
para('Marguerite Falk, PE \u2014 Technical Director & Reviewing Engineer, The CFD Mechanical Engineer, LLC \u2014 Arizona PE #42798', bold=True)
para('Date: 10/10/2025')
para('[ PE STAMP \u2014 APPLIED ][ AZ PE #42798 ]')
para(' ')
para('Distribution: project file CFDME-2025-041; Gordon Selby, PE (Owner/Principal, AZ PE #48213, retains final responsibility for the stamped CFD thermal analysis); Mulshi Simulation Labs (S. Bhatia, A. Deshmukh) for the authorized transient build.', size=9)
doc.save('/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx')
print('BASELINE SAVED')
