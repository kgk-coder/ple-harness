### Engineering Evaluation & Disposition Summary

**To:** Imogen Strathe, Project Manager, Halbray Community Solar LP  
**From:** Principal Licensed Electrical Engineer, DER Program Office, Alleniom Utilities  
**Coordinated with:** S. Rennick, Commissioning Coordinator  
**Date of Review / Record Cutoff:** July 14, 2025  
**Project:** Halbray Field Solar Site 3 | **Application ID:** PXA-2024-0002 | **Feeder:** ALN-159 (13.2 kV Grounded Wye)  
**Contract Reference:** ISA-Halbray-Field-Site-3 (Executed 11/18/2024) | **Nameplate Capacity:** 2.3 MW ac (2,300 kW)  
**Deliverable Created:** `/filesystem/Halbray_Backfeed_Reply.docx`  
**OpenProject Action:** Work Package #47 opened in Project 3 (*DER Program Backlog Review*)

---

### 1. Plain Determination on Energization Date (07/29/2025)

**Alleniom Utilities CANNOT confirm, schedule, or authorize energization of Halbray Field Solar Site 3 on July 29, 2025 based on the official records as they stand at our review cutoff date of July 14, 2025.**

While critical utility milestones have been completed and accepted (including executed ISA, primary revenue meter set, and utility RTU and POI recloser installed and accepted), mandatory statutory, municipal code, utility safety, and construction-record prerequisites remain unsatisfied on the current engineering docket. Under governing law and utility safety policies, Alleniom cannot connect or energize customer facilities until all preconditions are formally satisfied.

---

### 2. Governing Basis: What Stands on the Record

#### A. Primary Statutory & Permitting Barrier: Absence of AHJ Final Electrical Approval
* **Governing Authority & Rule:** Kelloway Township Building Department Electrical Permit **EP-25-0418** (issued May 12, 2025), governed by NFPA 70, *National Electrical Code* (NEC), 2023 edition, as adopted by Kelloway Township Ordinance 2024-03; Alleniom APUC Electric Tariff Volume III, Section 12.1; and DIS-01 Rev 4 §6.
* **Explicit Permit Mandate:** Permit EP-25-0418 explicitly conditions construction:  
  > *“Final inspection: Booked by the permit holder with the Building Department. **No permitted work shall be energized before final approval.**”*
* **Current Status (as of 07/14/2025):** The final electrical inspection has not taken place; it is merely booked for July 24, 2025 with Electrical Inspector Graham Telford. Under standard engineering and legal principles, a booked or scheduled inspection is not proof of compliance and cannot serve as legal authorization to energize.
* **Public & Worker Safety Mandate:** Energizing unapproved customer equipment (the 2,500 kVA step-up transformer T-1, switchboard CSB-1, collection feeders C-1 to C-4, and auxiliary panels) prior to official written AHJ clearance violates municipal building law, breaches the express terms of the permit, and introduces unacceptable hazard exposure to utility line crews, contractor personnel, and the public.

#### B. Technical Code Deficiencies & Discrepancies in Construction Records
A licensed professional engineering review of the as-built construction schedules submitted by Tamsworth Electrical Constructors Inc. (Drawings E-201, E-202, E-203, and E-301 Rev B, dated 06/20/2025) identified patent National Electrical Code (NEC 2023) violations and documentation deficiencies that jeopardize AHJ inspection sign-off:

1. **Prohibited Outdoor Green Enamel Strut Framing (Drawing E-202 Rev B):**
   * *Observed Record:* Auxiliary Power and Controls Schedule (Sheet `Mounting`, Row 2) specifies that the 800 V, NEMA 3R auxiliary distribution panelboard (AUX-1) and eight single-axis tracker controllers (TC-1 to TC-8) are mounted on *“1-5/8 in. steel strut, green enamel finish”* at the array north edge.
   * *Governing Code:* **NEC 2023 Section 300.6(A)(1)** explicitly mandates: *“Where protected from corrosion solely by enamel, they [ferrous metal equipment, raceways, boxes, cabinets, supports, and support hardware] shall not be used outdoors or in wet or damp locations.”*
   * *Engineering Evaluation:* The array north edge is an outdoor, wet location. Green painted/enameled steel strut provides only an organic coating that rapidly degrades and rusts, presenting structural and electrical hazards for 800 V distribution gear. This is an open code violation that Inspector Telford is liable to cite, failing the July 24 inspection.

2. **Inverter AC Output Conductor Insulation Specification (Drawing E-301 Rev B):**
   * *Observed Record:* Inverter Skid Schedule (Sheet `Inverter Circuits`, Rows 2 & 3) specifies conductors connecting the inverters to ac combiner panels (ACP-1 to ACP-4) inside rigid steel conduit on skid frames as:
     * Two Nordreem NG-XT-225 inverters (162.4 A FLA each): $3 \times 1/\text{C } 4/0\text{ AWG Cu, } 2\text{ kV Type USE-2}$.
     * One Nordreem NG-XT-125 inverter (90.2 A FLA): $3 \times 1/\text{C } 1\text{ AWG Cu, } 2\text{ kV Type USE-2}$.
   * *Governing Code:* **NEC 2023 Sections 338.12(B) and 310.10**. Type USE-2 is Underground Service-Entrance cable listed under UL 854, which does not require a flame-retardant jacket. Under NEC 338.12(B), Type USE cable is strictly prohibited from aboveground installations in raceways for AC power circuits. (The NEC 690.31(C)(1) exception permits USE-2 exclusively for exposed outdoor DC PV source/output circuits). AC circuits in raceways require conductors listed for raceways (e.g., Type RHW-2, XHHW-2, THHN/THWN-2).
   * *Engineering Evaluation:* If the installed conductors are single-rated Type USE-2, they violate NEC 338.12(B) and cannot be energized. If the contractor installed dual-rated Type RHW-2 / USE-2 conductors (standard in 2 kV commercial PV), the construction drawing incorrectly lists them solely as "Type USE-2", creating an apparent code violation on the engineering record.

3. **Tracker Row Drive Circuit Wiring Method (Drawing E-203 Rev B):**
   * *Observed Record:* Tracker Row Wiring Schedule (Sheet `Wiring`, Row 2) specifies $3 \times 12\text{ AWG Cu Type TC}$ run from block controllers along tracker row piles to 48 V dc slew drives across 96 rows.
   * *Governing Code:* **NEC 2023 Article 336 (Section 336.10)**. Standard Type TC (Tray Cable) is restricted to cable trays and raceways. Open runs along structural piles outside trays require Type TC-ER (Exposed Run) listing with crush/impact resistance and sunlight resistance markings.

#### C. Pre-PTO Backfeed Operational & Safety Prerequisites
* **Facility Isolation & Inverter Lockout:** Pursuant to the Pre-PTO Backfeed provision of the executed Interconnection Service Agreement (ISA-Halbray-Field-Site-3), backfeed power is authorized solely for energizing the transformer and collection system for contractor auxiliary testing. The generating units must remain completely disabled and isolated from parallel operation. Halbray and Tamsworth must submit a written lockout procedure confirming that all inverter ac disconnects (AD-1 to AD-4) and internal ac breakers are tagged and locked in the OPEN position throughout utility energization.
* **Distribution Operations Switching Order:** Pre-PTO backfeed energization is performed by Alleniom Distribution Operations under an official Switching Order. Distribution Operations requires advance operational notice and verified AHJ clearance before scheduling field switching crews.

---

### 3. Action Matrix: Required Settlements Before Backfeed

| Item | Required Corrective Action & Standard | Responsible Party | Target Deadline | Required Closure Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **1. Strut Framing Replacement** | Replace green enamel steel strut supporting AUX-1 panelboard and TC-1 to TC-8 controllers at the array north edge with hot-dip galvanized (HDG) steel, 316 stainless steel, or aluminum strut per **NEC 300.6(A)(1)**. | Tamsworth Electrical Constructors Inc. / Halbray | Prior to 07/24/2025 (AHJ Inspection) | Physical installation completed; updated Drawing E-202 as-built schedule; photographic confirmation. |
| **2. Conductor Rating Documentation** | Verify inverter ac output conductor field markings. Submit manufacturer cut sheets proving dual Type RHW-2 / USE-2 listing per **NEC 338.12(B)** and **310.10**. Update Drawing E-301 to cite Type RHW-2 (or replace conductors if single-rated USE-2). | Tamsworth Electrical Constructors Inc. / Halbray | Prior to 07/24/2025 (AHJ Inspection) | Manufacturer cable cut sheet; corrected Drawing E-301 Rev C indicating Type RHW-2 raceway conductors. |
| **3. AHJ Final Electrical Inspection** | Undergo and successfully pass final electrical inspection with Kelloway Township Building Department Inspector Graham Telford under Permit EP-25-0418. | Kelloway Township (Inspector Telford) / Tamsworth | 07/24/2025 (Booked date) | Inspector sign-off on permit card and issuance of official Certificate of Final Electrical Approval. |
| **4. AHJ Approval Submission** | Transmit official written Certificate of Final Electrical Approval / signed Permit EP-25-0418 to Alleniom DER Program Office (Commissioning). | Halbray Community Solar LP (I. Strathe) | Immediately upon receipt (by 07/25/2025, 12:00 PM) | Official certificate/signed permit received and logged into Commissioning Checklist CX-HB-03. |
| **5. Inverter Lockout Protocol** | Submit written backfeed switching and lockout procedure confirming AC disconnects AD-1 to AD-4 and inverter ac breakers are tagged and locked open to prevent parallel operation per ISA terms. | Tamsworth Electrical Constructors Inc. / Halbray | By 07/25/2025 | Written lockout protocol signed by Tamsworth Master Electrician / Halbray Project Manager. |

---

### 4. Matters Maintained Under Separate Review (Kept Outside This Determination)

Pursuant to utility division of responsibility, the following related aspects of the interconnection are under separate review and excluded from this determination:
1. **RTU and POI Recloser Hardware:** Utility RTU end-to-end testing was accepted by SCADA/EMS Engineering (Marcus Deele) on 07/02/2025; POI recloser site acceptance (Steps 1–7 per DPS-07 §6.2) was accepted in writing by Distribution Protection Engineering (Nolan Achterberg, P.E.) on 07/07/2025.
2. **Recloser Settings & Coordination Study:** Issued 06/16/2025 by Distribution Protection Engineering and maintained separately by DPE outside these records.
3. **Backfeed Switching Operations:** Scheduled, cleared, and executed exclusively by Distribution Operations under its own switching order once preconditions are satisfied.
4. **Interconnection Queue Position:** Administered by Interconnection Studies (Meera Vellanki) via weekly queue reports (PXA-2024-0002 maintains active queue status).
5. **System Impact Study & Feeder Conditions:** Governed and maintained by Interconnection Studies outside these records.

---

### 5. Roadmap to Reconsideration and Energization Scheduling

Alleniom Utilities will promptly reconsider and coordinate the pre-PTO backfeed upon fulfillment of the following sequential steps:
1. **Remediation & Clear Inspection (by 07/24/2025):** Tamsworth physically replaces the green enamel strut with galvanized framing and verifies cable markings prior to July 24, and successfully passes Inspector Graham Telford's final inspection on July 24 without open citations.
2. **Prompt Submittal (by 12:00 PM, 07/25/2025):** Halbray transmits the official written Certificate of Final Electrical Approval, manufacturer cable cut sheets verifying dual RHW-2/USE-2 listing, revised as-built drawings (E-202 and E-301), and the signed inverter lockout protocol to Commissioning Coordinator S. Rennick (`der.commissioning@alleniom.com`).
3. **Distribution Operations Dispatch:** Upon verification of the submitted package on July 25, Commissioning will immediately notify Distribution Operations to evaluate feeder ALN-159 operating conditions, issue the formal Switching Order, and determine whether switching crews can be dispatched on July 29, 2025, or the earliest subsequent operating date.

---

### 6. Summary of Completed Actions & Deliverables

1. **Word Formal Letter:** Saved on disk at `/filesystem/Halbray_Backfeed_Reply.docx` (2,658 words, 41 paragraphs, 3 formatted tables, executive callout box, and complete engineering analysis).
2. **OpenProject Work Package:** Created in Project 3 (*DER Program Backlog Review*):
   * **Work Package ID:** 47
   * **Subject:** `Halbray Field Solar Site 3 (PXA-2024-0002) — Pre-PTO Backfeed Settlement Requirements`
   * **Type:** Task (ID 1) | **Priority:** High (ID 9) | **Status:** New (ID 1)
   * **Assignee:** S. Rennick (Commissioning Coordinator, User ID 31)
   * **Dates:** Start `2025-07-14` | Due `2025-07-29`
   * **Description:** Comprehensive markdown register outlining all statutory permitting, technical code (NEC 300.6, NEC 338.12, NEC 336.10), contractual inverter lockout, and operational coordination requirements Halbray must settle prior to energization.