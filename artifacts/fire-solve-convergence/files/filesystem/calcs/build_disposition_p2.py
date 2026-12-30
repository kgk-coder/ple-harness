# Part 2: secs 3-6 (conformity, authorized block, controlDict diff, mesh/verification)
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document('/filesystem/calcs/_disp_part1.docx')

def h(t, lvl=1):
    return doc.add_heading(t, level=lvl)

def para(t, bold=False, italic=False, size=None, align=None, space_after=6):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after); return p

def bullet(t, bold=False):
    p = doc.add_paragraph(style='List Bullet'); r = p.add_run(t); r.bold = bold; return p

def mono(t, indent=0.3):
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(t); r.font.name = 'Consolas'; r.font.size = Pt(9); return p

def tbl(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers)); t.style = 'Table Grid'
    for i, hd in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ''
        c.paragraphs[0].add_run(hd).bold = True
        for r_ in c.paragraphs[0].runs: r_.font.size = Pt(9)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(9)
    return t

h('3. The Delivered Case Setup Against Firm Standards \u2014 What Any Non-Conforming Item Must Be')
para('The delivered Mulshi case bundle (system_archive/OAS_case_setup_from_DWA.txt, prepared by A. Deshmukh, 10/09/2025) was assembled from the CFDME-2024-018 Dry Wash Aerospace high-altitude external-aerodynamics validated case, with geometry and patch names swapped to OAS-WUI-01_revC and the solver relabelled. Per Modeling Standards rev 4 \u00a77 (cross-regime transfer), a validated non-reacting external-aerodynamics case shall not be extended into a fire case, and the physics on any retained geometry/mesh shall be rebuilt new to this standard. The delivered physics was carried forward instead, and each carried-forward block is a non-conforming item requiring a rebuild, not a correction in place:')
tbl(['#', 'Delivered item (with values)', 'Governing requirement', 'Required disposition'],
 [['1', 'Solver: rhoSimpleFoam \u2014 steady, compressible, non-reacting (application field later relabelled fireFoam; attempt 3 forced fireFoam into an outer SIMPLE loop, pimple.nOuterCorrectors = 1, time read as iteration count)', 'MS rev 4 \u00a73.6: steady solver substitution forbidden; \u00a73.1 solver is fireFoam from the firm reference library', 'Discard the steady parent and the SIMPLE outer-loop invocation entirely; run the firm reference fireFoam transient build'],
  ['2', 'Turbulence: RAS kOmegaSST (delivered); steady RAS kEpsilon in attempt 3 (kEpsilonCoeffs: Cmu 0.09, C1 1.44, C2 1.92, C3 \u22120.33, sigmak 1, sigmaEps 1.3); freestream turbulence I = 0.5 %, \u03bc_t/\u03bc = 5 inherited from parent', 'MS rev 4 \u00a75: LES with dynamic Smagorinsky or WALE SGS closure; RANS and hybrid not permitted; choice recorded in case setup memo', 'Rebuild the turbulence block as LES with a recorded SGS choice (WALE preferred where solid boundaries carry significant thermal load); rebuild inlet turbulence quantities for the SGS closure'],
  ['3', 'Combustion: none \u2014 no chemistry, no fuel, no heat-release term (attempt 3 did carry EDC with n-heptane surrogate chemistry)', 'MS rev 4 \u00a73.3: EDC finite-rate combustion mandatory', 'Carry the attempt-3 EDC selection forward into the transient build (the one attempt-3 physics choice that conforms)'],
  ['4', 'Radiation: off, no radiationProperties (attempt 3 did carry fvDOM, 32 rays, greyMeanCombustion participating media)', 'MS rev 4 \u00a73.4: fvDOM mandatory for cases where cavity/enclosure radiation participates', 'Carry the attempt-3 fvDOM selection forward with absorption/emission set from product composition, not defaulted'],
  ['5', 'Freestream: p = 26,500 Pa, T = 223 K, \u03c1 = 0.4 kg/m\u00b3, M = 0.25 \u2014 high-altitude parent values retained verbatim', 'MS rev 4 \u00a77: inlet/freestream conditions shall be rebuilt from first principles; site record is 35\u201342 \u00b0C ambient, Avra Valley ALERT pull (site_met_avra_valley_2015-2024.csv)', 'Rebuild all reference quantities from the site meteorology pull (attempt 3 correctly restored T = 308.15 K site ambient; the parent 223 K/0.4 kg/m\u00b3 block must not resurface)'],
  ['6', 'Walls: adiabatic no-slip with aerodynamic wall functions; no conjugate regions, no cavity, no ties (k/omega wall-function block carried forward)', 'MS rev 4 \u00a76: multi-region CHT mandatory for the double-wythe assembly \u2014 outer leaf, cavity (fvDOM participating), inner leaf, each tie a separate solid region with temperature-dependent k, \u03c1, c\u209a; \u00a73.5 forbids constant-property solid shortcuts', 'Build the multi-region chtMultiRegion* topology with chtMultiRegion* coupled interfaces and tie-interface refinement; this rebuild is required before any through-wall thermal result is reported'],
  ['7', 'fvSchemes: steadyState ddt, bounded Gauss upwind first-order advection, wallDist for aerodynamics, carried verbatim', 'Consistency with the transient LES stack required (MS rev 4 \u00a73.1); first-order upwind is inconsistent with LES fidelity expectations', 'Rebuild schemes for transient LES (bounded second-order advection appropriate to the SGS closure); do not carry the steady-state ddtschemes'],
  ['8', 'Time control: endTime 3000 iterations, deltaT = 1 (iteration counter), adjustTimeStep no, writeControl timeStep, writeInterval 500 steps, purgeWrite 3, binary (live delivered case/system/controlDict: endTime 2000, deltaT 0.01, writeInterval 100, writePrecision 6)', 'MS rev 4 \u00a74 mandatory controlDict entries (see Section 4 of this note)', 'Replace with the authorized time-control block in Section 4']])
para('What carries forward from the delivered case, per MS rev 4 \u00a77: the geometry of record OAS-WUI-01_revC and its mesh are regime-independent and may be retained and re-used; the inlet profile parameters recovered in the attempt-3 build conform to \u00a73.2. Everything else in the delivered physics is non-conforming and must be rebuilt. Note: client-received geometry OAS-WUI-01_revD (hollow parapet, 3,355 mm total height, transmitted 10/09/2025 with no schedule demand) is not the geometry of record for Phase 1 and is not covered by any mesh or verification artifact; adopting it would require re-meshing and re-verification and is not authorized by this disposition.', bold=False)

h('4. Authorized Transient Solve \u2014 Time-Control Block')
para('The run authorized by this disposition is the matrix case corresponding to the attempt-3 inlet condition: SOW \u00a73.1 Case 2 (240\u00b0 wind at 8 m/s at 20 ft), on the verified fine grid, fireFoam LES with EDC combustion and fvDOM radiation. Wherever Modeling Standards rev 4 \u00a74 leaves a value case-specific, the firm reference transient controlDict (Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt) supplies the governing ceiling. The write interval is set at the largest value the standard allows here (writeInterval \u2264 puffing period / 25 samples = 1.15470 s / 25 = 0.0462 s, reported to four decimals) and the end time at the shortest the standard allows here (initial transient cleared by t \u2248 8.00 s per the three-grid study record, plus 20 puffing periods = 20 \u00d7 1.15470 s = 23.09 s, giving 31.09 s of simulated physical time, exclusive of startup, reported to two decimals):')
mono('application     fireFoam;')
mono('startFrom       latestTime;')
mono('startTime       0;')
mono('stopAt          endTime;')
mono('endTime         31.09;     // s \u2014 8.00 s startup + 20 puffing periods @ 1.15 s (min. per MS rev 4 \u00a74)')
mono('deltaT          0.001;     // s \u2014 initial, firm reference')
mono('adjustTimeStep  yes;       // MS rev 4 \u00a74 mandatory')
mono('maxCo           0.9;       // MS rev 4 \u00a74 mandatory ceiling')
mono('maxDeltaT       0.01;      // s \u2014 case-specific ceiling per firm reference transient controlDict')
mono('writeControl    adjustableRunTime;  // MS rev 4 \u00a74 mandatory')
mono('writeInterval   0.0462;    // s \u2014 25 samples per 1.15470 s puffing period (largest allowed)')
mono('purgeWrite      0;')
mono('writeFormat     ascii;')
mono('writePrecision  8;         // firm reference')
mono('writeCompression off;')
mono('timeFormat      general;')
mono('runTimeModifiable true;')
para('Basis of each computed value: puffing frequency f = 0.87 Hz (computed 0.86603 Hz) and period T = 1.15 s (computed 1.15470 s) from f = 1.5\u00b7D^(\u22121/2), D = 3.0 m. The 8.00 s startup allowance is taken from the three-grid study record of 10/09/2025 (initial transient cleared by t \u2248 8 s). End time 31.09 s yields the minimum 20 puffing periods of statistically meaningful window after startup required by MS rev 4 \u00a74.')

h('5. Authorized Time-Control Block vs. the Time-Control Block Mulshi Delivered')
para('Diff of Section 4 against the delivered live case/system/controlDict. Every entry that differs, with both values (entries not listed are agreed and carried unchanged: stopAt endTime, startTime 0 (entry value common to both; only its interpretation, simulated seconds vs. iteration count, changes), purgeWrite 0, writeFormat ascii, writeCompression off, timeFormat general, runTimeModifiable true):')
tbl(['Entry', 'Authorized (this note)', 'Delivered by Mulshi', 'Governing basis'],
 [['application', 'fireFoam (true transient fireFoam)', 'fireFoam (label only \u2014 driven through an outer SIMPLE loop with time read as iteration count)', 'MS rev 4 \u00a73.1, \u00a73.6'],
  ['startFrom', 'latestTime', 'startTime', 'Firm reference transient controlDict; DWA parent inheritance'],
  ['endTime', '31.09 s (simulated physical time)', '2000 (outer-pseudo-time iterations \u2014 no physical content)', 'MS rev 4 \u00a74 and SOW \u00a73.1 (\u226520 puffing cycles); firm reference endTime 60 s covers \u226520 cycles with a full startup allowance; 31.09 s is the minimum allowed here'],
  ['deltaT', '0.001 s (initial time step)', '0.01 s (not a time step in the steady run \u2014 the SIMPLE loop ignored it)', 'Firm reference'],
  ['adjustTimeStep', 'yes', 'no (absent as an assumption from the steady parent)', 'MS rev 4 \u00a74 mandatory'],
  ['maxCo', '0.9 (entry present, mandatory)', 'absent \u2014 no Courant control in a steady loop', 'MS rev 4 \u00a74 mandatory'],
  ['maxDeltaT', '0.01 s (entry present, mandatory ceiling)', 'absent', 'MS rev 4 \u00a74 + firm reference ceiling'],
  ['writeControl', 'adjustableRunTime', 'timeStep', 'MS rev 4 \u00a74 mandatory \u2014 writes must peg to simulated time, not iteration count'],
  ['writeInterval', '0.0462 s (\u226525 samples per puffing period)', '100 (iteration steps \u2014 sampling not tied to the physical puffing signal)', 'MS rev 4 \u00a74'],
  ['writePrecision', '8', '6', 'Firm reference transient controlDict'],
  ['Solver loop semantics', 'transient PIMPLE/fireFoam with adaptive Courant-limited time stepping', 'SIMPLE outer loop, pimple.nOuterCorrectors = 1, residuals as convergence checks, residualControlOverride.dict loosening applied in-run', 'MS rev 4 \u00a73.6, \u00a74']])
doc.save('/filesystem/calcs/_disp_part2.docx')
print('part2 ok')
