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

"""Task container tools, document/CAD/visual inspectors, scratchpad, and MCP client."""

from __future__ import annotations

import asyncio
import base64
import dataclasses
import json
import os
import posixpath
import re
from typing import Any

import ifc_geometry
import prompts
import taskbridge

TOOL_RESULT_CHARS = int(os.environ.get("TOOL_RESULT_CHARS", "28000"))
DIRECT_MCP_CHARS = 36_000
MAX_TOOLS = 128
SCRATCHPAD_PATH = "/tmp/.ple_scratchpad/notes.md"
GATES_PATH = "/tmp/.ple_scratchpad/gates.md"
NO_GATES = "(no hard-gate ledger saved yet)"
MAX_IMAGE_BYTES = 4_500_000
# Reads the scheduler's processor count and cgroup v1/v2 limits; prints key=value.
RESOURCE_PROBE = (
    # GNU nproc honors OMP_NUM_THREADS/OMP_THREAD_LIMIT; unset them to count CPUs.
    'echo "nproc=$(env -u OMP_NUM_THREADS -u OMP_THREAD_LIMIT nproc 2>/dev/null'
    ' || getconf _NPROCESSORS_ONLN 2>/dev/null)";'
    ' echo "cpu_max=$(cat /sys/fs/cgroup/cpu.max 2>/dev/null)";'
    ' echo "cfs_quota=$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us 2>/dev/null)";'
    ' echo "cfs_period=$(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us 2>/dev/null)";'
    ' echo "mem_max=$(cat /sys/fs/cgroup/memory.max 2>/dev/null)";'
    ' echo "mem_v1=$(cat /sys/fs/cgroup/memory/memory.limit_in_bytes 2>/dev/null)";'
    " echo \"mem_total=$(awk '/^MemTotal:/{print $2*1024}' /proc/meminfo 2>/dev/null)\";"
    ' echo "omp=${OMP_NUM_THREADS:-}"'
)

STRUCTURED_EXTS = frozenset({
    ".pdf",
    ".xlsx",
    ".xlsm",
    ".xls",
    ".docx",
    ".dxf",
    ".ifc",
    ".zip",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
})


@dataclasses.dataclass
class ToolOutput:
  """Output of a single tool execution, optionally carrying a vision image."""

  text: str
  image_data_url: str | None = None
  image_label: str = ""


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters."""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`."""
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def _tool_spec(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


READ_TOOLS = [
    _tool_spec(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a fresh shell in the working directory; only"
        " files persist.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": "Stop the command after this many seconds (default 120, max 600).",
        },
    ),
    _tool_spec(
        "read_file",
        "Read a UTF-8 text file with 1-based line numbers and pagination."
        " Automatically inspects structured/binary files if given one.",
        ["path"],
        path={"type": "string"},
        offset={
            "type": "integer",
            "description": "1-based starting line number (default 1).",
        },
        limit={
            "type": "integer",
            "description": "Maximum number of lines to return (default 1000, max 2500).",
        },
    ),
    _tool_spec(
        "inspect_file",
        "Extract structure, metadata, text/tables, PDF review annotations,"
        " scanned-page flags, spreadsheet formulas, DXF layers, IFC entities,"
        " or ZIP contents from PDF, XLSX, DOCX, DXF, IFC, ZIP, or image files.",
        ["path"],
        path={"type": "string"},
        page={
            "type": "integer",
            "description": "Optional 1-based page number for detailed PDF page extraction.",
        },
        ifc_elements={
            "type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2,
            "description": "Two distinct IFC element names or GlobalIds. Return world bounds,"
                           " sizes, box-centre delta, and signed overlap in metres.",
        },
    ),
    _tool_spec(
        "view_image",
        "Inspect an engineering drawing or image (.png/.jpg/.webp) or render a"
        " PDF page, optionally zoomed to normalized crop=[x0, y0, x1, y1] in"
        " 0..1. Extracts dimensions, annotations, color features, and OCR text"
        " (and attaches the rendered image when vision is supported).",
        ["path"],
        path={"type": "string"},
        page={
            "type": "integer",
            "description": "1-based PDF page number when path is a .pdf (default 1).",
        },
        crop={
            "type": "array",
            "items": {"type": "number"},
            "description": "Optional normalized [x0, y0, x1, y1] crop box (each 0.0 to 1.0).",
        },
        dpi={
            "type": "integer",
            "description": "Render DPI for PDF pages (default 200, max 350).",
        },
    ),
    _tool_spec(
        "read_notes",
        "Read persistent engineering working notes and the hard-gate ledger"
        " saved in /tmp/.ple_scratchpad/.",
        [],
    ),
]

WRITE_TOOLS = [
    _tool_spec(
        "write_file",
        "Create or overwrite a text file in the task container; parent"
        " directories are created automatically.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": "Append to the end of the file instead of overwriting.",
        },
    ),
    _tool_spec(
        "edit_file",
        "Replace exact text in a UTF-8 file. old_text must match uniquely unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
    _tool_spec(
        "save_gates",
        "Replace the hard-gate ledger at /tmp/.ple_scratchpad/gates.md. Write a"
        " Markdown table with one row per hard constraint or explicit pass/fail"
        " threshold: gate | governing source and clause | limit with units |"
        " final deliverable value with units | margin | PASS/FAIL/UNVERIFIED |"
        " verified by (independent script or reader run on the exported file)."
        " The ledger survives context compaction and is shown to QA/QC as the"
        " engineer's claims to test.",
        ["content"],
        content={"type": "string"},
    ),
    _tool_spec(
        "save_notes",
        "Save or append structured engineering notes (governing vs. superseded"
        " docs, key parameters, deliverable checklist) to"
        " /tmp/.ple_scratchpad/notes.md so they survive context compaction.",
        ["content"],
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": "Append to existing notes instead of replacing them (default false).",
        },
    ),
]

MCP_SEARCH_TOOLS = [
    _tool_spec(
        "mcp_find",
        "Search the task's MCP tools by tool name, server name, or keyword (pass"
        " 'all' to list tool names) and show parameter schemas.",
        ["query"],
        query={"type": "string"},
    ),
    _tool_spec(
        "mcp_call",
        "Invoke one of the task's MCP tools by its listed name.",
        ["tool", "arguments"],
        tool={"type": "string"},
        arguments={"type": "object"},
    ),
]

_INSPECT_SCRIPT = ifc_geometry.PROBE_SCRIPT + r"""
import collections, io, json, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET, zipfile

req = json.loads(sys.stdin.read())
path = req["path"]
page_num = req.get("page")
ifc_elements = req.get("ifc_elements")

if not os.path.exists(path):
    print(f"error: file not found: {path}")
    sys.exit(1 if ifc_elements else 0)
if os.path.isdir(path):
    if ifc_elements:
        print(f"error: IFC world geometry requires a file, not a directory: {path}")
        sys.exit(1)
    entries = sorted(os.listdir(path))
    print(f"Directory {path} ({len(entries)} entries): {entries[:100]}")
    sys.exit(0)

size = os.path.getsize(path)
ext = os.path.splitext(path)[1].lower()

def run_ocr(img_path):
    if not shutil.which("tesseract"):
        return None
    try:
        p = subprocess.run(
            ["tesseract", img_path, "stdout", "--psm", "6"],
            capture_output=True, text=True, timeout=30
        )
        return p.stdout.strip() if p.returncode == 0 else None
    except Exception:
        return None

if ext == ".zip":
    with zipfile.ZipFile(path, "r") as zf:
        infos = zf.infolist()
        lines = [f"ZIP {path} ({size} bytes, {len(infos)} entries):"]
        for i in infos[:150]:
            lines.append(f"  {i.filename} ({i.file_size} bytes)")
        if len(infos) > 150:
            lines.append(f"  ... ({len(infos) - 150} more entries)")
        preview_exts = {
            ".csv", ".dxf", ".html", ".htm", ".ifc", ".json", ".log",
            ".md", ".py", ".tsv", ".txt", ".xml", ".yaml", ".yml",
        }
        max_member_bytes = 512 * 1024
        max_preview_chars = 48000
        previews = []

        def append_preview(name, text):
            text = text.strip()
            if not text:
                return
            remaining = max_preview_chars - sum(len(item) for item in previews)
            if remaining <= 0:
                return
            previews.append(f"\n--- {name} ---\n{text[:min(12000, remaining)]}")

        for info in infos:
            if info.is_dir() or info.file_size > max_member_bytes:
                continue
            member_ext = os.path.splitext(info.filename)[1].lower()
            if member_ext not in preview_exts | {".docx", ".pdf", ".xlsx", ".xlsm"}:
                continue
            raw = zf.read(info)
            if member_ext in preview_exts:
                text = raw.decode("utf-8-sig", "replace")
                if "\x00" not in text[:8192]:
                    append_preview(info.filename, text)
            elif member_ext == ".docx":
                with zipfile.ZipFile(io.BytesIO(raw), "r") as docx:
                    document = ET.fromstring(docx.read("word/document.xml"))
                paragraphs = []
                for paragraph in document.iter():
                    if paragraph.tag.endswith("}p"):
                        text = "".join(
                            node.text or ""
                            for node in paragraph.iter()
                            if node.tag.endswith("}t")
                        ).strip()
                        if text:
                            paragraphs.append(text)
                append_preview(info.filename, "\n".join(paragraphs))
            elif member_ext in (".xlsx", ".xlsm"):
                with zipfile.ZipFile(io.BytesIO(raw), "r") as workbook:
                    shared_strings = []
                    if "xl/sharedStrings.xml" in workbook.namelist():
                        shared_root = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
                        shared_strings = [
                            "".join(
                                node.text or ""
                                for node in item.iter()
                                if node.tag.endswith("}t")
                            )
                            for item in shared_root
                        ]
                    sheet_lines = []
                    for sheet_name in sorted(
                        name for name in workbook.namelist()
                        if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
                    ):
                        sheet_root = ET.fromstring(workbook.read(sheet_name))
                        sheet_lines.append(f"[{sheet_name}]")
                        for cell in sheet_root.iter():
                            if not cell.tag.endswith("}c"):
                                continue
                            ref = cell.attrib.get("r", "?")
                            formula = next(
                                (node.text for node in cell if node.tag.endswith("}f")),
                                None,
                            )
                            value_node = next(
                                (node for node in cell if node.tag.endswith("}v")),
                                None,
                            )
                            value = value_node.text if value_node is not None else ""
                            if cell.attrib.get("t") == "s" and value:
                                try:
                                    value = shared_strings[int(value)]
                                except (ValueError, IndexError):
                                    pass
                            elif cell.attrib.get("t") == "inlineStr":
                                value = "".join(
                                    node.text or ""
                                    for node in cell.iter()
                                    if node.tag.endswith("}t")
                                )
                            if formula or value:
                                detail = f"{ref}: {value}"
                                if formula:
                                    detail += f" [formula: {formula}]"
                                sheet_lines.append(detail)
                            if len(sheet_lines) >= 500:
                                sheet_lines.append("[cell preview limit reached]")
                                break
                    append_preview(info.filename, "\n".join(sheet_lines))
            elif member_ext == ".pdf":
                try:
                    import fitz
                    pdf = fitz.open(stream=raw, filetype="pdf")
                    pdf_text = "\n".join(
                        f"[Page {index + 1}]\n{page.get_text('text')}"
                        for index, page in enumerate(pdf)
                    )
                except ImportError:
                    if shutil.which("pdftotext"):
                        result = subprocess.run(
                            ["pdftotext", "-layout", "-", "-"],
                            input=raw, capture_output=True, timeout=30,
                        )
                        pdf_text = result.stdout.decode("utf-8", "replace")
                    else:
                        pdf_text = ""
                append_preview(info.filename, pdf_text)
        if previews:
            lines.append("\nARCHIVE MEMBER CONTENT PREVIEWS:")
            lines.extend(previews)
        else:
            lines.append(
                "\nARCHIVE CONTENT NOT INSPECTED: no supported textual member "
                "content could be extracted; inspect the relevant members directly."
            )
        print("\n".join(lines))

elif ext in (".xlsx", ".xlsm", ".xls"):
    try:
        import openpyxl
        wb_f = openpyxl.load_workbook(path, data_only=False)
        wb_v = openpyxl.load_workbook(path, data_only=True)
        out = [f"Excel {path} ({size} bytes, {len(wb_f.sheetnames)} sheet(s)): {wb_f.sheetnames}"]
        for name in wb_f.sheetnames:
            ws_f, ws_v = wb_f[name], wb_v[name]
            formulas = 0
            for r in range(1, min(ws_f.max_row + 1, 1500)):
                for c in range(1, min(ws_f.max_column + 1, 50)):
                    v = ws_f.cell(r, c).value
                    if isinstance(v, str) and v.startswith("="):
                        formulas += 1
            out.append(f"\n--- Sheet {name!r} ({ws_f.max_row} rows x {ws_f.max_column} cols, {formulas} formula cells) ---")
            for r in range(1, min(ws_f.max_row + 1, 12)):
                row_vals = []
                for c in range(1, min(ws_f.max_column + 1, 20)):
                    vf = ws_f.cell(r, c).value
                    vv = ws_v.cell(r, c).value
                    if isinstance(vf, str) and vf.startswith("=") and vv is not None and vv != vf:
                        row_vals.append(f"{vf} [={vv!r}]")
                    elif vf is not None:
                        row_vals.append(repr(vf)[:80])
                    else:
                        row_vals.append("")
                if any(row_vals):
                    out.append(f"  R{r}: " + " | ".join(row_vals).rstrip(" |"))
        print("\n".join(out))
    except ImportError:
        if ext == ".xls":
            import xlrd
            bk = xlrd.open_workbook(path)
            out = [f"XLS {path}: sheets={bk.sheet_names()}"]
            for s in bk.sheets():
                out.append(f"--- {s.name} ({s.nrows}x{s.ncols}) ---")
                for r in range(min(s.nrows, 10)):
                    out.append(f"  R{r+1}: {s.row_values(r)[:18]}")
            print("\n".join(out))
        else:
            with zipfile.ZipFile(path, "r") as zf:
                wb_xml = ET.fromstring(zf.read("xl/workbook.xml"))
                sheets = [el.attrib.get("name") for el in wb_xml.iter() if el.tag.endswith("}sheet")]
                print(f"XLSX {path} ({size} bytes): sheets={sheets} (openpyxl not installed; parse XML via zipfile)")

elif ext == ".docx":
    try:
        import docx
        doc = docx.Document(path)
        out = [f"DOCX {path} ({size} bytes, {len(doc.paragraphs)} paragraphs, {len(doc.tables)} tables)"]
        lines = []
        for p in doc.paragraphs:
            t = p.text.strip()
            if t:
                style = p.style.name if p.style else ""
                prefix = f"[{style}] " if "Heading" in style else ""
                lines.append(f"{prefix}{t}")
        out.append("\nParagraphs:\n" + "\n".join(lines[:200]))
        if len(lines) > 200:
            out.append(f"... ({len(lines) - 200} more non-empty paragraphs)")
        for idx, tbl in enumerate(doc.tables[:25], 1):
            out.append(f"\nTable #{idx} ({len(tbl.rows)} rows x {len(tbl.columns)} cols):")
            for r_i, row in enumerate(tbl.rows[:12], 1):
                cells = [re.sub(r"\s+", " ", c.text.strip())[:80] for c in row.cells]
                out.append(f"  R{r_i}: " + " | ".join(cells))
            if len(tbl.rows) > 12:
                out.append(f"  ... ({len(tbl.rows) - 12} more rows)")
        print("\n".join(out))
    except ImportError:
        with zipfile.ZipFile(path, "r") as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
            paras = []
            for p in root.iter():
                if p.tag.endswith("}p"):
                    txt = "".join(t.text for t in p.iter() if t.tag.endswith("}t") and t.text).strip()
                    if txt:
                        paras.append(txt)
            print(f"DOCX {path} ({size} bytes, {len(paras)} non-empty paragraphs):\n" + "\n".join(paras[:250]))

elif ext == ".pdf":
    try:
        import fitz
        doc = fitz.open(path)
        out = [f"PDF {path} ({size} bytes, {len(doc)} page(s), metadata={ {k:v for k,v in (doc.metadata or {}).items() if v} })"]
        all_annots = []
        page_summaries = []
        for idx, pg in enumerate(doc, 1):
            txt = pg.get_text("text") or ""
            imgs = pg.get_images(full=True)
            annots = list(pg.annots() or [])
            flag = " [SCANNED/IMAGE-ONLY: use view_image or OCR]" if len(txt.strip()) < 25 and len(imgs) > 0 else ""
            page_summaries.append(f"  p.{idx}: {pg.rect.width:.0f}x{pg.rect.height:.0f}pt, {len(txt.strip())} chars, {len(imgs)} img(s), {len(annots)} annot(s){flag}")
            for a in annots:
                info = a.info or {}
                all_annots.append({
                    "page": idx,
                    "type": a.type[1] if isinstance(a.type, (list, tuple)) and len(a.type) > 1 else str(a.type),
                    "author": info.get("title", ""),
                    "subject": info.get("subject", ""),
                    "contents": info.get("content", ""),
                    "created": info.get("creationDate", ""),
                    "modified": info.get("modDate", ""),
                    "colors": a.colors,
                    "rect": [round(x, 1) for x in a.rect],
                })
        out.append("Pages:\n" + "\n".join(page_summaries[:80]))
        if all_annots:
            out.append(f"\nPDF Annotations / Review Markups ({len(all_annots)} total):")
            for a in all_annots[:80]:
                out.append("  " + json.dumps(a, ensure_ascii=False))
        if page_num is not None and 1 <= int(page_num) <= len(doc):
            pg = doc[int(page_num) - 1]
            blocks = pg.get_text("blocks")
            out.append(f"\n--- Detailed Page {page_num} ({len(blocks)} text blocks) ---")
            for b in blocks[:200]:
                x0, y0, x1, y1, btxt = b[0], b[1], b[2], b[3], str(b[4]).strip()
                if btxt:
                    text = re.sub(r"\s+", " ", btxt)
                    out.append(f"  [{x0:.1f},{y0:.1f}..{x1:.1f},{y1:.1f}] {text}")
            if len((pg.get_text('text') or '').strip()) < 25 and len(pg.get_images()) > 0 and shutil.which("tesseract"):
                pix = pg.get_pixmap(dpi=200)
                tmp_png = "/tmp/.ple_inspect_ocr.png"
                pix.save(tmp_png)
                ocr_txt = run_ocr(tmp_png)
                if os.path.exists(tmp_png):
                    os.unlink(tmp_png)
                if ocr_txt:
                    out.append(f"\n--- OCR Text (Page {page_num}) ---\n{ocr_txt}")
        else:
            out.append("\n--- Text Preview (first 5 pages) ---")
            for idx in range(min(len(doc), 5)):
                t = (doc[idx].get_text("text") or "").strip()
                if t:
                    out.append(f"[Page {idx+1}]\n{t[:3500]}")
        print("\n".join(out))
    except ImportError:
        if shutil.which("pdftotext"):
            p = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, timeout=30)
            txt = p.stdout.strip()
            flag = " [WARNING: 0 extracted chars - likely scanned PDF; use pdftoppm + tesseract/view_image]" if not txt else ""
            print(f"PDF {path} ({size} bytes){flag}:\n{txt[:20000]}")
        else:
            print(f"PDF {path} ({size} bytes); inspect with python3 pdfplumber/pypdfium2 in bash")

elif ext == ".dxf":
    try:
        import ezdxf
        doc = ezdxf.readfile(path)
        msp = doc.modelspace()
        units = doc.header.get("$INSUNITS", "unspecified")
        by_layer = collections.Counter()
        by_type = collections.Counter()
        texts = []
        xs, ys = [], []
        for e in msp:
            tp = e.dxftype()
            ly = e.dxf.layer if e.dxf.hasattr("layer") else "0"
            by_layer[ly] += 1
            by_type[tp] += 1
            if tp == "TEXT" and e.dxf.hasattr("text"):
                ins = getattr(e.dxf, "insert", None)
                loc = f"@({ins.x:.1f},{ins.y:.1f})" if ins is not None else ""
                texts.append(f"[{ly}]{loc} {e.dxf.text}")
            elif tp == "MTEXT":
                ins = getattr(e.dxf, "insert", None)
                loc = f"@({ins.x:.1f},{ins.y:.1f})" if ins is not None else ""
                texts.append(f"[{ly}]{loc} {e.plain_text()[:120]}")
            for attr in ("insert", "start", "end"):
                if e.dxf.hasattr(attr):
                    pt = getattr(e.dxf, attr)
                    xs.append(pt.x)
                    ys.append(pt.y)
        bbox = f"x=[{min(xs):.2f}, {max(xs):.2f}], y=[{min(ys):.2f}, {max(ys):.2f}]" if xs else "unknown"
        out = [
            f"DXF {path} ({size} bytes, $INSUNITS={units}, bbox={bbox}, {len(msp)} modelspace entities)",
            f"Entity types: {dict(by_type.most_common(20))}",
            f"Layers ({len(doc.layers)} total, non-empty counts): {dict(by_layer.most_common(40))}",
        ]
        if texts:
            out.append(f"Sample TEXT/MTEXT ({len(texts)} total):\n  " + "\n  ".join(texts[:80]))
        print("\n".join(out))
    except ImportError:
        raw = open(path, "r", errors="replace").read(200000)
        print(f"DXF {path} ({size} bytes, ezdxf not installed); head:\n{raw[:8000]}")

elif ext == ".ifc":
    try:
        import ifcopenshell
        model = ifcopenshell.open(path)
        if ifc_elements:
            pair = []
            elements = model.by_type("IfcElement")
            for selector in ifc_elements:
                matches = [e for e in elements if selector in (e.GlobalId, e.Name)]
                if len(matches) != 1:
                    print(f"error: IFC selector {selector!r} matched {len(matches)} elements; use a unique GlobalId")
                    sys.exit(1)
                pair.append(matches[0])
            if pair[0] == pair[1]:
                print("error: IFC pair must identify two different elements")
                sys.exit(1)
            try:
                result = ifc_world_pair(pair)
            except (RuntimeError, ValueError) as exc:
                print(f"error: IFC world geometry unavailable: {exc}")
                sys.exit(1)
            result["relationship"] = ifc_box_relationship(result["signed_box_overlap_xyz"])
            print(f"IFC world geometry in metres ({path}):\n{json.dumps(result, indent=2)}")
            sys.exit(0)
        counts = collections.Counter(e.is_a() for e in model)
        psets = sorted({p.Name for p in model.by_type("IfcPropertySet") if getattr(p, "Name", None)})
        buildings = [getattr(b, "Name", "") for b in model.by_type("IfcBuilding")]
        out = [
            f"IFC {path} ({size} bytes, schema={model.schema}, {sum(counts.values())} entities)",
            f"Buildings: {buildings}",
            f"Top entity classes: {dict(counts.most_common(30))}",
            f"PropertySets ({len(psets)}): {psets[:40]}",
        ]
        print("\n".join(out))
    except ImportError:
        if ifc_elements:
            print("error: IFC world geometry unavailable; ifcopenshell geometry support is required")
            sys.exit(1)
        raw = open(path, "r", errors="replace").read()
        ents = collections.Counter(re.findall(r"=\s*(IFC[A-Z0-9_]+)\s*\(", raw))
        print(f"IFC {path} ({size} bytes, raw STEP): classes={dict(ents.most_common(30))}")

elif ext in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
    out = [f"Image {path} ({size} bytes)"]
    try:
        from PIL import Image
        im = Image.open(path)
        out[0] += f": {im.width}x{im.height} px, format={im.format}, mode={im.mode}"
        rgb = im.convert("RGB")
        small = rgb.resize((min(400, im.width), min(400, im.height)))
        colors = collections.Counter(small.getdata()).most_common(12)
        out.append(f"Dominant RGB colors (sampled): {colors}")
    except Exception as exc:
        out.append(f"(PIL metadata unavailable: {exc})")
    ocr_txt = run_ocr(path)
    if ocr_txt:
        out.append(f"OCR Text:\n{ocr_txt[:15000]}")
    else:
        out.append("Tip: call view_image(path=..., crop=[x0,y0,x1,y1]) to zoom/inspect regions or inspect pixel arrays with PIL/numpy in bash.")
    print("\n".join(out))

else:
    raw = open(path, "rb").read(65536)
    if b"\x00" in raw[:8192]:
        print(f"Binary file {path} ({size} bytes)")
    else:
        print(raw.decode("utf-8", "replace")[:20000])
"""

_VIEW_IMAGE_SCRIPT = r"""
import base64, collections, io, json, os, shutil, subprocess, sys

req = json.loads(sys.stdin.read())
path = req["path"]
page = max(1, int(req.get("page") or 1))
crop = req.get("crop")
dpi = min(350, max(72, int(req.get("dpi") or 200)))
want_b64 = bool(req.get("want_b64"))
max_bytes = int(req.get("max_bytes") or 4500000)

if not os.path.isfile(path):
    print(json.dumps({"ok": False, "error": f"file not found: {path}"}))
    sys.exit(0)

os.makedirs("/tmp/.ple_scratchpad", exist_ok=True)
ext = os.path.splitext(path)[1].lower()
meta_lines = []
work_png = None
cleanup = []

try:
    if ext == ".pdf":
        rendered = False
        try:
            import fitz
            doc = fitz.open(path)
            if page > len(doc):
                print(json.dumps({"ok": False, "error": f"{path} has {len(doc)} page(s); requested page {page}"}))
                sys.exit(0)
            pg = doc[page - 1]
            rect = pg.rect
            clip_rect = None
            if isinstance(crop, list) and len(crop) == 4:
                x0, y0, x1, y1 = [max(0.0, min(1.0, float(v))) for v in crop]
                if x1 > x0 and y1 > y0:
                    clip_rect = fitz.Rect(
                        rect.x0 + x0 * rect.width,
                        rect.y0 + y0 * rect.height,
                        rect.x0 + x1 * rect.width,
                        rect.y0 + y1 * rect.height,
                    )
            pix = pg.get_pixmap(dpi=dpi, clip=clip_rect)
            work_png = "/tmp/.ple_scratchpad/view_page.png"
            pix.save(work_png)
            cleanup.append(work_png)
            rendered = True
            meta_lines.append(f"Rendered PDF {path} page {page}/{len(doc)} at {dpi} DPI -> {pix.width}x{pix.height} px")
            target_rect = clip_rect or rect
            blocks = [
                f"[{b[0]:.0f},{b[1]:.0f}..{b[2]:.0f},{b[3]:.0f}] {str(b[4]).strip()}"
                for b in pg.get_text("blocks", clip=target_rect)
                if str(b[4]).strip()
            ]
            if blocks:
                meta_lines.append("Embedded PDF text in view:\n" + "\n".join(blocks[:120]))
            annots = []
            for a in (pg.annots() or []):
                if clip_rect is None or a.rect.intersects(clip_rect):
                    info = a.info or {}
                    annots.append({
                        "type": a.type[1] if isinstance(a.type, (list, tuple)) and len(a.type) > 1 else str(a.type),
                        "author": info.get("title", ""),
                        "contents": info.get("content", ""),
                        "rect": [round(v, 1) for v in a.rect],
                        "colors": a.colors,
                    })
            if annots:
                meta_lines.append("Annotations in view:\n" + "\n".join(json.dumps(a) for a in annots[:50]))
            crop = None  # already clipped during PDF rasterization
        except ImportError:
            if shutil.which("pdftoppm"):
                prefix = "/tmp/.ple_scratchpad/pdftoppm_out"
                subprocess.run(
                    ["pdftoppm", "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), "-singlefile", path, prefix],
                    check=True, capture_output=True, timeout=45
                )
                work_png = prefix + ".png"
                cleanup.append(work_png)
                rendered = os.path.isfile(work_png)
                meta_lines.append(f"Rendered PDF {path} page {page} via pdftoppm at {dpi} DPI")
        if not rendered:
            print(json.dumps({"ok": False, "error": f"unable to rasterize PDF {path} (neither fitz nor pdftoppm available)"}))
            sys.exit(0)
    else:
        work_png = path

    img_bytes = None
    mime = "image/png"
    try:
        from PIL import Image
        im = Image.open(work_png)
        orig_w, orig_h = im.width, im.height
        if isinstance(crop, list) and len(crop) == 4:
            x0, y0, x1, y1 = [max(0.0, min(1.0, float(v))) for v in crop]
            if x1 > x0 and y1 > y0:
                box = (int(x0 * orig_w), int(y0 * orig_h), int(x1 * orig_w), int(y1 * orig_h))
                im = im.crop(box)
                cropped_path = "/tmp/.ple_scratchpad/view_crop.png"
                im.save(cropped_path, format="PNG")
                work_png = cropped_path
                cleanup.append(cropped_path)
                meta_lines.append(f"Image {path} ({orig_w}x{orig_h} px) cropped to box={box} -> {im.width}x{im.height} px")
            else:
                meta_lines.append(f"Image {path}: {orig_w}x{orig_h} px")
        else:
            meta_lines.append(f"Image {path}: {orig_w}x{orig_h} px, mode={im.mode}")
        rgb = im.convert("RGB")
        thumb = rgb.resize((min(300, max(1, im.width)), min(300, max(1, im.height))))
        non_bg = [px for px in thumb.getdata() if not (px[0] > 245 and px[1] > 245 and px[2] > 245)]
        if non_bg:
            quant = collections.Counter(((r // 16) * 16, (g // 16) * 16, (b // 16) * 16) for r, g, b in non_bg)
            meta_lines.append(f"Non-white quantized RGB clusters: {quant.most_common(10)}")
        if want_b64:
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True)
            data = buf.getvalue()
            scale = 0.8
            while len(data) > max_bytes and min(im.width, im.height) > 400:
                im = im.resize((int(im.width * scale), int(im.height * scale)))
                buf = io.BytesIO()
                im.save(buf, format="PNG", optimize=True)
                data = buf.getvalue()
            if len(data) <= max_bytes:
                img_bytes = data
    except ImportError:
        raw = open(work_png, "rb").read()
        meta_lines.append(f"Image {work_png} ({len(raw)} bytes)")
        if want_b64 and len(raw) <= max_bytes:
            img_bytes = raw
            if ext in (".jpg", ".jpeg"):
                mime = "image/jpeg"
            elif ext == ".webp":
                mime = "image/webp"

    if shutil.which("tesseract") and os.path.isfile(work_png):
        p = subprocess.run(["tesseract", work_png, "stdout", "--psm", "6"], capture_output=True, text=True, timeout=30)
        if p.returncode == 0 and p.stdout.strip():
            meta_lines.append("OCR Text in view:\n" + p.stdout.strip()[:12000])

    out = {"ok": True, "text": "\n".join(meta_lines), "mime": mime}
    if img_bytes is not None:
        out["image_b64"] = base64.b64encode(img_bytes).decode("ascii")
    print(json.dumps(out))
finally:
    for p in cleanup:
        if os.path.exists(p):
            try:
                os.unlink(p)
            except OSError:
                pass
"""


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="ple-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


def _positive_number(value: str | None) -> float | None:
  try:
    number = float(value) if value else None
  except ValueError:
    return None
  return number if number is not None and number > 0 else None


def summarize_resources(probe_output: str) -> str:
  """Describes usable CPUs and memory from `RESOURCE_PROBE` output, or ""."""
  values = {}
  for line in probe_output.splitlines():
    key, sep, value = line.partition("=")
    if sep:
      values[key.strip()] = value.strip()

  visible = _positive_number(values.get("nproc"))
  quota = None
  cpu_max = values.get("cpu_max", "").split()
  if len(cpu_max) == 2 and cpu_max[0] != "max":
    limit, period = _positive_number(cpu_max[0]), _positive_number(cpu_max[1])
    quota = limit / period if limit and period else None
  if quota is None:
    limit = _positive_number(values.get("cfs_quota"))
    period = _positive_number(values.get("cfs_period"))
    quota = limit / period if limit and period else None
  cpus = min(c for c in (visible, quota) if c) if (visible or quota) else None

  memory_limits = [
      _positive_number(values.get(key))
      for key in ("mem_max", "mem_v1", "mem_total")
  ]
  # cgroup v1 reports "no limit" as a huge sentinel near 2**63.
  memory = min(
      (m for m in memory_limits if m and m < 2**60), default=None
  )
  if cpus is None and memory is None:
    return ""

  parts = []
  if cpus is not None:
    workers = max(1, int(cpus + 1e-9))
    cpu_text = f"{cpus:g} usable CPU(s)"
    if visible and quota and quota < visible:
      cpu_text += (
          f" (CPU quota; os.cpu_count()/nproc report {int(visible)}, which"
          " overstates it)"
      )
    parts.append(
        f"{cpu_text}. Run at most {workers} CPU-bound worker process(es) at"
        f" once (e.g. multiprocessing.Pool({workers})) for independent cases."
    )
  if memory is not None:
    parts.append(
        f"Memory limit about {memory / 2**30:.1f} GiB; keep headroom per worker."
    )
  if values.get("omp"):
    parts.append(
        f"OMP_NUM_THREADS={values['omp']}, so numerical libraries do not"
        " multithread on their own."
    )
  return "Container resources: " + " ".join(parts)


async def detect_resources(session: Any) -> str:
  """Probes the task container's CPU and memory limits; "" if unavailable."""
  try:
    result = await session.exec(RESOURCE_PROBE, timeout_sec=15)
  except Exception:  # pylint: disable=broad-except
    return ""
  if not isinstance(result, dict) or result.get("timed_out"):
    return ""
  return summarize_resources(str(result.get("output") or ""))


class ToolRegistry:
  """Manages container tools, file-write locking, scratchpad, and MCP tools."""

  def __init__(self, session: taskbridge.Session, vision: bool = False):
    self.session = session
    self.vision = vision
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.direct_mcp_tools: list[dict[str, Any]] = []
    self.mcp_prompt = ""
    self._write_lock = asyncio.Lock()

  async def connect_mcp(self) -> str:
    """Connects to task MCP servers and builds their prompt/tool bindings."""
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      self.mcp_prompt = ""
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    base_count = len(READ_TOOLS) + len(WRITE_TOOLS)
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and base_count + len(functions) <= MAX_TOOLS
    ):
      self.direct_mcp_tools = functions
      self.mcp_prompt = prompts.MCP_DIRECT
      return self.mcp_prompt
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.mcp.items():
      servers.setdefault(server.name, []).append(name)
    self.mcp_prompt = prompts.MCP_CATALOG.format(
        catalog="\n".join(
            f"{s}: {', '.join(names)}" for s, names in servers.items()
        )
    )
    return self.mcp_prompt

  def specs(self, read_only: bool = False) -> list[dict[str, Any]]:
    """Returns OpenAI function tool definitions for Worker or read-only Auditor."""
    out = list(READ_TOOLS)
    if not read_only:
      out += WRITE_TOOLS
    if self.mcp:
      out += self.direct_mcp_tools if self.direct_mcp_tools else MCP_SEARCH_TOOLS
    return out

  def is_parallel_safe(self, name: str) -> bool:
    """Returns whether `name` can safely run concurrently with read calls."""
    return name in ("read_file", "inspect_file", "view_image", "read_notes", "mcp_find")

  def resolve(self, path: str) -> str:
    return (
        path
        if path.startswith("/")
        else posixpath.normpath(posixpath.join(self.session.workdir, path))
    )

  async def _run_container_py(
      self, script: str, payload: dict[str, Any], timeout_sec: int = 60
  ) -> tuple[int, str]:
    s_b64 = base64.b64encode(script.encode("utf-8")).decode("ascii")
    p_b64 = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
    cmd = (
        "python3 -c 'import base64, subprocess, sys; "
        f'p = subprocess.run([sys.executable, "-c", base64.b64decode("{s_b64}").decode()], '
        f'input=base64.b64decode("{p_b64}"), capture_output=True); '
        "sys.stdout.buffer.write(p.stdout + p.stderr); sys.exit(p.returncode)'"
    )
    res = await self.session.exec(cmd, timeout_sec=timeout_sec)
    return res["exit_code"], res.get("output") or ""

  async def execute(
      self,
      name: str,
      args: dict[str, Any],
      finish_margin: float,
      read_only: bool = False,
  ) -> ToolOutput:
    """Executes tool `name` and returns a `ToolOutput`."""
    await self.session.log(f"{'[audit] ' if read_only else ''}{name} {json.dumps(args)[:400]}")
    if read_only and name in ("write_file", "edit_file", "save_notes", "save_gates"):
      return ToolOutput(f"error: {name} is disabled during read-only QA/QC audit")
    try:
      if name == "mcp_call":
        target = str(args.get("tool", ""))
        call_args = args.get("arguments") or {}
        if isinstance(call_args, str):
          call_args = json.loads(call_args)
        if target not in self.mcp:
          return ToolOutput(f"error: no MCP tool named {target!r}; call mcp_find first")
        server, t = self.mcp[target]
        return ToolOutput(clip(await server.call(t["name"], call_args)))
      if name in self.mcp:
        server, t = self.mcp[name]
        return ToolOutput(clip(await server.call(t["name"], args)))
      if name == "mcp_find":
        return ToolOutput(self.find_mcp(str(args.get("query", ""))))
      if name == "bash":
        return ToolOutput(
            clip(
                await self.bash(
                    str(args["command"]),
                    args.get("timeout_sec", 120),
                    finish_margin,
                )
            )
        )
      if name == "read_file":
        return ToolOutput(
            clip(
                await self.read_file(
                    str(args["path"]),
                    args.get("offset", 1),
                    args.get("limit", 1000),
                )
            )
        )
      if name == "inspect_file":
        return ToolOutput(
            clip(await self.inspect_file(
                str(args["path"]), args.get("page"), args.get("ifc_elements")
            ))
        )
      if name == "view_image":
        return await self.view_image(
            str(args["path"]),
            page=args.get("page", 1),
            crop=args.get("crop"),
            dpi=args.get("dpi", 200),
        )
      if name == "write_file":
        return ToolOutput(
            await self.write_file(
                str(args["path"]),
                str(args["content"]),
                bool(args.get("append", False)),
            )
        )
      if name == "edit_file":
        return ToolOutput(
            await self.edit_file(
                str(args["path"]),
                str(args["old_text"]),
                str(args["new_text"]),
                bool(args.get("replace_all", False)),
            )
        )
      if name == "save_notes":
        return ToolOutput(
            await self.save_notes(
                str(args["content"]), bool(args.get("append", False))
            )
        )
      if name == "save_gates":
        return ToolOutput(await self.save_gates(str(args["content"])))
      if name == "read_notes":
        notes = await self.read_notes()
        gates = await self.read_gates()
        return ToolOutput(clip(f"{notes}\n\n--- Hard-gate ledger ---\n{gates}"))
      return ToolOutput(f"error: there is no tool named {name}")
    except taskbridge.TaskError as exc:
      return ToolOutput(f"error: {exc}")
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return ToolOutput(f"error: {type(exc).__name__}: {exc}")

  async def bash(
      self, command: str, timeout_sec: Any, finish_margin: float
  ) -> str:
    cap = min(
        int(self.session.limits.get("exec_timeout_sec") or taskbridge.MAX_TIMEOUT_SEC),
        taskbridge.MAX_TIMEOUT_SEC,
    )
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - finish_margin)))
    timeout = taskbridge.positive_int(timeout_sec, 120, cap)
    result = await self.session.exec(command, timeout)
    notes = ""
    if result.get("timed_out"):
      notes = (
          f" (timed out after {timeout}s; later shell steps may not have run."
          " For a background job, check its status or log now without sleeping"
          " or relaunching it. Otherwise split the work"
          + (f" or request a larger timeout_sec, up to {cap}s" if timeout < cap else "")
          + ".)"
      )
    if result.get("truncated"):
      notes += (
          " [output exceeded 100 KB; middle was truncated by evaluator—"
          "redirect large output to a file and read in parts]"
      )
    return (
        f"exit code {result['exit_code']}{notes}\n"
        f"{result['output'] or '(no output)'}"
    )

  async def read_file(
      self, path: str, offset: Any = 1, limit: Any = 1000
  ) -> str:
    resolved = self.resolve(path)
    ext = posixpath.splitext(resolved)[1].lower()
    if ext in STRUCTURED_EXTS:
      return (
          f"[Note: {path} is a {ext} file; returning structured inspect_file"
          " output]\n"
          + await self.inspect_file(path)
      )
    data = await self.session.read_file(resolved)
    if b"\x00" in data[:8192]:
      return (
          f"[Note: {path} is binary ({len(data)} bytes); returning inspect_file"
          " output]\n"
          + await self.inspect_file(path)
      )
    text = data.decode("utf-8", "replace")
    if not text:
      return "(empty file)"
    lines = text.splitlines()
    start = taskbridge.positive_int(offset, 1)
    count = taskbridge.positive_int(limit, 1000, 2500)
    if start > len(lines):
      return (
          f"{path} has {len(lines)} line(s); requested offset {start} is past"
          " the end."
      )
    chunk = lines[start - 1 : start - 1 + count]
    end = start + len(chunk) - 1
    numbered = "\n".join(
        f"{line_no:6d}\t{line}" for line_no, line in enumerate(chunk, start)
    )
    footer = (
        f"\n[showing lines {start}-{end} of {len(lines)}; call"
        f" read_file(path={path!r}, offset={end + 1}) for more]"
        if len(chunk) < len(lines)
        else f"\n[total lines: {len(lines)}]"
    )
    return numbered + footer

  async def inspect_file(
      self, path: str, page: Any = None, ifc_elements: Any = None
  ) -> str:
    resolved = self.resolve(path)
    payload: dict[str, Any] = {"path": resolved}
    if page is not None:
      payload["page"] = taskbridge.positive_int(page, 1)
    if ifc_elements is not None:
      if (
          not resolved.lower().endswith(".ifc")
          or not isinstance(ifc_elements, list)
          or len(ifc_elements) != 2
          or any(not isinstance(item, str) or not item.strip() for item in ifc_elements)
          or ifc_elements[0] == ifc_elements[1]
      ):
        return "error: ifc_elements requires an IFC file and two distinct element names or GlobalIds"
      payload["ifc_elements"] = ifc_elements
    code, out = await self._run_container_py(
        _INSPECT_SCRIPT, payload, timeout_sec=60
    )
    if ifc_elements is not None and code != 0:
      return f"error: IFC world-geometry inspection exited {code}: {out.strip()}"
    return out.strip() or f"(no output inspecting {path})"

  async def view_image(
      self,
      path: str,
      page: Any = 1,
      crop: Any = None,
      dpi: Any = 200,
  ) -> ToolOutput:
    resolved = self.resolve(path)
    clean_crop = None
    if isinstance(crop, list) and len(crop) == 4:
      clean_crop = [float(v) for v in crop]
    _, raw = await self._run_container_py(
        _VIEW_IMAGE_SCRIPT,
        {
            "path": resolved,
            "page": taskbridge.positive_int(page, 1),
            "crop": clean_crop,
            "dpi": taskbridge.positive_int(dpi, 200, 350),
            "want_b64": self.vision,
            "max_bytes": MAX_IMAGE_BYTES,
        },
        timeout_sec=75,
    )
    try:
      data = json.loads(raw.strip().splitlines()[-1])
    except (ValueError, IndexError):
      return ToolOutput(clip(raw or f"error: could not inspect {path}"))
    if not data.get("ok"):
      return ToolOutput(f"error: {data.get('error', 'view_image failed')}")
    text = clip(str(data.get("text") or f"Inspected {path}"))
    img_b64 = data.get("image_b64")
    if self.vision and img_b64:
      mime = data.get("mime") or "image/png"
      label = f"{path} (page={page}, crop={clean_crop})"
      return ToolOutput(
          text=text + "\n[Visual image attached below]",
          image_data_url=f"data:{mime};base64,{img_b64}",
          image_label=label,
      )
    return ToolOutput(text=text)

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    resolved = self.resolve(path)
    async with self._write_lock:
      size = await self.session.write_file(resolved, content, append=append)
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    resolved = self.resolve(path)
    async with self._write_lock:
      text = (await self.session.read_file(resolved)).decode("utf-8")
      count = text.count(old_text) if old_text else 0
      if count == 0:
        return f"error: old_text was not found in {path}"
      if count > 1 and not replace_all:
        return (
            f"error: old_text occurs {count} times in {path}; add surrounding"
            " context to make it unique, or set replace_all=true"
        )
      await self.session.write_file(
          resolved, text.replace(old_text, new_text, -1 if replace_all else 1)
      )
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  async def save_notes(self, content: str, append: bool = False) -> str:
    prefix = "\n\n" if append else ""
    async with self._write_lock:
      if append:
        try:
          existing = await self.session.read_file(SCRATCHPAD_PATH)
          if not existing:
            prefix = ""
        except taskbridge.TaskError:
          prefix = ""
      size = await self.session.write_file(
          SCRATCHPAD_PATH, prefix + content, append=append
      )
    return f"saved engineering notes ({size} bytes in {SCRATCHPAD_PATH})"

  async def save_gates(self, content: str) -> str:
    async with self._write_lock:
      size = await self.session.write_file(GATES_PATH, content)
    return f"saved hard-gate ledger ({size} bytes in {GATES_PATH})"

  async def read_gates(self) -> str:
    try:
      data = await self.session.read_file(GATES_PATH)
    except taskbridge.TaskError:
      return NO_GATES
    return data.decode("utf-8", "replace").strip() or NO_GATES

  async def read_notes(self) -> str:
    try:
      data = await self.session.read_file(SCRATCHPAD_PATH)
    except taskbridge.TaskError:
      return "(no engineering notes saved yet; call save_notes to record key findings)"
    return data.decode("utf-8", "replace") or "(empty notes)"

  def find_mcp(self, query: str) -> str:
    if not self.mcp:
      return "no MCP servers are configured for this task"
    q = query.strip().lower()
    if q in ("", "all", "*"):
      names = sorted(self.mcp.keys())
      return f"All {len(names)} MCP tools:\n" + ", ".join(names)
    words = [w for w in re.split(r"[^a-z0-9]+", q) if w]

    def score(item: tuple[str, tuple[MCPServer, dict[str, Any]]]) -> int:
      name, (server, t) = item
      low_name = name.lower()
      desc = (t.get("description") or "").lower()
      hay = f"{low_name} {server.name.lower()} {desc}"
      return (
          (q == low_name) * 200
          + (q in low_name) * 40
          + (q == server.name.lower()) * 30
          + sum(w in low_name for w in words) * 6
          + sum(w in hay for w in words) * 2
      )

    ranked = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:10]
        if score(item) > 0
    ]
    if not ranked:
      return (
          f"no MCP tool matches {query!r}; pass query='all' or check server"
          " names in the system prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:450]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in ranked
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)
