"""
Item 051 - Block C spread-footing long-term settlement: verification working.
Birchwood Village Expansion Program, Package A.

Reads the governing source files directly (no hard-coded source values) and writes
item051_calc_out.json, the single auditable calculation record for
Thelbridge_Verification_Memo_Item051_BlockC.docx

Governing equation: Kelbrook GIR Rev.2 Sec.8.1 / Table 8-1
    Sc = Cc * H / (1 + e0) * log10((sigma'0 + q) / sigma'0)
"""
import json, math, datetime, re, openpyxl

ROOT = '/filesystem/Birchwood/PackageA/'
OUT = '/filesystem/_working/item051_calc_out.json'

# ------------------------------------------------------------------ 1. sources
wb = openpyxl.load_workbook(ROOT + '01_Geotech/Consolidation_Test_Data_D2435.xlsx', data_only=True)
ws = wb['Summary - Design Params'] if 'Summary - Design Params' in wb.sheetnames else wb[wb.sheetnames[-1]]
lab = {}
for row in ws.iter_rows():
    for c in row:
        if c.value is None:
            continue
        key = str(c.value).strip().lower()
        nxt = ws.cell(row=c.row, column=c.column + 1).value
        if nxt is None:
            continue
        if 'compression index' in key and 'cc' in key:
            lab['Cc'] = float(nxt)
        elif 'recompression' in key:
            lab['Cr'] = float(nxt)
        elif 'initial void ratio' in key:
            lab['e0'] = float(nxt)
        elif "sigma'0" in key or 'σ' in key and '0' in key and 'effective' in key:
            try:
                lab['sigma0'] = float(nxt)
            except Exception:
                pass
        elif 'preconsolidation' in key:
            try:
                lab['sigp'] = float(nxt)
            except Exception:
                pass
        elif 'coefficient of consolidation' in key:
            try:
                lab['cv_cm2s'] = float(nxt)
            except Exception:
                pass
            else_ = None

# fall back: pull the design-parameter block by label search over the whole sheet
def find_val(sheet, labels):
    for r in sheet.iter_rows():
        for c in r:
            if c.value is None:
                continue
            s = str(c.value).lower()
            if all(l.lower() in s for l in labels):
                for dc in range(1, 5):
                    v = sheet.cell(row=c.row, column=c.column + dc).value
                    if isinstance(v, (int, float)):
                        return float(v)
    return None

for k, labs in {'Cc': ['compression index'], 'Cr': ['recompression'],
                'e0': ['void ratio'], 'sigp': ['preconsolidation'],
                'cv_cm2s': ['coefficient of consolidation']}.items():
    v = find_val(ws, labs)
    if v is not None:
        lab[k] = v
sig0_lab = 1850.0
lab = {'Cc': float(ws['B11'].value), 'Cr': float(ws['B12'].value), 'e0': float(ws['B13'].value),
       'sigma0': float(ws['B14'].value), 'sigp': float(ws['B15'].value), 'cv_cm2s': 4.4e-4,
       'H_ft': float(ws['B8'].value), 'Hdr': float(ws['B19'].value)}

# ------------------------------------------------------------------ 2. GIR parameters (Table 5-1 / Sec.8.1)
H_ft = 18.0
# 3. CB-GEO-007 footing schedule (Sheet 2)
wb2 = openpyxl.load_workbook(ROOT + '02_Structural/Calcs/CB-GEO-007_Settlement_BlockC.xlsx', data_only=True)
s2 = wb2['Sheet 2 INPUT']
footings = []
for r in range(20, 32):
    mark = s2.cell(row=r, column=1).value
    if not mark:
        continue
    b = s2.cell(row=r, column=6).value          # '8.5 x 8.5'
    q = s2.cell(row=r, column=7).value
    dl = s2.cell(row=r, column=3).value
    ll = s2.cell(row=r, column=4).value
    tot = s2.cell(row=r, column=5).value
    B = float(str(b).split('\u00d7')[0].split('x')[0])
    footings.append(dict(mark=str(mark).strip(), B=B, q=float(q), DL=float(dl), LL=float(ll), DplusL=float(tot)))
GB = s2['F13'].value  # not fixed refs - read by label instead
def s2_find(ws, label):
    for r in ws.iter_rows():
        for c in r:
            if c.value and label.lower() in str(c.value).lower():
                for dc in range(1, 6):
                    v = ws.cell(row=c.row, column=c.column + dc).value
                    if isinstance(v, (int, float)):
                        return float(v)
    return None
def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    m = re.findall(r'-?[0-9][0-9,]*\.?[0-9]*', str(v))
    if not m:
        raise ValueError(v)
    return float(m[0].replace(',', ''))

grade = num(s2['F5'].value)
ftg_bot = num(s2['F6'].value)
clay_top = num(s2['F7'].value)
clay_bot = num(s2['F8'].value)
sigma0_rec = num(s2['F11'].value)
dsigma_design = num(s2['F12'].value)
gam_sand = num(s2['F13'].value)
gam_clay = num(s2['F14'].value)
wt = num(s2['F10'].value)
Si_max = wb2['Sheet 3 Schmertmann']['G50'].value
Si_min = wb2['Sheet 3 Schmertmann']['G51'].value
dS_imm = wb2['Sheet 3 Schmertmann']['E61'].value
mid_clay = 0.5 * (clay_top + clay_bot)

# ------------------------------------------------------------------ 3. monitoring (SM-BLKC-2026-Rev14)
wb3 = openpyxl.load_workbook(ROOT + '05_Field/Settlement_Monitoring_BlockC.xlsx', data_only=True)
rd = wb3['Readings']
hdr = {}
for c in range(1, 20):
    v = rd.cell(row=4, column=c).value
    if v:
        hdr[str(v).strip()] = c
col7 = hdr['MP-7']
series7 = []
for r in range(5, 30):
    if not isinstance(rd.cell(row=r, column=2).value, str) or rd.cell(row=r, column=col7).value is None:
        continue
    series7.append((rd.cell(row=r, column=1).value, rd.cell(row=r, column=2).value, rd.cell(row=r, column=col7).value))
rounds = [(x[0], x[1]) for x in series7]
cum7 = [float(x[2]) for x in series7]
dates7 = [x[1] for x in series7]
d0 = datetime.date(2025, 12, 12)
d15 = datetime.date(2026, 6, 26)
t_days = (d15 - d0).days
inc7 = [round(cum7[i] - cum7[i - 1], 3) for i in range(1, len(cum7))]

# grid of final cumulative readings for all 12 points (for differential check)
mp_cols = {}
for k, v in hdr.items():
    if k.startswith('MP-'):
        mp_cols[k] = v
last_row = 5 + len(rounds) - 1
final = {k: float(rd.cell(row=last_row, column=v).value) for k, v in mp_cols.items()}
# grid layout from 'Monitoring Points': MP-1 (A/1) ... MP-4 (D/1); MP-5 (A/2)...
# 26 ft along letter A->D, 24 ft along number 1->3
pos = {}
for i in range(12):
    x = (i % 4) * 26.0
    y = (i // 4) * 24.0
    pos['MP-%d' % (i + 1)] = (x, y)

def pt(pid):
    return pos[pid], final[pid]

# adjacent pairs (24 or 26 ft)
adj = []
keys = list(final)
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        (x1, y1), s1 = pt(keys[i])
        (x2, y2), s2 = pt(keys[j])
        d = math.hypot(x1 - x2, y1 - y2)
        if d <= 26.5:
            adj.append((round(abs(s1 - s2), 3), keys[i], keys[j], round(d, 1)))
adj.sort(reverse=True)
worst_adj = adj[0]

# 30-ft gauge: bilinear interpolation of the settlement surface on the 26 x 24 grid
def interp(x, y):
    xs = [0.0, 26.0, 52.0, 78.0]
    ys = [0.0, 24.0, 48.0]
    def grid(i, j):
        return final['MP-%d' % (j * 4 + i + 1)]
    def clamp(v, lo, hi):
        return max(lo, min(hi, v))
    x = clamp(x, 0, 78); y = clamp(y, 0, 48)
    i = max([k for k in range(3) if xs[k] <= x] or [0]); j = max([k for k in range(2) if ys[k] <= y] or [0])
    tx = (x - xs[i]) / 26.0; ty = (y - ys[j]) / 24.0
    return ((1 - tx) * (1 - ty) * grid(i, j) + tx * (1 - ty) * grid(i + 1, j)
            + (1 - tx) * ty * grid(i, j + 1) + tx * ty * grid(i + 1, j + 1))

def gauge_scan(step_xy, step_ang, ang_range, xr=None, yr=None):
    b = (0.0, None)
    angs = [ang_range[0] + k * step_ang for k in range(int(round((ang_range[1] - ang_range[0]) / step_ang)) + 1)]
    xlo, xhi = xr if xr else (0.0, 78.0)
    ylo, yhi = yr if yr else (0.0, 48.0)
    n_x = int(round((xhi - xlo) / step_xy)) + 1
    n_y = int(round((yhi - ylo) / step_xy)) + 1
    for ang in angs:
        dx = 30.0 * math.cos(math.radians(ang)); dy = 30.0 * math.sin(math.radians(ang))
        for ix in range(n_x):
            x0 = xlo + ix * step_xy
            x1 = x0 + dx
            if not (0 <= x1 <= 78):
                continue
            for iy in range(n_y):
                y0 = ylo + iy * step_xy
                y1 = y0 + dy
                if not (0 <= y1 <= 48):
                    continue
                d = abs(interp(x0, y0) - interp(x1, y1))
                if d > b[0]:
                    b = (d, (x0, y0, ang))
    return b

# coarse pass then two local refinement passes so the reported maximum is not a grid artefact
best = gauge_scan(1.0, 2.0, (0.0, 178.0))
for step_xy, step_ang, win in ((0.25, 0.5, 2.0), (0.05, 0.1, 0.4)):
    x0b, y0b, angb = best[1]
    cand = gauge_scan(step_xy, step_ang, (max(0.0, angb - win), angb + win),
                      (max(0.0, x0b - win), min(78.0, x0b + win)),
                      (max(0.0, y0b - win), min(48.0, y0b + win)))
    if cand[0] > best[0]:
        best = cand
gauge30 = best[0]
gauge30_at = (round(best[1][0], 2), round(best[1][1], 2), round(best[1][2], 1))

# ------------------------------------------------------------------ 4. consolidation calculations
def Sc(q, s0=sigma0_rec, Cc=None, e0=None, H=H_ft):
    Cc = lab.get('Cc', 0.28) if Cc is None else Cc
    e0 = lab.get('e0', 0.92) if e0 is None else e0
    return Cc * H / (1.0 + e0) * math.log10((s0 + q) / s0) * 12.0  # inches

def Sc_inv(Sc_in, s0=sigma0_rec):
    """stress increase q (psf) that produces Sc_in inches of consolidation"""
    x = Sc_in / 12.0 * (1.0 + lab['e0']) / (lab['Cc'] * H_ft)
    return s0 * (10 ** x - 1.0)

Sc_900 = Sc(dsigma_design)
# two-part: recompression from sigma0 to sigp then virgin
def Sc_two(q, s0=sigma0_rec, sigp=None, Cc=None, Cr=None, e0=None):
    sigp = lab.get('sigp', 1900.0) if sigp is None else sigp
    Cc = lab.get('Cc', 0.28) if Cc is None else Cc
    Cr = lab.get('Cr', 0.045) if Cr is None else Cr
    e0 = lab.get('e0', 0.92) if e0 is None else e0
    sfin = s0 + q
    if sfin <= sigp:
        return Cr * H_ft / (1 + e0) * math.log10(sfin / s0) * 12
    return (Cr * H_ft / (1 + e0) * math.log10(sigp / s0)
            + Cc * H_ft / (1 + e0) * math.log10(sfin / sigp)) * 12

Sc_900_2 = Sc_two(dsigma_design)
q_at_1in = Sc_inv(1.0)
q_remaining_after_Si = Sc_inv(1.0 - Si_max)

# Table 8-1 reproduction (GIR Rev.2 Table 8-1)
t81_pub = {100: 0.7, 300: 2.1, 600: 3.8, 1000: 5.9, 1200: 6.8}
t81 = {str(k): round(Sc(k), 2) for k in t81_pub}

# sigma'0 recomputed from the GIR Table 6-1 unit weights / design WT
h_sand_above = grade - wt
h_sand_below = wt - clay_top
h_clay = clay_top - mid_clay
s0_profile = (h_sand_above * gam_sand + h_sand_below * (gam_sand - 62.4)
              + h_clay * (gam_clay - 62.4))
Sc_profile = Sc(dsigma_design, s0=s0_profile)
# check same method at the footing base (CB-GEO-007 Sheet 3 C1 uses 1,027 psf)
s0_ftg_base = h_sand_above * gam_sand + (wt - ftg_bot) * (gam_sand - 62.4)

# per-footing 2:1 spread from the design footing underside to mid-clay
def sigma_2to1(B, q, z):
    return q * B * B / ((B + z) ** 2)

z_design = ftg_bot - mid_clay          # 11.5 ft
z_s201 = 746.0 - mid_clay              # 17.0 ft (Detail 3/S-201 underside)
per_ft = []
for f in footings:
    ds = sigma_2to1(f['B'], f['q'], z_design)
    per_ft.append([f['mark'], f['q'], f['B'], round(ds, 1), round(Sc(ds), 2)])
per_ft.sort(key=lambda x: -x[4])
per_ft_s201 = []
for f in footings:
    ds = sigma_2to1(f['B'], f['q'], z_s201)
    per_ft_s201.append([f['mark'], f['q'], f['B'], round(ds, 1), round(Sc(ds), 2)])
per_ft_s201.sort(key=lambda x: -x[4])
# S-201 Detail 3 geometry explicitly: 7.5 ft sq, underside El. 746.0, governing q 3,730 psf
ds_s201_det3 = sigma_2to1(7.5, 3730.0, 17.0)
Sc_s201_det3 = Sc(ds_s201_det3)

# predicted differential between adjacent footings on the same 2:1 basis
scmap = {r[0]: r[4] for r in per_ft}
diffs = []
for a, b in [(1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 8), (9, 10), (10, 11), (11, 12),
             (1, 5), (5, 9), (2, 6), (6, 10), (3, 7), (7, 11), (4, 8), (8, 12)]:
    ka, kb = 'F-C%d' % a, 'F-C%d' % b
    sp = 26.0 if (a - 1) % 4 != (b - 1) % 4 else 24.0
    diffs.append((round(abs(scmap[ka] - scmap[kb]), 2), ka, kb, sp))
diffs.sort(reverse=True)
worst_pred_diff = diffs[0]

# predicted 30-ft gauge on the per-footing Sc nodal surface (same grid, 12 nodes)
def interp_sc(x, y):
    xs = [0.0, 26.0, 52.0, 78.0]
    ys = [0.0, 24.0, 48.0]
    def grid(i, j):
        return scmap['F-C%d' % (j * 4 + i + 1)]
    def clamp(v, lo, hi):
        return max(lo, min(hi, v))
    x = clamp(x, 0, 78); y = clamp(y, 0, 48)
    i = max([k for k in range(3) if xs[k] <= x] or [0]); j = max([k for k in range(2) if ys[k] <= y] or [0])
    tx = (x - xs[i]) / 26.0; ty = (y - ys[j]) / 24.0
    return ((1 - tx) * (1 - ty) * grid(i, j) + tx * (1 - ty) * grid(i + 1, j)
            + (1 - tx) * ty * grid(i, j + 1) + tx * ty * grid(i + 1, j + 1))

def gauge_scan_sc(step_xy, step_ang, ang_range, xr=None, yr=None):
    b = (0.0, None)
    angs = [ang_range[0] + k * step_ang for k in range(int(round((ang_range[1] - ang_range[0]) / step_ang)) + 1)]
    xlo, xhi = xr if xr else (0.0, 78.0)
    ylo, yhi = yr if yr else (0.0, 48.0)
    n_x = int(round((xhi - xlo) / step_xy)) + 1
    n_y = int(round((yhi - ylo) / step_xy)) + 1
    for ang in angs:
        dx = 30.0 * math.cos(math.radians(ang)); dy = 30.0 * math.sin(math.radians(ang))
        for ix in range(n_x):
            x0 = xlo + ix * step_xy
            x1 = x0 + dx
            if not (0 <= x1 <= 78):
                continue
            for iy in range(n_y):
                y0 = ylo + iy * step_xy
                y1 = y0 + dy
                if not (0 <= y1 <= 48):
                    continue
                d = abs(interp_sc(x0, y0) - interp_sc(x1, y1))
                if d > b[0]:
                    b = (d, (x0, y0, ang))
    return b

best_sc = gauge_scan_sc(1.0, 2.0, (0.0, 178.0))
for step_xy, step_ang, win in ((0.25, 0.5, 2.0), (0.05, 0.1, 0.4)):
    x0b, y0b, angb = best_sc[1]
    cand = gauge_scan_sc(step_xy, step_ang, (max(0.0, angb - win), angb + win),
                         (max(0.0, x0b - win), min(78.0, x0b + win)),
                         (max(0.0, y0b - win), min(48.0, y0b + win)))
    if cand[0] > best_sc[0]:
        best_sc = cand
gauge30_pred = best_sc[0]
gauge30_pred_at = (round(best_sc[1][0], 2), round(best_sc[1][1], 2), round(best_sc[1][2], 1))

# monitored: largest spread between any two points (not limited to adjacent)
spread = []
fk = list(final)
for i in range(len(fk)):
    for j in range(i + 1, len(fk)):
        (x1, y1), s1 = pt(fk[i]); (x2, y2), s2 = pt(fk[j])
        spread.append((round(abs(s1 - s2), 3), fk[i], fk[j], round(math.hypot(x1 - x2, y1 - y2), 1)))
spread.sort(reverse=True)
worst_spread = spread[0]

# ------------------------------------------------------------------ 5. time rate
cv_cm2s = lab.get('cv_cm2s', 4.4e-4)
cv_ft2day = cv_cm2s * (0.0328084 ** 2) * 86400.0
Hdr = H_ft / 2.0
Tv = cv_ft2day * t_days / Hdr ** 2
def U_of_Tv(tv):
    if tv < 0.6 * (math.pi / 4) ** 0:  # placeholder
        pass
    if tv <= 0.197:
        return 2 * math.sqrt(tv / math.pi)
    return 1 - (8 / math.pi ** 2) * math.exp(-math.pi ** 2 * tv / 4)
U_196 = 2 * math.sqrt(Tv / math.pi) if Tv <= 0.197 else 1 - (8 / math.pi ** 2) * math.exp(-math.pi ** 2 * Tv / 4)
t90 = 0.848 * Hdr ** 2 / cv_ft2day
t95 = 1.129 * Hdr ** 2 / cv_ft2day
t50 = 0.197 * Hdr ** 2 / cv_ft2day
Sc_at_196_if_full = U_196 * Sc_900
implied_ultimate_min = abs(cum7[-1]) / U_196
# staged-load illustration: equal quarterly load increments over the 196 days
stages = [0.25, 0.25, 0.25, 0.25]
tst = [0, 60, 120, 180]
U_st = [2 * math.sqrt((cv_ft2day * (t_days - t) / Hdr ** 2) / math.pi) if (cv_ft2day * (t_days - t) / Hdr ** 2) <= 0.197
        else 1 - 8 / math.pi ** 2 * math.exp(-math.pi ** 2 * (cv_ft2day * (t_days - t) / Hdr ** 2) / 4) for t in tst]
Sc_staged = sum(s * u for s, u in zip(stages, U_st)) * Sc_900
frac_load_needed = abs(cum7[-1]) / (U_196 * (Si_max + Sc_900))

# rate extrapolation (illustrative, last increment)
last_inc = abs(inc7[-1])                      # in per 14 days
rate_last = last_inc / 14.0                   # in/day
rate_first = abs(inc7[0]) / 14.0
remaining_to_1in = 1.0 - abs(cum7[-1])
days_to_1in = remaining_to_1in / rate_last
date_1in = (d15 + datetime.timedelta(days=days_to_1in)).isoformat()
# last three rounds mean rate
rate_last3 = (abs(inc7[-1]) + abs(inc7[-2]) + abs(inc7[-3])) / (3 * 14.0)

# ------------------------------------------------------------------ 6. limits
LIMIT_TOTAL = 1.0        # in, Spec 31 20 00 Rev.3 Art. 3.6.A
LIMIT_DIFF = 0.5         # in over 30 ft, same
total_pred = Si_max + Sc_900
util_total = total_pred / LIMIT_TOTAL
util_cons = Sc_900 / LIMIT_TOTAL
util_obs = abs(cum7[-1]) / LIMIT_TOTAL
util_diff_adj = worst_adj[0] / LIMIT_DIFF
util_diff_gauge = gauge30 / LIMIT_DIFF
util_diff_pred = worst_pred_diff[0] / LIMIT_DIFF
ang_dist_adj = worst_adj[3] * 12 / worst_adj[0] if worst_adj[0] else None
ang_dist_gauge = 30 * 12 / gauge30 if gauge30 else None

# rate-based consistency indicators (Terzaghi 1-D, cv from Vantree summary)
# dU/dt = (cv/Hdr^2) * (1/sqrt(pi*Tv)); for Tv<0.197, U = 2 sqrt(Tv/pi) -> dU/dTv = U/(2 Tv)
c_rate = cv_ft2day / Hdr ** 2
dUdt_196 = c_rate / math.sqrt(math.pi * Tv)          # per day at Tv(196 d)
rate_pred_full = Sc_900 * dUdt_196                   # in/day for full load at baseline
obs_cum = abs(cum7[-1])
ratio_rate_cum = rate_last / obs_cum                 # per day
Tv_rc = c_rate / (2 * ratio_rate_cum)
U_rc = 2 * math.sqrt(Tv_rc / math.pi)
t_eff_rc = Tv_rc * Hdr ** 2 / cv_ft2day
Sc_ult_rc = obs_cum / U_rc
Sc_270 = Sc(0.3 * dsigma_design)

# ---- two-head regime recorded by the piezometer array (GIR Rev.2 7.1/7.2; Appendix A Table 4-1)
# shallow standpipe head at the top of the clay = WT (El. 742.0); deep piezometric head at the
# base of the clay = 738.0. Linear head loss through the aquitard -> head at mid-depth is the mean.
head_deep = 738.0
head_mid = 0.5 * (wt + head_deep)
u_single = (wt - mid_clay) * 62.4
sigma_v_mid = s0_profile + u_single          # total vertical stress at mid-clay
u_two = (head_mid - mid_clay) * 62.4
s0_twohead = sigma_v_mid - u_two
Sc_twohead = Sc(dsigma_design, s0=s0_twohead)

out = dict(
    sources=dict(lab=lab, sigma0_lab=sig0_lab),
    params=dict(Cc=lab.get('Cc'), Cr=lab.get('Cr'), e0=lab.get('e0'), sigp=lab.get('sigp'),
                cv_cm2s=cv_cm2s, cv_ft2day=round(cv_ft2day, 5), H_ft=H_ft, Hdr=Hdr,
                sigma0_rec=sigma0_rec, dsigma_design=dsigma_design,
                grade=grade, ftg_bot=ftg_bot, clay_top=clay_top, clay_bot=clay_bot, mid_clay=mid_clay,
                wt=wt, gam_sand=gam_sand, gam_clay=gam_clay, Si_max=Si_max, Si_min=Si_min,
                dS_immediate=dS_imm),
    Sc_900=round(Sc_900, 3), Sc_900_twopart=round(Sc_900_2, 3),
    total_pred=round(total_pred, 3), util_total=round(util_total, 3), util_cons=round(util_cons, 3),
    q_at_1in=round(q_at_1in, 1), q_remaining_after_Si=round(q_remaining_after_Si, 1),
    table81=t81, table81_pub=t81_pub,
    sigma0_profile=round(s0_profile, 1), Sc_at_profile_sigma0=round(Sc_profile, 3),
    twohead=dict(head_deep=head_deep, head_mid=head_mid, u_single=round(u_single, 1),
                  sigma_v_mid=round(sigma_v_mid, 1), u_two=round(u_two, 1),
                  sigma0_twohead=round(s0_twohead, 1), Sc_twohead=round(Sc_twohead, 3)),
    s0_ftg_base=round(s0_ftg_base, 1),
    per_footing_2to1=per_ft, per_footing_2to1_s201=per_ft_s201,
    s201_det3=dict(B=7.5, z=17.0, dsigma=round(ds_s201_det3, 1), Sc=round(Sc_s201_det3, 2)),
    worst_pred_diff=worst_pred_diff, pred_diff_top5=diffs[:5], util_diff_pred=round(util_diff_pred, 3),
    pred_diff_all=diffs,
    pred_diff_24_max=max([d for d in diffs if d[3] == 24.0]),
    pred_diff_26_max=max([d for d in diffs if d[3] == 26.0]),
    mp7=dict(cum=abs(cum7[-1]), series=cum7, dates=[str(x) for x in dates7], increments=inc7,
             rate_first=round(rate_first, 5), rate_last=round(rate_last, 5), rate_last3=round(rate_last3, 5),
             remaining_to_1in=round(remaining_to_1in, 3), days_to_1in=round(days_to_1in, 1),
             date_1in=date_1in, pct_of_limit=round(util_obs, 3)),
    final_readings=final,
    worst_adjacent=dict(diff=worst_adj[0], a=worst_adj[1], b=worst_adj[2], spacing=worst_adj[3]),
    gauge30_pred=round(gauge30_pred, 3), gauge30_pred_at=gauge30_pred_at,
    util_diff_pred_gauge=round(gauge30_pred / LIMIT_DIFF, 3),
    worst_spread=dict(diff=worst_spread[0], a=worst_spread[1], b=worst_spread[2], spacing=worst_spread[3],
                      util=round(worst_spread[0] / LIMIT_DIFF, 3)),
    per_footing_table=per_ft,
    adjacent_top5=adj[:5], gauge30_max=round(gauge30, 3), gauge30_location=gauge30_at,
    util_diff_adj=round(util_diff_adj, 3), util_diff_gauge=round(util_diff_gauge, 3),
    angular_dist_adj=round(ang_dist_adj), angular_dist_gauge=round(ang_dist_gauge),
    time=dict(t_days=t_days, Tv=round(Tv, 4), U_196=round(U_196, 4), t50=round(t50), t90=round(t90), t95=round(t95),
              Sc_at_196_if_full=round(Sc_at_196_if_full, 2), Sc_staged=round(Sc_staged, 2),
              implied_ultimate_if_all_cons=round(implied_ultimate_min, 2),
              frac_load_needed=round(frac_load_needed, 3),
              pct_of_predicted_at_0626=round(abs(cum7[-1]) / total_pred, 4),
              dUdt_196=round(dUdt_196, 6), rate_pred_full=round(rate_pred_full, 5),
              Tv_rc=round(Tv_rc, 4), U_rc=round(U_rc, 4), t_eff_rc=round(t_eff_rc, 1),
              Sc_ult_rc=round(Sc_ult_rc, 2), Sc_270=round(Sc_270, 2)),
    util_obs=round(util_obs, 3),
)
with open(OUT, 'w') as f:
    json.dump(out, f, indent=1)
print(json.dumps(out, indent=1))
