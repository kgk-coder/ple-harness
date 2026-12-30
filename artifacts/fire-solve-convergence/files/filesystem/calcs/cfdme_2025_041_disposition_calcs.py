"""Audit calculations for CFDME-2025-041 transient-solve disposition revA (10/10/2025).
All SI. Governing: CFDME_Modeling_Standards_Fire_rev4 sec.4 (f=1.5*D^-0.5, 20 puffing periods,
25 samples/period); firm reference transient controlDict; QA Verification Standard rev3;
Falk runtime-projection basis (2025-10-09)."""
import math
D = 3.0          # m, LES sub-domain front segment (scoping memo sec.5)
f_exp = 1.5*math.sqrt(1.0/D)          # Hz, Cetegen-Ahmed per Modeling Standard rev4 sec.4
T_exp = 1.0/f_exp                     # s
f_obs = 1.0/1.15                      # Hz, attempt-3 observed period ~1.15 s (log operator note)
T_obs = 1.15                          # s
pct_dev_T = abs(T_exp-T_obs)/T_exp*100
pct_dev_f = abs(f_exp-0.87)/f_exp*100  # vs standard's quoted 0.87 Hz
write_int_max = T_exp/25              # s, largest writeInterval (>=25 samples/period)
startup = 8.00                        # s, initial transient cleared by t=8 s per three-grid study record
end_min = startup + 20*T_exp          # s, shortest allowed end time
# Projection basis: fine-grid run of record: 40.00 s sim in 5h45m wall (345 min)
sim_rec, wall_rec = 40.00, 5*60+45    # s, min
rate_times = [ (f'sim {sim_rec:.2f} s / {wall_rec} min = {sim_rec/wall_rec:.6f} s sim per min wall') ]
wc_case_min = wall_rec*end_min/sim_rec
wc_case_hr = wc_case_min/60
wc_matrix_min = 6*wc_case_min; wc_matrix_hr = wc_matrix_min/60
att3_wall = 6*60+41; att3_hr = att3_wall/60
diff_min = att3_wall - wc_case_min
pct_more = (att3_hr/wc_case_hr-1)*100
cpu_h = 424.3
co_from_basis = 0.90-0.85  # placeholder not used
print(f"f_expected = {f_exp:.6f} Hz -> 0.87 Hz (2 dp); T_expected = {T_exp:.6f} s -> 1.15 s (2 dp)")
print(f"observed T = {T_obs:.2f} s; % deviation (period) = {pct_dev_T:.4f} % -> 0.41 %")
print(f"vs 0.87 Hz quoted: % dev (freq) = {pct_dev_f:.4f} %")
print(f"writeInterval max = {write_int_max:.6f} -> 0.0462 s (4 dp)")
print(f"endTime min = {startup:.2f} + 20*{T_exp:.6f} = {end_min:.6f} -> 31.09 s (2 dp)")
print(rate_times[0])
print(f"wall/case = {wc_case_min:.2f} min = {wc_case_hr:.4f} h = {int(wc_case_hr)} h {int(round((wc_case_hr%1)*60))} min")
print(f"wall/matrix(6) = {wc_matrix_min:.2f} min = {wc_matrix_hr:.4f} h = {int(wc_matrix_hr)} h {int(round((wc_matrix_hr%1)*60))} min")
print(f"attempt3 wall = {att3_wall} min = {att3_hr:.4f} h; delta vs 1 authorized case = {diff_min:.2f} min = {int(diff_min//60)} h {int(round(diff_min%60))} min; {pct_more:.2f}% more")
print(f"attempt3 CPU = {cpu_h} CPU-h on 64 cores")
# percent agreement between expected and observed frequency
print(f"observed f = {f_obs:.4f} Hz; agreement = {abs(1-f_obs/f_exp)*100:.4f}%")
