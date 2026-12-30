import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

import linter


class ExtractReferencedPathsTest(unittest.TestCase):

  def test_preserves_absolute_container_workdir_paths(self):
    paths = linter.extract_referenced_paths(
        "Write /filesystem/Reply.docx and `/filesystem/output/Checks.xlsx`.",
        "/filesystem",
    )
    self.assertEqual(
        paths,
        ["/filesystem/Reply.docx", "/filesystem/output/Checks.xlsx"],
    )

  def test_resolves_relative_and_other_container_root_paths(self):
    paths = linter.extract_referenced_paths(
        "Create output/Reply.docx and /app/submission/result.json.",
        "/app",
    )
    self.assertEqual(
        paths,
        ["/app/output/Reply.docx", "/app/submission/result.json"],
    )

  def test_does_not_match_paths_inside_larger_tokens(self):
    paths = linter.extract_referenced_paths(
        "See prefix/filesystem/Reply.docxSuffix and "
        "https://example.com/filesystem/Reply.docx.",
        "/filesystem",
    )
    self.assertEqual(paths, [])

  def test_expected_output_excludes_inputs_and_templates(self):
    instruction = (
        "## Inputs\nRead `docs/example.ifc`.\n"
        "## Expected output\nFill `templates/study_TEMPLATE.xlsx` and save"
        " `output/study.xlsx`.\n\nAlso write `output/notes.md`.\n"
        "## Notes\nSee `docs/other.ifc`."
    )
    self.assertEqual(
        linter.extract_expected_output_paths(instruction, "/work"),
        ["/work/output/study.xlsx", "/work/output/notes.md"],
    )
    self.assertEqual(
        linter.extract_expected_output_paths("Review /work/a.txt", "/work"), []
    )

  def test_expected_output_from_hand_back_sentence(self):
    self.assertEqual(
        linter.extract_expected_output_paths(
            "You are working in `/filesystem/project`.\n"
            "Write your deliverable to `/filesystem/project/output/submission.zip`"
            " and hand back `output/submission.zip`.",
            "/filesystem",
        ),
        ["/filesystem/project/output/submission.zip"],
    )

  def test_generator_preview_and_optional_side_file_are_not_required(self):
    for heading in ("Expected output", "## Expected output"):
      with self.subTest(heading=heading):
        instruction = (
            f"{heading}\nOne self-contained Python script at output/build.py that writes"
            " one IFC4 file to sys.argv[1] (default output/model.ifc).\n\n"
            "Additional requirements\n\n"
            "6. Reconciliation log (optional side file)\n"
            "Write output/reconciliation.json next to the IFC."
        )
        expected = linter.extract_expected_output_paths(instruction, "/work")
        self.assertEqual(
            linter.extract_required_output_paths(instruction, expected),
            ["/work/output/build.py"],
        )


class OutputSnapshotTest(unittest.IsolatedAsyncioTestCase):

  async def test_hashes_contents_and_missing_files(self):
    async def execute(command, timeout_sec):
      process = await asyncio.create_subprocess_shell(
          command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
      )
      output, _ = await asyncio.wait_for(process.communicate(), timeout_sec)
      return {"output": output.decode(), "exit_code": process.returncode}

    session = SimpleNamespace(exec=execute)
    with tempfile.TemporaryDirectory() as directory:
      path = Path(directory) / "output with spaces.ifc"
      missing = str(Path(directory) / "missing.ifc")
      path.write_text("starter")
      original = await linter.snapshot_output_files(session, [str(path), missing])
      os.utime(path, None)
      touched = await linter.snapshot_output_files(session, [str(path), missing])
      self.assertEqual(original, touched)
      self.assertIsNone(original[missing])
      path.write_text("completed")
      updated = await linter.snapshot_output_files(session, [str(path), missing])
      self.assertNotEqual(original[str(path)], updated[str(path)])


class RatioStatusLintTest(unittest.IsolatedAsyncioTestCase):

  async def test_linter_uses_declared_working_directory_for_relative_outputs(self):
    async def execute(command, timeout_sec):
      process = await asyncio.create_subprocess_shell(
          command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
      )
      output, _ = await asyncio.wait_for(process.communicate(), timeout_sec)
      return {"output": output.decode(), "exit_code": process.returncode}

    # Use a synthetic container root; only the referenced path needs resolving.
    instruction = (
        "You are working in `/filesystem/project`.\n"
        "## Deliverables\nWrite `output/result.csv`."
    )
    session = SimpleNamespace(
        exec=execute, workdir="/filesystem", instruction=instruction, time_left=lambda: None
    )
    report, _ = await linter.run_deliverable_lint(session)
    self.assertIn("/filesystem/project/output/result.csv", report)
    self.assertNotIn("/filesystem/output/result.csv", report)

  async def lint(self, files):
    async def execute(command, timeout_sec):
      process = await asyncio.create_subprocess_shell(
          command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
      )
      output, _ = await asyncio.wait_for(process.communicate(), timeout_sec)
      return {"output": output.decode(), "exit_code": process.returncode}

    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      for name, text in files.items():
        (out / name).write_text(text)
      session = SimpleNamespace(
          exec=execute, workdir=directory, instruction="", time_left=lambda: None
      )
      report, has_fail = await linter.run_deliverable_lint(session)
    self.assertFalse(has_fail, report)
    return report

  async def test_pass_with_ratio_over_one_is_flagged(self):
    report = await self.lint({
        "members.csv": "member,utilization,status\nB1,0.92,PASS\nB2,1.12,PASS\nB3,1.30,FAIL\n",
        "checks.json": '{"zones": {"Z1": {"D/C": "105%", "result": "OK"}, "Z2": {"D/C": "95%", "result": "OK"}}}',
    })
    self.assertIn("members.csv: HARD-GATE CONSISTENCY", report)
    self.assertIn("row 3 (utilization='1.12')", report)
    self.assertNotIn("row 4", report)
    self.assertIn("checks.json: HARD-GATE CONSISTENCY", report)
    self.assertIn("$.zones.Z1", report)
    self.assertNotIn("$.zones.Z2", report)

  async def test_consistent_or_unrelated_tables_are_not_flagged(self):
    report = await self.lint({
        "members.csv": "member,utilization,status\nB1,0.92,PASS\nB2,1.30,FAIL\n",
        "geometry.csv": "item,aspect ratio,Utility count,status\nP1,2.5,2,PASS\n",
        "inspection.csv": "item,D/C,Inspection status\nP1,1.2,PASS\n",
    })
    self.assertNotIn("HARD-GATE CONSISTENCY", report)


class ContainerLintScriptTest(unittest.TestCase):
  """Runs the container lint script directly with this interpreter."""

  def run_script(self, directory, instruction="", *, bootstrap="", contract=None):
    expected = linter.extract_expected_output_paths(instruction, directory)
    result = subprocess.run(
        [sys.executable, "-c", bootstrap + linter._CONTAINER_LINT_SCRIPT],
        input=json.dumps({
            "workdir": directory, "expected": expected, "since_epoch": 0,
            "required": linter.extract_required_output_paths(instruction, expected),
            "ifc_clash_checked": bool(linter._CLASH_BRIEF_RE.search(instruction)),
            "verification_contract_path": contract or str(Path(directory) / "verification.json"),
            **linter._ifc_generator_config(instruction, expected),
        }),
        capture_output=True, text=True, timeout=90, check=True,
    )
    return result.stdout

  @unittest.skipUnless(importlib.util.find_spec("ifcopenshell"), "needs ifcopenshell")
  def test_lints_fresh_generator_output_and_verifies_si_placement(self):
    import ifcopenshell
    import ifcopenshell.geom
    import ifcopenshell.util.placement
    import numpy as np

    instruction = (
        "Expected output\nOne self-contained Python script at output/build.py"
        " that writes one IFC4 file to sys.argv[1] (default output/model.ifc)."
    )
    generator = """\
import sys
from pathlib import Path
import ifcopenshell
import ifcopenshell.api
import numpy as np

assert not Path("output").exists(), "not running in a fresh directory"
run = ifcopenshell.api.run
model = ifcopenshell.file(schema="IFC4")
run("root.create_entity", model, ifc_class="IfcProject")
unit = run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
run("unit.assign_unit", model, units=[unit])
context = run("context.add_context", model, context_type="Model")
for i in range(12):
    wall = run("root.create_entity", model, ifc_class="IfcWall", name=f"Wall {i}")
    shape = run("geometry.add_wall_representation", model, context=context,
                length=1.0, height=2.0, thickness=0.2)
    run("geometry.assign_representation", model, product=wall, representation=shape)
    matrix = np.eye(4)
    matrix[0, 3] = i * 2.5
    run("geometry.edit_object_placement", model, product=wall, matrix=matrix, is_si=SI)
model.write(sys.argv[1])
"""
    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      script = out / "build.py"
      stale = out / "model.ifc"
      script.write_text(generator.replace("is_si=SI", "is_si=True"))
      # Generate a good preview that must not mask a broken submission script.
      with tempfile.TemporaryDirectory() as scratch:
        subprocess.run(
            [sys.executable, "-B", str(script), str(stale)],
            cwd=scratch, check=True, timeout=30,
        )
      model = ifcopenshell.open(str(stale))
      walls = sorted(model.by_type("IfcWall"), key=lambda wall: int(wall.Name.split()[-1]))
      placement = ifcopenshell.util.placement.get_local_placement(walls[1].ObjectPlacement)
      self.assertAlmostEqual(placement[0, 3], 2500.0)
      settings = ifcopenshell.geom.settings()
      settings.set("use-world-coords", True)
      shapes = [ifcopenshell.geom.create_shape(settings, wall) for wall in walls[:2]]
      xs = [np.array(shape.geometry.verts[::3]) for shape in shapes]
      self.assertAlmostEqual(xs[1].min() - xs[0].min(), 2.5)
      self.assertAlmostEqual(np.ptp(xs[1]), 1.0)

      clean = self.run_script(directory, instruction)
      self.assertIn("freshly generated IFC): 12 placed elements", clean)
      self.assertNotIn("ISSUES DETECTED", clean)
      script.write_text(generator.replace("is_si=SI", "is_si=False"))
      broken = self.run_script(directory, instruction)
      self.assertFalse(linter.lint_findings(broken, "FAIL"))
      self.assertIn("freshly generated IFC): 12 placed elements span only 0.0275 m",
                    "\n".join(linter.lint_findings(broken, "WARN")))
      review, = linter.lint_findings(broken, "REVIEW")
      evidence, _ = json.JSONDecoder().raw_decode(review.split("Evidence in metres: ", 1)[1])
      self.assertAlmostEqual(evidence["box_center_delta_xyz"][0], 0.0275)
      self.assertAlmostEqual(evidence["elements"][0]["size_xyz"][0], 1.0)

      script.write_text(
          generator.replace("is_si=SI", "is_si=True").replace("i * 2.5", "i * 0.025")
          .replace("length=1.0, height=2.0, thickness=0.2",
                   "length=0.02, height=0.02, thickness=0.02")
      )
      compact = self.run_script(directory, instruction)
      self.assertTrue(linter.lint_findings(compact, "WARN"))
      self.assertFalse(linter.lint_findings(compact, "REVIEW"))
      script.write_text(
          'import sys, ifcopenshell\nmodel = ifcopenshell.file(schema="IFC2X3")\n'
          'model.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0))\n'
          'model.write(sys.argv[1])\n'
      )
      wrong_schema = self.run_script(directory, instruction)
      self.assertIn("expected IFC4, got IFC2X3", "\n".join(linter.lint_findings(wrong_schema, "FAIL")))
      script.write_text("pass\n")
      missing = self.run_script(directory, instruction)
      self.assertIn("generator did not write a regular IFC", missing)
      self.assertNotIn("freshly generated IFC): opened IFC", missing)
      ordinary = self.run_script(directory, "Submit the Python script output/build.py.")
      self.assertNotIn("freshly generated IFC", ordinary)

  def test_explicit_numeric_limits_in_json_csv_and_zip(self):
    import zipfile

    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      (out / "checks.json").write_text(json.dumps([
          {"demand": 110, "capacity": 100, "unit": "L/day", "status": "PASS"},
          {"actual": 2, "minimum": 3, "unit": "m"},
          {"actual": 5, "maximum": 5, "unit": "m"},
          {"actual": 9, "maximum": 3},
          {"demand": True, "capacity": 1, "unit": "kW"},
      ]))
      csv = "item,actual,maximum,unit\npump,12,10,kW\nsafe,10,10,kW\n"
      (out / "checks.csv").write_text(csv)
      with zipfile.ZipFile(out / "package.zip", "w") as archive:
        archive.writestr("checks.csv", csv)
      report = self.run_script(directory)
    review = linter.lint_findings(report, "REVIEW")
    self.assertEqual(len(review), 4)
    self.assertIn("demand=110 L/day violates capacity=100", "\n".join(review))
    self.assertIn("actual=2 m violates minimum=3", "\n".join(review))
    self.assertIn("package.zip::checks.csv", "\n".join(review))
    self.assertNotIn("actual=5", "\n".join(review))
    self.assertNotIn("actual=9", "\n".join(review))
    self.assertIn("must be finite numbers",
                  "\n".join(linter.lint_findings(report, "UNVERIFIED")))

  def test_explicit_numeric_equality_requires_matching_values_and_tolerance(self):
    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      (out / "checks.json").write_text(json.dumps([
          {"ple_check": "numeric_equality", "actual": 7, "expected": 5, "tolerance": 0, "unit": "count"},
          {"ple_check": "numeric_equality", "actual": 10, "expected": 10.1, "tolerance": 0.1, "unit": "m"},
          {"ple_check": "numeric_equality", "actual": 3, "expected": 3, "tolerance": -1, "unit": "m"},
          {"ple_check": "numeric_equality", "actual": 3, "expected": 3, "tolerance": 0},
          {"ple_check": "numeric_equality", "actual": "1e1000000", "expected": 0, "tolerance": 0, "unit": "m"},
          {"actual": 7, "expected": 5, "tolerance": 0, "unit": "count"},
      ]))
      csv = "ple_check,actual,expected,tolerance,unit\nnumeric_equality,8,7,0,count\n"
      (out / "checks.csv").write_text(csv)
      with zipfile.ZipFile(out / "package.zip", "w") as archive:
        archive.writestr("checks.csv", csv)
      report = self.run_script(directory)
    review = linter.lint_findings(report, "REVIEW")
    self.assertEqual(len(review), 3, report)
    self.assertIn("actual=7 count differs from expected=5 count", "\n".join(review))
    self.assertIn("package.zip::checks.csv", "\n".join(review))
    self.assertNotIn("actual=10 m", "\n".join(review))
    unverified = "\n".join(linter.lint_findings(report, "UNVERIFIED"))
    self.assertIn("nonnegative tolerance", unverified)
    self.assertIn("equality comparison needs a unit", unverified)
    self.assertIn("exceeded numeric precision", unverified)

  def test_contract_numeric_equality_is_checked(self):
    with tempfile.TemporaryDirectory() as directory:
      source = Path(directory) / "source.txt"
      source.write_text("source")
      contract = Path(directory) / "verification.json"
      contract.write_text(json.dumps({"version": 1, "checks": [{
          "id": "total", "status": "verified",
          "source": {"path": str(source), "location": "p1", "scope": "total",
                     "applies_to": "output", "applicability": "verified"},
          "ple_check": "numeric_equality", "actual": 2, "expected": 3,
          "tolerance": 0, "unit": "count",
      }]}))
      report = self.run_script(directory, contract=str(contract))
    self.assertIn("[REVIEW] verification contract:total: NUMERIC EQUALITY", report)

  def test_verification_contract_checks_sources_dependencies_and_arithmetic(self):
    with tempfile.TemporaryDirectory() as directory:
      source = Path(directory) / "source.txt"
      source.write_text("Source for independent audit")
      reference = {"path": str(source), "location": "line 1", "scope": "current case",
                   "applies_to": "current case", "applicability": "verified"}
      records = [
          {"id": "input", "status": "verified", "source": reference},
          {"id": "result", "status": "verified", "source": reference,
           "depends_on": ["input"], "calculation": {"operation": "sum", "unit": "m",
             "inputs": [{"value": 2, "unit": "m", "source_check": "input"},
                        {"value": 3, "unit": "m", "source_check": "input"}], "reported": 6}},
          {"id": "blocked", "status": "verified", "depends_on": ["missing"]},
          {"id": "cycle", "status": "verified", "source": reference, "depends_on": ["cycle"]},
      ]
      path = Path(directory) / "verification.json"
      path.write_text(json.dumps({"version": 1, "checks": records}))
      report = self.run_script(directory)
      review = "\n".join(linter.lint_findings(report, "REVIEW"))
      self.assertIn("recalculated 5 m, reported 6 m", review)
      self.assertIn("prerequisite 'missing'", review)
      self.assertIn("circular prerequisite", review)
      self.assertIn("source needs", report)
      records[1]["calculation"]["reported"] = 5
      path.write_text(json.dumps({"version": 1, "checks": records[:2]}))
      clean = self.run_script(directory)
      self.assertFalse(linter.lint_findings(clean, "REVIEW"))
      self.assertFalse(linter.lint_findings(clean, "UNVERIFIED"))
      records[1]["calculation"]["inputs"][0]["unit"] = "ft"
      path.write_text(json.dumps({"version": 1, "checks": records[:2]}))
      self.assertIn("matching units", self.run_script(directory))
      path.write_text('{"version":1,"checks":[{"id":"duplicate"},{"id":"duplicate"}]}')
      self.assertIn("unique strings", self.run_script(directory))

  def test_version_two_contract_tracks_sources_stages_findings_and_stable_ids(self):
    with tempfile.TemporaryDirectory() as directory:
      source = Path(directory) / "source.txt"
      source.write_text("Primary record")
      def ref(ref_id):
        return {"id": ref_id, "path": str(source), "location": "p. 2, Table 1",
                "revision": "Rev 3", "scope": "Block A", "applies_to": "Stage 2",
                "applicability": "verified"}

      contract = {
          "version": 2,
          "checks": [],
          "sources": [ref(f"SRC-{suffix}") for suffix in
                      ("REQ", "PRE", "FND", "CLOSE", "CALC")],
          "requirements": [{
              "id": "REQ-01", "statement": "Verify the required limit",
              "status": "supported", "source_refs": ["SRC-REQ"],
              "affected_outputs": ["memo.pdf", "register.csv"],
          }],
          "prerequisites": [{
              "id": "PRE-01", "requirement_id": "REQ-01", "depends_on": [],
              "status": "closed", "decision_point": "Before startup", "owner": "Operations",
              "action": "Provide the release record", "source_refs": ["SRC-PRE"],
              "closure_evidence": "Release record R-4",
          }],
          "findings": [{
              "id": "FND-01", "requirement_id": "REQ-01", "state": "conflicting",
              "status": "closed", "evidence_refs": ["SRC-FND"],
              "affected_outputs": ["memo.pdf", "register.csv"],
              "closure_evidence": "Both outputs now state the reconciled value",
              "closure_refs": ["SRC-CLOSE"],
          }],
          "scenarios": [{
              "id": "SCN-01", "stage": "Stage 2", "scenario": "Peak case",
              "configuration": "Pump A active", "source_refs": ["SRC-CALC"],
              "limits": [{"source_ref": "SRC-CALC", "demand": 15, "capacity": 15,
                          "unit": "L/min"}],
              "calculation": {
                  "operation": "sum", "unit": "L/min", "reported": 15,
                  "inputs": [
                      {"value": 7, "unit": "L/min", "source_ref": "SRC-CALC"},
                      {"value": 8, "unit": "L/min", "source_ref": "SRC-CALC"},
                  ],
              },
          }],
      }
      contract["sources"][0]["applies_to"] = ["memo", "register"]
      path = Path(directory) / "verification.json"
      path.write_text(json.dumps(contract))
      clean = self.run_script(directory)
      self.assertFalse(linter.lint_findings(clean, "REVIEW"), clean)
      self.assertFalse(linter.lint_findings(clean, "UNVERIFIED"), clean)

      contract["sources"][0]["applies_to"] = ["memo", ""]
      contract["sources"][0]["revision"] = ""
      path.write_text(json.dumps(contract))
      invalid_source = self.run_script(directory)
      self.assertIn("missing or invalid source fields: revision, applies_to", invalid_source)
      contract["sources"][0]["applies_to"] = ["memo", "register"]
      contract["sources"][0]["revision"] = "Rev 3"

      contract["scenarios"][0]["calculation"]["reported"] = 16
      path.write_text(json.dumps(contract))
      mismatch = self.run_script(directory)
      self.assertIn("recalculated 15 L/min, reported 16 L/min", mismatch)

      contract["scenarios"][0]["calculation"]["reported"] = 15
      contract["scenarios"][0]["limits"][0]["demand"] = 16
      path.write_text(json.dumps(contract))
      limit_mismatch = self.run_script(directory)
      self.assertIn("demand=16 L/min violates capacity=15", limit_mismatch)

      contract["scenarios"][0]["limits"][0]["demand"] = 15
      contract["findings"] = []
      path.write_text(json.dumps(contract))
      removed = self.run_script(directory)
      self.assertIn("IDs were removed across repair rounds", removed)

      contract["findings"] = [{
          "id": "FND-01", "requirement_id": "REQ-01", "state": "conflicting",
          "status": "closed", "evidence_refs": [ref("SRC-FND2")],
          "affected_outputs": ["memo.pdf"],
      }]
      contract["prerequisites"][0]["status"] = "open"
      contract["prerequisites"][0]["depends_on"] = ["PRE-02"]
      path.write_text(json.dumps(contract))
      invalid_closure = self.run_script(directory)
      self.assertIn("closed finding lacks closure evidence", invalid_closure)
      self.assertIn("closed finding lacks closure evidence", invalid_closure)
      self.assertIn("prerequisite 'PRE-02' is missing", invalid_closure)

      contract["findings"] = [{
          "id": "FND-01", "requirement_id": "REQ-01", "state": "conflicting",
          "status": "closed", "evidence_refs": ["SRC-UNKNOWN"],
          "affected_outputs": ["memo.pdf"],
          "closure_evidence": "Reconciled output",
          "closure_refs": ["SRC-CLOSE"],
      }]
      path.write_text(json.dumps(contract))
      self.assertIn("unknown source reference ID 'SRC-UNKNOWN'", self.run_script(directory))

  def test_truncated_pdf_fails(self):
    with tempfile.TemporaryDirectory() as directory:
      (Path(directory) / "output").mkdir()
      (Path(directory) / "output" / "report.pdf").write_bytes(b"%PDF-1.7\n1 0 obj")
      report = self.run_script(directory)
    self.assertIn("[FAIL]", report)
    self.assertIn("report.pdf: PDF is truncated", report)

  def test_pdf_without_reader_is_unverified_instead_of_guessing_page_count(self):
    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      (out / "report.pdf").write_bytes(b"%PDF-1.5\n/Type /Page\n%%EOF\n")
      report = self.run_script(
          directory, bootstrap="import sys\nsys.modules.update(pypdf=None, fitz=None)\n"
      )
    self.assertIn("no PDF reader is available", "\n".join(linter.lint_findings(report, "UNVERIFIED")))
    self.assertFalse(linter.lint_findings(report, "FAIL"))
    self.assertNotIn("valid PDF", report)

  def test_generator_smoke_timeout_does_not_claim_a_task_failure(self):
    instruction = (
        "Expected output\nOne self-contained Python script at output/build.py"
        " that writes one IFC4 file to sys.argv[1]."
    )
    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      (out / "build.py").write_text("pass\n")
      report = self.run_script(directory, instruction, bootstrap=(
          "import subprocess\nfrom unittest.mock import Mock\n"
          "subprocess.run = Mock(side_effect=subprocess.TimeoutExpired('python', 30))\n"
      ))
    self.assertIn("smoke check timed out", "\n".join(linter.lint_findings(report, "UNVERIFIED")))
    self.assertFalse(linter.lint_findings(report, "FAIL"))

  @unittest.skipUnless(importlib.util.find_spec("ifcopenshell"), "needs ifcopenshell")
  def test_ifc_with_shrunken_placements_is_flagged(self):
    import ifcopenshell
    import ifcopenshell.api

    def build(path, offset, outlier=None):
      model = ifcopenshell.file(schema="IFC4")
      project = ifcopenshell.api.run(
          "root.create_entity", model, ifc_class="IfcProject"
      )
      unit = ifcopenshell.api.run(
          "unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI"
      )
      ifcopenshell.api.run("unit.assign_unit", model, units=[unit])
      del project
      locations = [i * offset for i in range(12)]
      if outlier is not None:
        locations.append(outlier)
      for x in locations:
        element = ifcopenshell.api.run(
            "root.create_entity", model, ifc_class="IfcWall"
        )
        matrix = [[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=element,
            matrix=matrix, is_si=False,
        )
      model.write(path)

    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      build(str(out / "shrunk.ifc"), 0.001)
      build(str(out / "millimetre_span.ifc"), 2.5)
      build(str(out / "normal.ifc"), 1000.0)
      build(str(out / "mixed_scale.ifc"), 2.5, outlier=24000.0)
      report = self.run_script(directory)
    warnings = "\n".join(linter.lint_findings(report, "WARN"))
    self.assertFalse(linter.lint_findings(report, "FAIL"))
    self.assertFalse(linter.lint_findings(report, "REVIEW"))
    self.assertIn(
        "millimetre_span.ifc: 12 placed elements span only 0.0275 m"
        " in the declared IFC length unit",
        warnings,
    )
    self.assertIn("mixed_scale.ifc: overall placements span 24 m", warnings)
    self.assertNotIn("normal.ifc", warnings)
    self.assertIn("normal.ifc: 12 placed elements span 1.1e+04 project units = 11 m", report)

  @unittest.skipUnless(importlib.util.find_spec("ifcopenshell"), "needs ifcopenshell")
  def test_ifc_overlap_below_stated_tolerance_needs_review_in_clash_checked_brief(self):
    import ifcopenshell
    import ifcopenshell.api

    run = ifcopenshell.api.run

    def build(path, segments):
      model = ifcopenshell.file(schema="IFC4")
      run("root.create_entity", model, ifc_class="IfcProject")
      unit = run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
      run("unit.assign_unit", model, units=[unit])
      context = run("context.add_context", model, context_type="Model")
      for name, x in segments:
        element = run("root.create_entity", model, ifc_class="IfcWall", name=name)
        shape = run("geometry.add_wall_representation", model, context=context,
                    length=1.0, height=0.2, thickness=0.2)
        run("geometry.assign_representation", model, product=element, representation=shape)
        matrix = [[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
        run("geometry.edit_object_placement", model, product=element, matrix=matrix, is_si=True)
      model.write(path)

    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      # 1 mm lap at one joint, exact end-to-end contact at the other, 5 mm gap at the third.
      build(str(out / "route.ifc"), [("Trunk", 0.0), ("Lapped", 0.999), ("Butted", 1.999),
                                      ("Gapped", 3.004)])
      clash_brief = self.run_script(directory, "Zero hard clashes: overlap > 2 mm fails.")
      plain_brief = self.run_script(directory, "Model the room.")
    review, = linter.lint_findings(clash_brief, "REVIEW")
    self.assertIn("1 element pair(s) overlap (1 exact box-box penetrations", review)
    self.assertIn('"a":"Trunk","b":"Lapped"', review)
    self.assertIn("[1.0,200.0,200.0]", review)
    self.assertNotIn("Butted", review)
    self.assertNotIn("Gapped", review)
    self.assertFalse(linter.lint_findings(plain_brief, "REVIEW"))
    self.assertIn("1 element pair(s) overlap", "\n".join(linter.lint_findings(plain_brief, "WARN")))

  @unittest.skipUnless(importlib.util.find_spec("ifcopenshell"), "needs ifcopenshell")
  def test_ifc_side_face_contact_between_element_types_needs_review(self):
    import ifcopenshell
    import ifcopenshell.api

    run = ifcopenshell.api.run

    def build(path, items):
      model = ifcopenshell.file(schema="IFC4")
      run("root.create_entity", model, ifc_class="IfcProject")
      unit = run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
      run("unit.assign_unit", model, units=[unit])
      context = run("context.add_context", model, context_type="Model")
      for ifc_class, name, x, z in items:
        element = run("root.create_entity", model, ifc_class=ifc_class, name=name)
        shape = run("geometry.add_wall_representation", model, context=context,
                    length=1.0, height=0.2, thickness=0.2)
        run("geometry.assign_representation", model, product=element, representation=shape)
        matrix = [[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]]
        run("geometry.edit_object_placement", model, product=element, matrix=matrix, is_si=True)
      model.write(path)

    with tempfile.TemporaryDirectory() as directory:
      out = Path(directory) / "output"
      out.mkdir()
      # Flush side by side (different types), stacked on top (vertical contact), and 10 mm apart.
      build(str(out / "room.ifc"), [("IfcWall", "Wall", 0.0, 0.0),
                                    ("IfcFurnishingElement", "Flush", 1.0, 0.0),
                                    ("IfcFurnishingElement", "Stacked", 0.0, 0.2),
                                    ("IfcColumn", "Spaced", 2.01, 0.0)])
      clash_brief = self.run_script(directory, "Zero hard clashes: overlap > 2 mm fails.")
      plain_brief = self.run_script(directory, "Model the room.")
    review, = linter.lint_findings(clash_brief, "REVIEW")
    self.assertIn("1 pair(s) of different element types touch face-to-face", review)
    self.assertIn('"a":"Wall","b":"Flush","axis":"X"', review)
    self.assertNotIn("Stacked", review)
    self.assertNotIn("Spaced", review)
    self.assertFalse(linter.lint_findings(plain_brief, "REVIEW"))


if __name__ == "__main__":
  unittest.main()
