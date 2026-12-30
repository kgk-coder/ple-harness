#!/usr/bin/env python3
"""One auditable calculation source for the CFDME-2025-041 ASTM E119 companion-simulation
validation rollup.  Run:  python3 CFDME-2025-041_E119_validation_calcs.py
Governing reporting rule: CFDME-QA-VAL-002 rev 2 (E = S - D, u_val, |E| <= 10% of D).
All times in minutes, all temperature rises in degrees Celsius (deg C).
"""
import csv, math

CSV = ("../Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv")
T_AMB = 21.0           # deg C, initial unexposed-face temperature (Red Butte RBFMT-25-0918 S2.1)
RISE_AVG = 139.0       # deg C rise, E119 average unexposed-face criterion
RISE_PT = 181.0        # deg C rise, E119 single-point unexposed-face criterion
D_TEST = 118.0         # min, single-point endurance per Red Butte report of record S5.2
T_TEST_AVGCRIT = 163.0 # min, average criterion per Red Butte S5.1
TC6_RISE = 181.0       # deg C, TC-6 rise at 118 min
NINE_MEAN_RISE = 96.0  # deg C, nine-TC mean rise at 118 min ("approximately 96 degC", S5.2)
D_RENNERT = 129.0      # min, client-marketing figure proposed as D (inadmissible per procedure S6)

def load(path):
    rows = []
    with open(path) as fh:
        lines = [l for l in fh if not l.startswith('#')]
    rd = csv.DictReader(lines)
    for r in rd:
        rows.append({k.strip(): float(v) for k, v in r.items()})
    return rows

def crossing(t, y, target):
    """Linear interpolation of the first up-crossing of target by y(t); returns minutes."""
    for i in range(1, len(y)):
        if y[i-1] < target <= y[i]:
            return t[i-1] + (target - y[i-1]) * (t[i] - t[i-1]) / (y[i] - y[i-1])
    return None

def at(t, rows, col):
    return rows[int(round(t))][col]

rows = load(CSV)
t = [r['time_min'] for r in rows]
rise_pt = [r['T_unexposed_max_C'] - T_AMB for r in rows]
rise_avg = [r['T_unexposed_avg_C'] - T_AMB for r in rows]

S_pt = crossing(t, rise_pt, RISE_PT)
S_avg = crossing(t, rise_avg, RISE_AVG)
S = S_pt                       # governing criterion is the earlier of the two
D = D_TEST
E = S - D
absE = abs(E)
crit = 0.10 * D
u_num, u_inp, u_exp = 4.0, 6.0, 5.0     # min, firm defaults (procedure S4)
u_val = math.sqrt(u_num**2 + u_inp**2 + u_exp**2)
u_val_r = float(f"{u_val:.0g}")

# quantities at the governing minute of the run
row_gov = rows[int(round(S_pt))]
rise_pt_gov = row_gov['T_unexposed_max_C'] - T_AMB
rise_avg_gov = row_gov['T_unexposed_avg_C'] - T_AMB

print("RUN (companion simulation, OAS-WUI-01_revC)")
print(f"  single-point 181 deg C rise reached at  {S_pt:.2f} min  -> {S_pt:.0f} min (nearest minute)")
print(f"  average 139 deg C rise reached at        {S_avg:.2f} min  -> {S_avg:.0f} min (nearest minute)")
print(f"  criterion separation in run              {S_avg - S_pt:.2f} min -> {round(S_avg) - round(S_pt)} min")
print(f"  at governing minute {round(S_pt)} min: max rise {rise_pt_gov:.1f} deg C, "
      f"mean rise {rise_avg_gov:.1f} deg C, difference {rise_pt_gov - rise_avg_gov:.1f} deg C "
      f"-> {round(rise_pt_gov - rise_avg_gov):.0f} deg C")
print("TEST (Red Butte RBFMT-25-0918)")
print(f"  single-point 181 deg C rise reached at  {D_TEST:.0f} min (TC-6)")
print(f"  average 139 deg C rise reached at        {T_TEST_AVGCRIT:.0f} min")
print(f"  criterion separation in test             {T_TEST_AVGCRIT - D_TEST:.0f} min")
print(f"  at 118 min: TC-6 rise {TC6_RISE:.0f} deg C, nine-TC mean rise {NINE_MEAN_RISE:.0f} deg C, "
      f"difference {TC6_RISE - NINE_MEAN_RISE:.0f} deg C")
print("VALIDATION ROLLUP (procedure rev 2)")
print(f"  S = {S:.0f} min   D = {D:.0f} min")
print(f"  E = S - D = {E:+.0f} min      |E| = {absE:.0f} min")
print(f"  acceptance criterion |E| <= 10% of D = {crit:.1f} min -> |E| {'MEETS' if absE<=crit else 'EXCEEDS'} criterion")
print(f"  u_num = ±{u_num:.0f} min, u_inp = ±{u_inp:.0f} min, u_exp = ±{u_exp:.0f} min  (RSS = {u_val:.2f} min)")
print(f"  u_val = ±{u_val_r:.0f} min  -> |E| {'is within' if absE<=u_val_r else 'EXCEEDS'} u_val")
print(f"  largest S that clears the criterion: {D + crit:.1f} min  (S <= {D + crit:.1f} min)")
print(f"  widest S band within u_val alone:  {D - u_val_r:.0f} min to {D + u_val_r:.0f} min")
print("RENNERT FIGURE (10/09/2025 email + burn_data_original_vs_revised.csv), if it were substantiated")
print(f"  E' = {S:.0f} - {D_RENNERT:.0f} = {S - D_RENNERT:+.0f} min;  10% of D' = {0.10*D_RENNERT:.1f} min; "
      f"u_val = ±{u_val_r:.0f} min  -> {abs(S-D_RENNERT) <= 0.10*D_RENNERT and abs(S-D_RENNERT)<=u_val_r}")
print(f"  129 min against the 120 min rung: {D_RENNERT - 120:.0f} min clear of 120 min")
print(f"  test of record 118 min against the 120 min rung: {120 - D_TEST:.0f} min SHORT of 120 min")
