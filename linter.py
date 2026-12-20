# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Deterministic, read-only container deliverable linter.

Runs inside the task container via `session.exec` using only Python's standard
library (plus optional `openpyxl`/`ifcopenshell`/`ezdxf` when installed) to
catch missing deliverables, nested zip folders, zero-byte files, malformed JSON,
spreadsheet formula errors, and fatal placeholder tokens (`TBD`, `NaN`, `Inf`)
before spending model tokens on the QA/QC Auditor.
"""

from __future__ import annotations

import base64
import json
import posixpath
import re
from typing import Any

import taskbridge

# Matches explicit deliverable-like file paths mentioned in task instructions.
_PATH_RE = re.compile(
    r"(?:`|(?<![A-Za-z0-9_./-]))((?:/filesystem/|/app/|output/|submission/|[A-Za-z0-9_.-]+/)"
    r"[A-Za-z0-9_./-]*\.(?:zip|ifc|dxf|xlsx|docx|pdf|csv|json|py|md|txt|html|xml))"
    r"(?:`|\b)"
)

_CONTAINER_LINT_SCRIPT = r"""
import ast, csv, io, json, math, os, re, sys, xml.etree.ElementTree as ET, zipfile

cfg = json.loads(sys.stdin.read())
workdir = cfg["workdir"]
expected = cfg["expected"]
since_epoch = float(cfg.get("since_epoch") or 0.0)

PLACEHOLDER_RE = re.compile(
    r"^(?:tbd|tba|to be determined|to be advised|nan|-?inf|-?infinity|xxx|<fill in>|#ref!|#div/0!|#value!|#name\?)$",
    re.I,
)
SUPERSEDED_RE = re.compile(r"\b(?:superseded|cancelled|canceled|obsolete)\b", re.I)
FENCED_JSON_RE = re.compile(r"```json\s*(.*?)```", re.S | re.I)

issues = []
checked = []

def resolve(p):
    return p if p.startswith("/") else os.path.normpath(os.path.join(workdir, p))

def reject_nan(val):
    raise ValueError(f"non-standard JSON constant {val}")

def lint_csv_bytes(label, raw):
    text = raw.decode("utf-8-sig", "replace")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        issues.append(f"[FAIL] {label}: CSV is empty (0 rows)")
        return
    header = rows[0]
    checked.append(f"{label}: CSV {len(rows)-1} data row(s), cols={header[:10]}")
    widths = {len(r) for r in rows if any(c.strip() for c in r)}
    if len(widths) > 1:
        issues.append(f"[WARN] {label}: inconsistent column counts across rows: {sorted(widths)}")
    bad_cells = []
    sup_docs = []
    doc_cols = [i for i, h in enumerate(header) if "doc" in h.lower() or "source" in h.lower()]
    for r_idx, row in enumerate(rows[1:], start=2):
        for c_idx, val in enumerate(row):
            s = val.strip()
            if PLACEHOLDER_RE.match(s):
                col = header[c_idx] if c_idx < len(header) else f"col_{c_idx}"
                bad_cells.append(f"row {r_idx} ({col}={s!r})")
        for dc in doc_cols:
            if dc < len(row) and SUPERSEDED_RE.search(row[dc]):
                sup_docs.append(f"row {r_idx} ({row[dc][:60]!r})")
    if bad_cells:
        issues.append(f"[FAIL] {label}: fatal placeholder/NaN/error value in {', '.join(bad_cells[:6])}")
    if sup_docs:
        issues.append(f"[WARN] {label}: document/source column mentions SUPERSEDED/CANCELLED in {', '.join(sup_docs[:4])} (verify not cited as live authority)")

def lint_json_bytes(label, raw):
    try:
        data = json.loads(raw.decode("utf-8-sig"), parse_constant=reject_nan)
        kind = f"dict({len(data)} keys)" if isinstance(data, dict) else f"list({len(data)} items)" if isinstance(data, list) else type(data).__name__
        checked.append(f"{label}: valid JSON ({kind})")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: invalid JSON ({exc})")

def lint_md_bytes(label, raw):
    text = raw.decode("utf-8", "replace")
    words = len(text.split())
    blocks = FENCED_JSON_RE.findall(text)
    checked.append(f"{label}: Markdown ({words} words, {len(blocks)} fenced json block(s))")
    for idx, b in enumerate(blocks, 1):
        try:
            json.loads(b, parse_constant=reject_nan)
        except Exception as exc:
            issues.append(f"[FAIL] {label}: fenced ```json block #{idx} is invalid JSON ({exc})")

def lint_xlsx_bytes(label, raw):
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except Exception as exc:
        issues.append(f"[FAIL] {label}: not a valid .xlsx zip archive ({exc})")
        return
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=False)
        summary = []
        bad = []
        sup_docs = []
        for name in wb.sheetnames:
            ws = wb[name]
            formulas = 0
            headers = [ws.cell(1, c).value for c in range(1, min(ws.max_column + 1, 30))]
            doc_cols = [i + 1 for i, h in enumerate(headers) if isinstance(h, str) and ("doc" in h.lower() or "source" in h.lower())]
            for r in range(1, min(ws.max_row + 1, 2000)):
                for c in range(1, min(ws.max_column + 1, 60)):
                    v = ws.cell(r, c).value
                    if isinstance(v, str):
                        s = v.strip()
                        if s.startswith("="):
                            formulas += 1
                        elif PLACEHOLDER_RE.match(s):
                            bad.append(f"{name}!R{r}C{c}={s!r}")
                        if r > 1 and c in doc_cols and SUPERSEDED_RE.search(s):
                            sup_docs.append(f"{name}!R{r}C{c}={s[:50]!r}")
                    elif isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                        bad.append(f"{name}!R{r}C{c}={v}")
            summary.append(f"{name}({ws.max_row}x{ws.max_column}, formulas={formulas})")
        checked.append(f"{label}: XLSX sheets=[{', '.join(summary)}]")
        if bad:
            issues.append(f"[FAIL] {label}: placeholder/error cell(s): {', '.join(bad[:6])}")
        if sup_docs:
            issues.append(f"[WARN] {label}: document column mentions SUPERSEDED/CANCELLED in {', '.join(sup_docs[:4])}")
    except ImportError:
        names = zf.namelist()
        if "xl/workbook.xml" not in names:
            issues.append(f"[FAIL] {label}: missing xl/workbook.xml")
        else:
            ET.fromstring(zf.read("xl/workbook.xml"))
            checked.append(f"{label}: XLSX archive XML valid ({len(names)} parts)")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: XLSX parse error ({exc})")

def lint_docx_bytes(label, raw):
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
        names = set(zf.namelist())
        for req in ("[Content_Types].xml", "_rels/.rels", "word/document.xml"):
            if req not in names:
                issues.append(f"[FAIL] {label}: invalid DOCX missing {req}")
                return
        root = ET.fromstring(zf.read("word/document.xml"))
        texts = [t.text for t in root.iter() if t.tag.endswith("}t") and t.text]
        full = " ".join(texts)
        words = len(full.split())
        checked.append(f"{label}: valid DOCX (~{words} words)")
        if words < 20:
            issues.append(f"[WARN] {label}: DOCX has very little text ({words} words)")
        if re.search(r"\{\{.+?\}\}|\[INSERT\b|<TODO\b", full, re.I):
            issues.append(f"[WARN] {label}: DOCX appears to contain unresolved template markers")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: DOCX parse error ({exc})")

def lint_ifc_path(label, path, raw):
    head, tail = raw[:512].decode("latin1", "replace"), raw[-512:].decode("latin1", "replace")
    if "ISO-10303-21;" not in head or "END-ISO-10303-21;" not in tail:
        issues.append(f"[FAIL] {label}: missing ISO-10303-21 STEP header or footer")
        return
    try:
        import ifcopenshell
        model = ifcopenshell.open(path)
        checked.append(f"{label}: valid IFC ({model.schema}, {len(list(model))} entities)")
    except ImportError:
        checked.append(f"{label}: STEP IFC framing valid ({len(raw)} bytes)")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: ifcopenshell failed to open IFC ({exc})")

def lint_dxf_path(label, path, raw):
    try:
        import ezdxf
        doc = ezdxf.readfile(path)
        msp = doc.modelspace()
        layers = sorted(l.dxf.name for l in doc.layers)
        checked.append(f"{label}: valid DXF ({len(msp)} modelspace entities, {len(layers)} layers: {layers[:12]})")
    except ImportError:
        text = raw[-256:].decode("latin1", "replace")
        if "EOF" not in text:
            issues.append(f"[FAIL] {label}: DXF missing trailing EOF marker")
        else:
            checked.append(f"{label}: DXF EOF marker present ({len(raw)} bytes)")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: ezdxf failed to parse DXF ({exc})")

def lint_py_bytes(label, raw):
    try:
        ast.parse(raw.decode("utf-8"))
        checked.append(f"{label}: valid Python syntax ({len(raw)} bytes)")
    except SyntaxError as exc:
        issues.append(f"[FAIL] {label}: Python SyntaxError ({exc})")

def lint_item(label, raw, disk_path=None):
    low = label.lower()
    if len(raw) == 0:
        issues.append(f"[FAIL] {label}: file is 0 bytes (empty)")
        return
    if low.endswith(".csv"):
        lint_csv_bytes(label, raw)
    elif low.endswith(".json"):
        lint_json_bytes(label, raw)
    elif low.endswith(".md"):
        lint_md_bytes(label, raw)
    elif low.endswith(".xlsx"):
        lint_xlsx_bytes(label, raw)
    elif low.endswith(".docx"):
        lint_docx_bytes(label, raw)
    elif low.endswith(".py"):
        lint_py_bytes(label, raw)
    elif low.endswith(".ifc") and disk_path:
        lint_ifc_path(label, disk_path, raw)
    elif low.endswith(".dxf") and disk_path:
        lint_dxf_path(label, disk_path, raw)
    else:
        checked.append(f"{label}: {len(raw)} bytes")

def lint_zip_file(path):
    size = os.path.getsize(path)
    if size == 0:
        issues.append(f"[FAIL] {path}: zip file is 0 bytes")
        return
    if size > 25 * 1024 * 1024:
        issues.append(f"[WARN] {path}: zip size {size / 1048576:.1f} MiB exceeds common 25 MB package cap")
    try:
        with zipfile.ZipFile(path, "r") as zf:
            bad_member = zf.testzip()
            if bad_member:
                issues.append(f"[FAIL] {path}: corrupted member {bad_member}")
                return
            infos = [i for i in zf.infolist() if not i.is_dir()]
            names = [i.filename for i in infos]
            checked.append(f"{path}: ZIP ({size} bytes, {len(names)} files): {names[:20]}")
            if not names:
                issues.append(f"[FAIL] {path}: zip archive contains 0 files")
                return
            if all("/" in n for n in names):
                roots = {n.split("/", 1)[0] for n in names}
                if len(roots) == 1:
                    issues.append(
                        f"[WARN] {path}: all zip entries are nested under '{ next(iter(roots)) }/' "
                        "(many graders require files at the zip root unless a subfolder is specified)"
                    )
            for info in infos[:60]:
                if info.file_size == 0 and not info.filename.endswith(".keep"):
                    issues.append(f"[FAIL] {path}::{info.filename}: 0-byte member inside zip")
                elif info.file_size <= 15 * 1024 * 1024:
                    raw = zf.read(info.filename)
                    if info.filename.lower().endswith(".dxf"):
                        tmp_dxf = None
                        try:
                            import tempfile
                            fd, tmp_dxf = tempfile.mkstemp(suffix=".dxf", dir="/tmp")
                            os.write(fd, raw)
                            os.close(fd)
                            lint_dxf_path(f"{path}::{info.filename}", tmp_dxf, raw)
                        finally:
                            if tmp_dxf and os.path.exists(tmp_dxf):
                                os.unlink(tmp_dxf)
                    else:
                        lint_item(f"{path}::{info.filename}", raw)
    except Exception as exc:
        issues.append(f"[FAIL] {path}: invalid zip archive ({exc})")

targets = []
seen = set()
for p in expected:
    rp = resolve(p)
    if rp not in seen:
        seen.add(rp)
        if os.path.isfile(rp):
            targets.append(rp)
        elif not any(seg in p for seg in ("input/", "docs/", "templates/", "library/", "standards/", "specs/")):
            issues.append(f"[WARN] Referenced path not found on disk: {rp} (verify if this is an expected output)")

for sub in ("output", "submission", "/app/output"):
    d = resolve(sub)
    if os.path.isdir(d):
        for root, _, files in os.walk(d):
            if "/." in root:
                continue
            for fn in sorted(files):
                if fn.startswith("."):
                    continue
                fp = os.path.join(root, fn)
                if fp not in seen and os.path.isfile(fp):
                    seen.add(fp)
                    targets.append(fp)

for root_entry in sorted(os.listdir(workdir)) if os.path.isdir(workdir) else []:
    fp = os.path.join(workdir, root_entry)
    if fp not in seen and os.path.isfile(fp) and root_entry.lower().endswith((".docx", ".xlsx", ".pdf", ".ifc", ".dxf", ".zip")):
        seen.add(fp)
        targets.append(fp)

if since_epoch > 0 and os.path.isdir(workdir):
    base_depth = workdir.rstrip("/").count("/")
    for root, dirs, files in os.walk(workdir):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", "node_modules", ".venv")]
        if root.count("/") - base_depth > 4:
            dirs[:] = []
            continue
        for fn in sorted(files):
            if fn.startswith(".") or fn.endswith((".pyc", ".log")):
                continue
            fp = os.path.join(root, fn)
            try:
                if fp not in seen and os.path.isfile(fp) and os.path.getmtime(fp) >= since_epoch - 1.0:
                    seen.add(fp)
                    targets.append(fp)
            except OSError:
                pass

for fp in targets[:40]:
    try:
        if fp.lower().endswith(".zip"):
            lint_zip_file(fp)
        elif os.path.getsize(fp) <= 25 * 1024 * 1024:
            with open(fp, "rb") as fh:
                lint_item(fp, fh.read(), disk_path=fp)
        else:
            checked.append(f"{fp}: {os.path.getsize(fp)} bytes (large file)")
    except Exception as exc:
        issues.append(f"[WARN] Could not inspect {fp}: {exc}")

out = []
if issues:
    out.append("ISSUES DETECTED:")
    out.extend(f"  - {i}" for i in issues)
else:
    out.append("STATUS: No structural, parse, or placeholder issues detected in scanned deliverables.")
if checked:
    out.append("SCANNED DELIVERABLES:")
    out.extend(f"  - {c}" for c in checked[:40])
else:
    out.append("NOTE: No deliverable files matched standard output paths; verify exact paths from task prompt.")
print("\n".join(out))
"""


def extract_referenced_paths(instruction: str, workdir: str) -> list[str]:
  """Extracts candidate output paths without stripping container-root prefixes."""
  found: list[str] = []
  for match in _PATH_RE.finditer(instruction or ""):
    raw = match.group(1).rstrip(".,;:)")
    resolved = (
        raw if raw.startswith("/") else posixpath.normpath(posixpath.join(workdir, raw))
    )
    if resolved not in found:
      found.append(resolved)
  return found


async def run_deliverable_lint(
    session: taskbridge.Session,
    since_epoch: float = 0.0,
    timeout_sec: int = 45,
) -> tuple[str, bool]:
  """Runs the read-only deliverable linter inside the task container.

  Args:
    session: Active `taskbridge.Session`.
    since_epoch: Unix timestamp recorded at session start to find modified files.
    timeout_sec: Max execution time for the lint check.

  Returns:
    Tuple `(report_text, has_hard_failures)`.
  """
  payload = json.dumps({
      "workdir": session.workdir,
      "expected": extract_referenced_paths(session.instruction, session.workdir),
      "since_epoch": since_epoch,
  })
  script_b64 = base64.b64encode(_CONTAINER_LINT_SCRIPT.encode("utf-8")).decode("ascii")
  payload_b64 = base64.b64encode(payload.encode("utf-8")).decode("ascii")
  cmd = (
      "python3 -c 'import base64, subprocess, sys; "
      f'p = subprocess.run([sys.executable, "-c", base64.b64decode("{script_b64}").decode()], '
      f'input=base64.b64decode("{payload_b64}"), capture_output=True); '
      "sys.stdout.buffer.write(p.stdout + p.stderr); sys.exit(p.returncode)'"
  )
  left = session.time_left()
  limit = timeout_sec if left is None else max(5, min(timeout_sec, int(left - 15)))
  try:
    res = await session.exec(cmd, timeout_sec=limit)
  except taskbridge.TaskError as exc:
    return f"[FAIL] Linter could not run: {exc}", True
  report = (res.get("output") or "").strip()
  if not report:
    report = "[FAIL] Linter returned no output."
  if res.get("exit_code") != 0:
    report = f"[FAIL] Linter exited with code {res.get('exit_code')}.\n{report}"
  has_fail = "[FAIL]" in report
  return report, has_fail
