### Process Cooling Water (PCW) Cleaning, Flushing, and Passivation Turnover Package
**Tull Creek Data Hall — Commissioning Engineering Turnover Package**

---

### Deliverable Verification and Package Status
- **Primary Deliverable Path:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`
- **Mirror Path:** `/filesystem/output/submission.zip` (verified identical on disk)
- **Archive Contents:** Exactly the seven (7) required deliverable files located at the archive root:
  1. `flush_plan.csv` (24 columns, 52 rows)
  2. `chemistry_plan.csv` (15 columns, 40 rows)
  3. `acceptance_matrix.csv` (10 columns, 72 rows)
  4. `schedule.csv` (9 columns, 57 activities)
  5. `resources.json` (6 top-level keys, fully populated schema)
  6. `constraint_register.csv` (6 columns, 64 governing entries)
  7. `MOP.md` (Markdown narrative & design basis, 20.4 kB)
- **Automated QA/QC Lint Status:** Clean pass (`STATUS: No structural, parse, or placeholder issues detected in scanned deliverables`). Zero fatal placeholders (`TBD`, `TBA`, `NaN`, `Inf`, `XXX`), zero unresolved tokens, and zero superseded/cancelled documents cited.

---

### 1. Executive Authority, Regulatory Precedence & Conflict Resolution

1. **Governing Water Treatment Authority:** UFC 3-230-13 (*Industrial Water Treatment Operation and Maintenance*, 2023 edition) governs all closed-loop water treatment, chemical cleaning, passive film formation, and residual criteria. Per Project Specification Section 23 25 16 cl. 1.2, UFC 3-240-13FN (2005) is cancelled and was rejected.
2. **Hydraulic Calculation Authority:** DOE-HDBK-1012/3-92 and Specification Section 23 21 16 cl. 2.2 govern hydraulic relations and pipe absolute roughness:
   - Carbon steel: $\epsilon = 0.00015\text{ ft}$
   - Hot-dip galvanized steel: $\epsilon = 0.0005\text{ ft}$
   - Drawn copper tubing: $\epsilon = 0.000005\text{ ft}$
   - Temporary lay-flat hose: $\epsilon = 0.0008\text{ ft}$
   - Water kinematic viscosity at $68^\circ\text{F}$ (SW-02): $\nu = 1.082 \times 10^{-5}\text{ ft}^2/\text{s}$
3. **Discharge Authorization & Sewer Cap Resolution:**
   - Industrial Wastewater Discharge Authorization No. IWD-2026-0417 Revision B (issued as SW-03 Rev B on 2026-07-21) supersedes Revision A and RFI-031, reducing the authorized sewer discharge volume cap from 540,000 gal to **500,000 gallons**.
   - Local sewer discharge limits (SW-03 Section 2): $\text{pH } 6.0\text{ to }9.0$, temperature $\le 104.0^\circ\text{F}$, total $\text{Mo} \le 0.5\text{ mg/L}$, total $\text{Cu} \le 1.0\text{ mg/L}$, total $\text{Zn} \le 1.0\text{ mg/L}$.
4. **Hydrostatic Test Integrity Audit:**
   - Specification Section 01 91 13 cl. 1.3 requires certified evidence on file for every accepted commissioning entry. Pressure charts TR-0412 (C1), TR-0413 (C2), TR-0415 (C4), and TR-0419 (C8) were verified on file and accepted without retesting.
   - Pressure charts TR-0414 (C3), TR-0416 (C5), TR-0417 (C6), and TR-0418 (C7) are missing from project files. Per Section 23 21 16 cl. 3.3, circuits C3, C5, C6, and C7 are scheduled and retested under the `HYDRO` stage (127.5 psig, 120-minute hold) prior to chemical cleaning.
5. **Out-of-Scope Exclusions:**
   - Architectural RFI-009 (fan-wall roof curb flashing) and Vendor Data VD-08 (450-ton comfort cooling chiller) were confirmed non-governing/adjacent and excluded from the constraint register.

---

### 2. Circuit Physical Parameters and Hydraulic Performance Summary

Circuits were bounded per P&ID drawings M-PID-101 through 104 and isometric sheets M-ISO-201 through 208, with line dimensions and equipment holdups extracted directly from Schedules M-601 and M-602:

| Circuit | Location & Wetted Metallurgy | Equipment in Flushed Path / Bypassed | Flush Vol ($V_f$, gal) | System Vol ($V_s$, gal) | Governing Line Segment | Flow ($Q$, gpm) | Velocity ($v$, fps) & $Re$ | Required Head ($H_{req}$, ft w.c.) | Skid Assigned & Available Head |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** | MER-1; Carbon steel | PMP-101 (2,400 gal), BT-101 (5,000 gal) in path | 32,983.4 | 32,983.4 | Line 1043 (NPS 6, 4 legs) | 1,181.42 | 3.28 fps ($Re = 153,213$) | 88.25 | FS-1200-A (119.66 ft) |
| **C2** | MER-1; Carbon / SS / Nitrile | HX-201A (2,350 gal) bypassed | 5,596.0 | 7,946.0 | Line 2011 (NPS 8, 1 leg) | 623.71 | 4.00 fps ($Re = 245,872$) | 48.80 | FS-1200-A (185.91 ft) |
| **C3** | MER-2; Carbon / SS / Nitrile | HX-201B (2,350 gal) bypassed | 6,203.2 | 8,553.2 | Line 2023 (NPS 6, 2 legs) | 720.38 | 4.00 fps ($Re = 186,845$) | 56.66 | FS-1200-A (177.38 ft) |
| **C4** | L3-N; Carbon / Copper / SS | CDU-301 (1,550 gal), CP-311 (1,030 gal) bypassed | 5,956.6 | 8,536.6 | Line 4021 (NPS 6, 1 leg) | 360.19 | 4.00 fps ($Re = 186,845$) | 98.93 | FS-600-A (155.41 ft) |
| **C5** | L3-S; Carbon / Copper / SS | CDU-302 (1,550 gal), CP-321 (1,030 gal) bypassed | 6,405.8 | 8,985.8 | Line 4033 (NPS 4, 3 legs) | 476.14 | 4.00 fps ($Re = 124,030$) | 129.88 | FS-600-A (134.21 ft) |
| **C6** | L3-W; Carbon / Copper / Aluminium | CP-331 (1,450 gal Al) bypassed | 4,227.1 | 5,677.1 | Line 4041 (NPS 6, 1 leg) | 360.19 | 4.00 fps ($Re = 186,845$) | 102.00 | FS-600-A (155.41 ft) |
| **C7** | ROOF; Carbon / Copper | CL-401 (1,950 gal Cu coil) bypassed | 4,086.0 | 6,036.0 | Line 5011 (NPS 6, 1 leg) | 295.36 | 3.28 fps ($Re = 153,213$) | 107.13 | FS-600-B (164.50 ft) |
| **C8** | YARD; Hot-dip galvanized steel | ST-601 (3,750 gal galv) in path ($\Delta P = 9.52\text{ ft}$) | 5,790.8 | 5,790.8 | Line 6013 (NPS 3, 2 legs) | 151.16 | 3.28 fps ($Re = 77,503$) | 66.84 | FS-600-B (177.62 ft) |

---

### 3. Governing Constraints and Critical Margins by Circuit

In compliance with the Method of Procedure design basis protocol, the governing constraint and its decimal margin $(limit - achieved) / limit$ are:

1. **Circuit C1:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ ($1.10 \times C_{mk}$) | *Achieved:* $656.4\ \mu\text{S/cm}$ (4 displacements, $\eta = 0.62$, $C_0 = 2,600\ \mu\text{S/cm}$)  
   - **Margin:** **0.0297** (2.97%)
2. **Circuit C2:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ | *Achieved:* $656.4\ \mu\text{S/cm}$ (4 displacements)  
   - **Margin:** **0.0297** (2.97%)
3. **Circuit C3:** **Temporary Electrical Power at Tie-In Panel**  
   - *Limit:* $80.0\text{ kW}$ (Panel TP-MER-2 available capacity) | *Achieved:* $75.0\text{ kW}$ (Skid FS-1200-A load)  
   - **Margin:** **0.0625** (6.25%) (Rinse conductivity margin is 0.0297)
4. **Circuit C4:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ | *Achieved:* $669.9\ \mu\text{S/cm}$ (6 displacements, $\eta = 0.45$ for manifold bank)  
   - **Margin:** **0.0098** (0.98%)
5. **Circuit C5:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ | *Achieved:* $669.9\ \mu\text{S/cm}$ (6 displacements)  
   - **Margin:** **0.0098** (0.98%)  
   - *Secondary Hydraulic Head Margin:* $H_{req} = 129.88\text{ ft}$ vs. $H_{avail} = 134.21\text{ ft}$, leaving a head margin of **0.0323** (3.23%).
6. **Circuit C6:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ | *Achieved:* $657.4\ \mu\text{S/cm}$ (6 displacements, $\eta = 0.45$, $C_0 = 2,150\ \mu\text{S/cm}$ for CL-210)  
   - **Margin:** **0.0282** (2.82%)
7. **Circuit C7:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ | *Achieved:* $669.9\ \mu\text{S/cm}$ (6 displacements)  
   - **Margin:** **0.0098** (0.98%)
8. **Circuit C8:** **Rinse Endpoint (Conductivity)**  
   - *Limit:* $676.5\ \mu\text{S/cm}$ | *Achieved:* $648.1\ \mu\text{S/cm}$ (4 displacements, $\eta = 0.62$, $C_0 = 2,150\ \mu\text{S/cm}$)  
   - **Margin:** **0.0420** (4.20%)

---

### 4. Chemistry, Environmental Hauling, and Cost Summary

1. **Chemistry Programme Implementation:**
   - **Neutral Cleaner CL-210 ($pH = 8.1$):** Mandated on C6 (aluminium cold plates) and C8 (galvanized steel break tank and riser) at 1.5 gal / 1,000 gal to eliminate caustic attack and white rust.
   - **Alkaline Cleaner CL-100 ($pH = 8.4$):** Applied on C1–C5 and C7 at 1.0 gal / 1,000 gal.
   - **Polymer Dispersant PD-45:** Dosed with cleaning charge at 4 ppm active polyacrylate polymer across all circuits (UFC 3-230-13 cl. 5-3.7) and circulated for **24.0 hours**.
   - **Polysilicate-Azole Passivation:** Program selected per UFC 3-230-13 cl. 6-2.2.5. Inhibitor **PS-330** dosed at 50 ppm as $\text{SiO}_2$ with **TA-90 tolyltriazole** co-dosed at 10 ppm as TTA on all copper circuits (C4, C5, C6, C7), held for **10 days (240.0 hours)**.
   - **Turnover Top-Up:** Executed under `RETAIN_AND_TOP_UP` per cl. 3.8 with 30 ppm $\text{SiO}_2$ delta to achieve the 80 ppm maintenance level.
2. **Construction Water Pacing — Zero Surcharges:**
   - Flushing activities are paced across Days 0 through 17 so that every single day's water draw remains strictly within its daily allocation ($62,000\text{ gal/day}$ base, $31,000\text{ gal/day}$ on Days 2–3).
   - **Day 6 Main Isolation:** Zero water draw scheduled on Day 6, drawing **0.0 gallons** of trucked water ($0.00 trucked cost).
3. **Effluent Compliance & Hauling Disposition:**
   - Spent cleaner carries $1.6\text{ to }3.4\text{ mg/L}$ Cu on copper circuits and $5.5\text{ mg/L}$ Zn on galvanized circuits, exceeding the $1.0\text{ mg/L}$ sewer local limits.
   - All `CHEM_CLEAN` effluent from C4, C5, C6, C7, and C8, along with C1 and C2, is designated for **vacuum tanker hauling** at $\$168.00/1,000\text{ gal}$.
   - **Total Hauled Volume:** **65,045.7 gallons**
   - **Total Sewered Volume:** **495,970.3 gallons** discharged through MH-14 (0.81% margin against the 500,000-gallon permit ceiling).
   - **Total Effluent:** **561,016.0 gallons**
   - **Total Water Drawn:** **645,524.9 gallons** (100% metered construction water, zero trucked water).
4. **Programme Cost Breakdown (`resources.json`):**
   - Skid Fleet Rental (FS-600-A: 20 d; FS-600-B: 19 d; FS-1200-A: 26 d): **$37,310.00**
   - Commissioning Crew Labor (38 attended 12-hour shifts @ $820/shift across Crews 1 and 2): **$31,160.00**
   - Metered Construction Water (645,524.9 gal @ $6.20 / 1,000 gal): **$4,002.25**
   - Effluent Sewer & Hauling Fees ($4,166.15 sewer + $10,927.68 hauling): **$15,093.83**
   - Treatment Chemicals (17 pails CL-100, 4 pails CL-210, 8 jugs PD-45, 19 pails PS-330, 4 jugs TA-90): **$8,611.00**
   - **Total Programme Cost (`total_usd`):** **$96,177.08**

---

### 5. Milestone Compliance & Safety Protocols

- **Milestone Verification:** All hydrostatic tests complete by hour 102 ($\le 144\text{ h}$ TM-1); chemical cleaning completes by hour 336 ($\le 528\text{ h}$ TM-2); passivation hold completes by hour 650 ($\le 1056\text{ h}$ TM-3); turnover completes at hour 650.5 ($\le 1128\text{ h}$ TM-4).
- **Hazard Communication Plan:** The Method of Procedure fully discharges all contractor obligations under OSHA 29 CFR 1910.1200, establishing complete SDS availability, chemical-resistant PPE requirements, 15-minute emergency eyewash placements within 25 ft of tie-ins, 110% spill berming, and segregated storage.

The turnover package at `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` is complete, schema-valid, and ready for turnover.