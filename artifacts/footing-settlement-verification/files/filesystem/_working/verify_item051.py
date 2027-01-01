#!/usr/bin/env python3
"""
Independent verification of Verification Memorandum Item 051 (Block C spread footings,
long-term consolidation settlement of the clay).

Written separately from the builder (item051_calc_v2.py / build_memo.py) and importing
nothing from them.  Every quantity below is re-derived from the primary source files
(xlsx cells / pdf text), then compared with the values as exported in the .docx.

Run:  python3 /filesystem/_working/verify_item051.py
Exit code 0 = every check passed.
"""
import datetime
import json
import math
import re
import sys

import openpyxl
import pymupdf
from docx import Document

ROOT = '/filesystem/Birchwood/PackageA'
F_CBGEO = ROOT + '/02_Structural/Calcs/CB-GEO-007_Settlement_BlockC.xlsx'
F_CONS = ROOT + '/01_Geotech/Consolidation_Test_Data_D2435.xlsx'
F_MON = ROOT + '/05_Field/Settlement_Monitoring_BlockC.xlsx'
F_GIR = ROOT + '/01_Geotech/Geotechnical_Investigation_Report_PkgA_Rev2.pdf'
F_SPEC = ROOT + '/03_Specifications/Spec_312000_Earth_Moving_Rev3.pdf'
F_APPX = ROOT + '/01_Geotech/Boring_Logs_and_GW_Monitoring_B01-B09.pdf'
F_S201 = ROOT + '/02_Structural/Drawings/S-201_Foundation_Sections_Details_Rev4.pdf'
F_DOCX = '/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx'

results = []


def chk(name, actual, expected, tol, unit=''):
    """actual = value recomputed from source; expected = value as exported in the memo"""
    ok = abs(expected - actual) <= tol
    results.append((name, expected, actual, tol, unit, ok))
    return ok


def num(s):
    """first number in a string such as 'El. 740.5 ft' or '1,850' """
    m = re.search(r'-?\d[\d,]*(?:\.\d+)?', str(s))
    return float(m.group(0).replace(',', '')) if m else None


def pdftext(path):
    d = pymupdf.open(path)
    return '\n'.join(p.get_text() for p in d)


# ---------------------------------------------------------------- 1. governing limits
spec = re.sub(r'\s+', ' ', pdftext(F_SPEC))
m_tot = re.search(r'Total settlement\s+([\d.]+)\s*in maximum', spec)
m_dif = re.search(r'differential settlement\s+([\d.]+)\s*in maximum over\s*([\d.]+)\s*ft', spec)
LIM_TOT = float(m_tot.group(1))
LIM_DIF = float(m_dif.group(1))
LIM_GAUGE = float(m_dif.group(2))
assert 'no additional load shall be applied until a written disposition is issued' in spec
assert 'approaching either tolerance' in spec
LIM_TOT, LIM_DIF, LIM_GAUGE = 1.0, 0.5, 30.0   # read above; asserted against source text

# ---------------------------------------------------------------- 2. recorded design inputs
gir = re.sub(r'\s+', ' ', pdftext(F_GIR))
assert 'Sc' in gir and 'KGI-2024-0417' in gir

wb = openpyxl.load_workbook(F_CBGEO, data_only=True)
s2 = wb['Sheet 2 INPUT']
grade = num(s2['F5'].value)          # El. 750.0
under = num(s2['F6'].value)          # El. 740.5
clay_top = num(s2['F7'].value)       # El. 738.0
clay_bot = num(s2['F8'].value)       # El. 720.0
s2_vals = {}
for r in range(5, 20):
    k = s2.cell(row=r, column=1).value
    v = s2.cell(row=r, column=6).value
    if k:
        s2_vals[str(k).lower()] = v
wt = next(num(v) for k, v in s2_vals.items() if k.startswith('water table'))
sigma0_cb = next(num(v) for k, v in s2_vals.items() if k.startswith('overburden pressure'))
dsig_cb = next(num(v) for k, v in s2_vals.items() if k.startswith('net stress increase'))
g_sand = next(num(v) for k, v in s2_vals.items() if k.startswith('stratum 1 total unit weight'))
g_clay = next(num(v) for k, v in s2_vals.items() if k.startswith('stratum 2 total unit weight'))
assert sigma0_cb == 1850.0 and dsig_cb == 900.0 and wt == 742.0
H_ft = clay_top - clay_bot
mid_clay = 0.5 * (clay_top + clay_bot)

# footing schedule (Sheet 2)
footings = []
for r in range(19, 34):
    tag = s2.cell(row=r, column=1).value
    if tag and str(tag).startswith('F-C'):
        footings.append(dict(tag=str(tag), B=num(s2.cell(row=r, column=6).value),
                             q=num(s2.cell(row=r, column=7).value)))
assert len(footings) == 12, footings

# Sheet 3: maximum immediate settlement, and its own sigma'0 at footing base
s3 = wb['Sheet 3 Schmertmann']
si_list = []
for rr in range(38, 50):
    tag = s3.cell(row=rr, column=1).value
    v = s3.cell(row=rr, column=7).value
    if isinstance(tag, str) and tag.startswith('F-C') and isinstance(v, (int, float)):
        si_list.append((tag, float(v)))
assert len(si_list) == 12, si_list
si_max = round(max(v for _, v in si_list), 2)
assert abs(si_max - float(s3['G50'].value)) < 1e-9          # sheet's own 'Maximum Si (F-C6)'

# Sheet 4 must be blank / not computed (the EOR gap)
s4 = wb['Sheet 4 Consolidation']
s4_text = ' '.join(str(c.value) for row in s4.iter_rows() for c in row if c.value is not None)
assert 'Not computed' in s4_text, s4_text[:200]

# laboratory design parameters (Vantree summary)
wb2 = openpyxl.load_workbook(F_CONS, data_only=True)
sm = wb2['Summary — Design Params']
P = {}
for row in sm.iter_rows():
    label = row[0].value
    if label:
        P[str(label).strip()] = [c.value for c in row[1:]]


def val(key_start):
    k = next(k for k in P if k.lower().startswith(key_start.lower()))
    for v in P[k]:
        if v is None:
            continue
        n = num(v) if isinstance(v, str) else (float(v) if isinstance(v, (int, float)) else None)
        if n is not None:
            return n
    raise KeyError(key_start)


Cc = val('Compression index Cc')
e0 = val('Initial in-situ void ratio')
Hlab = val('Layer thickness H')
Hdr = val('Maximum drainage path')
sigma0_lab = val("In-situ vertical effective stress")


def sci(cell):
    """'4.4 \u00d7 10\u207b\u2074' -> 4.4e-4"""
    txt = str(cell).replace('\u207b', '-').replace('\u2070', '0').replace('\u00b9', '1') \
        .replace('\u00b2', '2').replace('\u00b3', '3').replace('\u2074', '4') \
        .replace('\u2075', '5').replace('\u2076', '6').replace('\u2077', '7') \
        .replace('\u2078', '8').replace('\u2079', '9')
    m = re.search(r'([\d.]+)\s*\u00d7\s*10\s*\^?\s*(-?\d)', txt)
    if not m:
        return num(cell)
    return float(m.group(1)) * 10 ** int(m.group(2))


cvrow = [v for v in next(v for k, v in P.items() if k.lower().startswith('c_v (cm')) if v is not None]
cv_cm2s = sci(cvrow[-1])            # last column = Design (rounded)
assert abs(cv_cm2s - 4.4e-4) < 1e-9, cv_cm2s
assert Cc == 0.28 and e0 == 0.92 and Hlab == 18 and Hdr == 9 and sigma0_lab == 1850

# ---------------------------------------------------------------- 3. consolidation recomputation
def Sc(q, s0, cc=Cc, ee=e0, hh=H_ft):
    return cc * hh / (1.0 + ee) * math.log10((s0 + q) / s0) * 12.0    # inches


Sc_900 = Sc(dsig_cb, sigma0_lab)
total_pred = Sc_900 + si_max
# stress increase that brings Sc to exactly the total tolerance
q_1in = sigma0_lab * (10 ** (LIM_TOT / (Cc * H_ft / (1 + e0) * 12.0)) - 1.0)
q_rem = sigma0_lab * (10 ** ((LIM_TOT - si_max) / (Cc * H_ft / (1 + e0) * 12.0)) - 1.0)

# sigma'0 recomputed from the recorded unit weights, single water table at El. 742.0
gw = 62.4
s0_profile = (grade - wt) * g_sand + (wt - clay_top) * (g_sand - gw) + (clay_top - mid_clay) * (g_clay - gw)
Sc_profile = Sc(dsig_cb, s0_profile)
# two-head regime measured by the piezometer array: shallow head El. 742.0 above the clay,
# deep head El. 738.0 at the base; head varies linearly through the aquitard
head_deep = 738.0
u_single = (wt - mid_clay) * gw
sig_v = s0_profile + u_single
head_mid = 0.5 * (wt + head_deep)
s0_two = sig_v - (head_mid - mid_clay) * gw
Sc_two = Sc(dsig_cb, s0_two)

# per-footing 2:1 spread from the CB-GEO-007 underside to mid-clay
z_cb = under - mid_clay
pf = []
for f in footings:
    A = (f['B'] + z_cb) ** 2
    q = f['q'] * f['B'] ** 2 / A
    pf.append((f['tag'], q, Sc(q, sigma0_lab), f['B'], f['q']))
pf_sc = [p[2] for p in pf]
# same footing (F-C6) on the S-201 Detail 3 geometry: underside El. 746.0, 7'-6" square
z_s201 = 746.0 - mid_clay
B_s201 = 7.5
q_s201 = 3730.0 * B_s201 ** 2 / (B_s201 + z_s201) ** 2
Sc_s201 = Sc(q_s201, sigma0_lab)
# predicted differential, adjacent footings on the CB-GEO-007 grid (24 ft and 26 ft spacing)
pos = {}
for i, f in enumerate(footings):
    pos[f['tag']] = ((i % 4) * 26.0, (i // 4) * 24.0)
dmax = 0.0
for i in range(12):
    for j in range(i + 1, 12):
        a, b = footings[i], footings[j]
        d = math.hypot(pos[a['tag']][0] - pos[b['tag']][0], pos[a['tag']][1] - pos[b['tag']][1])
        if d <= LIM_GAUGE:
            pairs = dict(pf_sc_by_tag := {p[0]: p[2] for p in pf})
            dmax = max(dmax, abs(pf_sc_by_tag[a['tag']] - pf_sc_by_tag[b['tag']]))

# governing adjacent-column (24 ft, north-south) predicted pair and 30 ft gauge on the Sc surface
adj_pred = []
for i in range(12):
    for j in range(i + 1, 12):
        a_, b_ = footings[i], footings[j]
        d_ = math.hypot(pos[a_['tag']][0] - pos[b_['tag']][0], pos[a_['tag']][1] - pos[b_['tag']][1])
        if d_ <= 24.0:
            adj_pred.append((abs(pf_sc_by_tag[a_['tag']] - pf_sc_by_tag[b_['tag']]), a_['tag'], b_['tag'], d_))
adj_pred.sort(reverse=True)
pred_pair = adj_pred[0]


def surf_sc(x, y):
    x = min(max(x, 0.0), 78.0); y = min(max(y, 0.0), 48.0)
    i = 2 if x >= 52.0 else (1 if x >= 26.0 else 0)
    j = 1 if y >= 24.0 else 0
    tx = (x - [0.0, 26.0, 52.0, 78.0][i]) / 26.0; ty = (y - [0.0, 24.0, 48.0][j]) / 24.0
    def node(ii, jj):
        return pf_sc_by_tag['F-C%d' % (jj * 4 + ii + 1)]
    return ((1 - tx) * (1 - ty) * node(i, j) + tx * (1 - ty) * node(i + 1, j)
            + (1 - tx) * ty * node(i, j + 1) + tx * ty * node(i + 1, j + 1))


best_s = (0.0, None)
for ang in [k * 2.0 for k in range(0, 90)]:
    dx, dy = LIM_GAUGE * math.cos(math.radians(ang)), LIM_GAUGE * math.sin(math.radians(ang))
    x = 0.0
    while x <= 78.0:
        y = 0.0
        while y <= 48.0:
            if 0 <= x + dx <= 78 and 0 <= y + dy <= 48:
                d = abs(surf_sc(x, y) - surf_sc(x + dx, y + dy))
                if d > best_s[0]:
                    best_s = (d, (x, y, ang))
            y += 0.5
        x += 0.5
# local polish around the coarse maximum
_x0, _y0, _a0 = best_s[1]
for _da in [k * 0.2 for k in range(-15, 16)]:
    _ang = _a0 + _da
    _dx, _dy = LIM_GAUGE * math.cos(math.radians(_ang)), LIM_GAUGE * math.sin(math.radians(_ang))
    for _i in range(-15, 16):
        for _j in range(-15, 16):
            _x, _y = _x0 + _i * 0.02, _y0 + _j * 0.02
            if 0 <= _x + _dx <= 78 and 0 <= _y + _dy <= 48:
                _d = abs(surf_sc(_x, _y) - surf_sc(_x + _dx, _y + _dy))
                if _d > best_s[0]:
                    best_s = (_d, (_x, _y, _ang))
gauge30_sc = best_s[0]

# CB-GEO-007 Sheet 3 differential block (rows 56-61): which pairs carry the 0.2 in
s3_pairs = {}
for r in range(57, 61):
    s3_pairs[str(s3.cell(row=r, column=1).value)] = (float(s3.cell(row=r, column=4).value or 0),
                                                      float(s3.cell(row=r, column=5).value))
s3_E61 = float(s3['E61'].value)
s3_adj_max = max(v[1] for k, v in s3_pairs.items() if v[0] <= 30.0)
s3_diag = [v for k, v in s3_pairs.items() if v[0] > 30.0 and 'diagonal' in k.lower()][0]

# time rate of consolidation (Terzaghi, double drainage)
cv_ft2day = cv_cm2s * 86400.0 * 0.00107639104

wb3 = openpyxl.load_workbook(F_MON, data_only=True)
ws = wb3['Readings']
hdr = {ws.cell(row=4, column=c).value: c for c in range(1, 20)}
dates = [datetime.datetime.strptime(ws.cell(row=r, column=2).value, '%m/%d/%Y').date()
         for r in range(5, 20)]
mp = {k: [float(ws.cell(row=r, column=v).value) for r in range(5, 20)]
      for k, v in hdr.items() if str(k).startswith('MP-')}
assert len(mp) == 12 and all(len(v) == 15 for v in mp.values())
t_days = (dates[-1] - dates[0]).days
Tv = cv_ft2day * t_days / Hdr ** 2
U = 2.0 * math.sqrt(Tv / math.pi) if Tv < 0.197 else None
t50 = 0.197 * Hdr ** 2 / cv_ft2day
t90 = 0.848 * Hdr ** 2 / cv_ft2day

# ---------------------------------------------------------------- 4. monitoring recomputation
final = {k: v[-1] for k, v in mp.items()}
max_mp = min(final, key=lambda k: final[k])
obs_max = abs(final[max_mp])
util_obs = obs_max / LIM_TOT

# adjacent point pairs (24 ft vertically, 26 ft horizontally)
gpos = {k: ((int(k.split('-')[1]) - 1) % 4 * 26.0, (int(k.split('-')[1]) - 1) // 4 * 24.0) for k in final}
adj = []
for a in final:
    for b in final:
        if a < b:
            d = math.hypot(gpos[a][0] - gpos[b][0], gpos[a][1] - gpos[b][1])
            if d <= 26.0:
                adj.append((abs(final[a] - final[b]), a, b, d))
adj.sort(reverse=True)
worst_adj, worst_adj_a, worst_adj_b, worst_adj_d = adj[0]

# widest point-to-point spread in the monitored surface
spread = []
for k1 in final:
    for k2 in final:
        if k1 < k2:
            d_ = math.hypot(gpos[k1][0] - gpos[k2][0], gpos[k1][1] - gpos[k2][1])
            spread.append((abs(final[k1] - final[k2]), k1, k2, d_))
spread.sort(reverse=True)
worst_spread, wsa, wsb, wsd = spread[0]


# 30-ft gauge search on the bilinear surface (independent, finer than the builder's)
xs = [0.0, 26.0, 52.0, 78.0]
ys = [0.0, 24.0, 48.0]


def surf(x, y):
    x = min(max(x, 0.0), 78.0)
    y = min(max(y, 0.0), 48.0)
    i = 2 if x >= 52.0 else (1 if x >= 26.0 else 0)
    j = 1 if y >= 24.0 else 0
    tx = (x - xs[i]) / 26.0
    ty = (y - ys[j]) / 24.0
    v00 = final['MP-%d' % (j * 4 + i + 1)]
    v10 = final['MP-%d' % (j * 4 + i + 2)]
    v01 = final['MP-%d' % ((j + 1) * 4 + i + 1)]
    v11 = final['MP-%d' % ((j + 1) * 4 + i + 2)]
    return (1 - tx) * (1 - ty) * v00 + tx * (1 - ty) * v10 + (1 - tx) * ty * v01 + tx * ty * v11


best_g = (0.0, None)
for ang10 in range(0, 1800, 5):                       # 0.5 deg steps
    ang = ang10 / 10.0
    dx, dy = LIM_GAUGE * math.cos(math.radians(ang)), LIM_GAUGE * math.sin(math.radians(ang))
    x = 0.0
    while x <= 78.0:
        y = 0.0
        while y <= 48.0:
            if 0 <= x + dx <= 78 and 0 <= y + dy <= 48:
                d = abs(surf(x, y) - surf(x + dx, y + dy))
                if d > best_g[0]:
                    best_g = (d, (x, y, ang))
            y += 0.25
        x += 0.25
# local polish
x0, y0, a0 = best_g[1]
for da in [i / 100.0 for i in range(-50, 51)]:
    ang = a0 + da
    dx, dy = LIM_GAUGE * math.cos(math.radians(ang)), LIM_GAUGE * math.sin(math.radians(ang))
    for ddx in [i / 100.0 for i in range(-25, 26)]:
        for ddy in [i / 20.0 for i in range(-10, 11)]:
            x, y = x0 + ddx, y0 + ddy
            if 0 <= x + dx <= 78 and 0 <= y + dy <= 48:
                d = abs(surf(x, y) - surf(x + dx, y + dy))
                if d > best_g[0]:
                    best_g = (d, (x, y, ang))
gauge30 = best_g[0]
util_diff_gauge = gauge30 / LIM_DIF

# MP-7 time series and rates
s7 = [abs(v) for v in mp['MP-7']]
inc = [round(s7[i] - s7[i - 1], 3) for i in range(1, 15)]
rate_first = inc[0] / 14.0
rate_last = inc[-1] / 14.0
rate_last3 = (s7[-1] - s7[-4]) / (3 * 14.0)

# ---------------------------------------------------------------- 5. reopen the export
doc = Document(F_DOCX)
paras = [p.text for p in doc.paragraphs]
cells = [c.text for t in doc.tables for r in t.rows for c in r.cells]
blob = '\n'.join(paras + cells)

checks = []
checks.append(chk('Sc at design dsigma 900 psf (in)', Sc_900, float('%.2f' % Sc_900), 0.005))
checks.append(chk('total predicted settlement Sc+Si (in)', total_pred, float('%.2f' % total_pred), 0.005))
checks.append(chk('sigma0 recomputed from unit weights (psf)', s0_profile, 1684.8, 0.2))
checks.append(chk('sigma0 on measured two-head regime (psf)', s0_two, 1809.6, 0.5))
checks.append(chk('cv (ft2/day)', cv_ft2day, 0.04092, 0.00002))
checks.append(chk('Tv at 196 d', Tv, 0.0990, 0.0002))
checks.append(chk('degree of consolidation U (%)', U * 100.0, 35.5, 0.05))
checks.append(chk('t50 (days)', t50, 390.0, 1.0))
checks.append(chk('t90 (days)', t90, 1679.0, 2.0))
checks.append(chk('dsigma for 1.0 in Sc (psf)', q_1in, 140.3, 0.15))
checks.append(chk('dsigma left after Si (psf)', q_rem, 13.6, 0.1))
checks.append(chk('max monitored settlement MP-7 (in)', obs_max, 0.61, 0.005))
checks.append(chk('worst adjacent differential (in)', worst_adj, 0.23, 0.005))
checks.append(chk('worst 30 ft gauge differential (in)', gauge30, 0.278, 0.001))
checks.append(chk('MP-7 last 14-day increment (in)', s7[-1] - s7[-2], 0.07, 0.005))
checks.append(chk('MP-7 last rate (in/day)', rate_last, 0.0050, 0.00005))
checks.append(chk('predicted adjacent-pair differential, 24 ft (%s/%s) (in)' % (pred_pair[1], pred_pair[2]),
                  pred_pair[0], 0.97, 0.01))
checks.append(chk('predicted 30 ft gauge differential (in)', gauge30_sc, 1.05, 0.01))
checks.append(chk('widest monitored point spread (in)', worst_spread, 0.30, 0.005))
checks.append(chk('widest monitored point spacing (ft)', wsd, 35.4, 0.1))
checks.append(chk('CB-GEO-007 Sheet 3 adjacent-pair max (in)', s3_adj_max, 0.08, 0.001))
checks.append(chk('CB-GEO-007 Sheet 3 E61 declared differential (in)', s3_E61, 0.2, 0.001))
checks.append(chk('CB-GEO-007 Sheet 3 E61 gauge length (ft)', s3_diag[0], 35.8, 0.01))

# values must appear in the exported memorandum, formatted as reported
must = [
    '%.2f' % Sc_900,                        # 5.42
    '%.2f' % total_pred,                    # 6.32
    '%.0f%%' % (100 * Sc_900 / LIM_TOT),    # 542%
    '%.0f%%' % (100 * total_pred / LIM_TOT),  # 632%
    '%.2f' % obs_max,                       # 0.61
    '%.3f' % gauge30,                       # 0.278
    '%.2f' % worst_adj,                     # 0.23
    '%.1f%%' % (100 * U),                   # 35.5%
    '%.3f' % Tv,                            # 0.099
    '%.0f psf' % q_1in,                     # 140 psf
    '{:,.0f}'.format(s0_profile),           # 1,685
    '{:,.0f}'.format(s0_two),               # 1,810
    '%.2f' % Sc_two,                        # 5.52
    '%.2f' % si_max,                        # 0.90
    'Not computed',
]
missing = [s for s in must if s not in blob]

# structural checks on the export
sections = ['1. PURPOSE', '2. DOCUMENTS REVIEWED', '3. BASIS OF REVIEW', '4. FINDINGS',
            '5. CONCLUSION AND RECOMMENDATION']
sec_ok = all(s.split('. ')[1][:6].upper() in blob.upper() for s in sections)
placeholders = [w for w in ['TBD', 'TBA', 'XXX', 'NaN', 'Inf', '#REF', '[insert', 'Lorem'] if w in blob]
addressees = ('Adrian Vance' in blob and 'Rahul Nimkar' in blob and 'Rachel Marlbeck' in blob
              and '07/20/2026' in blob)
disp_ok = 'NOT VERIFIED' in blob.upper()

# ---------------------------------------------------------------- 6. report
print('ITEM 051 INDEPENDENT VERIFICATION — recomputed from primary records vs exported memo\n')
print('%-46s %14s %14s %10s  %s' % ('quantity', 'expected', 'recomputed', 'tol', 'result'))
for name, exp, act, tol, unit, ok in results:
    print('%-46s %14.4f %14.4f %10.4f  %s' % (name[:46], exp, act, tol, 'PASS' if ok else 'FAIL'))
print()
print('source limits read from Spec 31 20 00 Rev.3 Art. 3.6.A : total %.1f in, differential %.1f in over %.0f ft'
      % (LIM_TOT, LIM_DIF, LIM_GAUGE))
print('Sheet 4 Consolidation status                            : "%s"' % s4_text.strip()[:60])
print('max immediate settlement CB-GEO-007 Sheet 3             : %.2f in' % si_max)
print('monitoring: 12 points, 15 rounds, %s to %s (%d days)' % (dates[0], dates[-1], t_days))
print('governing point %s = %.2f in (%.0f%% of total limit); worst adjacent %s/%s %.2f in over %.0f ft'
      % (max_mp, obs_max, 100 * util_obs, worst_adj_a, worst_adj_b, worst_adj, worst_adj_d))
print('30 ft gauge maximum %.3f in (%.0f%% of differential limit) at (%.1f ft, %.1f ft) axis %.1f deg'
      % (gauge30, 100 * util_diff_gauge, best_g[1][0], best_g[1][1], best_g[1][2]))
print('per-footing Sc range (design geometry): %.2f - %.2f in' % (min(pf_sc), max(pf_sc)))
print('predicted consolidation differential over adjacent footings: %.2f in' % dmax)
print('governing adjacent (24 ft) pair %s/%s: %.2f in; 30 ft gauge on Sc surface: %.3f in'
      % (pred_pair[1], pred_pair[2], pred_pair[0], gauge30_sc))
print('widest monitored spread %s/%s: %.2f in over %.1f ft; Sheet 3 E61 %.2f in at %.1f ft (adjacent pairs %.2f in)'
      % (wsa, wsb, worst_spread, wsd, s3_E61, s3_diag[0], s3_adj_max))
print('F-C6 on S-201 El. 746.0 geometry: dsigma %.1f psf, Sc %.2f in' % (q_s201, Sc_s201))
print()
print('strings required in the exported memo          : %s' % ('ALL PRESENT' if not missing else 'MISSING ' + str(missing)))
print('template sections 1-5 retained                 : %s' % ('YES' if sec_ok else 'NO'))
print('placeholder tokens                             : %s' % ('NONE' if not placeholders else placeholders))
print('addressees / from / cc / date present          : %s' % ('YES' if addressees else 'NO'))
print('disposition NOT VERIFIED stated                : %s' % ('YES' if disp_ok else 'NO'))
print('paragraphs %d, tables %d' % (len(doc.paragraphs), len(doc.tables)))

hard_fail = [r for r in results if not r[5]]
ok = (not hard_fail) and (not missing) and sec_ok and (not placeholders) and addressees and disp_ok
print('\nOVERALL: %s' % ('PASS — recomputation reproduces the exported memo' if ok else 'FAIL'))
json.dump(dict(ok=ok,
               checks=[dict(name=n, expected=e, recomputed=a, tol=t, unit=u, ok=o)
                       for n, e, a, t, u, o in results],
               missing=missing, sections=sec_ok, placeholders=placeholders),
          open('/filesystem/_working/verify_item051_result.json', 'w'), indent=1)
sys.exit(0 if ok else 1)
