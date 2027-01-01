# -*- coding: utf-8 -*-
"""Build Thelbridge_Verification_Memo_Item051_BlockC.docx from the project template.
Numbers come from item051_calc_out.json (item051_calc_v2.py)."""
import json, sys
sys.path.insert(0, '/filesystem/_working')
from memo_lib import Memo, fnum, BODY, SMALL
from docx.shared import Pt, Inches

J = json.load(open('/filesystem/_working/item051_calc_out.json'))

def scmap_s(J, mark):
    for r in J['per_footing_table']:
        if r[0] == mark:
            return fnum(r[4], 2)
    return ''
TEMPLATE = '/filesystem/Thelbridge_Verification_Memo_TEMPLATE_v1.docx'
OUT = '/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx'

m = Memo(TEMPLATE, J)
p = m.p
doc = m.doc

# ------------------------------------------------------------------ header
from docx.shared import Twips

def add_val(par, value):
    """Append a normal-weight value after the template's bold label run."""
    if par.runs and par.runs[-1].text.strip('\t') == '' and '\t' in par.runs[-1].text:
        par.runs[-1]._r.getparent().remove(par.runs[-1]._r)
    r = par.add_run('\t' + value)
    r.font.name = 'Calibri'
    r.font.size = Pt(10)
    ts = par.paragraph_format.tab_stops
    if not any(int(t.position) == 762000 for t in ts):
        ts.add_tab_stop(Twips(1200))

add_val(p[3], 'Adrian Vance, Project Engineer')
add_val(p[4], 'Rahul Nimkar, Geotechnical Reviewer')
add_val(p[5], '07/20/2026')

def label_line(anchor, label, value):
    par = anchor.insert_paragraph_before()
    r = par.add_run(label)
    r.bold = True; r.font.name = 'Calibri'; r.font.size = Pt(10)
    add_val(par, value)
    return par

label_line(p[5], 'Cc:', 'Rachel Marlbeck')
label_line(p[6], 'Item:', 'Verification Register Item 051 (Package A) \u2014 geotechnical / design '
                          '\u2014 due 07/20/2026')
add_val(p[6], 'Block C spread footings \u2014 long-term consolidation settlement of the underlying '
              'clay \u2014 disposition: NOT VERIFIED (item remains open)')

# ================================================================== 1. PURPOSE
a = m.a_purpose
m.para(a, 'This memorandum records the Thelbridge verification of Item 051 on the Package A Review '
          'Comment and Verification Register for the Thelbridge Project \u2014 Block C, Birchwood Hall '
          '(Thornbury State University). Item 051 is a Geotechnical / Design item raised on 07/10/2026 '
          '(register REGISTER sheet, Item 051, \u201cRaised by: R. Nimkar (Thelbridge)\u201d; the register '
          'was last updated 07/15/2026) and assigned to Rahul Nimkar, Geotechnical Reviewer, with a '
          'verification date of '
          '**07/20/2026** \u2014 two days before the Level-3 concrete placement contractual hold-point of '
          '07/22/2026 (Progress Meeting Minutes 026, item 26.7.1; Monthly Progress Report No. 014, \u00a75; '
          'Verification Register, SCHEDULE sheet). The register entry reads:')
q = m.para(a, '\u201cVerify Block C spread-footing foundations for long-term settlement over the '
              'compressible CL clay (Cc 0.28, e0 0.92, \u03c3\u2032p 1,900 psf; 18 ft layer) with stress '
              'increase \u0394\u03c3 900 psf at mid-layer against the settlement tolerance of 1 in total / '
              '0.5 in differential. Verify that the settlement analysis is complete and reconciled against '
              'the project tolerances; correlate with the monitoring reading of 0.61 in cumulative on '
              '06/26/2026.\u201d', left=0.22, after=5)
m.para(a, 'The item is answered in the terms used on the register. Thelbridge does not use the word '
          '\u201capproved\u201d; the dispositions available are VERIFIED, VERIFIED WITH COMMENT and '
          'NOT VERIFIED (Verification Register, REVIEWER ASSIGNMENTS). The disposition for Item 051 is '
          'given in Section 5.')
m.para(a, '**Question answered.** Does the design record, read with the field monitoring record to '
          '06/26/2026, establish that long-term consolidation settlement of the Stratum 2 CL clay beneath '
          'the Block C spread footings meets the settlement tolerances of Specification 31 20 00 Rev. 3, '
          'Article 3.6.A, and has the structural design record produced the settlement analysis that the '
          'geotechnical report requires of it?')
m.para(a, '**Short answer.** No. The consolidation settlement analysis required by Geotechnical '
          'Investigation Report KGI-2024-0417 Rev. 2, \u00a78.1 and \u00a79.1 has not been produced: '
          'CB-GEO-007 Rev. 0, Sheet 4 (Consolidation) is blank and marked \u201cNot computed\u201d. '
          'Recomputed from the parameters of Table 5-1 and the design stress increase the report itself '
          'carries (\u0394\u03c3 = 900 psf), the clay consolidates 5.42 in under the Block C footings, or '
          '6.32 in including the 0.90 in of immediate settlement reported in CB-GEO-007 Sheet 3 \u2014 '
          '5.4 to 6.3 times the 1.0 in total tolerance. Settlement actually monitored to 06/26/2026 is '
          '0.61 in at MP-7 (61% of the total tolerance, still accelerating), which the governing '
          'specification treats as settlement \u201capproaching\u201d the tolerance. On the predicted '
          'settlement the notification and hold in Specification 31 20 00 Rev. 3, Article 3.6.B, are '
          'triggered and are not evidenced in the record.')
m.para(a, 'This memorandum deals only with Item 051 (Block C spread footings and long-term settlement '
          'of the clay beneath them). Block A basement, the Block B mat, ties and plant-room '
          'excavation, and Items 050, 052, 053, 055 and 057 on the register are outside its scope; the '
          'Level-3 hold-point conditions that attach to those items are referred to only where the '
          'schedule bears on what may proceed at Block C.')

# ====================================================== 2. DOCUMENTS REVIEWED
a = m.a_docs
m.para(a, 'The following current revisions were reviewed. Documents superseded, cancelled or outside '
          'the scope of Item 051 are listed separately below the table and were not treated as live '
          'authority.', after=4)
rows = [
 ['D-01', 'Specification 31 20 00, Earth Moving, Calloway Braddock (SEOR)', 'Rev. 3, 03/06/2026 '
  '(supersedes Rev. 2 of 11/14/2025)',
  '**Governing** settlement criteria: Art. 3.6.A tolerances; 3.6.B notification and hold on further '
  'load; 3.6.C monitoring and immediate reporting; Art. 3.4.B fill compaction; Art. 1.6 proof-roll '
  'before structural fill'],
 ['D-02', 'Design Basis Memorandum CB-DBM-001, Calloway Braddock', 'Rev. 2, 11/14/2025',
  '\u00a71 order of precedence; \u00a77.3 Block C (settlement of the clay is a serviceability '
  'consideration; criteria are Spec. 31 20 00 Art. 3.6); \u00a79 allowable bearing'],
 ['D-03', 'Geotechnical Investigation Report, KGI-2024-0417, Kelbrook', 'Rev. 2, 02/14/2025, 21 pp.',
  '\u00a77.3 groundwater monitoring; \u00a78.1 duty of the EOR to compute consolidation settlement; '
  '\u00a79.1 Block C foundations and remedies; Table 5-1 parameters; Table 8-1 published Sc values'],
 ['D-04', 'Consolidation Test Data, VMT-2025-0109-CON, Vantree \u2014 sheet \u201cSummary \u2014 '
  'Design Params\u201d, specimens B-06 U3 and B-08 U2', 'Tested 2025',
  'Source of Cc 0.28, Cr 0.045, e0 0.92, \u03c3\u20320 1,850 psf, \u03c3\u2032p 1,900 psf, design cv '
  '4.4\u00d710\u207b\u2074 cm\u00b2/s (rounded mean of the specimen Taylor \u221at values, 4.5 for '
  'B-06 U3 and 4.3 for B-08 U2, the summary quoting a virgin range of 4 to 5, all \u00d710\u207b\u2074 '
  'cm\u00b2/s), H 18 ft, Hdr 9 ft, double drainage. No specimen from a Block C boring'],
 ['D-05', 'CB-GEO-007, Settlement \u2014 Block C, Calloway Braddock', 'Rev. 0, 09/30/2025 (only '
  'issue on the record)',
  'Sheet 2 (12 footings F-C1\u2013F-C12, q, B, underside El. 740.5, \u0394\u03c3 900 psf); Sheet 3 '
  '(Schmertmann Si 0.70\u20130.90 in, differential 0.2 in, \u201cOK\u201d); **Sheet 4 Consolidation '
  '\u2014 blank, \u201cNot computed\u201d**; Sheet 5 (compiled parameters)'],
 ['D-06', 'Settlement Monitoring \u2014 Block C, SM-BLKC-2026-Rev14, Rowan Bay Constructors, Inc. '
  '(Survey Crew 3)', 'Rev. 14, rounds 1\u201315',
  '12 monitoring points MP-1\u2013MP-12 on the Block C column pedestals; rounds 12/12/2025 to '
  '06/26/2026 at 14-day intervals; baseline 0.00 in at Round 1; max cumulative \u22120.61 in at MP-7'],
 ['D-07', 'S-101 Foundation Plan and S-201 Foundation Sections and Details', 'Rev. 4, 05/29/2026 '
  '(signed G. Nash)',
  'Block C spread footings on compressible clay, no basement; S-201 Detail 3 geometry (7\u2032-6\u2033 '
  'sq. \u00d7 2\u2032-0\u2033, underside El. 746.0); notes referring to CB-GEO-007 and Spec. 31 20 00 '
  'Art. 3.4.B'],
 ['D-08', 'Thelbridge Review Comment and Verification Register \u2014 Package A: REGISTER, SCHEDULE, '
  'REVIEWER ASSIGNMENTS sheets', 'Last updated 07/15/2026',
  'Item 051 text, assignment, due date 07/20/2026; disposition terms; Level-3 hold-point conditions '
  '(Items 052, 053, 057 plus 050, 055)'],
 ['D-09', 'Monthly Progress Report No. 014 (June 2026) \u00a75; Progress Meeting Minutes 026 (issued '
  '07/10/2026) item 26.7.1', 'June 2026 / 07/10/2026',
  'Recorded Block C settlement status (0.61 in, \u201crate is being tracked against the 1.0 in total / '
  '0.5 in differential tolerance\u201d); Level-3 pour 07/22/2026 05:30'],
 ['D-10', 'Correspondence: R. Marlbeck verification directive 07/06/2026; S. Kendrow pour-readiness '
  'notice 07/14/2026', '06\u201307 July 2026',
  'Written verification required before permanent work; Level-3 pour-readiness request (does not '
  'address Block C settlement)'],
 ['D-11', 'Submittal Register \u2014 Package A, submittal 31-BM-B, Settlement Monitoring Program '
  '\u2014 Block C', 'Received 12/03/2025; reviewed RN 12/15/2025; disposition NM, Rev. 0',
  'Status of the Block C monitoring programme submittal; no separate Block C settlement calculation '
  'submittal is on the register'],
 ['D-12', 'Boring logs and groundwater monitoring, borings B-01 to B-09, Kelbrook (GIR Appendix A)',
  'Compiled 06/30/2026; 19 rounds to 06/28/2026',
  'Stratigraphy at Block C (B-09 at the Block C centre, ground El. 749.9, clay El. 738.0\u2013720.0); '
  'piezometer array; Table 4-1 groundwater record (P-09 standpipe at Block C)'],
 ['D-13', 'Field Observation Report \u2014 Excavation and Groundwater, KGI-FO-2026-0528', '05/28/2026',
  'Covers Block A basement and Block B fill placement only; no Block C subgrade or footing '
  'observation'],
]
m.table(a, ['Ref', 'Document / issuer', 'Revision / date', 'Use in this review'], rows,
        [0.38, 1.95, 1.12, 3.30], size=8, after=8,
        caption='Table 2-1  Documents reviewed and their status for Item 051')

m.sub(a, 'Documents set aside (not live authority for this item)')
m.bullet(a, 'Specification 31 20 00 Rev. 2 (11/14/2025) and Rev. 1 \u2014 superseded by Rev. 3 '
            '(03/06/2026). The Rev. 3 revision history records only that \u201cArticle 3.6 settlement '
            'tolerances restated\u201d at Rev. 3; the Rev. 2 text is not in the record, so it has not been '
            'compared and only the Rev. 3 text is applied.')
m.bullet(a, 'S-101 Rev. 1 to Rev. 3 and all earlier S-201 issues \u2014 superseded by Rev. 4.')
m.bullet(a, 'The \u201cOwner\u2019s Basis of Design memo (Rev. 1, 06/12/2025)\u201d cited as the '
            'criteria source on the CB-GEO-007 cover is not in the record. Criteria for this item are '
            'taken from Specification 31 20 00 Rev. 3 Art. 3.6, as required by CB-DBM-001 Rev. 2 '
            '\u00a77.3, which governs the interpretation of subordinate design documents.')
m.bullet(a, 'Block A mat and basement items, the Block B plant-room excavation, ties and piles, and '
            'register items other than 051 \u2014 different scope and different responsible reviewers.')

m.sub(a, 'Records called for by the review that are not on the record')
m.bullet(a, 'The survey field books FB-C-01 to FB-C-04 and the instrument calibration record for the '
            'settlement levelling (cited in D-06 Notes); the closure and benchmark-recovery figures '
            'quoted in this review are therefore taken from the summary statement on the D-06 cover.')
m.bullet(a, 'Any Block C subgrade proof-roll / acceptance record under Specification 31 20 00 '
            'Art. 1.6, and any Block C subgrade observation by the geotechnical engineer (D-13 covers '
            'Blocks A and B only).')
m.bullet(a, 'As-built footing dimensions and underside elevations for Block C (needed to reconcile '
            'D-05 against D-07).')
m.bullet(a, 'Settlement monitoring rounds after 06/26/2026 \u2014 the 07/10/2026 round (Round 16) '
            'and later. The most recent reading in the record is therefore 24 days old at the date of '
            'this memorandum.')
m.bullet(a, 'The written notification to the Structural Engineer of Record and the SEOR\u2019s written '
            'disposition required by Specification 31 20 00 Rev. 3 Art. 3.6.B, and any written report '
            'of approaching tolerance under Art. 3.6.C.')

# ======================================================== 3. BASIS OF REVIEW
a = m.a_basis
m.para(a, 'The review is made against the documents that govern Block C settlement in the order of '
          'precedence fixed by CB-DBM-001 Rev. 2 \u00a71: the Design Basis Memorandum controls the '
          'interpretation of subordinate design documents where a conflict arises; the criteria it '
          'identifies for Block C are those of Specification 31 20 00 Art. 3.6; the geotechnical '
          'report states the parameters and the analysis duty; the structural calculation and the '
          'drawings are the subordinate design record being verified. The criteria applied are set '
          'out below and are referred to by the requirement numbers used in Section 4.', after=5)
m.para(a, 'Applicability of the Art. 3.6 tolerances. Specification 31 20 00 Rev. 3 was read for this '
          'review. \u00a71.1.A.1 (p.1) brings \u201cexcavation, subgrade preparation, and grading for '
          'building foundations, mat foundations, pile caps, footings, and slabs-on-grade within the '
          'Package A limits of work\u201d within the Section, so the Block C spread footings are '
          'inside its scope. Art. 3.6.A (p.5) states the tolerances \u2014 total settlement 1.0 in '
          'maximum, differential settlement 0.5 in maximum over 30 ft \u2014 and Art. 3.6.B (p.5) '
          'fixes their application: the tolerances \u201capply to the completed foundation system as '
          'constructed on the accepted subgrade and structural fill delivered under this Section\u201d, '
          'and where predicted or monitored settlements exceed either tolerance the Structural '
          'Engineer of Record is to be notified in writing and no additional load applied until a '
          'written disposition is issued. No exception for Block C, for spread footings or for '
          'foundations over compressible clay appears in Art. 3.6, and the Section states no other '
          'settlement criterion; the tolerances are therefore the live, contractual criteria for the '
          'Block C footings, and CB-DBM-001 Rev. 2 \u00a77.3 independently identifies them as the '
          'Block C criteria. The one condition Art. 3.6.B attaches \u2014 construction on subgrade '
          'and fill accepted under the Section \u2014 is a separate open item (R-6; F-9, no Block C '
          'proof-roll or fill acceptance record is on file) and does not displace the criterion. The '
          'revision history (p.6) records that Art. 3.6 was \u201crestated\u201d at Rev. 3 '
          '(03/06/2026); the Rev. 2 text is not on the record, so no comparison with the earlier '
          'wording is made and the Rev. 3 figures are applied as issued.', after=5)

rows = [
 ['R-1', 'Total settlement of the completed foundation system on the accepted subgrade and '
  'structural fill', 'Spec. 31 20 00 Rev. 3, Art. 3.6.A; identified as the Block C criterion by '
  'CB-DBM-001 Rev. 2 \u00a77.3',
  '**1.0 in maximum** total settlement'],
 ['R-2', 'Differential settlement of the completed foundation system', 'Spec. 31 20 00 Rev. 3, '
  'Art. 3.6.A (same)', '**0.5 in maximum over any 30 ft**'],
 ['R-3', 'Exceedance of either tolerance, predicted or monitored', 'Spec. 31 20 00 Rev. 3, '
  'Art. 3.6.B',
  'SEOR notified **in writing**; **no additional load** applied until a written disposition is issued'],
 ['R-4', 'Monitoring where points are shown on the Drawings', 'Spec. 31 20 00 Rev. 3, Art. 3.6.C',
  'Readings taken and transmitted to the Owner\u2019s Representative Engineer at the indicated '
  'frequency; cumulative settlement **approaching** either tolerance reported **immediately**'],
 ['R-5', 'Consolidation settlement of the clay at mid-depth for the governing footing', 'GIR '
  'KGI-2024-0417 Rev. 2 \u00a78.1 and \u00a79.1; CB-DBM-001 Rev. 2 \u00a77.3',
  'The Structural Engineer of Record **must explicitly compute** Sc with the Table 5-1 parameters '
  'and compare it with the total and differential tolerances'],
 ['R-6', 'Subgrade acceptance before fill and footings', 'Spec. 31 20 00 Rev. 3, Art. 1.6; '
  'Art. 3.4.B', 'Proof-roll before structural fill; fill at not less than 95% of ASTM D1557 Method '
  'C maximum dry density'],
]
m.table(a, ['Req.', 'Requirement', 'Source', 'Limit / obligation'], rows,
        [0.40, 1.85, 1.55, 2.95], size=8, after=8,
        caption='Table 3-1  Governing requirements applied (requirement numbers used throughout)')

m.sub(a, 'Parameters used (as recorded, not adjusted)')
m.bullet(a, 'Geometry and levels: finished grade El. 750.0; footing underside El. 740.5 (CB-GEO-007 '
            'Sheet 2, F6); top of Stratum 2 clay El. 738.0; base of Stratum 2 El. 720.0, H = 18 ft '
            '(Table 5-1); mid-depth of the clay El. 729.0, which is also the depth of the consolidation '
            'specimens (B-06 U3 at El. 729.5, B-08 U2 at El. 728.7). Groundwater: shallow water table '
            'El. 742.0 and confined piezometric head below the clay El. 738.0, both as designed and '
            'as confirmed by the 19-round piezometer record to 06/28/2026 (Appendix A, Table 4-1: '
            'P-01/P-03/P-09 range El. 741.6\u2013742.4, P-04/P-08 range El. 737.7\u2013738.3).')
m.bullet(a, 'Stratum 2, CL lean clay (GIR \u00a75.2; N 8\u201312, w 25\u201328% at B-09): \u03b3 120 pcf; Cc 0.28; Cr 0.045; e0 0.92; \u03c3\u20320 '
            '1,850 psf at El. 729; \u03c3\u2032p 1,900 psf (OCR 1.03) \u2014 GIR Table 5-1 and Vantree '
            'VMT-2025-0109-CON \u201cSummary \u2014 Design Params\u201d (values agreed between the '
            'two records).')
m.bullet(a, 'Rate of consolidation: cv = 4.4\u00d710\u207b\u2074 cm\u00b2/s = 0.0409 ft\u00b2/day '
            '\u2014 the rounded design value on the Vantree \u201cSummary \u2014 Design Params\u201d sheet, '
            'taken as the mean of the specimen values determined by the Taylor \u221at method (4.5\u00d710\u207b\u2074 '
            'for B-06 U3 and 4.3\u00d710\u207b\u2074 for B-08 U2; the summary quotes the virgin-range cv as '
            '4 to 5\u00d710\u207b\u2074 cm\u00b2/s). Drainage path Hdr 9 ft, double drainage; the summary '
            'records the parameters as applicable to the full 18 ft aquitard. The value recorded in '
            'CB-GEO-007 Sheet 5, 4.5\u00d710\u207b\u2074 cm\u00b2/s, is the single B-06 specimen value; '
            'the Vantree design value of 4.4\u00d710\u207b\u2074 cm\u00b2/s governs, and the '
            'difference is immaterial to time (90% consolidation in 1,679 days on 4.4 against 1,641 '
            'days on 4.5).')
m.bullet(a, 'Structural loading: 12 spread footings F-C1 to F-C12 (CB-GEO-007 Sheet 2): net contact '
            'pressure q 3,450 to 3,730 psf on footings 8.5, 9.5 and 10.5 ft square. The design stress '
            'increase at the clay mid-depth carried by CB-GEO-007 Sheet 2, F12, is \u0394\u03c3 = '
            '900 psf, described there as a Boussinesq superposition of four adjacent footings.')

m.sub(a, 'Basis and method of the review')
m.para(a, 'The review does not accept the settlement statement in CB-GEO-007 Sheet 3 (immediate '
          'settlement only, 0.90 in, \u201cOK\u201d against 1.0 in) as a demonstration of R-1 for '
          'Block C, because R-5 requires consolidation settlement of the clay to be computed and '
          'compared with the same tolerance. I therefore recomputed the consolidation settlement from '
          'the recorded parameters using the one-dimensional consolidation equation set out in GIR Rev. 2 '
          '\u00a78.1 (that section carries no equation number):', after=4)
m.para(a, 'Sc = Cc \u00b7 H / (1 + e0) \u00b7 log\u2081\u2080[(\u03c3\u20320 + \u0394\u03c3) / '
          '\u03c3\u20320]', left=0.35, after=4, bold=True)
m.para(a, 'with Cc 0.28, e0 0.92, H 18 ft and \u03c3\u20320 1,850 psf, and expressed in inches '
          '(x 12). The same calculation was run with a two-term Cr/Cc path from \u03c3\u20320 to '
          '\u03c3\u2032p, with \u03c3\u20320 recomputed from the unit weights of GIR Table 6-1, and '
          'with per-footing 2:1 stress distribution for each of the 12 footings, to test whether the '
          'result depends on the \u0394\u03c3 of 900 psf carried in CB-GEO-007. The published Table '
          '8-1 values were reproduced first, to confirm that the recomputation follows the geotechnical '
          'engineer\u2019s own method.', after=5)
m.para(a, 'The field record (D-06) was then tested in three ways: the cumulative settlement and the '
          'tolerances; the differential settlement across the monitored footprint, both point to '
          'adjacent point and on a 30 ft gauge interpolated bilinearly over the 12-point grid; and the '
          'rate of settlement against Terzaghi one-dimensional consolidation theory for the recorded '
          'cv and drainage path (Tv = cv\u00b7t/Hdr\u00b2; graphical U\u2013Tv relations), to '
          'establish whether the monitored magnitude and rate are consistent with the design load and '
          'the predicted settlement. Every number in Section 4 is taken from those project records alone '
          '\u2014 the parameters of GIR Rev. 2 Table 5-1 and Vantree VMT-2025-0109-CON, the footing '
          'loads and stress increase of CB-GEO-007 Sheet 2, the immediate settlement of CB-GEO-007 Sheet 3, '
          'and the readings of SM-BLKC-2026-Rev14 \u2014 and the working is set out in full so that it can '
          'be repeated from the same records.')
m.para(a, 'Sign convention: settlement is reported as a reduction in elevation and as a positive '
          'increment of settlement; the readings in D-06 are elevation differences from the Round 1 '
          'baseline and are quoted with their sign (negative = downward). All pressures are psf '
          'unless stated; all settlements inches unless stated.')

# ============================================================== 4. FINDINGS
a = m.a_find
m.para(a, 'The findings are numbered F-1 to F-10 and are each tied to the requirement numbers of '
          'Table 3-1. Table 4-1 is the limit-check summary; the working behind each entry is in the '
          'finding that follows.', after=4)
rows = [
 ['R-1', 'Total settlement, predicted at the design load', '\u2264 1.0 in', '6.32 in '
  '(Si 0.90 + Sc 5.42)', '632% of limit', '**FAIL**'],
 ['R-5', 'Consolidation settlement of the clay alone', '\u2264 1.0 in', '5.42 in (design \u0394\u03c3 '
  '900 psf)', '542% of limit', '**FAIL**'],
 ['R-2', 'Differential settlement, predicted', '\u2264 0.5 in over 30 ft', '%s in on a 30 ft gauge '
  '(max); %s in between adjacent footings at 24 ft (verification; not computed by the EOR)'
  % (fnum(J['gauge30_pred'], 2), fnum(J['worst_pred_diff'][0], 2)),
  '%s%% of limit on the 30 ft gauge; %s%% at 24 ft' % (fnum(100 * J['util_diff_pred_gauge'], 0),
  fnum(100 * J['util_diff_pred'], 0)), '**FAIL** \u2014 not demonstrated'],
 ['R-1', 'Total settlement, monitored to 06/26/2026', '\u2264 1.0 in', '0.61 in at MP-7', '61% of '
  'limit used', 'PASS to date \u2014 approaching tolerance'],
 ['R-2', 'Differential settlement, monitored to 06/26/2026', '\u2264 0.5 in over 30 ft',
  '%s in on a 30 ft gauge; %s in adjacent (24 ft)' % (fnum(J['gauge30_max'], 3),
  fnum(J['worst_adjacent']['diff'], 2)),
  '%s%% of limit used' % fnum(100 * J['util_diff_gauge'], 0), 'PASS to date \u2014 approaching '
  'tolerance'],
 ['R-5', 'EOR consolidation computation on the record', 'Must be produced', 'CB-GEO-007 Rev. 0 '
  'Sheet 4 \u2014 \u201cNot computed\u201d', '\u2014', '**FAIL**'],
 ['R-3', 'Written SEOR notification and hold on further load', 'Notice in writing; no additional load '
  'until disposition', 'Trigger met on the predicted settlement; no notification and no disposition '
  'in the record', '\u2014', '**OPEN** \u2014 not evidenced'],
 ['R-4', 'Immediate report of approaching tolerance', 'Report immediately',
  '%s%% (total) and %s%% (differential) of tolerance used; no report in the record'
  % (fnum(100 * J['util_obs'], 0), fnum(100 * J['util_diff_gauge'], 0)), '\u2014',
  '**OPEN** \u2014 not evidenced'],
]
m.table(a, ['Req.', 'Limit check', 'Limit', 'Computed / observed', 'Utilisation', 'Result'], rows,
        [0.40, 1.35, 0.85, 1.45, 0.85, 1.85], size=8, after=8,
        caption='Table 4-1  Limit-check summary \u2014 Specification 31 20 00 Rev. 3 Art. 3.6.A (1.0 in total; 0.5 in differential over 30 ft)')

# ---- F-1
m.sub(a, 'F-1  The consolidation settlement analysis the geotechnical report requires has not been '
         'produced  (R-5)')
m.para(a, 'GIR Rev. 2 \u00a78.1 requires that where spread footings bear over the compressible clay '
          'the Structural Engineer of Record compute the consolidation settlement of the clay at '
          'mid-depth of the layer for the governing footing, using the stress increase at that depth '
          'and the parameters of Table 5-1, and compare the result with the total and differential '
          'settlement tolerances in the project structural criteria. \u00a79.1 carries the same duty '
          'into the Block C recommendations \u2014 the Structural Engineer of Record \u201cmust '
          'explicitly compute consolidation settlement of the clay under the stress increase q at '
          'mid-depth of the clay caused by each governing footing, using the parameters in Table '
          '5-1\u201d, and the computed settlement \u201cmust be reconciled against the '
          'total-and-differential settlement tolerances specified in the project structural '
          'criteria\u201d \u2014 and CB-DBM-001 Rev. 2 \u00a77.3 confirms that the criteria to '
          'compare against are those of Specification 31 20 00 Art. 3.6.')
m.para(a, 'CB-GEO-007 Rev. 0 is the Block C settlement calculation and the only one on the record '
          '(no Block C settlement calculation appears on the Submittal Register, D-11). Its Sheet 4, '
          'headed \u201cConsolidation\u201d, contains a single note that consolidation settlement is '
          '\u201cNot computed\u201d. Sheet 2 carries the footing geometry, the 12 loads and a stress '
          'increase at the clay of \u0394\u03c3 = 900 psf; Sheet 5 copies the Vantree parameters. No '
          'consolidation settlement is calculated anywhere in the workbook, and no comparison is made '
          'with either Art. 3.6 tolerance. Sheet 3 computes immediate settlement by the Schmertmann '
          'method only, 0.70\u20130.90 in, and its conclusion (\u201cOK\u201d against 0.90 in / 1.0 in) '
          'is an elastic check that takes no account of the 18 ft clay layer. The omission is the '
          'substance of Item 051, not a presentational defect: the clay is the reason a Block C '
          'settlement calculation was called for, and its settlement is left unquantified.')
m.para(a, 'Governing value, and why the competing entry does not govern. Two statements compete in '
          'the record: the requirement (Specification 31 20 00 Art. 3.6.A as fixed for Block C by '
          'CB-DBM-001 Rev. 2 \u00a77.3, and the duty to compute the clay component placed on the '
          'Structural Engineer of Record by GIR Rev. 2 \u00a78.1 and \u00a79.1), and the note on '
          'CB-GEO-007 Sheet 4 that serviceability has been taken from the immediate-settlement result '
          'on Sheet 3. What governs is the requirement: Art. 3.6.A limits the settlement of the '
          'completed foundation system, and GIR \u00a78.1 requires the consolidation settlement of '
          'the clay to be computed and compared with it. The Sheet 4 note is not a computed value for '
          'the long-term component and cannot discharge the duty, because Sheet 3 by its own terms '
          '(Schmertmann elastic strain influence, sublayers to 2B below the footing base) excludes the '
          '18 ft clay layer. The competing entry is therefore not a second opinion on the same '
          'quantity; it is a statement that the quantity has not been evaluated.')
m.para(a, 'The item therefore cannot be closed on the design record as it stands, irrespective of '
          'what the recomputation below shows.')

# ---- F-2
m.sub(a, 'F-2  Recomputed using the parameters and the stress increase the design record itself '
         'carries, the clay consolidates 5.42 in; with the elastic settlement the total is 6.32 in  '
         '(R-1, R-5)')
m.para(a, 'Applying the consolidation equation of GIR Rev. 2 \u00a78.1 with Cc 0.28, e0 0.92, H 18 ft and \u03c3\u20320 '
          '1,850 psf to the design stress increase of 900 psf carried in CB-GEO-007 Sheet 2 (F12):',
     after=4)
import math as _math
_logterm = _math.log10((1850.0 + 900.0) / 1850.0)
m.para(a, 'Sc = 0.28 \u00d7 18 ft / (1 + 0.92) \u00d7 log\u2081\u2080[(1,850 + 900) / 1,850] \u00d7 12 '
          '= 2.625 \u00d7 %s \u00d7 12 = **%s in** (%s in before rounding to two decimals).'
          % (fnum(_logterm, 5), fnum(J['Sc_900']), fnum(J['Sc_900'], 3)), left=0.35, after=4)
m.bullet(a, 'Sc = **%s in** against the 1.0 in total tolerance of Art. 3.6.A \u2014 **%s%%** of the '
            'limit, a shortfall of **%s in**.'
            % (fnum(J['Sc_900']), fnum(100 * J['util_cons'], 0), fnum(J['Sc_900'] - 1.0)))
m.bullet(a, 'Adding the immediate settlement reported in CB-GEO-007 Sheet 3 (Si = %s in at the '
            'heaviest footing), total predicted settlement is **%s in** \u2014 **%s%%** of the 1.0 in '
            'limit.'
            % (fnum(J['params']['Si_max']), fnum(J['total_pred']), fnum(100 * J['util_total'], 0)))
m.bullet(a, 'The two-term path (Cr = %s from \u03c3\u20320 to \u03c3\u2032p = 1,900 psf, then Cc) '
            'gives %s in; because the preconsolidation margin is only 50 psf (OCR 1.03) the '
            'single-term expression governs and the difference is immaterial.'
            % (fnum(J['params']['Cr'], 3), fnum(J['Sc_900_twopart'])))
m.bullet(a, 'Stress headroom: with the recorded parameters, consolidation settlement reaches the '
            '1.0 in tolerance at a stress increase of only **%s psf**; once the 0.90 in of immediate '
            'settlement is counted, only **%s psf** of clay stress remains before the total tolerance '
            'is reached. The design \u0394\u03c3 of 900 psf is about %s times the value that alone '
            'would consume the whole tolerance.'
            % (fnum(J['q_at_1in'], 0), fnum(J['q_remaining_after_Si'], 1),
               fnum(900.0 / J['q_at_1in'], 1)))
m.para(a, 'Governing value, and why the competing entry does not govern. CB-GEO-007 Sheet 3 reports '
          '\u201cmaximum total settlement = 0.90 in, tolerance 1 in, OK\u201d. That value is the '
          'Schmertmann immediate settlement (Si) and nothing else; it is an input to the total, not '
          'the total. The quantity that governs is the sum required by the definition in Art. 3.6.A and '
          'GIR \u00a78.1 \u2014 the consolidation settlement of the clay computed from the recorded '
          'Table 5-1 parameters under the stress increase the design record itself carries, plus the '
          'immediate settlement. On the GIR expression that is 5.42 + 0.90 = 6.32 in; on the '
          'alternative two-term path from \u03c3\u20320 to \u03c3\u2032p it is 5.12 + 0.90 = '
          '%s in. Both are given here; the single-term value of 5.42 in governs because GIR '
          '\u00a78.1 states that the preconsolidation margin is only about 50 psf (\u03c3\u2032p '
          '1,900 psf against \u03c3\u20320 1,850 psf) so that virgin compression on Cc controls, '
          'and the two-term path is the lower bound. The Sheet 3 \u201cOK\u201d does not compete '
          'with either figure: it compares the elastic component alone against the tolerance and '
          'leaves the clay out. What governs for R-1 is therefore the total of **%s in**, against a '
          'limit of 1.0 in; the 0.90 in on Sheet 3 does not govern because it is not a total, and the '
          '5.42 in is the clay component of the governing total rather than a rival value. The two '
          'components are additive \u2014 immediate elastic compression of the sand and fill above '
          'the clay, and primary consolidation of the 18 ft clay layer beneath it \u2014 and the '
          'tolerance is exceeded **whether or not the immediate component is counted**: 5.42 in of '
          'consolidation alone is 542%% of the limit, and the immediate settlement on its own is '
          'already 90%% of the whole tolerance before any clay settlement occurs. The exceedance '
          'therefore does not depend on how the elastic and consolidation components are combined.'
          % (fnum(J['Sc_900_twopart'] + J['params']['Si_max']), fnum(J['total_pred'])))
m.para(a, 'The recomputation method reproduces the geotechnical engineer\u2019s own published values. '
          'GIR Rev. 2 Table 8-1 tabulates Sc at five stress increases; recomputing each from the '
          'Table 5-1 parameters returns the published figures to within rounding (Table 4-2), which '
          'confirms both the equation used and the parameter set. Table 8-1 itself already shows that '
          'the clay passes 1.0 in of consolidation settlement at a stress increase between 100 and '
          '300 psf \u2014 a factor of roughly 6 to 9 below the design stress increase of 900 psf.',
          after=4)

rows = [
 ['100', '0.7 in', '%s in' % fnum(J['table81']['100'])],
 ['300', '2.1 in', '%s in' % fnum(J['table81']['300'])],
 ['600', '3.8 in', '%s in' % fnum(J['table81']['600'])],
 ['1,000', '5.9 in', '%s in' % fnum(J['table81']['1000'])],
 ['1,200', '6.8 in', '%s in' % fnum(J['table81']['1200'])],
]
m.table(a, ['\u0394\u03c3 at clay mid-depth (psf)', 'GIR Table 8-1 as published', 'Recomputed in this '
            'review'], rows, [1.75, 1.60, 1.65], size=8, align_right=[0], after=8,
        caption='Table 4-2  Verification of the recomputation method against GIR Rev. 2 Table 8-1 '
                '(the GIR values as published are the record and govern; the recomputation is a check '
                'of method only)')

# ---- F-3
m.sub(a, 'F-3  The exceedance does not depend on the superposition used in the design record  '
         '(R-1, R-5)')
m.para(a, 'The design \u0394\u03c3 of 900 psf in CB-GEO-007 Sheet 2 is described as a Boussinesq '
          'superposition of four adjacent footings and no derivation of it is shown in the workbook. '
          'The same equation was therefore run on independent stress-increase bases, including a '
          'per-footing 2:1 spread from the footing underside to the clay mid-depth, which is the '
          'simplest defensible check of a single footing and cannot be increased by any judgement '
          'about adjacent loads:', after=4)
rows = [
 ['Design value carried in CB-GEO-007 Sheet 2 (superposition of four footings)', '1,850', '900',
  '%s' % fnum(J['Sc_900']), '5.4\u00d7'],
 ['As above, two-term Cr/Cc path to \u03c3\u2032p = 1,900 psf', '1,850', '900',
  '%s' % fnum(J['Sc_900_twopart']), '5.1\u00d7'],
 ['Reviewer\u2019s own recomputation of \u03c3\u20320 from the GIR Table 6-1 unit weights and a '
  'single water table at El. 742.0 (8 ft sand @ 118 pcf above groundwater, 4 ft submerged sand, 9 ft '
  'submerged clay @ 120 pcf) \u2014 sensitivity only, not a recorded value',
  '%s' % fnum(J['sigma0_profile'], 0), '900', '%s' % fnum(J['Sc_at_profile_sigma0']), '5.9\u00d7'],
 ['Reviewer\u2019s own recomputation of \u03c3\u20320 on the two-head regime measured by the '
  'piezometer array (shallow head El. 742.0 above the clay, deep head El. 738.0 below; linear head '
  'loss through the aquitard) \u2014 sensitivity only', '%s' % fnum(J['twohead']['sigma0_twohead'], 0),
  '900', '%s' % fnum(J['twohead']['Sc_twohead'], 2), '5.5\u00d7'],
 ['Per-footing 2:1 spread from the CB-GEO-007 underside El. 740.5 to mid-clay El. 729.0 (z = 11.5 ft), '
  'all 12 footings', '1,850', '629\u2013850', '4.00\u2013%s' % fnum(J['per_footing_2to1'][0][4]),
  '4.0\u20135.2\u00d7'],
 ['Per-footing 2:1 spread from the S-201 Rev. 4 Detail 3 underside El. 746.0 (z = 17.0 ft), all 12 '
  'footings', '1,850', '387\u2013544', '2.60\u2013%s' % fnum(J['per_footing_2to1_s201'][0][4]),
  '2.6\u20133.5\u00d7'],
 ['Governing footing F-C6 alone (7\u2032-6\u2033 sq., q 3,730 psf, z = 17.0 ft)', '1,850',
  '%s' % fnum(J['s201_det3']['dsigma'], 1), '%s' % fnum(J['s201_det3']['Sc']), '2.4\u00d7'],
]
m.table(a, ['Basis of the stress increase at clay mid-depth', '\u03c3\u20320 (psf)', '\u0394\u03c3 (psf)',
            'Sc (in)', '\u00d7 1.0 in limit'], rows,
        [2.85, 0.70, 0.75, 0.85, 0.85], size=8, align_right=[1, 2, 3, 4], after=8,
        caption='Table 4-3  Consolidation settlement on independent stress-increase bases (\u03c3\u20320 as noted, Cc 0.28, e0 0.92, H 18 ft)')
m.para(a, 'Every footing, on either geometry and however the load is spread, settles more than 2.3 in '
          'in consolidation alone; the lowest value in the table is still 2.4 times the whole 1.0 in '
          'tolerance. The 2:1 spread is a simple idealisation that ignores the contribution of '
          'neighbouring footings and therefore returns less than the 900 psf superposition; it is '
          'enough to establish that the exceedance is a property of the section, not an artefact of '
          'the design workbook\u2019s \u0394\u03c3. On effective stress the two recomputations of '
          'this review both sit below the %s psf carried in Table 5-1: %s psf on a single water table at '
          'El. 742.0 (the conservative bound, Sc %s in) and %s psf on the two-head regime the '
          'piezometers actually measure (Sc %s in). Neither figure is a value the record states: the '
          'Vantree summary records \u03c3\u20320 as 1,850 psf, \u201ccomputed from profile, water '
          'table El. 742.0\u201d, so the 1,685 psf is the reviewer\u2019s own recomputation from the '
          'GIR Table 6-1 unit weights on the same nominal water table and not what the record '
          'attributes, and the 165 psf between that recomputation and the recorded figure is a '
          'difference the record does not explain. The recorded 1,850 psf has been used throughout '
          'as the governing value, and the recomputations are sensitivities only. The residual '
          'difference and the basis of the recorded \u03c3\u20320 are drawn to Kelbrook\u2019s '
          'attention in Section 5 rather than resolved here.'
          % (fnum(J['params']['sigma0_rec'], 0), fnum(J['sigma0_profile'], 0),
             fnum(J['Sc_at_profile_sigma0'], 2), fnum(J['twohead']['sigma0_twohead'], 0),
             fnum(J['twohead']['Sc_twohead'], 2)))

# ---- F-4
m.sub(a, 'F-4  Predicted differential settlement was not computed; the verification check exceeds the '
         '30 ft tolerance  (R-2)')
m.para(a, 'Specification 31 20 00 Art. 3.6.A limits differential settlement to 0.5 in over 30 ft. '
          'CB-GEO-007 Sheet 3 declares a maximum differential of 0.2 in (0.4 of the 0.5 in tolerance, '
          '\u201cOK\u201d), but the figure is neither an adjacent-pair value nor a settlement on the '
          'clay. Cell E61 takes the spread of the elastic (Schmertmann) settlement between F-C6 and '
          'F-C12, footings 35.8 ft apart on the diagonal of the 26 ft \u00d7 24 ft grid (cell E59), '
          'while the two adjacent-column pairs listed on the same sheet (F-C6/F-C7 at 26 ft and '
          'F-C6/F-C2 at 24 ft, rows 57 and 58) give 0.08 in each. The \u201cmaximum differential (any '
          'adjacent pair)\u201d of cell E61 is therefore a 35.8 ft diagonal value and not an '
          'adjacent-pair value at all; the sheet mixes two gauge lengths under one heading, and no '
          'differential is computed on the consolidating clay. R-2 is not demonstrated by the design '
          'record.')
m.para(a, 'Using the per-footing consolidation settlements of F-3 (2:1 spread from underside El. '
          '740.5), tabulated footing by footing in Table 4-4, the largest difference between '
          'footings adjacent on the grid is **%s in between %s (Sc %s in) and %s (Sc %s in), 24 ft '
          'apart** \u2014 **%s%%** of the 0.5 in tolerance. The next pairs are %s in (%s/%s), %s in '
          '(%s/%s) and %s in (%s/%s); all of these are adjacent-column pairs at 24 ft (the north\u2013'
          'south grid spacing), and the largest difference across a 26 ft east\u2013west bay is %s in '
          '(%s/%s). This is a verification check, not an EOR calculation, and the EOR must produce '
          'the differential on its own stress model; but it indicates that the second tolerance is '
          'exceeded as well as the first.'
          % (fnum(J['worst_pred_diff'][0]), J['worst_pred_diff'][1], scmap_s(J, J['worst_pred_diff'][1]),
             J['worst_pred_diff'][2], scmap_s(J, J['worst_pred_diff'][2]),
             fnum(100 * J['util_diff_pred'], 0),
             fnum(J['pred_diff_top5'][1][0]), J['pred_diff_top5'][1][1], J['pred_diff_top5'][1][2],
             fnum(J['pred_diff_top5'][2][0]), J['pred_diff_top5'][2][1], J['pred_diff_top5'][2][2],
             fnum(J['pred_diff_top5'][3][0]), J['pred_diff_top5'][3][1], J['pred_diff_top5'][3][2],
             fnum(J['pred_diff_26_max'][0]), J['pred_diff_26_max'][1], J['pred_diff_26_max'][2]))
m.para(a, 'Basis for comparing a 24 ft difference with a limit written over 30 ft. The 0.97 in has '
          'not been scaled or extrapolated to 30 ft. Instead the per-footing consolidation '
          'settlements were interpolated bilinearly over the 12 footing positions on the 26 ft '
          '\u00d7 24 ft grid and every 30 ft gauge on that surface was searched directly, by the '
          'same method used for the monitoring surface in F-7. The maximum predicted difference on '
          'a **30 ft gauge is %s in** at about (%s ft, %s ft) on the grid with its axis at %s\u00b0 '
          '\u2014 **%s%%** of the 0.5 in tolerance. The longer gauge gives the larger value, so the '
          'exceedance does not depend on the shorter spacing at which the pair sits.'
          % (fnum(J['gauge30_pred'], 2), fnum(J['gauge30_pred_at'][0], 0),
             fnum(J['gauge30_pred_at'][1], 0), fnum(J['gauge30_pred_at'][2], 0),
             fnum(100 * J['util_diff_pred_gauge'], 0)))
# ---- Table 4-4: per-footing consolidation settlement
_grid = ['A/1', 'B/1', 'C/1', 'D/1', 'A/2', 'B/2', 'C/2', 'D/2', 'A/3', 'B/3', 'C/3', 'D/3']
_pf = sorted(J['per_footing_table'], key=lambda r: int(r[0].split('-C')[1]))
_rows = []
for _i, _r in enumerate(_pf):
    _rows.append([_r[0], _grid[_i], fnum(_r[2], 1), fnum(_r[1], 0), fnum(_r[3], 1), fnum(_r[4], 2),
                  '%s\u00d7' % fnum(_r[4], 1)])
_rows.append(['Range (lightest\u2013heaviest)', '\u2014', '8.5\u201310.5', '3,450\u20133,730',
              '628.6\u2013849.7', '4.00\u20135.17', '4.0\u20135.2\u00d7'])
m.table(a, ['Footing', 'Grid', 'B (ft)', 'q (psf)', '\u0394\u03c3 at mid-clay (psf)', 'Sc (in)',
            '\u00d7 1.0 in limit'], _rows, [1.25, 0.55, 0.65, 0.75, 1.15, 0.65, 0.80],
        size=8, align_right=[2, 3, 4, 5, 6], after=8,
        caption='Table 4-4  Per-footing consolidation settlement, 2:1 spread from underside El. 740.5 to mid-clay El. 729.0 (\u03c3\u20320 1,850 psf, Cc 0.28, e0 0.92, H 18 ft)')

# ---- F-5
m.sub(a, 'F-5  The footing geometry in the design calculation does not match the current drawings  '
         '(record conflict)')
m.para(a, 'CB-GEO-007 Sheet 2 analyses footings 8.5, 9.5 and 10.5 ft square bearing at underside El. '
          '740.5 (5.5 ft below the clay surface). S-201 Rev. 4, Detail 3 shows the typical Block C '
          'spread footing as 7\u2032-6\u2033 square by 2\u2032-0\u2033 deep with its underside at El. '
          '746.0, which places the bearing level 8.0 ft above the clay, and the monitoring record '
          '(D-06, Monitoring Points sheet) lists as-built sizes of 8.5 ft \u00d7 8.5 ft \u00d7 30 in, '
          '9.5 ft \u00d7 9.5 ft \u00d7 30 in and 10.5 ft \u00d7 10.5 ft \u00d7 36 in \u2014 a third set '
          'of dimensions. The depth to the clay layer governs the stress increase: on the design '
          'level (z = 11.5 ft) a single footing produces up to 850 psf at mid-clay; on the Detail 3 '
          'level (z = 17.0 ft) up to 544 psf (Table 4-3). The as-built footing record needed to '
          'settle the three is not on the file. This conflict does not change the disposition of '
          'Item 051 \u2014 all three geometries exceed the tolerance \u2014 but CB-GEO-007 Rev. 1 must '
          'be re-based on the as-built dimensions, and CB-DBM-001 Rev. 2 governs the interpretation '
          'in the meantime.')

# ---- F-6
m.sub(a, 'F-6  Monitored total settlement has reached 0.61 in \u2014 61% of the total tolerance \u2014 '
         'and the rate is increasing  (R-1, R-4)')
m.para(a, 'The Block C monitoring record (D-06, SM-BLKC-2026-Rev14, kept by Rowan Bay Constructors, '
          'Inc. \u2014 Survey Crew 3, party chief Dennis Halloran, PLS) comprises 12 brass-pin points MP-1 to MP-12 set in the column pedestals, '
          'read by precise closed-loop differential leveling from BM-SITE-A1 with a two-peg check each '
          'round. Fifteen rounds were taken at 14-day intervals from 12/12/2025 to 06/26/2026; Round 1 '
          'is the zero baseline. The record states that every round closed within the stated tolerance '
          'of 0.004 ft \u221aK and that independent recovery of BM-SITE-A1 from BM-SITE-A2 varies '
          'by not more than 0.003 ft (D-06, Cover). The raw closure sheets (field books FB-C-01 to '
          'FB-C-04) are not on the record, so benchmark stability rests on that statement rather '
          'than on a re-check of the loop data.', after=4)
m.para(a, 'Settlement at 06/26/2026 (Table 4-5) ranges from **0.31 in at MP-12 to 0.61 in at MP-7**. '
          'The maximum, MP-7, is on the interior footing FTG-C7 (grid C/2, 10.5 ft \u00d7 10.5 ft '
          '\u00d7 36 in, recorded as the heaviest tributary load) and equals **%s%% of the 1.0 in total '
          'tolerance** of Art. 3.6.A, leaving 0.39 in of the tolerance unused. The interior and edge '
          'footings on the '
          '10.5 ft and 9.5 ft sizes carry the larger movements and the corner footings the smaller, '
          'as expected. Monthly Progress Report No. 014 \u00a75 records the same figure.' % fnum(100 * J['util_obs'], 0),
     after=4)

MP = [('MP-1', 'FTG-C1, grid A/1 (NW corner, 8.5 ft)', 750.124),
      ('MP-2', 'FTG-C2, grid B/1 (north edge, 9.5 ft)', 750.081),
      ('MP-3', 'FTG-C3, grid C/1 (north edge, 9.5 ft)', 750.153),
      ('MP-4', 'FTG-C4, grid D/1 (NE corner, 8.5 ft)', 750.062),
      ('MP-5', 'FTG-C5, grid A/2 (west edge, 10.5 ft)', 750.112),
      ('MP-6', 'FTG-C6, grid B/2 (interior, 10.5 ft)', 750.045),
      ('MP-7', 'FTG-C7, grid C/2 (interior, 10.5 ft, heaviest load)', 750.094),
      ('MP-8', 'FTG-C8, grid D/2 (east edge, 10.5 ft)', 750.138),
      ('MP-9', 'FTG-C9, grid A/3 (SW corner, 9.5 ft)', 750.071),
      ('MP-10', 'FTG-C10, grid B/3 (south edge, 9.5 ft)', 750.131),
      ('MP-11', 'FTG-C11, grid C/3 (south edge, 8.5 ft)', 750.098),
      ('MP-12', 'FTG-C12, grid D/3 (SE corner, 8.5 ft)', 750.055)]
rows = []
for pid, loc, base in MP:
    s = abs(J['final_readings'][pid])
    rows.append([pid if pid != 'MP-7' else '**MP-7**', loc, '%.3f' % base, '%s' % fnum(s),
                 '%s%%' % fnum(100 * s, 0)])
m.table(a, ['Point', 'Location', 'Baseline El. (ft NAVD88)', 'Settlement to 06/26/2026 (in)',
            '% of 1.0 in'], rows, [0.55, 2.55, 1.05, 1.35, 0.70], size=8, align_right=[2, 3, 4],
        after=8, caption='Table 4-5  Block C monitoring points \u2014 cumulative settlement to 06/26/2026 (SM-BLKC-2026-Rev14, Round 15)')

m.para(a, 'The MP-7 history (Table 4-6) shows the rate increasing, not decaying: the increment over '
          'successive 14-day rounds grows from 0.03 in to 0.07 in. The rate over the first three '
          'intervals is %s in/day; over the most recent three intervals %s in/day; and over the last '
          'interval %s in/day, still rising. The monitoring firm\u2019s own notes record the same: '
          '\u201cRound-to-round settlement rate has not stabilized \u2026 Rate not decreasing.\u201d '
          'At the last observed rate the remaining 0.39 in would be consumed in about %s days, i.e. '
          'about %s \u2014 that figure is an illustration of the trend only and is not a prediction '
          'of the date of exceedance.'
          % (fnum(J['mp7']['rate_first'], 5), fnum(J['mp7']['rate_last3'], 5),
             fnum(J['mp7']['rate_last'], 4), fnum(J['mp7']['days_to_1in'], 0),
             '12 September 2026'), after=4)
rows = []
for k, (d, s) in enumerate(zip(J['mp7']['dates'], J['mp7']['series'])):
    inc = '' if k == 0 else '%s' % fnum(-J['mp7']['increments'][k - 1])
    rate = '' if k == 0 else '%s' % fnum(-J['mp7']['increments'][k - 1] / 14.0, 4)
    rows.append(['%d' % (k + 1), d, '%s' % fnum(abs(s)), inc, rate])
m.table(a, ['Round', 'Date', 'Cumulative settlement (in)', 'Increment in 14 d (in)', 'Rate (in/day)'],
        rows, [0.55, 1.05, 1.55, 1.55, 1.05], size=8, align_right=[2, 3, 4], after=8,
        caption='Table 4-6  MP-7 (FTG-C7, heaviest tributary load) \u2014 rounds 1 to 15, 12/12/2025 to 06/26/2026')

# ---- F-7
m.sub(a, 'F-7  Monitored differential settlement is within tolerance but over half used  (R-2, R-4)')
m.para(a, 'Differential settlement across the monitored footprint has not reached the 0.5 in '
          'tolerance. The largest difference between any two monitoring points that are adjacent on '
          'the 26 ft \u00d7 24 ft footing grid is **0.23 in over 24 ft** (%s/%s and %s/%s), which is '
          '**%s%%** of the tolerance. Because the tolerance is written over 30 ft, the settlement '
          'surface was also interpolated bilinearly over the 12-point grid and searched for the '
          'largest difference on any 30 ft gauge (Table 4-7); the maximum found is **%s in**, at about '
          '(%s ft, %s ft) on the grid with its axis at %s\u00b0, %s%% of the tolerance. Equivalent '
          'angular distortion is about '
          '1/%s (adjacent points) and 1/%s (30 ft gauge); no angular-distortion or tilt limit '
          'applicable to Block C was found in the governing documents, so those values are reported '
          'for the record only and no acceptance is claimed against them.'
          % (J['adjacent_top5'][0][1], J['adjacent_top5'][0][2], J['adjacent_top5'][1][1],
             J['adjacent_top5'][1][2], fnum(100 * J['util_diff_adj'], 0), fnum(J['gauge30_max'], 3),
             fnum(J['gauge30_location'][0], 0), fnum(J['gauge30_location'][1], 0),
             fnum(J['gauge30_location'][2], 0), fnum(100 * J['util_diff_gauge'], 0),
             J['angular_dist_adj'], J['angular_dist_gauge']),
     after=4)
m.para(a, 'Governing record, and why the competing statement does not govern. CB-GEO-007 Sheet 3 '
          'declares Block C footing serviceability \u201cSATISFACTORY\u201d on a total of 0.9 in and '
          'a differential of 0.2 in. What governs on this point is the as-run monitoring record '
          '(SM-BLKC-2026-Rev14), because Art. 3.6.A is a limit on the settlement that actually '
          'occurs, and the record reports 0.61 in at MP-7 with the rate still increasing and a '
          'spread of %s in between MP-7 and MP-12 (%s ft apart on the diagonal of the grid) \u2014 '
          'that spread alone already exceeds the 0.2 in the calculation declared, and uses %s%% of '
          'the 0.5 in tolerance on a gauge longer than 30 ft. The Sheet 3 declaration does not '
          'compete with the measurement: it is an elastic estimate on a different geometry (F-5), '
          'its 0.2 in is the 35.8 ft diagonal spread noted in F-4, and it contains no consolidation '
          'component. The measured values therefore govern the present position, and they are all '
          'that can be said until the EOR produces the analysis the design requires.'
          % (fnum(J['worst_spread']['diff'], 2), fnum(J['worst_spread']['spacing'], 1),
             fnum(100 * J['worst_spread']['util'], 0)), after=4)
rows = [
 ['MP-8 / MP-12  (D/2 \u2013 D/3)', '24', '%s' % fnum(J['adjacent_top5'][0][0]), '%s%%'
  % fnum(100 * J['adjacent_top5'][0][0] / 0.5, 0)],
 ['MP-3 / MP-7  (C/1 \u2013 C/2)', '24', '%s' % fnum(J['adjacent_top5'][1][0]), '%s%%'
  % fnum(100 * J['adjacent_top5'][1][0] / 0.5, 0)],
 ['MP-6 / MP-10  (B/2 \u2013 B/3)', '24', '%s' % fnum(J['adjacent_top5'][2][0]), '%s%%'
  % fnum(100 * J['adjacent_top5'][2][0] / 0.5, 0)],
 ['MP-11 / MP-12  (C/3 \u2013 D/3)', '26', '%s' % fnum(J['adjacent_top5'][3][0]), '%s%%'
  % fnum(100 * J['adjacent_top5'][3][0] / 0.5, 0)],
 ['Worst 30 ft gauge on the interpolated surface', '30', '%s' % fnum(J['gauge30_max'], 3), '%s%%'
  % fnum(100 * J['util_diff_gauge'], 0)],
 ['%s / %s (widest point-to-point spread, not a 30 ft gauge)' % (J['worst_spread']['a'],
  J['worst_spread']['b']), '%s' % fnum(J['worst_spread']['spacing'], 1),
  '%s' % fnum(J['worst_spread']['diff'], 2), '%s%%'
  % fnum(100 * J['worst_spread']['util'], 0)],
]
m.table(a, ['Point pair / gauge', 'Spacing (ft)', 'Differential (in)', '% of 0.5 in limit'], rows,
        [2.35, 0.90, 1.10, 1.10], size=8, align_right=[1, 2, 3], after=8,
        caption='Table 4-7  Differential settlement to 06/26/2026 against the 0.5 in over 30 ft tolerance')

# ---- F-8
m.sub(a, 'F-8  The monitored magnitude and rate cannot both be reconciled with the predicted '
         'settlement \u2014 the record does not show which case governs  (R-1, R-5)')
m.para(a, 'The recorded coefficient of consolidation (cv 4.4\u00d710\u207b\u2074 cm\u00b2/s = %s '
          'ft\u00b2/day \u2014 the rounded design value on the Vantree \u201cSummary \u2014 Design '
          'Params\u201d sheet, the mean of the specimen values 4.5 and 4.3\u00d710\u207b\u2074 cm\u00b2/s '
          'and within the 4 to 5\u00d710\u207b\u2074 virgin range quoted there) and the double-drained '
          '18 ft layer (Hdr 9 ft) fix how fast the clay can '
          'settle. Over the %d days from the 12/12/2025 baseline to the 06/26/2026 round the time '
          'factor is Tv = cv\u00b7t/Hdr\u00b2 = %s, for which Terzaghi theory gives a degree of '
          'consolidation U = %s%%. Fifty per cent consolidation takes about %s days, ninety per cent '
          'about %s days (4.6 years); the layer is in the early, steep part of the curve, and most of '
          'the settlement is still to come.'
          % (fnum(J['params']['cv_ft2day'], 5), J['time']['t_days'], fnum(J['time']['Tv'], 3),
             fnum(100 * J['time']['U_196'], 1), fnum(J['time']['t50'], 0), fnum(J['time']['t90'], 0)), after=4)
m.para(a, 'Read against that clock the field record does not close on the design prediction (Table '
          '4-8). If the design stress increase had been in place from the baseline, 35.5% of the 5.42 '
          'in of consolidation settlement \u2014 1.93 in \u2014 would have occurred by 06/26/2026, '
          'three times the 0.61 in measured. The measured rate, on the other hand, 0.0050 in/day over '
          'the last interval, is almost exactly the rate theory gives at Tv 0.099 for the full design '
          'load (0.0049 in/day). Cumulative and rate therefore point to different ultimate '
          'settlements: about 1.7 in from the cumulative on the full-load clock, about 3.1 in from '
          'the ratio of rate to cumulative (which behaves as though the load had been in place only '
          'about 61 days), against 5.42 to 6.32 in from the design stress increase.', after=4)
m.para(a, 'Governing value, and why the competing entry does not govern. CB-GEO-007 Sheet 3 applies '
          'the Schmertmann correction factor C2 = 1.00 for t = 0.1 yr \u2014 a short-term, immediate '
          'elastic value \u2014 and computes no time rate or duration for the clay; Sheet 4 leaves the '
          'consolidation out altogether. What governs is the long-term (ultimate) settlement of the '
          'completed foundation system, because that is the quantity Art. 3.6.A limits and Art. 3.6.B '
          'applies: a design accepted on a 0.1-year elastic value would be accepted without the '
          'settlement the layer will actually develop. GIR Rev. 2 \u00a78.1 records that primary '
          'consolidation of the clay \u201cis expected to require on the order of several years\u201d, '
          'and the recorded cv and drainage path reproduce that: with cv 4.4\u00d710\u207b\u2074 '
          'cm\u00b2/s (%s ft\u00b2/day) and Hdr 9 ft, 90%% consolidation takes %s days (4.6 years) and '
          '95%% takes %s days (6.1 years), and over the 196-day monitoring window only %s%% has occurred. '
          'CB-GEO-007 Sheet 5 quotes cv as 4.5\u00d710\u207b\u2074 cm\u00b2/s (0.042 ft\u00b2/day), '
          'the single B-06 specimen value, which would give 90%% consolidation in 1,641 days; the '
          'difference is 2%% and changes nothing. The Vantree summary design value of 4.4\u00d710\u207b\u2074 '
          'cm\u00b2/s governs because it is the rounded mean of both specimens and the value stated '
          'applicable to the full 18 ft aquitard. On either value the clay is in the early part of its '
          'consolidation curve at the verification date, which is why the monitored 0.61 in cannot be '
          'read as evidence that the long-term settlement will be small.'
          % (fnum(J['params']['cv_ft2day'], 5), fnum(J['time']['t90'], 0), fnum(J['time']['t95'], 0),
             fnum(100 * J['time']['U_196'], 1)), after=4)
rows = [
 ['Coefficient of consolidation cv (Vantree summary design value, Taylor \u221at)', '%s ft\u00b2/day' % fnum(J['params']['cv_ft2day'], 5)],
 ['Drainage path Hdr (18 ft layer, double drainage)', '%d ft' % J['params']['Hdr']],
 ['Elapsed time t, 12/12/2025 to 06/26/2026', '%d days' % J['time']['t_days']],
 ['Time factor Tv = cv\u00b7t/Hdr\u00b2', '%s' % fnum(J['time']['Tv'], 3)],
 ['Degree of consolidation U(Tv) \u2014 Terzaghi, U = 2\u221a(Tv/\u03c0) for Tv < 0.197',
  '%s%%' % fnum(100 * J['time']['U_196'], 1)],
 ['Time to 50% / 90% / 95% consolidation', '%s d / %s d (4.6 yr) / %s d (6.1 yr)'
  % (fnum(J['time']['t50'], 0), fnum(J['time']['t90'], 0), fnum(J['time']['t95'], 0))],
 ['Consolidation settlement by 06/26/2026 if the design load had been in place since the baseline',
  '%s in (U \u00d7 5.42 in)' % fnum(J['time']['Sc_at_196_if_full'])],
 ['Settlement observed at MP-7, 06/26/2026, as a share of that value', '0.61 in = 32%'],
 ['Rate predicted at Tv 0.099 for the design load / rate observed in the last interval',
  '%s / 0.0050 in/day' % fnum(J['time']['rate_pred_full'], 5)],
 ['Tv and U implied by the observed ratio of rate to cumulative; effective age of the load',
  'Tv %s, U %s%% \u2248 %d days' % (fnum(J['time']['Tv_rc'], 3), fnum(100 * J['time']['U_rc'], 1),
                                    J['time']['t_eff_rc'])],
 ['Ultimate consolidation settlement implied by the record: from the cumulative / from the rate '
  'ratio / from the design \u0394\u03c3',
  '%s in / %s in / %s in' % (fnum(J['time']['implied_ultimate_if_all_cons']),
                              fnum(J['time']['Sc_ult_rc']), fnum(J['Sc_900']))],
 ['Share of the design \u0394\u03c3 that would reconcile 0.61 in with the predicted settlement',
  '\u2248 %s%% (\u2248 %d psf)' % (fnum(100 * J['time']['frac_load_needed'], 0),
                                  round(900 * J['time']['frac_load_needed']))],
 ['Consolidation settlement at %s%% of the design \u0394\u03c3 (270 psf) \u2014 sensitivity'
  % fnum(100 * 0.30, 0), '%s in (still > 1.0 in)' % fnum(J['time']['Sc_270'])],
]
m.table(a, ['Quantity', 'Value'], rows, [3.55, 3.10], size=8, after=8,
        caption='Table 4-8  Rate of consolidation \u2014 predicted from the recorded cv against the monitored record')
m.para(a, 'The loading history recorded on the Notes sheet of D-06 explains part of the difference: '
          'the footings were complete and backfilled in 12/2025, Level-1 columns and the Level-2 '
          'slab followed in 01\u201302/2026, Level-2 partitions, Level-3 framing and roof steel in '
          '03\u201305/2026 and the podium slab-on-grade in 06/2026, so the design stress increase has '
          'been applied progressively and the full design load may not be on the clay. It does not '
          'explain all of it, and the record does not quantify the load in place at any round \u2014 '
          'whether measured by load counts, column shortening or a construction load record. Two '
          'readings remain open and only the EOR can close them: either the clay has been loaded to '
          'a large part of the design pressure, in which case the predicted 5.4 to 6.3 in will '
          'develop and the tolerances are exceeded several times over; or the actual stress increase '
          'is far below the 900 psf carried in CB-GEO-007 Sheet 2, in which case that figure is not '
          'supported by the design record and must be re-derived. On either reading the implied '
          'ultimate settlement exceeds 1.0 in: the record\u2019s own figures, 1.7 in and 3.1 in, are '
          '1.7 and 3.1 times the tolerance, and the design figure is 5.4 times it. Even the stress '
          'increase that alone would produce 1.0 in of consolidation is only 140 psf, 15.6% of the '
          'design value.')

# ---- F-9
m.sub(a, 'F-9  Gaps and inconsistencies in the record relied on')
for txt in [
 'Pore-pressure regime: the piezometer record (D-12, Table 4-1, 19 rounds to 06/28/2026) shows a '
 'shallow water table at El. 742.0 in the upper sand and a confined head of El. 738.0 in the '
 'aquifer below the clay, and the readings are steady within a few tenths of a foot with no '
 'trend from fill, piling or excavation. The clay therefore carries a downward head loss of '
 'about 4 ft over its 18 ft thickness, so pore pressure at mid-depth is not single-hydrostatic: '
 'assuming a single water table at El. 742.0 (the basis of the recomputed \u03c3\u20320 in F-3) '
 'understates \u03c3\u20320 by about 125 psf. On the measured two-head regime \u03c3\u20320 at '
 'mid-clay is %s psf and Sc is %s in, still 5.5 times the tolerance (Table 4-3), so the finding '
 'does not turn on the assumption; but the EOR should state which pore-pressure profile its '
 'recorded \u03c3\u20320 of 1,850 psf rests on.' % (fnum(J['twohead']['sigma0_twohead'], 0),
                                                     fnum(J['twohead']['Sc_twohead'], 2)),
 'Subgrade acceptance and fill: Specification 31 20 00 Art. 1.6 requires the subgrade to be '
 'proof-rolled before structural fill and Art. 3.4.B requires fill at not less than 95% of D1557 '
 'Method C. The only field observation on the file (KGI-FO-2026-0528) covers Block A basement and '
 'Block B fill placement; there is no Block C subgrade or proof-roll record. The Art. 3.6 '
 'tolerances apply to the foundation system on the accepted subgrade and structural fill.',
 'Monitoring provenance: the Block C log is kept by the contractor\u2019s survey crew (Rowan Bay, '
 'Survey Crew 3; party chief Dennis Halloran, PLS), transmitted to Marcus Whitfield and Steven '
 'Kendrow, copied to the Owner\u2019s Representative file, at Rev. 14. It is not a submittal and has '
 'not been reviewed by the Owner\u2019s laboratory. Block C subgrade observation is not recorded '
 '(above) and no as-built footing survey has been issued, so the baseline of 12/12/2025 cannot be '
 'tied to the completion of the footings on the record. Precision is stated as \u00b10.01 in for '
 'differential.',
 'Submittal status: submittal 31-BM-B, Settlement Monitoring Program \u2014 Block C, was received '
 '12/03/2025 and reviewed 12/15/2025 with disposition NM, Rev. 0; the monitoring actually being '
 'produced is Rev. 14 of a contractor worksheet. No submittal carries the Block C settlement '
 'calculation.',
 'Parameter provenance: Cc, Cr, e0, cv and \u03c3\u2032p come from specimens B-06 U3 (El. 729.5) and '
 'B-08 U2 (El. 728.7), taken in and beside the Block B plant-room and Blocks A/B, and reported as '
 'applicable to the full 18 ft aquitard. Boring B-09 is the Block C boring (ground El. 749.9). The '
 'geotechnical engineer should confirm that the two specimens represent the clay beneath Block C, '
 'and that secondary compression has been considered; no secondary compression is included in the '
 'prediction above, which would increase the settlement.',
 'Transcription in Sheet 5: the parameter sheet records the specimens at El. 727.5 and El. 731.0 '
 'where the Vantree report and the boring logs put B-06 U3 at El. 729.5 and B-08 U2 at El. 728.7, '
 'gives natural water content as 33.4% and 32.9% where the boring logs show 25\u201328% in the clay, '
 'LL 41 against LL 34\u201339 in the GIR, and quotes cv as the single B-06 value 4.5\u00d710\u207b\u2074 '
 'cm\u00b2/s (0.042 ft\u00b2/day) against the 4.4\u00d710\u207b\u2074 cm\u00b2/s design mean '
 '(0.0409 ft\u00b2/day) used here from the Vantree summary. None of these changes the conclusion, but '
 'they show that Sheet 5 was not checked against the source documents and must be in the next issue.',
 'Criteria citation: the CB-GEO-007 cover cites an \u201cOwner\u2019s Basis of Design memo (Rev. 1, '
 '06/12/2025)\u201d and AISC Design Guide 3 / Bjerrum limits as the criteria source. That memo is '
 'not in the record and the governing criteria for Block C are Specification 31 20 00 Rev. 3 '
 'Art. 3.6 as fixed by CB-DBM-001 Rev. 2 \u00a77.3. The review has applied the governing criteria; '
 'the cover must be corrected in the next issue.',
 'Records currency: the newest settlement round on file is 06/26/2026. The 07/10/2026 round (Round '
 '16) and later rounds have not been issued, so the position 24 days before the Level-3 pour is not '
 'in the record. The 07/14/2026 pour-readiness notice from Steven Kendrow (D-10) does not address '
 'Block C settlement at all.',
 'Checked and found consistent: the effective stress at the footing base used in CB-GEO-007 Sheet 3 '
 '(1,027 psf) reproduces from the recorded unit weights (%s psf), so the elastic calculation rests '
 'on the right density profile.' % fnum(J['s0_ftg_base'], 0),
]:
    m.bullet(a, txt)

# ---- F-10
m.sub(a, 'F-10  The notification and reporting duties of Specification 31 20 00 Art. 3.6.B and '
         '3.6.C are engaged and are not evidenced')
m.para(a, 'Art. 3.6.B is written as a trigger on prediction as well as on measurement: \u201cWhere '
          'predicted or monitored settlements exceed the tolerances of Paragraph A, the Structural '
          'Engineer of Record shall be notified in writing and no additional load shall be applied '
          'until a written disposition is issued.\u201d Predicted total settlement of 6.32 in exceeds '
          'the 1.0 in tolerance, and the predicted differential (0.97 in between adjacent footings 24 ft '
          'apart, %s in on a 30 ft gauge) exceeds 0.5 in; the ' % fnum(J['gauge30_pred'], 2) +
          'condition is therefore met on the design record alone. No written notification and no '
          'written disposition are on the file.')
m.para(a, 'Art. 3.6.C requires that cumulative settlement approaching either tolerance be reported '
          'immediately to the Owner\u2019s Representative Engineer. At %s%% of the total tolerance '
          'with the rate rising, and %s%% of the differential tolerance on the 30 ft gauge, the '
          'approaching condition is met. ' % (fnum(100 * J['util_obs'], 0),
                                              fnum(100 * J['util_diff_gauge'], 0)) + 'The monitoring rounds are transmitted round by round to the '
          'contractor\u2019s superintendent and project executive and copied to the Owner\u2019s '
          'Representative file, and the position is recorded in MPR No. 014 \u00a75; but no separate '
          'written report of approaching tolerance is on the record, and the monitoring round '
          'transmittal is not the report the article calls for.')

# ============================================ 5. CONCLUSION AND RECOMMENDATION
a = m.a_conc
m.para(a, '**Disposition: NOT VERIFIED. Item 051 remains OPEN.**', after=4)
m.para(a, 'The record as it stands does not establish that long-term consolidation settlement of the '
          'Stratum 2 clay beneath the Block C spread footings meets the settlement tolerances of '
          'Specification 31 20 00 Rev. 3 Art. 3.6.A. The reasons are independent of one another and '
          'each is sufficient:')
m.numitem(a, '(a)', 'The consolidation settlement analysis the geotechnical report requires of the '
           'Structural Engineer of Record (GIR Rev. 2 \u00a78.1, \u00a79.1) has not been produced. '
           'CB-GEO-007 Rev. 0, Sheet 4, is blank and marked \u201cNot computed\u201d; the workbook '
           'demonstrates immediate settlement only.')
m.numitem(a, '(b)', 'Recomputed from the recorded parameters (Cc 0.28, e0 0.92, H 18 ft, \u03c3\u20320 '
           '1,850 psf) using the design record\u2019s own stress increase of 900 psf, the clay '
           'consolidates %s in \u2014 %s%% of the 1.0 in total tolerance \u2014 and total settlement '
           'with the 0.90 in of immediate settlement is %s in, %s%% of the tolerance. The tolerance is '
           'exceeded whether or not the immediate component is counted, and the value that governs is '
           'the long-term (ultimate) settlement, not a short-term elastic value: with cv 4.4\u00d710\u207b\u2074 '
           'cm\u00b2/s over the 9 ft drainage path, 90%% consolidation takes %s days (4.6 years). The exceedance '
           'survives every sensitivity tested: it is 2.4 times the tolerance for the single governing '
           'footing on the shallower S-201 geometry, and 4.0 to 5.2 times for the 12 footings on the '
           'design geometry. Predicted differential settlement also exceeds the 0.5 in over 30 ft '
           'tolerance: %s in on a 30 ft gauge and %s in between adjacent footings 24 ft apart.'
           % (fnum(J['Sc_900']), fnum(100 * J['util_cons'], 0), fnum(J['total_pred']),
              fnum(100 * J['util_total'], 0), fnum(J['time']['t90'], 0),
              fnum(J['gauge30_pred'], 2), fnum(J['worst_pred_diff'][0], 2)))
m.numitem(a, '(c)', 'Settlement actually monitored has reached %s in at MP-7 at 06/26/2026 (%s%% of '
           'the total tolerance; %s in or %s%% of the differential tolerance on a 30 ft gauge), and '
           % (fnum(J['mp7']['cum'], 2), fnum(100 * J['util_obs'], 0), fnum(J['gauge30_max'], 3),
              fnum(100 * J['util_diff_gauge'], 0)) +
           'the rate is rising (0.0021 to 0.0050 in/day). The record\u2019s own figures imply an '
           'ultimate consolidation settlement of 1.7 to 3.1 in, still above the tolerance. The '
           'condition the specification calls \u201capproaching either tolerance\u201d is present and '
           'the reporting, notification and hold provisions of Art. 3.6.B and 3.6.C are engaged. '
           'Neither a written notification to the SEOR with the SEOR\u2019s written disposition, nor '
           'the immediate report of approaching tolerance to the Owner\u2019s Representative '
           'Engineer, is on the record.')
m.para(a, '**What can and cannot be confirmed as of 07/20/2026.** The verification date of '
          '07/20/2026 cannot be achieved on the current record, and no disposition other than NOT '
          'VERIFIED can be issued: the analysis that would allow a comparison against the tolerances '
          'has not been produced by the responsible engineer, and the settlement the monitoring '
          'already shows is still developing with a rising rate. What can be confirmed is what has '
          'been measured to 06/26/2026 and what the recorded parameters give when the missing '
          'calculation is carried out. That is a verification finding, not an acceptance, and it '
          'does not close Item 051.')
m.para(a, '**Consequence for the Level-3 concrete placement.** The Block C footings are not listed '
          'on the register as one of the conditions of the 07/22/2026 Level-3 release (Items 052, '
          '053 and 057 at minimum, supported by 050 and 055) and this memorandum does not purport to '
          'add or remove any of those conditions. What does apply independently of the register '
          'schedule is Art. 3.6.B: where predicted settlement exceeds the tolerance, no additional '
          'load is to be applied to the Block C foundation system until the Structural Engineer of '
          'Record has issued a written disposition. The Level-3 framing, the podium slab-on-grade '
          'and any other load added over Block C would be additional load on the Block C foundation '
          'system, and the condition stands whatever the register schedule says. It should not be '
          'read as released by the Level-3 verification of other items.')
m.para(a, '**Required before Item 051 can be closed.** Table 5-1 lists what has to be produced, by '
          'whom, and what evidence will close each point. Item 051 will be re-verified against that '
          'evidence; no other reviewer is asked to close any part of it. Reconsideration is possible '
          'once items 1 and 2 below are in the record, and not before.', after=4)

rows = [
 ['1', 'Revised, sealed Block C settlement calculation CB-GEO-007 Rev. 1, completing Sheet 4 as GIR '
  'Rev. 2 \u00a78.1 requires: the stress increase at clay mid-depth derived per footing, the '
  'consolidation settlement, total settlement with immediate settlement, differential over a 30 ft '
  'gauge, and the comparison with Specification 31 20 00 Rev. 3 Art. 3.6 tolerances. The geometry '
  'must be reconciled with S-201 Rev. 4 Detail 3 and the as-built footings, the cover criteria '
  'corrected to Art. 3.6 (CB-DBM-001 Rev. 2 \u00a77.3), and the \u0394\u03c3 of 900 psf shown to be '
  'supported by the actual framing loads on the clay, including the loading staged to date.',
  'Structural Engineer of Record \u2014 Gregory Nash, PE, Calloway Braddock', 'Sealed CB-GEO-007 '
  'Rev. 1 issued on the record; before any further load is placed over Block C.'],
 ['2', 'Sealed written disposition under Specification 31 20 00 Rev. 3 Art. 3.6.B addressing the '
  'predicted exceedance and the 0.61 in observed \u2014 either a written acceptance with the '
  'technical basis and the acceptance criteria relied on, or a remedial scheme consistent with the '
  'GIR Rev. 2 \u00a79.1 remedies (for example a mat, deepening or reduction of the load carried on the '
  'clay) with its own predicted settlements against Art. 3.6.A.', 'Structural Engineer of Record '
  '\u2014 Gregory Nash, PE, Calloway Braddock', 'Sealed disposition letter. Until it is issued, no '
  'additional load on the Block C foundation system.'],
 ['3', 'Written notification to the Structural Engineer of Record, and the immediate report of '
  'approaching tolerance to the Owner\u2019s Representative Engineer, required by Art. 3.6.B and '
  '3.6.C respectively; Item 051 to be recorded as NOT VERIFIED and kept open on the register; the '
  'next round (Round 16, 07/10/2026) and subsequent rounds to be called for and re-verified.',
  'Thelbridge \u2014 Adrian Vance, Project Engineer (register owner and signatory)', 'Transmitted '
  'copy of this memorandum as the notice to the SEOR and the report to the Owner; register entry '
  'updated; monitoring rounds on file.'],
 ['4', 'Continue the 14-day monitoring rounds without interruption; issue Round 16 (07/10/2026) and '
  'later rounds; give written notice to the Owner\u2019s Representative Engineer immediately if '
  'either tolerance is approached further; issue the as-built footing record (dimensions, underside '
  'elevations) and the Block C subgrade proof-roll acceptance record under Art. 1.6; submit the '
  'Block C monitoring log as a submittal.', 'Rowan Bay Constructors, Inc. \u2014 Steven Kendrow '
  '(Project Executive) / Marcus Whitfield (Superintendent)', 'Rounds 16 and later on the record; '
  'as-built and subgrade acceptance records; submittal covering the monitoring log.'],
 ['5', 'Confirm the effective stress basis and the pore-pressure profile behind the recorded '
  '\u03c3\u20320 of 1,850 psf (recorded as computed from the profile with water table El. 742.0; the '
  'reviewer\u2019s own recomputation gives %s psf on a single water table at El. 742.0 and %s psf '
  'on the measured two-head regime), confirm that specimens B-06 U3 and B-08 U2 represent the clay '
  'beneath Block C (boring B-09, which was sampled with split spoons only and has no '
  'consolidation test), and state whether secondary compression has been allowed for.'
  % (fnum(J['sigma0_profile'], 0), fnum(J['twohead']['sigma0_twohead'], 0)),
  'Kelbrook Geotechnical \u2014 Alden Roscombe, PE (reviewer of record), with Thomas Kilbray',
  'Written confirmation from the geotechnical engineer, signed and sealed. Confirmation obtained '
  'after 07/20/2026 does not retrospectively close the disposition of that date: the item is '
  're-verified on whatever is on the record when it is issued.'],
 ['6', 'Decision on cost and programme consequences if the SEOR\u2019s disposition requires a '
  'remedial scheme, and acceptance of the Owner\u2019s risk position on the continuing settlement '
  'of Block C.', 'Thornbury State University \u2014 Rachel Marlbeck (Owner)', 'Owner\u2019s '
  'direction following item 2.'],
]
m.table(a, ['#', 'What must be produced', 'Who is required to produce it', 'Evidence that closes the '
            'point / timing'], rows, [0.28, 2.62, 1.40, 2.45], size=8, after=8,
        caption='Table 5-1  What must be produced before Item 051 can be closed, by whom, and the evidence required')

m.para(a, 'I have not verified Items 050, 052, 053, 055 or 057 and express no view on them. This '
          'memorandum addresses Item 051 only, and the determination is made on the record available '
          'at 07/20/2026.', after=6)

# ------------------------------------------------------------------ sign-off
m.sign_name.text = ''
r = m.sign_name.add_run('Rahul Nimkar'); r.font.name = 'Calibri'; r.font.size = Pt(10)
m.sign_title.text = ''
r = m.sign_title.add_run('Geotechnical Reviewer'); r.font.name = 'Calibri'; r.font.size = Pt(10)
m.sign_org.text = ''
r = m.sign_org.add_run("Thelbridge Project Management Services \u2013 Owner's Representative")
r.font.name = 'Calibri'; r.font.size = Pt(10)
m.sign_date.text = ''
r = m.sign_date.add_run('07/20/2026'); r.font.name = 'Calibri'; r.font.size = Pt(10)
for par in (m.sign_name, m.sign_title, m.sign_org, m.sign_date):
    par.paragraph_format.space_after = Pt(2)

m.save(OUT)
print('saved', OUT)
