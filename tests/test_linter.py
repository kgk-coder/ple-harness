import unittest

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


if __name__ == "__main__":
  unittest.main()
