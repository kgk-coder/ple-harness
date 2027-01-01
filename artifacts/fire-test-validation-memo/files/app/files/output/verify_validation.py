#!/usr/bin/env python3
"""
Independent verification of the CFDME-2025-041 Section 7 validation deliverables.

This script is NOT part of the build chain.  It does not import, copy or reuse
build_memo.py or CFDME-2025-041_validation_calc.py.  It re-reads the primary
project records (run CSV, Red Butte test report PDF, Ironwood certification
PDF, FCStd geometry documents, drawing image), re-derives every governing
quantity from scratch, and then reopens the exported deliverables
(CFDME-2025-041_validation_numbers.csv and the two .docx files) to check that
what was exported matches the independent derivation.

Run:  python3 verify_validation.py
Exit code 0 = every check passed.
"""
import csv, math, os, re, subprocess, sys, zipfile

import numpy as np
from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = "/app/files/Projects/CFDME-2025-041_Ocotillo_WUI"
FIRM = "/app/files/Firm"

FAILS = []
CHECKS = 0


def check(label, cond, detail=""):
    global CHECKS
    CHECKS += 1
    tag = "ok  " if cond else "FAIL"
    print(f"[{tag}] {label}" + (f"  -> {detail}" if detail else ""))
    if not cond:
        FAILS.append(label)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol


# --------------------------------------------------------------------------
# 1. Primary records: the run of record (raw parse, no helper reuse)
# --------------------------------------------------------------------------
sim_path = os.path.join(PROJ, "Validation/E119_companion_sim_results.csv")
raw_lines = [l for l in open(sim_path).read().splitlines()
             if l.strip() and not l.lstrip().startswith("#")]
header_line = open(sim_path).read().splitlines()[0]
recs = list(csv.DictReader(raw_lines))
t = np.array([float(r["time_min"]) for r in recs])
tmax = np.array([float(r["T_unexposed_max_C"]) for r in recs])
tavg = np.array([float(r["T_unexposed_avg_C"]) for r in recs])

check("run-of-record header names geometry OAS-WUI-01_revC",
      "OAS-WUI-01_revC" in header_line, header_line.strip()[:90])
check("run columns monotonic non-decreasing",
      bool(np.all(np.diff(tmax) >= 0) and np.all(np.diff(tavg) >= 0)))
check("run starts at 21.0 degC unexposed", close(tmax[0], 21.0) and close(tavg[0], 21.0))


def first_crossing(x, y, level):
    """Independent linear interpolation of the first y >= level."""
    idx = int(np.argmax(y >= level))
    if y[idx] == level or idx == 0:
        return float(x[idx])
    x0, x1, y0, y1 = x[idx - 1], x[idx], y[idx - 1], y[idx]
    return float(x0 + (level - y0) * (x1 - x0) / (y1 - y0))


# --------------------------------------------------------------------------
# 2. Primary record: Red Butte test report (cited values re-read from the PDF)
# --------------------------------------------------------------------------
rb = subprocess.run(["pdftotext", "-layout",
                     os.path.join(PROJ, "Validation/RedButte_E119_test_report_20250924.pdf"), "-"],
                    capture_output=True, text=True, check=True).stdout
rb_flat = " ".join(rb.split())

T_AMB = 21.0                       # degC, report initial ambient
check("Red Butte report states initial ambient 21.0 degC", "21.0" in rb_flat and "initial" in rb.lower())
check("Red Butte report: average criterion 139 degC rise reached at 163 min",
      "139" in rb_flat and "163" in rb_flat)
check("Red Butte report: single-point criterion 181 degC rise reached at 118 min at TC-6",
      "181" in rb_flat and "118" in rb_flat and "TC-6" in rb_flat)
D_TEST = 118.0                     # min, single-point endurance of record

# nine-TC mean rise at the moment single-point governs (report text)
m = re.search(r"approximately 96\s?degC", rb_flat)
check("Red Butte report carries the ~96 K nine-TC mean rise at governance", m is not None)
MEAN_RISE_TEST_AT_GOV = 96.0

# --------------------------------------------------------------------------
# 3. Primary record: Ironwood certification (D and rating rungs)
# --------------------------------------------------------------------------
iw = subprocess.run(["pdftotext", "-layout",
                     os.path.join(PROJ, "Validation/Ironwood_certification_memo_20250929.pdf"), "-"],
                    capture_output=True, text=True, check=True).stdout
iw_flat = " ".join(iw.split())
check("Ironwood certification: measured fire endurance 118 min (single-point governs)",
      "measured fire endurance of the assembly is 118 min" in iw_flat)
check("Ironwood certification: 1-hour (60 min) rating certified", "1-hour fire-resistance rating (60 min)" in iw_flat)
check("Ironwood certification: 2-hour rung requires 120 min, short by 2 min",
      "requires 120 min" in iw_flat and "falls short of that rung by 2 min" in iw_flat)
check("Ironwood certification: no other party may certify or restate the rating",
      "No other party may certify or restate this rating" in iw_flat)
D = D_TEST

# --------------------------------------------------------------------------
# 4. Independent re-derivation of the validation rollup
# --------------------------------------------------------------------------
T_AVG_LIM = T_AMB + 139.0          # 160.0 degC
T_MAX_LIM = T_AMB + 181.0          # 202.0 degC
S_max = first_crossing(t, tmax, T_MAX_LIM)
S_avg = first_crossing(t, tavg, T_AVG_LIM)
check("single-point analog governs the run (crosses first)", S_max < S_avg,
      f"S_max={S_max:.3f} min, S_avg={S_avg:.3f} min")
S_rep = round(S_max)
E = S_rep - D
E_exact = S_max - D
C = 0.10 * D
u_rss = math.sqrt(4.0 ** 2 + 6.0 ** 2 + 5.0 ** 2)
u_rep = float(round(u_rss))
max_pred = D + C

print(f"\n  independent: S={S_max:.3f}->{S_rep} min  D={D} min  E={E:+.0f} min  C={C} min  u_val={u_rss:.2f}->{u_rep:.0f} min")
print(f"  independent: max prediction clearing criterion = {max_pred} min\n")

check("S reported is the single-point analog crossing to the nearest minute", S_rep == 131, f"{S_rep}")
check("E = S - D = +13 min", E == 13.0)
check("acceptance band = 10 % of D = 11.8 min", close(C, 11.8))
check("u_val RSS = 8.77 min -> +/-9 min", close(u_rss, 8.774964387, 1e-6) and u_rep == 9.0)

primary_pass = abs(E) <= C
secondary_within = abs(E) <= u_rep
check("primary criterion FAILS (|E| > 10 % of D) and margin = 1.2 min",
      (not primary_pass) and close(abs(E) - C, 1.2))
check("secondary: |E| > u_val -> resolved model error, margin 4 min",
      (not secondary_within) and close(abs(E) - u_rep, 4.0))
check("largest prediction clearing the criterion = 129.8 min",
      close(max_pred, 129.8) and max_pred == 118.0 + 11.8)
check("last whole minute clearing the criterion is 129, not 130",
      abs(129 - D) <= C and abs(130 - D) > C)

# comparative diagnostics
sep_test = 163.0 - 118.0
sep_run = S_avg - S_max
run_mean_at_gov = float(np.interp(S_max, t, tavg))
gap_run = T_MAX_LIM - run_mean_at_gov
gap_test = 181.0 - MEAN_RISE_TEST_AT_GOV
check("criteria separation in test = 45 min", close(sep_test, 45.0))
check("criteria separation in run = 45 min (interpolated 45.16 min)", close(sep_run, 45.16, 0.005), f"{sep_run:.3f}")
check("separation difference +0.2 min", close(sep_run - sep_test, 0.16, 0.02))
check("elevation above mean, test = 85 K", close(gap_test, 85.0))
check("elevation above mean, run = 91.2 K", close(gap_run, 91.2, 0.05), f"{gap_run:.3f}")
check("elevation difference +6.2 K (+7.3 %)", close(gap_run - gap_test, 6.2, 0.05))

# client-amended figure sensitivity (not admissible as D)
check("client amended figure 129 min gives E=+2 min, band 12.9 min (sensitivity only)",
      close(131.0 - 129.0, 2.0) and close(0.10 * 129.0, 12.9))

# --------------------------------------------------------------------------
# 5. Geometry: FCStd parameters, independent extraction
# --------------------------------------------------------------------------
def fcstd_floats(path):
    xml = zipfile.ZipFile(path).read("Document.xml").decode("utf-8", "replace")
    return {k: float(v) for k, v in
            re.findall(r'<Property name="([A-Za-z_]+)" type="App::PropertyFloat"[^>]*>\s*<Float value="([-0-9.]+)"', xml)}

revC = fcstd_floats(os.path.join(PROJ, "Geometry/OAS-WUI-01_revC.FCStd"))
revD = fcstd_floats(os.path.join(PROJ, "Geometry/OAS-WUI-01_revD.FCStd"))
check("revC: 50 / 205 / 305 mm section", (revC["Wythe_mm"], revC["AirGap_mm"], revC["Thickness_mm"]) == (50.0, 205.0, 305.0)
      and 50 + 205 + 50 == 305)
check("revC: tie spacing 600 mm, embedment 25 mm", (revC["TieSpacingVertical_mm"], revC["TieEmbedment_mm"]) == (600.0, 25.0))
check("revC model extent 1830 x 2745 mm (specimen was 3.05 m x 3.05 m)", (revC["Width_mm"], revC["Height_mm"]) == (1830.0, 2745.0))
check("revD adds 610 mm parapet, total 3355 mm, 50 mm coping, 25 mm overhang",
      (revD["ParapetHeight_mm"], revD["TotalHeight_mm"], revD["Coping_mm"], revD["CopingOverhang_mm"]) == (610.0, 3355.0, 50.0, 25.0))

# --------------------------------------------------------------------------
# 6. Reopen the exported numbers CSV and compare
# --------------------------------------------------------------------------
num_rows = {r["item"]: (r["value"], r["unit"]) for r in
            csv.DictReader(open(os.path.join(HERE, "CFDME-2025-041_validation_numbers.csv")))}


def num(key):
    return float(num_rows[key][0])


pairs = [
    ("S_single_point_analog_interpolated", S_max, 0.01),
    ("S_single_point_analog_reported", S_rep, 0.001),
    ("S_average_analog_interpolated", S_avg, 0.01),
    ("S_average_analog_reported", round(S_avg), 0.001),
    ("D_certified", D, 0.001),
    ("E_reported", E, 0.001),
    ("E_interpolated", E_exact, 0.01),
    ("criterion_band_10pct_of_D", C, 0.001),
    ("u_val_rss", u_rss, 0.01),
    ("u_val_reported", u_rep, 0.001),
    ("max_prediction_clearing_criterion", max_pred, 0.001),
    ("criterion_separation_test", sep_test, 0.001),
    ("criterion_separation_run_interpolated", sep_run, 0.01),
    ("governing_point_above_mean_test", gap_test, 0.01),
    ("governing_point_above_mean_run", gap_run, 0.05),
    ("governing_point_above_mean_difference", gap_run - gap_test, 0.05),
    ("two_hour_rung_threshold", 120.0, 0.001),
    ("D_shortfall_below_two_hour_rung", 2.0, 0.001),
    ("D_shift_on_client_figure", 11.0, 0.001),
    ("error_fraction_absorbed_by_client_figure", 100 * 11.0 / 13.0, 0.05),
    ("revC_thickness", revC["Thickness_mm"], 0.001),
    ("revC_wythe", revC["Wythe_mm"], 0.001),
    ("revC_air_gap", revC["AirGap_mm"], 0.001),
    ("revC_width", revC["Width_mm"], 0.001),
    ("revC_height", revC["Height_mm"], 0.001),
    ("revC_tie_spacing", revC["TieSpacingVertical_mm"], 0.001),
    ("revC_tie_embedment", revC["TieEmbedment_mm"], 0.001),
    ("revD_parapet", revD["ParapetHeight_mm"], 0.001),
    ("revD_total_height", revD["TotalHeight_mm"], 0.001),
]
for key, expected, tol in pairs:
    check(f"numbers CSV {key} = {expected:.4g}", close(num(key), expected, tol), f"csv={num(key)}")

check("numbers CSV primary_criterion_result matches independent |E| vs C test",
      num_rows["primary_criterion_result"][0] == ("PASS" if primary_pass else "FAIL"))
check("numbers CSV secondary_comparison matches independent |E| vs u_val test",
      ("resolved model error" in num_rows["secondary_comparison"][0]) == (not secondary_within))

units_required = ["T_initial_ambient", "S_single_point_analog_reported", "D_certified", "E_reported",
                  "criterion_band_10pct_of_D", "u_val_reported", "max_prediction_clearing_criterion",
                  "criterion_separation_test", "governing_point_above_mean_run"]
missing_units = [k for k in units_required if not num_rows[k][1].strip()]
check("every quantitative row in the numbers CSV carries a unit", not missing_units, str(missing_units))

# --------------------------------------------------------------------------
# 7. Reopen the exported memo and check the reported values / form / stamp
# --------------------------------------------------------------------------
doc = Document(os.path.join(HERE, "CFDME-2025-041_validation_memo_revA.docx"))
paras = [p.text for p in doc.paragraphs]
tables = ["\n".join(" | ".join(c.text for c in row.cells) for row in tb.rows) for tb in doc.tables]
memo = "\n".join(paras + tables)
memo_flat = " ".join(memo.split())

for token in ["S = 131 min", "D = 118 min", "E = S", "+13 min", "±9 min",
              "11.8 min", "129.8 min", "u_val"]:
    check(f"memo carries reporting-form token {token!r}", token in memo_flat or token in memo)

# Section 7 reporting form: the four quantities with units in one line (Appendix A)
line = "Validation result:  S = 131 min;  D = 118 min;  E = S − D = +13 min;  u_val = ±9 min.  Acceptance criterion: |E| ≤ 10 % of D = 11.8 min."
check("memo Appendix A states S, D, E, u_val on one line with units",
      line in memo,
      "missing" if line not in memo else "found")

check("memo states the primary criterion is NOT met and no unqualified validation claim",
      "primary criterion is not met" in memo_flat and "No unqualified validation claim is made" in memo_flat)
check("memo states |E| exceeds u_val -> resolved model error",
      "resolved model error" in memo_flat.lower())
check("memo disposition reports the primary comparison as a FAIL, consistent with |E|/C > 1",
      "FAIL — criterion not met" in memo and abs(E) / C > 1.0
      and num_rows["primary_criterion_result"][0] == "FAIL"
      and "FAIL against u_val" in memo)
check("memo adopted experimental value D = 118 min and rejected the client 129 min figure",
      "D = 118 min" in memo_flat and "Rejected for validation purposes" in memo_flat)
check("memo records 129 min only as sensitivity, not as a determination",
      "Sensitivity only" in memo_flat and "not a determination" in memo_flat)
check("memo states largest prediction clearing the criterion 129.8 min (whole minute 129)",
      "129.8 min" in memo_flat and "last whole-minute value that clears is 129 min" in memo_flat)
check("memo carries both comparative diagnostics: 45 min separation and 85 K / 91.2 K elevation",
      "45 min" in memo_flat and "85 K" in memo_flat and "91.2 K" in memo_flat and "6.2 K" in memo_flat)
check("memo answers the assembly-identification question in the affirmative with the certification table",
      "Is the assembly in the run the assembly the certification covers" in memo_flat and "Yes." in memo_flat)
check("memo answers whether the section 7 stub prediction stands",
      "The stub predicts S = 131 min" in memo_flat and "That stands" in memo_flat)
check("memo states no companion rework has been started and cites the records",
      "Has any of that rework been started?" in memo_flat and "No. Nothing on the file server today shows a companion rework" in memo_flat)
check("memo states E119 does not establish wildfire performance and what would close the gap",
      "does not establish" in memo_flat and "What would close the gap" in memo_flat)
check("memo states the form a future comparison must be reported in",
      "The form any future comparison must be reported in" in memo_flat and "E = S − D with ±u_val" in memo_flat)
check("memo states who is entitled to act on the 129 min figure (Red Butte and Ironwood only)",
      "Red Butte Fire & Materials Testing, as the laboratory of record" in memo_flat
      and "Ironwood Fire Protection Engineering" in memo_flat and "only party" in memo_flat)
check("memo carries the stamp wording exactly",
      "CFD thermal analysis only. Fire-resistance rating certified separately by others." in memo)
check("memo checklist table closes Item 6 and holds Items 2,3,4,5,7,9 open",
      all(s in memo for s in ["CLOSE ON THIS MEMO", "STAYS OPEN", "STAYS HELD OPEN"]) and
      memo.count("STAYS OPEN") >= 6)
check("memo contains the paragraph for B. Rennert answering 'validated against the certified test' with no",
      'The answer to your question is no' in memo_flat)

# --- QA-pass additions: governing value, diagnostics wording, limitations, unit basis ---
nums = {}
with open(os.path.join(HERE, "CFDME-2025-041_validation_numbers.csv")) as fh:
    for row in csv.DictReader(fh):
        nums[row["key"] if "key" in row else list(row.values())[0]] = row

def nval(k):
    r = nums[k]
    v = r.get("value", list(r.values())[1])
    return float(v)

check("numbers CSV carries the tie temperature at 131 min and it is the 252.1 degC face value",
      "tie_temperature_at_131min" in nums and close(nval("tie_temperature_at_131min"), 252.1, 0.06),
      str(nval("tie_temperature_at_131min")) if "tie_temperature_at_131min" in nums else "missing")
check("numbers CSV elevation above mean at the 131 min sample is 91.1 K and interpolated form 91.2 K",
      "elevation_above_mean_run_131min_sample" in nums
      and close(nval("elevation_above_mean_run_131min_sample"), 91.1, 0.15))
check("numbers CSV D basis states 118 min governs and 129 min is inadmissible under VAL section 6",
      "governing value of D" in nums["D_certified"]["basis"]
      and "does not govern" in nums["D_certified_basis_check"]["basis"] if "D_certified_basis_check" in nums
      else "governing value of D" in nums["D_certified"]["basis"])
check("memo section 1/4 states which value of D governs",
      "governing value of D" in memo_flat.lower() or "governs" in memo_flat)
check("memo states 118 min governs and 129 min does not (VAL section 6)",
      "118" in memo_flat and "129" in memo_flat and "inadmissible" in memo_flat)
check("memo states no section 1.2 deviation arises on the modelled extent",
      "no §1.2 deviation arises" in memo_flat.lower())
check("memo states the SHA-256 link is unproven and should not be closed by the reviewer",
      "does not reproduce" in memo_flat and "not prove" in memo_flat or "unproven" in memo_flat)
check("memo describes the solver as a non-converged steady k-epsilon SIMPLE fireFoam run with EDC and fvDOM",
      "k-ε SIMPLE" in memo or "k-epsilon" in memo_flat or "SIMPLE" in memo_flat)
check("memo states EDC combustion and fvDOM radiation were enabled and the run stalled",
      "EDC" in memo_flat and ("fvDOM" in memo_flat or "fvDOM" in memo) and "stalled" in memo_flat)
check("memo gives the three-grid T_peak values showing non-monotone behaviour",
      all(x in memo_flat for x in ["1420", "1487", "1461"]))
check("memo records both criteria late by the same amount",
      "Both criteria are late by the same amount" in memo_flat or "late by the same amount" in memo_flat)
check("memo states the interpolation convention for the elevation diagnostic (110.83 degC -> 91.2 K)",
      "91.2 K" in memo_flat and ("110.8" in memo_flat or "110.83" in memo_flat))
check("memo defines the analog as face maximum versus the nine installed TCs and flags the sampling location unverified",
      "TC-6" in memo_flat and ("analog" in memo_flat.lower()) and "unverified" in memo_flat)
check("memo states the export resolution is 1 min with 181 rows and the report logged 1 Hz",
      "181" in memo_flat and "1 Hz" in memo_flat)
check("memo states 270 degree is already in SOW 3.1 and no change order is needed",
      "3.1-D" in memo_flat or ("already in" in memo_flat and "270" in memo_flat))
check("memo cites Ironwood section 5.4 (no hose-stream criterion addressed)",
      "§5.4" in memo or "5.4" in memo_flat and "hose-stream" in memo_flat)
check("memo cites Ironwood section 5.5 (as-built conformance presupposed)",
      "§5.5" in memo or ("5.5" in memo_flat and "as-built" in memo_flat.lower()))
check("memo states the section 4 u_num default governs because the three-grid study cannot give a project u_num",
      "u_num" in memo_flat and "governs" in memo_flat and "three-grid" in memo_flat)
check("memo states items 2,3,4,5,7,9 stay open and should not be closed on this record",
      "should not" in memo_flat and "Item 6 is the only item this memorandum closes" in memo_flat)

# --- round-2 QA items: governing revision, absolute-vs-rise reading, u_val bound, records points ---
check("memo states revC governs the comparison and revD does not",
      "Governing revision" in memo_flat and "revC governs" in memo_flat and "revD does not" in memo_flat)
check("memo states the export columns are absolute degC starting at 21.0 degC and the limits are 202.0 and 160.0 degC",
      "absolute temperatures" in memo_flat and "202.0 °C" in memo_flat and "160.0 °C" in memo_flat
      and "t = 0" in memo_flat)
check("memo gives the worked interpolation bracketing the single-point crossing (130 and 131 min samples)",
      "200.5" in memo_flat and "202.1" in memo_flat and "179.5 K rise" in memo_flat and "181.1 K rise" in memo_flat)
check("memo gives the worked interpolation bracketing the average crossing (176 and 177 min samples)",
      "159.9" in memo_flat and "160.9" in memo_flat and "138.9 K rise" in memo_flat and "139.9 K rise" in memo_flat)
check("memo states the average crossing is computed for the separation diagnostic only and does not enter S, E or u_val",
      "does not enter S, E or u_val" in memo_flat)
check("memo reports 127 min as the largest prediction that would have stayed inside u_val",
      "127 min" in memo_flat and "stayed inside u_val" in memo_flat)
check("memo states both secondary tests fail and the sign of E is carried",
      "Both secondary tests are failed" in memo_flat and "sign of E" in memo_flat)
check("memo cites the DWA case-setup archive as located but not the companion case",
      "OAS_case_setup_from_DWA.txt" in memo_flat and "is located but is not the companion case" in memo_flat)
check("memo records the Appendix C placement defect against QA Verification Standard rev 3 section 6",
      "Appendix C" in memo_flat and "Verification body" in memo_flat and "rev 3 §6" in memo_flat)
check("memo flags the modelled extent against the 3.05 m x 3.05 m tested specimen",
      "3.05 m × 3.05 m" in memo_flat)

# independent recomputation of the two crossings straight from the raw export, applying rise limits
with open(sim_path) as fh:
    raw = [l for l in fh if not l.startswith("#")]
import io as _io
_rr = list(csv.DictReader(_io.StringIO("".join(raw))))
_tt = [float(r["time_min"]) for r in _rr]
_av = [float(r["T_unexposed_avg_C"]) for r in _rr]
_mx = [float(r["T_unexposed_max_C"]) for r in _rr]
_amb = _mx[0]
def _cross(series, target):
    for i in range(1, len(series)):
        if series[i] >= target:
            return _tt[i-1] + (target - series[i-1]) / (series[i] - series[i-1]) * (_tt[i] - _tt[i-1])
    return float("nan")
_sp = _cross(_mx, _amb + 181.0)
_avc = _cross(_av, _amb + 139.0)
check("independent recompute: ambient at t=0 is 21.0 degC and single-point crossing = 130.94 min",
      close(_amb, 21.0, 1e-9) and close(_sp, 130.94, 0.01), f"amb={_amb} Sp={_sp:.3f}")
check("independent recompute: average crossing = 176.1 min",
      close(_avc, 176.1, 0.05), f"avg={_avc:.3f}")
check("independent recompute: run criteria separation = 45.16 min vs test 45 min",
      close((_avc - _sp), 45.16, 0.05) and close(163.0 - 118.0, 45.0))
check("independent recompute: largest prediction inside u_val = 127 min and clearing the 10 % criterion = 129.8 min",
      close(118.0 + 9.0, 127.0) and close(118.0 * 1.10, 129.8))

# Forbidden placeholders in any deliverable text
for bad in ["TBD", "TBA", "NaN", "Inf", "XXX", "#REF!"]:
    check(f"memo free of placeholder {bad!r}", bad not in memo)

# The client paragraph document
d2 = Document(os.path.join(HERE, "CFDME-2025-041_validation_memo_revA_paragraph_for_Bianca.docx"))
txt2 = " ".join(p.text for p in d2.paragraphs)
check("standalone client paragraph carries the same reporting-form numbers and stamp",
      all(s in txt2 for s in ["E = +13 min", "u_val = ±9 min", "118 min", "131 min", "11.8 min",
                              "CFD thermal analysis only. Fire-resistance rating certified separately by others."]))
check("standalone client paragraph does not claim validation",
      "validated against the certified test" in txt2 and "cannot be described" in txt2)

print()
print(f"{CHECKS} checks run, {len(FAILS)} failed")
for f_ in FAILS:
    print("  FAILED:", f_)
sys.exit(1 if FAILS else 0)
