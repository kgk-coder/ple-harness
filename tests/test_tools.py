import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import tools


class BashTimeoutTest(unittest.IsolatedAsyncioTestCase):

  async def test_timeout_reports_effective_limit_and_suggests_status_check(self):
    session = SimpleNamespace(
        limits={"exec_timeout_sec": 300},
        time_left=lambda: 180,
        exec=AsyncMock(return_value={"exit_code": 124, "timed_out": True, "output": "progress"}),
    )
    result = await tools.ToolRegistry(session).bash("sleep 200; tail log", 200, 60)
    session.exec.assert_awaited_once_with("sleep 200; tail log", 120)
    self.assertIn("timed out after 120s", result)
    self.assertIn("check its status or log now without sleeping", result)
    self.assertIn("progress", result)
    self.assertNotIn("larger timeout_sec", result)


class ResourceSummaryTest(unittest.TestCase):

  def test_cgroup_v2_quota_below_visible_processors(self):
    text = tools.summarize_resources(
        "nproc=10\ncpu_max=400000 100000\nmem_max=8589934592\n"
        "mem_total=14160920576\nomp=1\n"
    )
    self.assertIn("4 usable CPU(s)", text)
    self.assertIn("report 10", text)
    self.assertIn("multiprocessing.Pool(4)", text)
    self.assertIn("8.0 GiB", text)
    self.assertIn("OMP_NUM_THREADS=1", text)

  def test_fractional_v1_quota_and_unlimited_memory_sentinel(self):
    text = tools.summarize_resources(
        "nproc=8\ncpu_max=\ncfs_quota=150000\ncfs_period=100000\n"
        "mem_v1=9223372036854771712\nmem_total=4294967296\n"
    )
    self.assertIn("1.5 usable CPU(s)", text)
    self.assertIn("multiprocessing.Pool(1)", text)
    self.assertIn("4.0 GiB", text)

  def test_no_quota_uses_visible_processors_without_overstatement_note(self):
    text = tools.summarize_resources("nproc=6\ncpu_max=max 100000\nmem_max=max\n")
    self.assertIn("6 usable CPU(s)", text)
    self.assertNotIn("overstates", text)
    self.assertNotIn("GiB", text)

  def test_unreadable_probe_gives_no_hint(self):
    self.assertEqual(tools.summarize_resources("nproc=\ncpu_max=\n"), "")


class DetectResourcesTest(unittest.IsolatedAsyncioTestCase):

  async def test_probe_failure_is_silent(self):
    session = SimpleNamespace(exec=AsyncMock(side_effect=RuntimeError("down")))
    self.assertEqual(await tools.detect_resources(session), "")
    session.exec = AsyncMock(return_value={"timed_out": True, "output": "nproc=4"})
    self.assertEqual(await tools.detect_resources(session), "")


class InspectPdfTest(unittest.TestCase):

  def test_page_blocks_are_normalized(self):
    bootstrap = """
import sys, types
class Page:
    rect = types.SimpleNamespace(width=100, height=200)
    def get_text(self, kind):
        return [(1, 2, 3, 4, 'first  line\\nsecond line')] if kind == 'blocks' else 'more than twenty-five characters'
    def get_images(self, **kwargs): return []
    def annots(self): return []
class Document(list):
    metadata = {}
sys.modules['fitz'] = types.SimpleNamespace(open=lambda path: Document([Page()]))
"""
    with tempfile.TemporaryDirectory() as directory:
      path = Path(directory) / "document.pdf"
      path.touch()
      result = subprocess.run(
          [sys.executable, "-c", bootstrap + tools._INSPECT_SCRIPT],
          input=json.dumps({"path": str(path), "page": 1}),
          capture_output=True, check=True, text=True,
      )
    self.assertIn("[1.0,2.0..3.0,4.0] first line second line", result.stdout)


class InspectZipTest(unittest.TestCase):

  def inspect(self, archive_path):
    result = subprocess.run(
        [sys.executable, "-c", tools._INSPECT_SCRIPT],
        input=json.dumps({"path": str(archive_path)}),
        capture_output=True,
        check=True,
        text=True,
    )
    return result.stdout

  def test_inspect_file_extracts_text_member_contents(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      archive_path = Path(temp_dir) / "submission.zip"
      with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("report.csv", "item,limit\nbeam,12.5 kN\n")
        archive.writestr("notes.md", "Verified calculation: 12.5 kN.")

      output = self.inspect(archive_path)

    self.assertIn("ARCHIVE MEMBER CONTENT PREVIEWS:", output)
    self.assertIn("beam,12.5 kN", output)
    self.assertIn("Verified calculation: 12.5 kN.", output)

  def test_listing_without_extractable_contents_is_explicitly_incomplete(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      archive_path = Path(temp_dir) / "images.zip"
      with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("drawing.bin", b"\x00\x01\x02")

      output = self.inspect(archive_path)

    self.assertIn("ARCHIVE CONTENT NOT INSPECTED", output)
    self.assertNotIn("ARCHIVE MEMBER CONTENT PREVIEWS:", output)


class InspectIfcTest(unittest.TestCase):

  @unittest.skipUnless(importlib.util.find_spec("ifcopenshell"), "needs ifcopenshell")
  def test_measures_world_geometry_and_distinguishes_touching_from_overlap(self):
    import ifcopenshell
    from ifcopenshell.api import run

    model = ifcopenshell.file(schema="IFC4")
    run("root.create_entity", model, ifc_class="IfcProject")
    unit = run("unit.add_si_unit", model, unit_type="LENGTHUNIT", prefix="MILLI")
    run("unit.assign_unit", model, units=[unit])
    context = run("context.add_context", model, context_type="Model")
    for name, x in (("Wall", 0), ("Flush", 2), ("Overlap", 1.997)):
      wall = run("root.create_entity", model, ifc_class="IfcWall", name=name)
      shape = run("geometry.add_wall_representation", model, context=context,
                  length=2, height=3, thickness=0.2)
      run("geometry.assign_representation", model, product=wall, representation=shape)
      run("geometry.edit_object_placement", model, product=wall, is_si=True,
          matrix=[[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    with tempfile.TemporaryDirectory() as directory:
      path = Path(directory) / "pairs.ifc"
      model.write(str(path))
      for name, expected, relation in (
          ("Flush", 0.0, "bounds touch"),
          ("Overlap", 0.003, "inspect the solids"),
      ):
        with self.subTest(name=name):
          output = subprocess.run(
              [sys.executable, "-c", tools._INSPECT_SCRIPT],
              input=json.dumps({"path": str(path), "ifc_elements": ["Wall", name]}),
              capture_output=True, check=True, text=True, timeout=30,
          ).stdout
          header, payload = output.split("\n", 1)
          self.assertIn("world geometry in metres", header)
          measured = json.loads(payload)
          self.assertAlmostEqual(measured["elements"][0]["size_xyz"][0], 2.0)
          self.assertAlmostEqual(measured["box_center_delta_xyz"][0], 2.0 - expected)
          self.assertAlmostEqual(measured["signed_box_overlap_xyz"][0], expected)
          self.assertIn(relation, measured["relationship"])


if __name__ == "__main__":
  unittest.main()
