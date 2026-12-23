import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import tools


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


if __name__ == "__main__":
  unittest.main()
