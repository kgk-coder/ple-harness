#!/usr/bin/env python3
"""Independent numeric reconciliation of the exported Item 051 memo against primary records.

Reopens /filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx, extracts the headline
figures actually printed in the memo, and compares each with a value recomputed here directly
from the primary workbooks (no import of the builder script, its JSON, or verify_item051.py).
Writes /tmp/.ple_scratchpad/numcheck.json (list of numeric_equality checks).
"""
import json
import math
import re

import openpyxl
from docx import Document

ROOT = '/filesystem/Birchwood/PackageA'
MEMO = '/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx'

# ---- 1. Reopen the exported memo -------------------------------------------------------
doc = Document(MEMO)
parts = [p.text for p in doc.paragraphs]
for t in doc.tables:
    for r in t.rows:
        parts.extend(c.text for c in r.cells)
TEXT = '\n'.join(parts)

# ---- 2. Recompute from the primary records --------------------------------------------
# Design parameters: Vantree consolidation summary sheet (values stored as text)
wb = openpyxl.load_workbook(ROOT + '/01_Geotech/Consolidation_Test_Data_D2435.xlsx', data_only=True)
ws = wb['Summary — Design Params']
par = {}
for row in ws.iter_rows(values_only=True):
    if row[0] is not None and row[1] is not None:
        try:
            par[str(row[0]).strip()] = float(str(row[1]).replace(',', ''))
        except ValueError:
            pass


def pick(*fragments):
    for k, v in par.items():
        if any(f.lower() in k.lower() for f in fragments):
            return v
    raise SystemExit('parameter not found: %s' % (fragments,))


Cc = pick('Compression index Cc')
e0 = pick('void ratio e0')
sig0 = pick("effective stress σ'0")
H = pick('Layer thickness H')
print('Vantree: Cc=%.2f e0=%.2f sig0=%.0f H=%.0f' % (Cc, e0, sig0, H))

# Stress increase carried by the design record: CB-GEO-007 Sheet 2, F12
wb2 = openpyxl.load_workbook(ROOT + '/02_Structural/Calcs/CB-GEO-007_Settlement_BlockC.xlsx', data_only=True)
s2 = wb2['Sheet 2 INPUT']
_v = s2['F12'].value
dsig = float(_v) if isinstance(_v, (int, float)) else float(re.search(r'([0-9.]+)', str(_v)).group(1))
# Immediate settlement: maximum Schmertmann Si on Sheet 3 (G50)
s3 = wb2['Sheet 3 Schmertmann']
si_max = float(s3['G50'].value)
print('CB-GEO-007: delta sigma F12=%.0f psf, max Si G50=%.2f in' % (dsig, si_max))

Sc_expected = Cc * H / (1 + e0) * math.log10((sig0 + dsig) / sig0) * 12.0
tot_expected = Sc_expected + si_max
print('recomputed Sc = %.4f in, total = %.4f in' % (Sc_expected, tot_expected))

# Monitored record: Settlement_Monitoring_BlockC.xlsx, Readings sheet (rows 5-19 = rounds 1-15)
wb3 = openpyxl.load_workbook(ROOT + '/05_Field/Settlement_Monitoring_BlockC.xlsx', data_only=True)
rd = wb3['Readings']
last = {}
rounds = 0
for row in rd.iter_rows(min_row=5, max_row=19, values_only=True):
    if isinstance(row[0], (int, float)) and isinstance(row[1], str):
        rounds += 1
        for j in range(3, 15):
            if row[j] is not None:
                last['MP-%d' % (j - 2)] = abs(float(row[j]))
mp_max = max(last.values())
mp_max_id = max(last, key=last.get)
spread = max(abs(last[a] - last[b]) for a in last for b in last)
print('rounds=%d max=%.3f (%s) widest spread=%.3f' % (rounds, mp_max, mp_max_id, spread))

# ---- 3. Compare with the numbers printed in the memo ----------------------------------
checks = []


def add(cid, what, pattern, expected, tol, unit, location):
    m = re.search(pattern, TEXT)
    if not m:
        print('FAIL', cid, what, '- pattern not printed in memo:', pattern)
        checks.append({'id': cid, 'status': 'failed', 'actual': None, 'expected': expected,
                       'tolerance': tol, 'unit': unit, 'source': src(location),
                       'ple_check': 'numeric_equality'})
        return
    actual = float(m.group(1).replace(',', ''))
    ok = abs(actual - expected) <= tol
    checks.append({
        'id': cid, 'status': 'verified' if ok else 'failed',
        'actual': actual, 'expected': expected, 'tolerance': tol, 'unit': unit,
        'source': src(location), 'ple_check': 'numeric_equality',
    })
    print(('PASS' if ok else 'FAIL'), cid, what, '->', actual, 'vs', expected)


def src(location):
    return {'path': MEMO, 'location': location,
            'scope': 'Value printed in the exported Item 051 verification memorandum; expected value recomputed independently from the primary records named in verification.json sources S-03, S-04, S-06, S-07',
            'applies_to': ['Item 051 verification memorandum (verification.json SC-1, SC-6)'],
            'applicability': 'verified'}


add('NC-1', 'Consolidation settlement Sc of the clay (delta sigma %d psf, sigma0 %d psf, Cc %.2f, e0 %.2f, H %d ft)'
    % (dsig, sig0, Cc, e0, H), r'clay consolidates ([0-9.]+) in', round(Sc_expected, 2), 0.005, 'in',
    'Section 4, F-2 heading (also Section 3 basis paragraph)')
add('NC-2', 'Predicted total settlement Sc + max Si',
    r'the total is ([0-9.]+) in', round(tot_expected, 2), 0.005, 'in',
    'Section 4, F-2 heading; Table 4-1 row 1')
add('NC-3', 'Maximum monitored cumulative settlement at %s, Round %d, 06/26/2026' % (mp_max_id, rounds),
    r'([0-9.]+) in at MP-7', round(mp_max, 2), 0.005, 'in',
    'Section 4, F-6; Table 4-5; Table 4-6 final row')
add('NC-4', 'Widest point-to-point monitored spread across the 12 points',
    r'spread of ([0-9.]+) in', round(spread, 2), 0.005, 'in',
    'Section 4, F-7; Table 4-7 final row')
add('NC-5', 'Number of monitoring rounds on the record to 06/26/2026',
    r'rounds 1[–-]([0-9]+)', float(rounds), 0.0, 'rounds',
    'Section 2, D-06 row; Section 4, F-6')

ok_all = all(c['status'] == 'verified' for c in checks)
json.dump({'checks': checks, 'all_verified': ok_all, 'recomputed': {
    'Sc': Sc_expected, 'total': tot_expected, 'mp_max': mp_max, 'mp_max_id': mp_max_id,
    'spread': spread, 'rounds': rounds, 'dsig': dsig, 'si_max': si_max}},
    open('/tmp/.ple_scratchpad/numcheck.json', 'w'), indent=1)
print('ALL VERIFIED' if ok_all else 'SOME FAILED')
raise SystemExit(0 if ok_all else 1)
