# Copyright 2026 Google LLC
# Copyright 2026-2027 Koushik Ganesh K (github.com/kgk-coder)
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

"""Deterministic container deliverable linter.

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

import ifc_geometry
import taskbridge

# Matches explicit deliverable-like file paths mentioned in task instructions.
_PATH_RE = re.compile(
    r"(?:`|(?<![A-Za-z0-9_./-]))((?:/filesystem/|/app/|output/|submission/|[A-Za-z0-9_.-]+/)"
    r"[A-Za-z0-9_./-]*\.(?:zip|ifc|dxf|xlsx|docx|pdf|csv|json|py|md|txt|html|xml))"
    r"(?:`|\b)"
)

_IFC_CLUSTER_PROBE = ifc_geometry.PROBE_SCRIPT + r"""
import json, sys
import ifcopenshell

request = json.load(sys.stdin)
model = ifcopenshell.open(request["path"])
errors = []
for pair in request["pairs"]:
    try:
        measured = ifc_world_pair([model.by_id(step_id) for step_id in pair])
    except (RuntimeError, ValueError) as exc:
        errors.append(str(exc))
        continue
    if (
        min(measured["signed_box_overlap_xyz"]) > 1e-6
        and max(map(abs, measured["box_center_delta_xyz"])) < 0.5
        and all(max(element["size_xyz"]) >= 0.5 for element in measured["elements"])
    ):
        print(json.dumps({"measurement": measured}))
        break
else:
    print(json.dumps({"errors": errors}))
"""

_IFC_OVERLAP_PROBE = r"""
import json, sys
import numpy as np
import ifcopenshell, ifcopenshell.geom

request = json.load(sys.stdin)
model = ifcopenshell.open(request["path"])
skip = ("IfcOpeningElement", "IfcVirtualElement", "IfcFeatureElement")
elements = [e for e in model.by_type("IfcElement")
            if e.Representation and not any(e.is_a(t) for t in skip)]
truncated = len(elements) > request["limit"]
elements = elements[:request["limit"]]
excused = set()
def excuse(a, b):
    excused.add(frozenset((a.id(), b.id())))
for rel in model.by_type("IfcRelAggregates") + model.by_type("IfcRelNests"):
    parts = rel.RelatedObjects or ()
    for part in parts:
        excuse(rel.RelatingObject, part)
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            excuse(a, b)
for rel in model.by_type("IfcRelFillsElement"):
    for voids in rel.RelatingOpeningElement.VoidsElements or ():
        excuse(voids.RelatingBuildingElement, rel.RelatedBuildingElement)
settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
settings.set("convert-back-units", False)
ids, lows, highs, is_box, classes, distribution = [], [], [], [], [], []
if elements:
    iterator = ifcopenshell.geom.iterator(settings, model, 1, include=elements)
    if iterator.initialize():
        while True:
            shape = iterator.get()
            v = np.asarray(shape.geometry.verts, dtype=float).reshape(-1, 3)
            if v.size and np.isfinite(v).all():
                lo, hi = v.min(axis=0), v.max(axis=0)
                ids.append(shape.id)
                entity = model.by_id(shape.id)
                classes.append(entity.is_a())
                distribution.append(entity.is_a("IfcDistributionElement"))
                lows.append(lo)
                highs.append(hi)
                is_box.append(bool(np.all((np.abs(v - lo) <= 1e-6) | (np.abs(v - hi) <= 1e-6))))
            if not iterator.next():
                break
lows, highs = np.array(lows).reshape(-1, 3), np.array(highs).reshape(-1, 3)
found = []
for i in range(len(ids) - 1):
    overlap = np.minimum(highs[i], highs[i + 1:]) - np.maximum(lows[i], lows[i + 1:])
    depth = overlap.min(axis=1)
    for k in np.nonzero(depth > request["tolerance_m"])[0]:
        j = i + 1 + int(k)
        if frozenset((ids[i], ids[j])) in excused:
            continue
        a, b = model.by_id(ids[i]), model.by_id(ids[j])
        found.append({
            "a": a.Name or a.is_a(), "b": b.Name or b.is_a(),
            "overlap_mm": [round(float(x) * 1000, 1) for x in overlap[k]],
            "solid": "box-box penetration" if is_box[i] and is_box[j] else "bounds overlap",
        })
found.sort(key=lambda item: min(item["overlap_mm"]))
# Side-by-side face contact (zero gap on a horizontal axis, real overlap on the other two) between
# elements of different classes that are not both distribution elements, e.g. equipment flush on a wall.
contact_m = request.get("contact_m", 0.0005)
contacts = []
classes_arr, distribution_arr = np.array(classes, dtype=object), np.array(distribution, dtype=bool)
for i in range(len(ids) - 1):
    overlap = np.minimum(highs[i], highs[i + 1:]) - np.maximum(lows[i], lows[i + 1:])
    eligible = (classes_arr[i + 1:] != classes[i]) & ~(distribution_arr[i + 1:] & distribution[i])
    flush = np.abs(overlap) <= contact_m
    spread = overlap > contact_m
    on_x = flush[:, 0] & spread[:, 1] & spread[:, 2]
    on_y = flush[:, 1] & spread[:, 0] & spread[:, 2]
    for k in np.nonzero(eligible & (on_x | on_y))[0]:
        j = i + 1 + int(k)
        if frozenset((ids[i], ids[j])) in excused:
            continue
        axis = 0 if on_x[k] else 1
        a, b = model.by_id(ids[i]), model.by_id(ids[j])
        contacts.append({"a": a.Name or a.is_a(), "b": b.Name or b.is_a(), "axis": "XY"[axis],
                         "gap_mm": round(float(-overlap[k][axis]) * 1000, 2)})
print(json.dumps({"measured": len(ids), "of": len(elements), "truncated": truncated,
                  "count": len(found), "boxes": sum(f["solid"] == "box-box penetration" for f in found),
                  "smallest": found[:8], "contacts": len(contacts), "contact_pairs": contacts[:8]}))
"""

_CONTAINER_LINT_SCRIPT = (
    f"IFC_CLUSTER_PROBE = {_IFC_CLUSTER_PROBE!r}\n"
    f"IFC_OVERLAP_PROBE = {_IFC_OVERLAP_PROBE!r}\n"
) + r"""
import ast, csv, io, json, math, os, re, subprocess, sys, tempfile, xml.etree.ElementTree as ET, zipfile
from decimal import Decimal, DecimalException, Inexact, InvalidOperation, Rounded, localcontext

cfg = json.loads(sys.stdin.read())
workdir = cfg["workdir"]
expected = cfg["expected"]
required = set(cfg.get("required", []))
ifc_generator = cfg.get("ifc_generator")
ifc_preview = cfg.get("ifc_preview")
ifc_schema = cfg.get("ifc_schema")
ifc_clash_checked = bool(cfg.get("ifc_clash_checked"))
since_epoch = float(cfg.get("since_epoch") or 0.0)

PLACEHOLDER_RE = re.compile(
    r"^(?:tbd|tba|to be determined|to be advised|nan|-?inf|-?infinity|xxx|<fill in>|#ref!|#div/0!|#value!|#name\?)$",
    re.I,
)
SUPERSEDED_RE = re.compile(r"\b(?:superseded|cancelled|canceled|obsolete)\b", re.I)
FENCED_JSON_RE = re.compile(r"```json\s*(.*?)```", re.S | re.I)

issues = []
checked = []

RATIO_HEADER_RE = re.compile(
    r"^(?:(?:utili[sz]ation|unity|d\s*/\s*c|dcr|demand[\s_/-]*(?:to[\s_-]*)?capacity)"
    r"(?:[ _-]+(?:ratio|factor|check))?|interaction[ _-]+(?:ratio|factor))"
    r"\s*(?:\(\s*(?:%|ratio|-)\s*\)|\[\s*%\s*\]|%)?$",
    re.I,
)
STATUS_HEADER_RE = re.compile(
    r"^(?:(?:capacity|compliance|utili[sz]ation)\s+)?"
    r"(?:status|result|check|pass(?:\s*/\s*fail)?|ok|compliance|verdict|disposition|acceptable)$",
    re.I,
)
PASS_VALUE_RE = re.compile(r"^(?:pass(?:ed|es)?|ok|yes|true|compliant|complies|acceptable|adequate|satisfied|meets)$", re.I)

def ratio_value(value, percent):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        num = float(value)
    else:
        s = str(value).strip().replace(",", "")
        if s.endswith("%"):
            percent, s = True, s[:-1].strip()
        try:
            num = float(s)
        except ValueError:
            return None
    if math.isnan(num) or math.isinf(num):
        return None
    return num / 100.0 if percent else num

def ratio_status_violations(header, rows, first_row=2):
    # Rows whose own demand/capacity ratio exceeds 1.0 while the row reports a pass.
    names = ["" if h is None else str(h).strip() for h in header]
    ratio_cols = [i for i, h in enumerate(names) if RATIO_HEADER_RE.search(h)]
    status_cols = [i for i, h in enumerate(names) if i not in ratio_cols and STATUS_HEADER_RE.search(h)]
    bad = []
    if not ratio_cols or not status_cols:
        return bad
    for r_idx, row in enumerate(rows, start=first_row):
        passed = any(
            i < len(row) and row[i] is not None and PASS_VALUE_RE.match(str(row[i]).strip())
            for i in status_cols
        )
        if not passed:
            continue
        for i in ratio_cols:
            if i < len(row):
                num = ratio_value(row[i], "%" in names[i])
                if num is not None and num > 1.0 + 1e-9:
                    bad.append(f"row {r_idx} ({names[i]}={row[i]!r})")
                    break
    return bad

def report_ratio_status(label, bad, kind="row(s)"):
    if bad:
        issues.append(
            f"[WARN] {label}: HARD-GATE CONSISTENCY - {kind} marked as passing with a demand/capacity ratio above 1.0: "
            + ", ".join(bad[:6])
            + " (revise the design or correct the status)"
        )

def json_ratio_status_violations(data, path="$", depth=0):
    bad = []
    if depth > 8:
        return bad
    if isinstance(data, list):
        for i, item in enumerate(data[:500]):
            bad.extend(json_ratio_status_violations(item, f"{path}[{i}]", depth + 1))
    elif isinstance(data, dict):
        keys = [k for k, v in data.items() if not isinstance(v, (dict, list))]
        if ratio_status_violations(keys, [[data[k] for k in keys]]):
            bad.append(path)
        for k, v in list(data.items())[:500]:
            if isinstance(v, (dict, list)):
                bad.extend(json_ratio_status_violations(v, f"{path}.{k}", depth + 1))
    return bad

def numeric_limit_findings(record, location):
    # Only explicit, same-unit records; do not infer engineering semantics from prose.
    if not isinstance(record, dict):
        return []
    unit = record.get("unit")
    if not isinstance(unit, str) or not unit.strip():
        if record.get("ple_check") == "numeric_equality":
            return [f"[UNVERIFIED] {location}: equality comparison needs a unit"]
        return []
    pairs = [("demand", "capacity", "maximum"), ("actual", "minimum", "minimum"),
             ("actual", "maximum", "maximum")]
    findings = []
    if record.get("ple_check") == "numeric_equality":
        def decimal_value(value):
            if isinstance(value, bool) or value is None:
                return None
            try:
                number = Decimal(str(value).strip().replace(",", ""))
            except InvalidOperation:
                return None
            return number if number.is_finite() else None
        actual = decimal_value(record.get("actual"))
        expected = decimal_value(record.get("expected"))
        tolerance = decimal_value(record.get("tolerance"))
        if actual is None or expected is None or tolerance is None or tolerance < 0:
            findings.append(f"[UNVERIFIED] {location}: equality comparison needs finite actual, expected and nonnegative tolerance")
        else:
            try:
                with localcontext() as context:
                    context.traps[Inexact] = True
                    context.traps[Rounded] = True
                    mismatch = abs(actual - expected) > tolerance
            except DecimalException:
                findings.append(f"[UNVERIFIED] {location}: equality comparison exceeded numeric precision")
            else:
                if mismatch:
                    findings.append(
                        f"[REVIEW] {location}: NUMERIC EQUALITY - actual={actual:g} {unit}"
                        f" differs from expected={expected:g} {unit} by more than"
                        f" tolerance={tolerance:g} {unit}; verify both values against their sources"
                    )
    for actual_key, limit_key, direction in pairs:
        if actual_key not in record or limit_key not in record:
            continue
        actual = ratio_value(record[actual_key], False)
        limit = ratio_value(record[limit_key], False)
        if actual is None or limit is None:
            findings.append(f"[UNVERIFIED] {location}: {actual_key}/{limit_key} must be finite numbers")
            continue
        tolerance = 1e-9 * max(1.0, abs(actual), abs(limit))
        failed = actual < limit - tolerance if direction == "minimum" else actual > limit + tolerance
        if failed:
            findings.append(
                f"[REVIEW] {location}: NUMERIC LIMIT - {actual_key}={actual:g} {unit}"
                f" violates {limit_key}={limit:g} {unit}; verify the source-backed limit"
                " and correct the design or report the failure"
            )
    return findings

def lint_numeric_limits(label, data, path="$", depth=0):
    if depth > 8:
        issues.append(f"[UNVERIFIED] {label}:{path}: numeric limit inspection exceeded nesting limit")
        return
    if isinstance(data, dict):
        issues.extend(numeric_limit_findings(data, f"{label}:{path}"))
        children = list(data.items())
    elif isinstance(data, list):
        children = list(enumerate(data))
    else:
        return
    if len(children) > 500:
        issues.append(f"[UNVERIFIED] {label}:{path}: numeric limit inspection capped at 500 entries")
    for key, value in children[:500]:
        if isinstance(value, (dict, list)):
            lint_numeric_limits(label, value, f"{path}[{key!r}]", depth + 1)

def resolve(p):
    return p if p.startswith("/") else os.path.normpath(os.path.join(workdir, p))

def reject_nan(val):
    raise ValueError(f"non-standard JSON constant {val}")

def lint_contract_sources(label, refs, known_refs):
    if not isinstance(refs, list) or not refs:
        issues.append(f"[UNVERIFIED] {label}: at least one source reference is required")
        return
    for ref in refs:
        if isinstance(ref, str):
            if ref not in known_refs:
                issues.append(f"[UNVERIFIED] {label}: unknown source reference ID {ref!r}")
            continue
        if not isinstance(ref, dict):
            issues.append(f"[UNVERIFIED] {label}: source reference must be an ID or object")
            continue
        ref_id = ref.get("id")
        fields = ("path", "location", "revision", "scope")
        if not isinstance(ref_id, str) or not ref_id.strip():
            issues.append(f"[UNVERIFIED] {label}: source reference IDs must be nonempty strings")
            continue
        if ref_id in known_refs:
            if known_refs[ref_id] != ref:
                issues.append(f"[UNVERIFIED] {label}:{ref_id}: conflicting definitions for source reference")
            continue
        missing = [key for key in fields if not isinstance(ref.get(key), str) or not ref[key].strip()]
        applies_to = ref.get("applies_to")
        if not (isinstance(applies_to, str) and applies_to.strip()) and not (
            isinstance(applies_to, list) and applies_to
            and all(isinstance(item, str) and item.strip() for item in applies_to)
        ):
            missing.append("applies_to (nonempty string or list of nonempty strings)")
        if missing:
            issues.append(f"[UNVERIFIED] {label}:{ref_id}: missing or invalid source fields: {', '.join(missing)}")
        if "path" not in missing and not os.path.isfile(resolve(ref["path"])):
            issues.append(f"[UNVERIFIED] {label}:{ref_id}: source file does not exist: {ref['path']}")
        if ref.get("applicability") not in ("verified", "unverified"):
            issues.append(f"[UNVERIFIED] {label}:{ref_id}: applicability must be verified or unverified")
        elif ref["applicability"] != "verified":
            issues.append(f"[UNVERIFIED] {label}:{ref_id}: source applicability is unverified")
        known_refs[ref_id] = ref

def lint_contract_calculation(label, calc, known_refs, require_stage=False, input_source_key="source_ref"):
    if not isinstance(calc, dict):
        issues.append(f"[UNVERIFIED] {label}: calculation must be an object")
        return
    op, inputs, unit = calc.get("operation"), calc.get("inputs"), calc.get("unit")
    if require_stage and not all(isinstance(calc.get(k), str) and calc[k].strip()
                                 for k in ("stage", "scenario", "configuration")):
        issues.append(f"[UNVERIFIED] {label}: stage, scenario and configuration are required")
    if op not in ("sum", "difference", "minimum", "maximum") or not isinstance(inputs, list) or not 1 <= len(inputs) <= 500:
        issues.append(f"[UNVERIFIED] {label}: supported operations are sum, difference, minimum and maximum with 1..500 inputs")
        return
    if op == "difference" and len(inputs) != 2:
        issues.append(f"[UNVERIFIED] {label}: difference needs exactly two inputs")
        return
    if not isinstance(unit, str) or not unit.strip() or not all(
        isinstance(x, dict) and x.get("unit") == unit and ratio_value(x.get("value"), False) is not None
        and isinstance(x.get(input_source_key), str) and x[input_source_key] in known_refs
        for x in inputs
    ):
        issues.append(f"[UNVERIFIED] {label}: inputs need finite values, matching units and existing source_ref IDs")
        return
    values = [ratio_value(x["value"], False) for x in inputs]
    try:
        actual = (math.fsum(values) if op == "sum" else values[0] - values[1] if op == "difference"
                  else min(values) if op == "minimum" else max(values))
    except OverflowError:
        issues.append(f"[UNVERIFIED] {label}: calculation overflow")
        return
    reported = ratio_value(calc.get("reported"), False)
    if not math.isfinite(actual) or reported is None:
        issues.append(f"[UNVERIFIED] {label}: calculation result and reported value must be finite")
    elif not math.isclose(actual, reported, rel_tol=1e-9, abs_tol=1e-9):
        issues.append(f"[REVIEW] {label}: recalculated {actual:g} {unit}, reported {reported:g} {unit}")

def lint_verification_contract():
    path = cfg.get("verification_contract_path", "/tmp/.ple_scratchpad/verification.json")
    if not os.path.exists(path):
        return
    label = "verification contract"
    try:
        if os.path.getsize(path) > 256 * 1024:
            raise ValueError("exceeds 256 KiB")
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream, parse_constant=reject_nan)
        if not isinstance(data, dict) or data.get("version") not in (1, 2):
            raise ValueError("requires version 1 or 2 object")
        records = data.get("checks")
        if not isinstance(records, list) or len(records) > 500:
            raise ValueError("checks must be a list of at most 500 records")
        nodes = {}
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("each check must be an object")
            key = record.get("id")
            if not isinstance(key, str) or not key.strip() or key in nodes:
                raise ValueError("check IDs must be nonempty unique strings")
            deps = record.get("depends_on", [])
            if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
                raise ValueError(f"{key}: depends_on must be a list of IDs")
            nodes[key] = record
    except (OSError, ValueError, TypeError) as exc:
        issues.append(f"[UNVERIFIED] {label}: invalid contract ({exc})")
        return
    known_source_refs = set()
    all_ids = set(nodes)
    if data["version"] == 2:
        sources = data.get("sources")
        if not isinstance(sources, list) or len(sources) > 500:
            issues.append(f"[UNVERIFIED] {label}: version 2 requires sources list (max 500)")
            sources = []
        known_source_refs = {}
        for source in sources:
            lint_contract_sources(f"{label}:sources", [source], known_source_refs)
        for section in ("requirements", "prerequisites", "findings", "scenarios"):
            records_v2 = data.get(section)
            if not isinstance(records_v2, list) or len(records_v2) > 500:
                issues.append(f"[UNVERIFIED] {label}: version 2 requires {section} list (max 500)")
                continue
            section_ids = set()
            for record in records_v2:
                if not isinstance(record, dict):
                    issues.append(f"[UNVERIFIED] {label}: {section} entries must be objects")
                    continue
                key = record.get("id")
                if not isinstance(key, str) or not key.strip() or key in all_ids:
                    issues.append(f"[UNVERIFIED] {label}: IDs must be unique nonempty strings across sections")
                    continue
                all_ids.add(key)
                section_ids.add(key)
                if section == "requirements":
                    if not isinstance(record.get("statement"), str) or not record["statement"].strip():
                        issues.append(f"[UNVERIFIED] {label}:{key}: requirement statement is missing")
                    if record.get("status") not in ("supported", "contradicted", "unverified"):
                        issues.append(f"[UNVERIFIED] {label}:{key}: requirement status must distinguish supported, contradicted or unverified")
                    elif record["status"] != "supported":
                        severity = "REVIEW" if record["status"] == "contradicted" else "UNVERIFIED"
                        issues.append(f"[{severity}] {label}:{key}: requirement status is {record['status']}")
                    outputs = record.get("affected_outputs")
                    if not isinstance(outputs, list) or not outputs or not all(isinstance(x, str) and x.strip() for x in outputs):
                        issues.append(f"[UNVERIFIED] {label}:{key}: affected_outputs must name at least one deliverable or record")
                    lint_contract_sources(f"{label}:{key}", record.get("source_refs"), known_source_refs)
                elif section == "prerequisites":
                    if record.get("status") not in ("open", "closed", "unverified"):
                        issues.append(f"[UNVERIFIED] {label}:{key}: prerequisite status must be open, closed or unverified")
                    elif record["status"] != "closed":
                        severity = "REVIEW" if record["status"] == "open" else "UNVERIFIED"
                        issues.append(f"[{severity}] {label}:{key}: prerequisite status is {record['status']}")
                    req = record.get("requirement_id")
                    if not isinstance(req, str) or req not in nodes and req not in all_ids:
                        issues.append(f"[UNVERIFIED] {label}:{key}: requirement_id must reference a requirement/check ID")
                    deps = record.get("depends_on", [])
                    if not isinstance(deps, list) or not all(isinstance(x, str) for x in deps):
                        issues.append(f"[UNVERIFIED] {label}:{key}: depends_on must be a list of IDs")
                    for field in ("decision_point", "owner", "action"):
                        if not isinstance(record.get(field), str) or not record[field].strip():
                            issues.append(f"[UNVERIFIED] {label}:{key}: {field} is required")
                    if record.get("status") == "closed" and not (
                        isinstance(record.get("closure_evidence"), str) and record["closure_evidence"].strip()
                    ):
                        issues.append(f"[REVIEW] {label}:{key}: marked closed without closure evidence")
                    lint_contract_sources(f"{label}:{key}", record.get("source_refs"), known_source_refs)
                elif section == "findings":
                    if record.get("state") not in ("supported", "contradicted", "missing", "conflicting"):
                        issues.append(f"[UNVERIFIED] {label}:{key}: finding state must distinguish evidence condition")
                    if record.get("status") not in ("open", "closed", "unverified"):
                        issues.append(f"[UNVERIFIED] {label}:{key}: finding status must be open, closed or unverified")
                    elif record["status"] != "closed":
                        severity = "REVIEW" if record["status"] == "open" else "UNVERIFIED"
                        issues.append(f"[{severity}] {label}:{key}: finding remains {record['state']} / {record['status']}")
                    req = record.get("requirement_id")
                    if not isinstance(req, str) or req not in nodes and req not in all_ids:
                        issues.append(f"[UNVERIFIED] {label}:{key}: requirement_id must reference a requirement/check ID")
                    outputs = record.get("affected_outputs")
                    if not isinstance(outputs, list) or not outputs:
                        issues.append(f"[UNVERIFIED] {label}:{key}: affected_outputs must not be empty")
                    if record.get("status") != "closed":
                        for field in ("owner", "action"):
                            if not isinstance(record.get(field), str) or not record[field].strip():
                                issues.append(f"[UNVERIFIED] {label}:{key}: open finding needs {field}")
                    lint_contract_sources(f"{label}:{key}", record.get("evidence_refs"), known_source_refs)
                    if record.get("status") == "closed":
                        if not isinstance(record.get("closure_evidence"), str) or not record["closure_evidence"].strip():
                            issues.append(f"[REVIEW] {label}:{key}: closed finding lacks closure evidence")
                        lint_contract_sources(f"{label}:{key} closure", record.get("closure_refs"), known_source_refs)
                else:
                    lint_contract_sources(f"{label}:{key}", record.get("source_refs"), known_source_refs)
                    calc = record.get("calculation")
                    if isinstance(calc, dict):
                        calc = {**calc, **{k: record.get(k) for k in ("stage", "scenario", "configuration")}}
                    lint_contract_calculation(f"{label}:{key}", calc, known_source_refs, True)
                    limits = record.get("limits", [])
                    if not isinstance(limits, list):
                        issues.append(f"[UNVERIFIED] {label}:{key}: limits must be a list")
                    else:
                        for limit_index, limit in enumerate(limits):
                            if not isinstance(limit, dict) or limit.get("source_ref") not in known_source_refs:
                                issues.append(f"[UNVERIFIED] {label}:{key}: limit {limit_index + 1} needs a source_ref")
                            else:
                                issues.extend(numeric_limit_findings(limit, f"{label}:{key}:limit {limit_index + 1}"))
        # Validate all prerequisite edges after IDs from every section are known.
        prereqs = {x.get("id"): x for x in data.get("prerequisites", []) if isinstance(x, dict) and isinstance(x.get("id"), str)}
        for key, record in prereqs.items():
            deps = record.get("depends_on", [])
            if isinstance(deps, list):
                for dep in deps:
                    if dep not in prereqs:
                        issues.append(f"[REVIEW] {label}:{key}: prerequisite {dep!r} is missing")
                    elif prereqs[dep].get("status") != "closed":
                        issues.append(f"[REVIEW] {label}:{key}: prerequisite {dep!r} is not closed")
            pending, visited = list(deps) if isinstance(deps, list) else [], set()
            while pending:
                dep = pending.pop()
                if dep == key:
                    issues.append(f"[REVIEW] {label}:{key}: circular prerequisite chain")
                    break
                if dep in prereqs and dep not in visited:
                    visited.add(dep)
                    more = prereqs[dep].get("depends_on", [])
                    if isinstance(more, list):
                        pending.extend(more)
        # Keep stable IDs across repair rounds; a previous finding cannot silently disappear.
        index_path = cfg.get("verification_index_path", path + ".index")
        prior_ids = set()
        try:
            with open(index_path, encoding="utf-8") as stream:
                index = json.load(stream)
            prior_ids = set(index.get("ids", []))
        except FileNotFoundError:
            pass
        current_ids = all_ids
        removed = prior_ids - current_ids
        if removed:
            issues.append(f"[REVIEW] {label}: IDs were removed across repair rounds; retain and resolve them explicitly: {sorted(removed)[:20]}")
        else:
            try:
                os.makedirs(os.path.dirname(index_path), exist_ok=True)
                with open(index_path, "w", encoding="utf-8") as stream:
                    json.dump({"ids": sorted(current_ids)}, stream)
            except OSError as exc:
                issues.append(f"[UNVERIFIED] {label}: could not preserve stable IDs ({exc})")
    for key, record in nodes.items():
        loc = f"{label}:{key}"
        issues.extend(numeric_limit_findings(record, loc))
        if record.get("status") not in ("verified", "failed", "unverified"):
            issues.append(f"[UNVERIFIED] {loc}: status must be verified, failed or unverified")
        elif record["status"] != "verified":
            severity = "REVIEW" if record["status"] == "failed" else "UNVERIFIED"
            issues.append(f"[{severity}] {loc}: recorded status is {record['status']}")
        source = record.get("source")
        source_fields = ("path", "location", "scope", "applies_to")
        if not isinstance(source, dict) or not all(
            isinstance(source.get(f), str) and source[f].strip() for f in source_fields
        ):
            issues.append(f"[UNVERIFIED] {loc}: source needs path, location, scope and applies_to")
        else:
            if not os.path.isfile(resolve(source["path"])):
                issues.append(f"[UNVERIFIED] {loc}: source file does not exist: {source['path']}")
            if source.get("applicability") != "verified":
                issues.append(f"[UNVERIFIED] {loc}: source applicability has not been verified")
        deps = record.get("depends_on", [])
        for dep in deps:
            if dep not in nodes or nodes[dep].get("status") != "verified":
                issues.append(f"[REVIEW] {loc}: prerequisite {dep!r} is missing or not verified")
        visited, pending = set(), list(deps)
        while pending:
            dep = pending.pop()
            if dep == key:
                issues.append(f"[REVIEW] {loc}: circular prerequisite chain")
                break
            if dep in nodes and dep not in visited:
                visited.add(dep)
                pending.extend(nodes[dep].get("depends_on", []))
        calc = record.get("calculation")
        if calc is None:
            continue
        lint_contract_calculation(loc, calc, set(nodes), input_source_key="source_check")
        if isinstance(calc, dict) and isinstance(calc.get("inputs"), list):
            for item in calc["inputs"]:
                if isinstance(item, dict) and item.get("source_check") in nodes and nodes[item["source_check"]].get("status") != "verified":
                    issues.append(f"[UNVERIFIED] {loc}: calculation input source check {item['source_check']!r} is not verified")
    checked.append(f"{label}: inspected {len(nodes)} checks; source meaning and input extraction require independent audit")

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
    report_ratio_status(label, ratio_status_violations(header, rows[1:]))
    if len(header) == len(set(header)):
        for index, row in enumerate(rows[1:], 2):
            if len(row) == len(header):
                issues.extend(numeric_limit_findings(dict(zip(header, row)), f"{label}:row {index}"))

def lint_json_bytes(label, raw):
    try:
        data = json.loads(raw.decode("utf-8-sig"), parse_constant=reject_nan)
        kind = f"dict({len(data)} keys)" if isinstance(data, dict) else f"list({len(data)} items)" if isinstance(data, list) else type(data).__name__
        checked.append(f"{label}: valid JSON ({kind})")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: invalid JSON ({exc})")
        return
    report_ratio_status(label, json_ratio_status_violations(data), "object(s)")
    lint_numeric_limits(label, data)

def lint_md_bytes(label, raw):
    text = raw.decode("utf-8", "replace")
    words = len(text.split())
    blocks = FENCED_JSON_RE.findall(text)
    checked.append(f"{label}: Markdown ({words} words, {len(blocks)} fenced json block(s))")
    for idx, b in enumerate(blocks, 1):
        try:
            block = json.loads(b, parse_constant=reject_nan)
        except Exception as exc:
            issues.append(f"[FAIL] {label}: fenced ```json block #{idx} is invalid JSON ({exc})")
            continue
        report_ratio_status(f"{label} json block #{idx}", json_ratio_status_violations(block), "object(s)")
        lint_numeric_limits(f"{label} json block #{idx}", block)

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
            grid = [
                [ws.cell(r, c).value for c in range(1, min(ws.max_column + 1, 60))]
                for r in range(1, min(ws.max_row + 1, 2000))
            ]
            for h_idx, hdr in enumerate(grid[:10]):
                ratio_bad = ratio_status_violations(hdr, grid[h_idx + 1:], first_row=h_idx + 2)
                if ratio_bad:
                    report_ratio_status(f"{label} sheet {name!r}", ratio_bad)
                    break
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

def lint_ifc_path(label, path, require_reader=False, schema=None):
    with open(path, "rb") as stream:
        head = stream.read(512).decode("latin1", "replace")
        stream.seek(max(0, os.fstat(stream.fileno()).st_size - 512))
        tail = stream.read().decode("latin1", "replace")
    if "ISO-10303-21;" not in head or "END-ISO-10303-21;" not in tail:
        issues.append(f"[FAIL] {label}: missing ISO-10303-21 STEP header or footer")
        return
    try:
        import ifcopenshell
        model = ifcopenshell.open(path)
        if schema and model.schema.upper() != schema:
            issues.append(f"[FAIL] {label}: expected {schema}, got {model.schema}")
            return
        checked.append(f"{label}: opened IFC ({model.schema}, {len(list(model))} entities)")
    except ImportError:
        if require_reader:
            issues.append(f"[UNVERIFIED] {label}: ifcopenshell unavailable")
        else:
            checked.append(f"{label}: STEP IFC framing valid")
    except Exception as exc:
        issues.append(f"[FAIL] {label}: ifcopenshell failed to open IFC ({exc})")
    else:
        if not lint_ifc_placements(label, path, model):
            lint_ifc_overlaps(label, path)

def lint_ifc_placements(label, path, model):
    try:
        import ifcopenshell.util.placement as placement
        import ifcopenshell.util.unit as unit
        scale = float(unit.calculate_unit_scale(model))
        placements = []
        for element in model.by_type("IfcElement"):
            if getattr(element, "ObjectPlacement", None) is None:
                continue
            matrix = placement.get_local_placement(element.ObjectPlacement)
            placements.append((element, (matrix[0][3], matrix[1][3], matrix[2][3])))
            if len(placements) >= 5000:
                break
    except (ImportError, AttributeError, TypeError, ValueError) as exc:
        issues.append(
            f"[WARN] {label}: could not assess IFC placement units or span ({exc})"
        )
        return
    points = [point for _, point in placements]
    if not math.isfinite(scale) or scale <= 0 or any(
        not math.isfinite(coordinate) for point in points for coordinate in point
    ):
        issues.append(f"[WARN] {label}: non-finite placement coordinates or invalid length scale")
        return
    if len(points) < 2:
        return
    axes = [sorted(axis) for axis in zip(*points)]
    span = max(axis[-1] - axis[0] for axis in axes)
    span_m = span * scale
    checked.append(
        f"{label}: {len(points)} placed elements span {span:.4g} project units"
        f" = {span_m:.4g} m (length unit {scale:g} m)"
    )
    if len(points) < 10:
        return
    trim = len(points) // 10
    core_span_m = max(axis[-1 - trim] - axis[trim] for axis in axes) * scale
    if span_m < 0.5:
        issues.append(
            f"[WARN] {label}: {len(points)} placed elements span only"
            f" {span_m:.4g} m in the declared IFC length unit; compare a known"
            " source separation before changing the model"
        )
        lint_ifc_cluster(label, path, placements,
                         tuple((axis[0], axis[-1]) for axis in axes))
        return True
    elif span_m > 20000:
        issues.append(
            f"[WARN] {label}: placed elements span {span:.4g} project units"
            f" ({span_m:.4g} m); verify length units and placement scale"
            " against a known source dimension"
        )
    elif core_span_m < 0.5 and span_m > 10 * core_span_m:
        issues.append(
            f"[WARN] {label}: overall placements span {span_m:.4g} m but after"
            f" trimming outer placements on each axis the span is {core_span_m:.4g} m;"
            " compare a known source separation within the cluster"
        )
        lint_ifc_cluster(label, path, placements,
                         tuple((axis[trim], axis[-1 - trim]) for axis in axes))
        return True
    return False

def lint_ifc_cluster(label, path, placements, ranges):
    groups = {}
    axis = max(range(3), key=lambda i: ranges[i][1] - ranges[i][0])
    for element, point in placements:
        if element.Representation and all(lo <= p <= hi for p, (lo, hi) in zip(point, ranges)):
            groups.setdefault(element.is_a(), []).append((point[axis], element.id()))
    pairs = []
    for group in sorted(groups.values(), key=len, reverse=True)[:4]:
        if len(group) >= 2:
            pairs.append([min(group)[1], max(group)[1]])
    if not pairs:
        return
    try:
        probe = subprocess.run(
            [sys.executable, "-c", IFC_CLUSTER_PROBE],
            input=json.dumps({"path": path, "pairs": pairs}), capture_output=True,
            text=True, timeout=8, check=True,
        )
        result = json.loads(probe.stdout)
    except subprocess.CalledProcessError as exc:
        error = (exc.stderr or str(exc)).strip()[-250:]
        issues.append(f"[WARN] {label}: IFC world-geometry probe incomplete ({error})")
        return
    except subprocess.TimeoutExpired:
        issues.append(f"[WARN] {label}: IFC world-geometry probe exceeded 8 seconds")
        return
    except (ValueError, OSError) as exc:
        issues.append(f"[WARN] {label}: IFC world-geometry probe incomplete ({exc})")
        return
    if result.get("errors"):
        issues.append(f"[WARN] {label}: IFC world-geometry probe incomplete ({result['errors'][0][:250]})")
    if measured := result.get("measurement"):
        issues.append(
            f"[REVIEW] {label}: IFC placement scale unresolved. Standard-reader world bounds"
            f" overlap within the placement cluster. Evidence in metres: {json.dumps(measured, separators=(',', ':'))}."
            " Compare the named elements' separation and size with the source. Do not rescale exported geometry;"
            " if it disagrees with the source, correct the generator and re-export."
        )

def lint_ifc_overlaps(label, path):
    try:
        probe = subprocess.run(
            [sys.executable, "-c", IFC_OVERLAP_PROBE],
            input=json.dumps({"path": path, "limit": 3000, "tolerance_m": 1e-6}),
            capture_output=True, text=True, timeout=15, check=True,
        )
        result = json.loads(probe.stdout)
    except subprocess.TimeoutExpired:
        issues.append(f"[WARN] {label}: IFC solid-overlap probe exceeded 15 seconds; overlaps not checked")
        return
    except subprocess.CalledProcessError as exc:
        error = (exc.stderr or str(exc)).strip()[-250:]
        issues.append(f"[WARN] {label}: IFC solid-overlap probe incomplete ({error})")
        return
    except (ValueError, OSError) as exc:
        issues.append(f"[WARN] {label}: IFC solid-overlap probe incomplete ({exc})")
        return
    scope = f"{result['measured']} of {result['of']} elements with geometry"
    if result["truncated"]:
        scope += " (element limit reached; the rest were not checked)"
    if result.get("contacts") and ifc_clash_checked:
        evidence = json.dumps(result["contact_pairs"], separators=(",", ":"))
        issues.append(
            f"[REVIEW] {label}: {result['contacts']} pair(s) of different element types touch face-to-face"
            f" side by side with zero gap: {evidence}. A clash checker may count face contact as a clash."
            " Leave a small clear gap (about 10 mm) between new elements and the background, and do not"
            " model background elements the brief does not list."
        )
    if not result["count"]:
        checked.append(f"{label}: no positive solid-bounds overlap between distinct elements ({scope})")
        return
    evidence = json.dumps(result["smallest"], separators=(",", ":"))
    kinds = f"{result['boxes']} exact box-box penetrations"
    if result["boxes"] < result["count"]:
        kinds += "; the rest are bounding-box overlaps whose solids may not meet"
    summary = (
        f"{result['count']} element pair(s) overlap ({kinds}). Smallest overlaps first,"
        f" per axis in mm: {evidence}. Checked {scope}."
    )
    if ifc_clash_checked:
        issues.append(
            f"[REVIEW] {label}: {summary} A clash checker may count any overlap, even below a stated"
            " tolerance. Remove overlaps between solids, including laps at segment joints, unless the brief"
            " permits them; join runs end-to-end or with a small gap within the stated connection"
            " tolerance, and re-export. Do not move source-fixed geometry without source support."
        )
    else:
        issues.append(f"[WARN] {label}: {summary}")

def lint_ifc_generator(path):
    label = f"{path} (freshly generated IFC)"
    if not os.path.isfile(path):
        issues.append(f"[FAIL] {label}: generator is missing")
        return
    with tempfile.TemporaryDirectory(prefix="ple-ifc-lint-") as scratch:
        output = os.path.join(scratch, "model.ifc")
        try:
            result = subprocess.run(
                [sys.executable, "-B", path, output], cwd=scratch,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=30, check=False,
            )
        except subprocess.TimeoutExpired:
            issues.append(
                f"[UNVERIFIED] {label}: 30-second smoke check timed out;"
                " this does not establish that the task's runtime limit was exceeded"
            )
            return
        if result.returncode:
            error = result.stderr[-600:].decode("utf-8", "replace").strip()
            issues.append(f"[FAIL] {label}: generator exited {result.returncode}: {error}")
        elif not os.path.isfile(output) or os.path.islink(output):
            issues.append(f"[FAIL] {label}: generator did not write a regular IFC at sys.argv[1]")
        else:
            lint_ifc_path(label, output, require_reader=True, schema=ifc_schema)

def lint_pdf_bytes(label, raw):
    if not raw.lstrip()[:5] == b"%PDF-":
        issues.append(f"[FAIL] {label}: not a PDF (missing %PDF- header)")
        return
    if b"%%EOF" not in raw[-2048:]:
        issues.append(f"[FAIL] {label}: PDF is truncated (no %%EOF trailer)")
        return
    try:
        try:
            import pypdf
            from pypdf.errors import PyPdfError
        except ImportError:
            try:
                import fitz
            except ImportError:
                issues.append(f"[UNVERIFIED] {label}: PDF framing present, but no PDF reader is available")
                return
            with fitz.open(stream=raw, filetype="pdf") as doc:
                pages = doc.page_count
        else:
            try:
                pages = len(pypdf.PdfReader(io.BytesIO(raw)).pages)
            except PyPdfError as exc:
                issues.append(f"[FAIL] {label}: PDF parse error ({exc})")
                return
    except (ValueError, RuntimeError, OSError, KeyError) as exc:
        issues.append(f"[FAIL] {label}: PDF parse error ({exc})")
        return
    checked.append(f"{label}: valid PDF ({pages} page(s), {len(raw)} bytes)")
    if pages == 0:
        issues.append(f"[FAIL] {label}: PDF has no pages")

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
    elif low.endswith(".pdf"):
        lint_pdf_bytes(label, raw)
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
        elif p == ifc_generator:
            continue  # The generator check reports this failure.
        elif p in required:
            issues.append(f"[FAIL] {rp}: required deliverable missing or not a regular file")
        elif p != ifc_preview and not any(seg in p for seg in ("input/", "docs/", "templates/", "library/", "standards/", "specs/")):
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

if ifc_generator:
    lint_ifc_generator(ifc_generator)

lint_verification_contract()

for fp in targets[:40]:
    try:
        if fp.lower().endswith(".zip"):
            lint_zip_file(fp)
        elif fp.lower().endswith(".ifc"):
            if fp != ifc_preview:
                lint_ifc_path(fp, fp)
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


def _is_template_input(path: str) -> bool:
  return bool(
      re.search(r"template", path, re.I)
      and not re.search(r"(?:^|/)output/", path, re.I)
  )


_OUTPUT_SECTION = re.compile(
    r"^[ \t]*(?:#{1,6}[ \t]+)?(?:expected outputs?|expected deliverables?|"
    r"required outputs?|required deliverables?|deliverables?)[ \t]*#*[ \t]*\n"
    r"(.*?)(?=^[ \t]*(?:#{1,6}[ \t]|additional (?:requirements|diagnostic data)[ \t]*$)|\Z)",
    re.I | re.M | re.S,
)
_OPTIONAL_OUTPUT = re.compile(
    r"\(\s*optional\b|^\s*(?:optional\b|(?:you\s+)?may\s+(?:write|include|submit|provide)\b)",
    re.I,
)


def _output_references(text: str, workdir: str) -> list[str]:
  blocks = re.split(
      r"\n[ \t]*\n|(?m:^[ \t]*(?:\d+\.|[-*])[ \t]+)|(?<=[.!?])\s+(?=[A-Z])",
      text,
  )
  return list(dict.fromkeys(
      path
      for block in blocks
      if not _OPTIONAL_OUTPUT.search(block)
      for path in extract_referenced_paths(block, workdir)
      if not _is_template_input(path)
  ))


def extract_expected_output_paths(instruction: str, workdir: str) -> list[str]:
  """Finds expected files in output sections or explicit output instructions."""
  text = instruction or ""
  location = re.search(
      r"\b(?:working|project|task)\s+(?:directory\s+)?(?:in|at|is)\s+"
      r"`(/(?:filesystem|app)/[^`\s]+)`",
      text,
      re.I,
  )
  if location:
    workdir = location.group(1).rstrip("/")
  section = _OUTPUT_SECTION.search(text)
  if section:
    paths = _output_references(section[1], workdir)
    if paths:
      return paths

  explicit = []
  for path in _output_references(text, workdir):
    if re.search(r"(?:^|/)output/", path, re.I):
      explicit.append(path)
      continue
    for match in re.finditer(re.escape(path.rsplit("/", 1)[-1]), text):
      context = text[max(0, match.start() - 180):match.end() + 180]
      if re.search(
          r"\b(?:write|save|submit|hand\s+back|deliver(?:able)?|create)\b",
          context,
          re.I,
      ):
        explicit.append(path)
        break
  return list(dict.fromkeys(explicit))


def extract_required_output_paths(instruction: str, expected: list[str]) -> list[str]:
  """Identifies paths safe to treat as required rather than just lint candidates."""
  section = _OUTPUT_SECTION.search(instruction)
  preview = _ifc_generator_config(instruction, expected).get("ifc_preview")
  result = []
  for path in expected:
    if path == preview:
      continue
    name = re.escape(posixpath.basename(path))
    reference = rf"(?<![\w./-])(?:[\w./-]+/)?{name}(?![\w/-]|\.\w)"
    if (section and re.search(reference, section[1])) or re.search(
        r"\b(?:write|save|submit|hand\s+back|deliver|produce|create)\s+"
        r"[^.!?\n`]{0,70}`?" + reference,
        instruction,
        re.I,
    ):
      result.append(path)
  return result


_CLASH_BRIEF_RE = re.compile(r"\bclash(?:es|ing|-free)?\b|\binterpenetrat|\bcollid|\bcollision", re.I)


def _ifc_generator_config(instruction: str, expected: list[str]) -> dict[str, str]:
  """Recognizes a positional IFC output and distinguishes its default preview."""
  scripts = [path for path in expected if path.lower().endswith(".py")]
  contract = re.search(
      r"\bwrites?\b[^.\n]{0,80}\b(IFC(?:2X3|4X3|4)?)\s+file\s+to\s+`?sys\.argv\[1\]`?"
      r"(?:\s*\(default\s+`?([A-Za-z0-9_./-]+\.ifc))?",
      instruction, re.I,
  )
  if (
      len(scripts) == 1
      and re.search(r"\bself-contained\s+Python\s+script\b", instruction, re.I)
      and contract
  ):
    config = {"ifc_generator": scripts[0]}
    if contract[1].upper() != "IFC":
      config["ifc_schema"] = contract[1].upper()
    default = contract[2]
    if default:
      preview = next(
          (path for path in expected
           if path == default or path.endswith("/" + default)),
          None,
      )
      if preview:
        config["ifc_preview"] = preview
    return config
  return {}


def lint_findings(report: str, severity: str) -> list[str]:
  """Reads checker findings, not arbitrary matches inside output or diagnostics."""
  prefix = f"[{severity}] "
  return [
      line for raw in report.splitlines()
      if (line := raw.strip().removeprefix("- ")).startswith(prefix)
  ]


_OUTPUT_HASH_SCRIPT = r"""
import base64, hashlib, json, os, sys

paths = json.loads(base64.b64decode(sys.argv[1]))
result = {}
for path in paths:
    if not os.path.exists(path):
        result[path] = None
        continue
    if not os.path.isfile(path):
        raise ValueError(f"{path}: expected a regular file")
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    result[path] = digest.hexdigest()
print(json.dumps(result))
"""


async def snapshot_output_files(
    session: taskbridge.Session, paths: list[str]
) -> dict[str, str | None]:
  """Hashes expected files in the task container; raises on inspection errors."""
  script = base64.b64encode(_OUTPUT_HASH_SCRIPT.encode()).decode()
  payload = base64.b64encode(json.dumps(paths).encode()).decode()
  command = (
      "python3 -c 'import base64, sys; "
      f'exec(base64.b64decode("{script}"))\' {payload}'
  )
  result = await session.exec(command, timeout_sec=45)
  output = result.get("output") or ""
  if result.get("timed_out") or result.get("truncated"):
    raise ValueError("output check timed out or its response was truncated")
  if result.get("exit_code") != 0:
    raise ValueError(f"output check exited {result.get('exit_code')}: {output[:500]}")
  try:
    snapshot = json.loads(output)
  except (TypeError, ValueError) as exc:
    raise ValueError("output check returned invalid JSON") from exc
  if (
      not isinstance(snapshot, dict)
      or set(snapshot) != set(paths)
      or any(
          value is not None
          and (not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value))
          for value in snapshot.values()
      )
  ):
    raise ValueError("output check returned an invalid file snapshot")
  return snapshot


async def run_deliverable_lint(
    session: taskbridge.Session,
    since_epoch: float = 0.0,
    timeout_sec: int = 75,
) -> tuple[str, bool]:
  """Runs deliverable lint inside the task container.

  Args:
    session: Active `taskbridge.Session`.
    since_epoch: Unix timestamp recorded at session start to find modified files.
    timeout_sec: Max execution time for the lint check.

  Returns:
    Tuple `(report_text, has_hard_failures)`. Incomplete checks use `[UNVERIFIED]`.
  """
  expected = extract_expected_output_paths(session.instruction, session.workdir)
  payload = json.dumps({
      "workdir": session.workdir,
      "expected": expected,
      "required": extract_required_output_paths(session.instruction, expected),
      "since_epoch": since_epoch,
      "ifc_clash_checked": bool(_CLASH_BRIEF_RE.search(session.instruction)),
      **_ifc_generator_config(session.instruction, expected),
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
  if res.get("timed_out") or res.get("truncated"):
    reason = "timed out" if res.get("timed_out") else "returned truncated output"
    incomplete = f"[UNVERIFIED] Linter {reason}; inspection is incomplete."
    return f"{incomplete}\n{report}".rstrip(), bool(lint_findings(report, "FAIL"))
  if not report:
    report = "[FAIL] Linter returned no output."
  if res.get("exit_code") != 0:
    report = f"[FAIL] Linter exited with code {res.get('exit_code')}.\n{report}"
  return report, bool(lint_findings(report, "FAIL"))
