Second recheck complete. The QA/QC review again supplied no specific finding, so I re-tested the memo's assertions line by line against the primary record and tightened three points. The determination is unchanged.

## Determination

**Permission to Operate may issue on 08/04/2025.** All four ISA-Corwyn-Office-Complex Art. 6.2 preconditions are met on the 07/14/2025 record, and nothing on the record bars issuance.

| Art. 6.2 precondition | Record evidence | Status |
|---|---|---|
| Company facilities commissioned/accepted | RM-0629 set/tested 07/08/2025; RTU end-to-end accepted by SCADA/EMS (M. Deele) 07/08/2025; POI recloser site acceptance items 1–7 accepted by DPE (N. Achterberg, P.E.) 07/08/2025 | MET (RTU/recloser elements confirmed in the separate reviews) |
| Telemetry live at SOC | L. Kovalchuk confirmation 07/08/2025; TCS-02 §5 requires it at the moment of issuance | MET; re-confirm on 08/04/2025 |
| Witness test complete | WT-0629-01, 07/08/2025, M. Halbrook P.E., all points passed, SWO DO-2025-0677; waiver unavailable (SWBD-PV breakers not on CEL-2025-Q2), test not deferrable (§4.2) | MET (§4.3 record one document short — item B) |
| AHJ final approval | City of Wrenford WEP-25-0317, Certificate of Final Approval 07/02/2025, no corrections | MET |

## Deliverables (final)

- **`/filesystem/Corwyn_PTO_Memo.docx`** — Rev 1, ~2,670 words, 1 comparison table, 8 sections, signature block for the reviewing engineer P.E., dated 07/14/2025, addressed to Lena Kovalchuk.
- **OpenProject WP 47** (project 3, DER Program Backlog Review, Task, S. Rennick, 07/14→08/04/2025, In progress) — description holds the determination, the CEL/waiver analysis, items A/B/C with owner and date, Corwyn's position, the separate-review carve-outs and directive citations; comments 59 and 60 record both rechecks.

## Changes made on this pass

1. **SOC citations corrected** (Part 5, item A): now cites SOC PTO-Hold Log Notes 3 and 5 (SOC confirms live telemetry at the moment PTO is requested; closure logged against the interconnection file with operator initials and timestamp) and Note 2 (absence of an interim clause is not a stated exception).
2. **Part 6 capacity bullet softened** so it no longer asserts as settled what item C leaves open: TX-1/PP-1 do not alter capacity or POI, but whether they fell within the Company's construction package (and so whether ISA Article 12 is engaged) is dealt with at item C.
3. **New Part 6 verification bullet — station service/UPS:** customer-furnished RTU enclosure, 20 A circuit (PP-1 circuit 1) and 1.5 kVA Corvane OL-1500R online UPS stated at 5.5 h at the RTU load (E-101 Rev C) against TCS-02 §3.4's 4 h minimum. The OL-1500R table gives 5.07 h at 30 W and 4.40 h at 40 W (new battery, 25 °C); the record does not state the Corwyn RTU load, so runtime cannot be independently recomputed — the load is fixed by the SCADA/EMS site-specific RTU installation drawing (separate review). Recorded as unverified, not a bar.

Also re-confirmed against source: ENG-PRC-014 §4.3 bars PTO absent a signed witness-test disposition or signed waiver disposition (WT-0629-01 signed 07/08/2025 satisfies it); Vexlar certificate VX-CC-25-0522 (VX-140C, UL 1741-SB, IEEE 1547-2018 Category III, firmware family 4.2); CEL-2025-Q2 row 18; SOC PTO-Hold Log's seven entries (none Corwyn); active queue shows Corwyn at "commissioning", queue date 07/11/2023.

## Unresolved gaps (closure items, none a bar to 08/04/2025)

- **Item B** — witness-test scheduling correspondence with Corwyn/Brantley Electric not on file; ENG-PRC-014 §4.3; owner S. Rennick, Commissioning, DER Program Office; closable well before 08/04/2025.
- **Item C** — Corwyn construction package (or any change order) for TX-1 and PP-1 not in the record; owner DER Program Office — Contracts; confirmation or, at worst, a §12.1 change order countersigned by Corwyn; closable before 08/04/2025.
- **UPS runtime** — stated 5.5 h cannot be recomputed because the RTU load is not in this record; verification sits with the SCADA/EMS RTU review.
- **Matters expressly not determined here** — RTU/POI recloser installation, configuration and commissioning tests; POI recloser settings and coordination study; queue position; system impact study conditions. An adverse conclusion in any leaves the corresponding Art. 6.2 precondition unmet and PTO must not issue.
- **Same-day act** — TCS-02 §5 confirmation by the on-shift SOC Shift Supervisor at the moment of issuance on 08/04/2025; without it PTO does not issue that day and the site reverts to a telemetry hold.