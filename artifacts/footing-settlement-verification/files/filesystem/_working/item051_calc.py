"""
Item 051 — Block C spread footing long-term settlement verification working
Birchwood Village Package A.  Reproducible record of every number quoted in
Thelbridge_Verification_Memo_Item051_BlockC.docx
"""
import math, json, datetime

# ---------------------------------------------------------------- source inputs
# GIR Rev.2 Sec.8.1 / Table 5-1 & CB-GEO-007 Sheet 5
Cc, Cr, e0, H_ft = 0.28, 0.045, 0.92, 18.0
sig0 = 1850.0          # psf, recorded value at mid-clay El.729 (GIR Sec.8.1; CB-GEO-007 Sheet 5)
sigp = 1900.0          # psf
dsig = 900.0           # psf, CB-GEO-007 Sheet 2 F40 (Boussinesq superposition, 4 adjacent footings)
# GIR Sec.8.1 equation: Sc = Cc*H/(1+e0) * log10((sig0+q)/sig0)
def sc_in(q, s0=sig0, Cc_=Cc, e0_=e0, H=H_ft):
    return (Cc_*H/(1+e0_))*math.log10((s0+q)/s0)*12.0

def sc_two_part_in(q, s0=sig0, Cc_=Cc, Cr_=Cr, e0_=e0, H=H_ft, sp=sigp):
    """Cr from s0 to sp, then Cc from sp to s0+q (only if s0+q > sp)"""
    val = 0.0
    if s0+q <= sp:
        return (H/(1+e0_))*Cr_*math.log10((s0+q)/s0)*12.0
    val += Cr_*math.log10(sp/s0)
    val += Cc_*math.log10((s0+q)/sp)
    return (H/(1+e0_))*val*12.0

res = {}
res['Sc_900_GIR'] = sc_in(dsig)
res['Sc_900_twopart'] = sc_two_part_in(dsig)
res['GiR_Table8_1_check'] = {q: round(sc_in(q),2) for q in (100,300,600,1000,1200)}
res['thresh_sigp_minus_sig0'] = sigp - sig0

# profile recomputation of sigma'0 (sensitivity only)
gw = 62.4
s0_prof = 8*118 + 4*(118-gw) + 9*(120-gw)
res['sigma0_profile_recomputed'] = s0_prof
res['Sc_900_at_profile_sigma0'] = sc_in(dsig, s0=s0_prof)

# ---------------------------------------------------------- extreme fibre checks
# Even a single footing at the least-loaded corner, by 2:1 spread to mid-clay
foot = [('F-C1',3590,8.5),('F-C2',3720,9.5),('F-C3',3635,9.5),('F-C4',3495,8.5),
        ('F-C5',3650,10.5),('F-C6',3730,10.5),('F-C7',3555,10.5),('F-C8',3450,10.5),
        ('F-C9',3660,9.5),('F-C10',3570,9.5),('F-C11',3540,8.5),('F-C12',3480,8.5)]
z = 740.5 - 729.0   # footing underside to mid-clay, CB-GEO-007 Sheet 2
rows = []
for m,q,B in foot:
    ds = q*B*B/(B+z)**2
    rows.append((m,q,B,ds,sc_in(ds)))
res['per_footing_2to1'] = rows
res['per_footing_dsig_range'] = (min(r[3] for r in rows), max(r[3] for r in rows))
res['per_footing_Sc_range'] = (min(r[4] for r in rows), max(r[4] for r in rows))

# S-201 Rev.4 Detail 3 geometry sensitivity: 7'-6" sq, underside El.746.0
z2 = 746.0-729.0; B2=7.5; q2=3730.0
ds2 = q2*B2*B2/(B2+z2)**2
res['S201_geometry'] = dict(z=z2,B=B2,dsig=ds2,Sc=sc_in(ds2))

# ------------------------------------------------------------- time rate (GIR)
cv_cm2s = 4.4e-4                 # Vantree design value (D2435, Taylor sqrt-t)
cv_ft2day = cv_cm2s*86400/929.0304
Hdr = H_ft/2.0                   # double drainage, GIR Sec.4.3 / 9.1
t_days = 196                     # 12/12/2025 -> 06/26/2026
Tv = cv_ft2day*t_days/Hdr**2
U = 2*math.sqrt(Tv/math.pi)      # valid U<60%
res['cv_ft2day'] = cv_ft2day
res['Tv_196d'] = Tv
res['U_196d'] = U
res['t_days_90pct'] = 0.848*Hdr**2/cv_ft2day
res['t_days_95pct'] = 1.129*Hdr**2/cv_ft2day
dUdt = math.sqrt(cv_ft2day/(math.pi*Hdr**2*t_days))
res['dUdt_196d_perday'] = dUdt
res['rate_implied_for_Sc542'] = dUdt*res['Sc_900_GIR']
res['rate_implied_for_Sc100'] = dUdt*1.0

# ------------------------------------------------------------------ monitoring
import openpyxl
wb = openpyxl.load_workbook('Birchwood/PackageA/05_Field/Settlement_Monitoring_BlockC.xlsx', data_only=True)
ws = wb['Readings']
dates=[]; data={}
for r in range(5,20):
    rnd = ws.cell(row=r,column=1).value
    if rnd is None: break
    dates.append((rnd, ws.cell(row=r,column=2).value))
    for c in range(4,16):
        data.setdefault('MP-%d'%(c-3), []).append(ws.cell(row=r,column=c).value)
res['rounds'] = dates
last = {mp: data[mp][-1] for mp in data}
res['last_round_0626'] = last
res['max_settlement'] = min(last.items(), key=lambda kv: kv[1])
res['min_settlement'] = max(last.items(), key=lambda kv: kv[1])

# grid geometry: letters A-D at 26 ft (x), numbers 1-3 at 24 ft (y)
grid = {'MP-1':(0,0),'MP-2':(26,0),'MP-3':(52,0),'MP-4':(78,0),
        'MP-5':(0,24),'MP-6':(26,24),'MP-7':(52,24),'MP-8':(78,24),
        'MP-9':(0,48),'MP-10':(26,48),'MP-11':(52,48),'MP-12':(78,48)}
pairs=[]
names=list(grid)
for i in range(len(names)):
    for j in range(i+1,len(names)):
        a,b=names[i],names[j]
        d=math.dist(grid[a],grid[b])
        if abs(d-24)<1e-6 or abs(d-26)<1e-6:
            pairs.append((a,b,round(d,1),abs(last[a]-last[b])))
pairs.sort(key=lambda p:-p[3])
res['adjacent_pairs_worst'] = pairs[:5]

# bilinear interpolation function over the 4x3 grid -> 30-ft gauge differential
import itertools
def S(x,y):
    # x in [0,78], y in [0,48]
    i = 0 if x<=26 else (1 if x<=52 else 2)
    j = 0 if y<=24 else 1
    x0,x1 = 26*i, 26*(i+1); y0,y1 = 24*j, 24*(j+1)
    def v(ix,iy): return last['MP-%d'%(1+ix+4*iy)]
    fx=(x-x0)/(x1-x0); fy=(y-y0)/(y1-y0)
    return (v(i,j)*(1-fx)*(1-fy) + v(i+1,j)*fx*(1-fy) + v(i,j+1)*(1-fx)*fy + v(i+1,j+1)*fx*fy)
best=(0,None)
for y in [0,24,48]:
    for x in [i*0.5 for i in range(0,97)]:
        if x+30<=78:
            d=abs(S(x+30,y)-S(x,y))
            if d>best[0]: best=(d,('x',x,y))
for x in [0,26,52,78]:
    for y in [i*0.5 for i in range(0,37)]:
        if y+30<=48:
            d=abs(S(x,y+30)-S(x,y))
            if d>best[0]: best=(d,('y',x,y))
# diagonals at 30 ft: direction cos/sin
import numpy as np
for ang in (30,45,60):
    th=math.radians(ang)
    dx,dy=30*math.cos(th),30*math.sin(th)
    for x0 in np.arange(0,78-dx+1e-9,1.0):
        for y0 in np.arange(0,48-dy+1e-9,1.0):
            d=abs(S(x0+dx,y0+dy)-S(x0,y0))
            if d>best[0]: best=(d,('diag%d'%ang,round(x0,1),round(y0,1)))
res['gauge30_max'] = best

# rates at MP-7
mp7 = data['MP-7']
incs = [round(mp7[i+1]-mp7[i],3) for i in range(len(mp7)-1)]
res['mp7_increments'] = incs
res['mp7_rate_last'] = incs[-1]/14.0
res['mp7_rate_first'] = incs[0]/14.0
res['remaining_to_1in'] = 1.0 - abs(mp7[-1])
res['days_to_1in_at_last_rate'] = res['remaining_to_1in']/res['mp7_rate_last']
d0 = datetime.date(2026,6,26)
res['date_1in_at_last_rate'] = str(d0+datetime.timedelta(days=round(res['days_to_1in_at_last_rate'])))

# block-average increment trend
avg_inc = []
for i in range(len(dates)-1):
    avg_inc.append(round(sum(data[mp][i+1]-data[mp][i] for mp in data)/12,4))
res['block_avg_increments'] = avg_inc

# totals
Si_max = 0.90
res['Si_max'] = Si_max
res['total_computed'] = Si_max + res['Sc_900_GIR']
res['utilisation_total'] = res['total_computed']/1.0
res['consolidation_utilisation'] = res['Sc_900_GIR']/1.0
res['remaining_predicted'] = res['total_computed'] - abs(mp7[-1])
res['pct_of_tolerance_used'] = abs(mp7[-1])/1.0
res['pct_of_ultimate_observed'] = abs(mp7[-1])/res['total_computed']
res['differential_measured_max_adj'] = pairs[0][3]
res['differential_util_adj'] = pairs[0][3]/0.5
res['differential_util_gauge30'] = best[0]/0.5
res['angular_distortion_measured'] = pairs[0][2]*12/pairs[0][3]

print(json.dumps(res, indent=2, default=str))
