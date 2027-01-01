#!/usr/bin/env python3
"""
CFDME-2025-041 - Section 7 validation arithmetic (single auditable calculation source)
Governing procedure: CFDME-QA-VAL-002 rev 2 (Validation QA Procedure, ASME V&V 20)
Inputs (read-only, project file server):
  Validation/E119_companion_sim_results.csv        run of record (S)
  Validation/RedButte_E119_test_report_20250924.pdf  D, criteria, initial ambient
  Validation/Ironwood_certification_memo_20250929.pdf certified D
  Validation/burn_data_original_vs_revised.csv     client-amended figure (sensitivity only)
  Geometry/OAS-WUI-01_revC.FCStd, OAS-WUI-01_revD.FCStd (parameter check)
Writes: CFDME-2025-041_validation_numbers.csv (machine-readable rollup)
"""
import csv, math, os, zipfile, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/app/files/Projects/CFDME-2025-041_Ocotillo_WUI"

# ---- ASTM E119 thermal-transmission criteria, Red Butte RBFMT-25-0918 §1, §3.4, §5 ----
T_AMB = 21.0                      # degC, initial ambient (avg TC-A1, TC-A2)
RISE_AVG = 139.0                  # degC rise, nine-TC average criterion
RISE_MAX = 181.0                  # degC rise, single-point criterion
T_AVG_LIMIT = T_AMB + RISE_AVG    # 160.0 degC
T_MAX_LIMIT = T_AMB + RISE_MAX    # 202.0 degC

D = 118.0                         # min, certified endurance (Ironwood §2, Red Butte §5.3)
D_CLIENT = 129.0                  # min, Rennert 10/09/2025 revised figure (not admissible as D)
RUNG_2H = 120.0                   # min, endurance required for the 2-hour standard rung (Ironwood §3)

T_AVG_TEST = 163.0                # min, nine-TC mean reached 139 degC rise
T_MAX_TEST = 118.0                # min, single point reached 181 degC rise at TC-6
RISE_MEAN_AT_GOV_TEST = 96.0      # degC rise, nine-TC mean at the moment TC-6 hit 181 degC

def load_sim():
    lines = [l.strip() for l in open(os.path.join(ROOT, "Validation/E119_companion_sim_results.csv"))
             if l.strip() and not l.startswith("#")]
    return [{k: float(v) for k, v in r.items()} for r in csv.DictReader(lines)]

sim = load_sim()
t = [r["time_min"] for r in sim]
tavg = [r["T_unexposed_avg_C"] for r in sim]
tmax = [r["T_unexposed_max_C"] for r in sim]
ttie = [r["T_tie_C"] for r in sim]
for nm, col in (("avg", tavg), ("max", tmax)):
    assert all(col[i + 1] >= col[i] for i in range(len(col) - 1)), nm + " column not monotonic"

def crossing(times, vals, limit):
    for i in range(len(times)):
        if vals[i] >= limit:
            if i == 0 or vals[i] == limit:
                return times[i]
            return times[i-1] + (limit - vals[i-1]) * (times[i] - times[i-1]) / (vals[i] - vals[i-1])
    return None

def interp(times, vals, x):
    for i in range(len(times)):
        if times[i] >= x:
            if i == 0 or times[i] == x:
                return vals[i]
            return vals[i-1] + (vals[i] - vals[i-1]) * (x - times[i-1]) / (times[i] - times[i-1])
    return vals[-1]

# ---- S: ASTM E119 analog times from the run of record ----
S_max_exact = crossing(t, tmax, T_MAX_LIMIT)
S_avg_exact = crossing(t, tavg, T_AVG_LIMIT)
S = round(S_max_exact)            # governing prediction, nearest minute
S_avg = round(S_avg_exact)
assert S_max_exact < S_avg_exact, "single-point analog must govern in the run"

run_mean_at_gov = interp(t, tavg, S_max_exact)     # degC, mean analog at governance
run_gap = T_MAX_LIMIT - run_mean_at_gov            # K, governing point above nine-point mean
test_gap = RISE_MAX - RISE_MEAN_AT_GOV_TEST        # K, test: 181 - 96

# ---- validation rollup, Validation Procedure §3-§5 ----
E_exact = S_max_exact - D
E = S - D
C = 0.10 * D                       # primary acceptance criterion, min
u_num, u_inp, u_exp = 4.0, 6.0, 5.0
u_val_exact = math.sqrt(u_num**2 + u_inp**2 + u_exp**2)
u_val = 9.0

primary = "PASS" if abs(E) <= C else "FAIL"
secondary = ("within u_val" if abs(E) <= u_val else "resolved model error (|E| > u_val)")
S_limit_primary = D + C            # largest prediction that clears the primary criterion

# ---- sensitivity: client-amended D (not a determination; §6 forbids substitution) ----
E_sens = S - D_CLIENT
C_sens = 0.10 * D_CLIENT

# ---- geometry parameter cross-check (FCStd documents) ----
def fcstd_props(name):
    d = zipfile.ZipFile(os.path.join(ROOT, "Geometry", name)).read("Document.xml").decode()
    props = dict(re.findall(r'<Property name="([A-Za-z_]+)" type="App::PropertyFloat"[^>]*>\s*<Float value="([-0-9.]+)"', d))
    comment = re.findall(r'name="Comment" type="App::PropertyString"[^>]*>\s*<String value="([^"]*)"', d)
    dates = dict(re.findall(r'(CreationDate|LastModifiedDate)"[^>]*>\s*<String value="([^"]*)"', d))
    return ({k: float(v) for k, v in props.items()}, comment[0] if comment else "", dates)

revC_props, revC_meta, revC_created = fcstd_props("OAS-WUI-01_revC.FCStd")
revD_props, revD_meta, revD_created = fcstd_props("OAS-WUI-01_revD.FCStd")

rows = [
    ("item", "value", "unit", "basis"),
    ("T_initial_ambient", T_AMB, "degC", "RBFMT-25-0918 §3.4"),
    ("avg_criterion_limit", T_AVG_LIMIT, "degC", "21.0 degC + 139 degC rise, §5.1"),
    ("single_point_criterion_limit", T_MAX_LIMIT, "degC", "21.0 degC + 181 degC rise, §5.2"),
    ("S_single_point_analog_interpolated", round(S_max_exact, 2), "min", "run of record, T_unexposed_max_C crossing"),
    ("S_single_point_analog_reported", S, "min", "nearest minute"),
    ("S_average_analog_interpolated", round(S_avg_exact, 2), "min", "run of record, T_unexposed_avg_C crossing"),
    ("S_average_analog_reported", S_avg, "min", "nearest minute"),
    ("D_certified", D, "min", "governing value of D: Ironwood IWFPE-CERT-25-0374 §2; RBFMT-25-0918 §5.3"),
    ("E_interpolated", round(E_exact, 2), "min", "E = S - D"),
    ("E_reported", E, "min", "E = S - D at reported whole minutes"),
    ("criterion_band_10pct_of_D", round(C, 2), "min", "Validation Procedure §5"),
    ("u_num", u_num, "min", "Validation Procedure §4 default"),
    ("u_inp", u_inp, "min", "Validation Procedure §4 default"),
    ("u_exp", u_exp, "min", "Validation Procedure §4 default"),
    ("u_val_rss", round(u_val_exact, 2), "min", "sqrt(4^2+6^2+5^2)"),
    ("u_val_reported", u_val, "min", "§4: whole minutes"),
    ("primary_criterion_result", primary, "", "|E| vs 10% of D"),
    ("secondary_comparison", secondary, "", "|E| vs u_val"),
    ("max_prediction_clearing_criterion", round(S_limit_primary, 1), "min", "D + 0.10*D"),
    ("max_prediction_within_u_val", round(T_MAX_TEST + u_val, 1), "min", "D + u_val = 118 + 9"),
    ("run_export_ambient_at_t0", tmax[0], "degC", "t = 0 row: columns are absolute degC and start at the 21.0 degC initial ambient"),
    ("run_max_analog_at_130min_sample", tmax[t.index(130.0)], "degC", "sample at 130 min"),
    ("run_max_rise_at_130min_sample", round(tmax[t.index(130.0)] - T_AMB, 1), "K", "T_unexposed_max_C - 21.0 degC"),
    ("run_max_rise_at_131min_sample", round(tmax[t.index(131.0)] - T_AMB, 1), "K", "T_unexposed_max_C - 21.0 degC"),
    ("run_avg_analog_at_176min_sample", tavg[t.index(176.0)], "degC", "sample at 176 min"),
    ("run_avg_rise_at_176min_sample", round(tavg[t.index(176.0)] - T_AMB, 1), "K", "T_unexposed_avg_C - 21.0 degC"),
    ("run_avg_analog_at_177min_sample", tavg[t.index(177.0)], "degC", "sample at 177 min"),
    ("run_avg_rise_at_177min_sample", round(tavg[t.index(177.0)] - T_AMB, 1), "K", "T_unexposed_avg_C - 21.0 degC"),
    ("sign_of_E", "positive", "", "simulation over-predicts endurance"),
    ("criterion_separation_test", T_AVG_TEST - T_MAX_TEST, "min", "163 - 118"),
    ("criterion_separation_run_interpolated", round(S_avg_exact - S_max_exact, 2), "min", "run, interpolated crossings"),
    ("criterion_separation_run_reported", S_avg - S, "min", "run, nearest minute"),
    ("governing_point_above_mean_test", test_gap, "K", "181 K - 96 K rise at 118 min"),
    ("governing_point_above_mean_run", round(run_gap, 1), "K", "202.0 degC - mean analog at governance"),
    ("governing_point_above_mean_difference", round(run_gap - test_gap, 1), "K", "run minus test"),
    ("run_export_row_count", len(t), "count", "E119_companion_sim_results.csv data rows"),
    ("run_export_resolution", round(min(t[i + 1] - t[i] for i in range(len(t) - 1)), 3), "min",
     "one row per minute, 0 min to 180 min"),
    ("run_mean_analog_at_governance_interpolated", round(run_mean_at_gov, 2), "degC",
     "T_unexposed_avg_C interpolated to the crossing instant (130.94 min)"),
    ("run_mean_analog_at_131min_sample", tavg[t.index(131.0)], "degC", "sample at 131 min"),
    ("run_max_analog_at_131min_sample", tmax[t.index(131.0)], "degC", "sample at 131 min"),
    ("elevation_above_mean_run_131min_sample", round(T_MAX_LIMIT - tavg[t.index(131.0)], 1), "K",
     "criterion limit 202.0 degC less the 131 min mean sample (110.9 degC); convention check against the interpolated 91.2 K"),
    ("tie_temperature_at_131min", ttie[t.index(131.0)], "degC",
     "T_tie_C at 131 min; embedded tie temperature, no equivalent in RBFMT-25-0918, not used in the rollup"),
    ("client_amended_D_sensitivity", D_CLIENT, "min", "does not govern: inadmissible as D under Validation Procedure §6 (Rennert 10/09/2025)"),
    ("E_on_client_amended_D_sensitivity", E_sens, "min", "sensitivity only"),
    ("criterion_band_on_client_amended_D_sensitivity", round(C_sens, 1), "min", "sensitivity only"),
    ("revC_thickness", revC_props.get("Thickness_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revC_wythe", revC_props.get("Wythe_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revC_air_gap", revC_props.get("AirGap_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revC_width", revC_props.get("Width_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revC_height", revC_props.get("Height_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revC_tie_spacing", revC_props.get("TieSpacingVertical_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revC_tie_embedment", revC_props.get("TieEmbedment_mm"), "mm", "OAS-WUI-01_revC.FCStd"),
    ("revD_parapet", revD_props.get("ParapetHeight_mm"), "mm", "OAS-WUI-01_revD.FCStd"),
    ("revD_total_height", revD_props.get("TotalHeight_mm"), "mm", "OAS-WUI-01_revD.FCStd"),
    ("revD_coping", revD_props.get("Coping_mm"), "mm", "OAS-WUI-01_revD.FCStd"),
    ("revD_drip_overhang", revD_props.get("CopingOverhang_mm"), "mm", "OAS-WUI-01_revD.FCStd"),
    ("two_hour_rung_threshold", RUNG_2H, "min", "Ironwood IWFPE-CERT-25-0374 §3"),
    ("D_shortfall_below_two_hour_rung", RUNG_2H - D, "min", "120 - 118"),
    ("D_shift_on_client_figure", D_CLIENT - D, "min", "129 - 118: direction of the client adjustment"),
    ("error_fraction_absorbed_by_client_figure", round(100*(D_CLIENT - D)/E, 1), "percent", "(129 - 118) / |E| = 11 / 13"),
    ("revC_created", revC_meta and revC_created.get("CreationDate"), "", "OAS-WUI-01_revC.FCStd"),
    ("revD_last_modified", revD_created.get("LastModifiedDate"), "", "OAS-WUI-01_revD.FCStd"),
]

with open(os.path.join(HERE, "CFDME-2025-041_validation_numbers.csv"), "w", newline="") as f:
    csv.writer(f).writerows(rows)

for r in rows:
    print(f"{r[0]:42s} {str(r[1]):24s} {r[2]:5s} {r[3]}")
print()
print("revC meta:", revC_meta)
print("revD meta:", revD_meta)
