"""PDF statements are read by the agent, not by a script."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.intake.extract import PDF_NOT_SCRIPTED, extract_rows  # noqa: E402


class PdfStatementTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.pdf = Path(self.folder.name) / "statement.pdf"
        self.pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")

    def tearDown(self):
        self.folder.cleanup()

    def test_extract_refuses_pdf_and_points_to_the_skill(self):
        with self.assertRaises(ValueError) as caught:
            extract_rows(str(self.pdf), {})
        self.assertIn("Extract the PDF yourself", str(caught.exception))

    def test_extract_cli_reports_refusal_as_issue(self):
        run = subprocess.run([sys.executable, str(ROOT / "scripts/intake/extract.py"),
                              "--file", str(self.pdf), "--mapping", "{}"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout)["issues"], [PDF_NOT_SCRIPTED])

    def test_inspect_does_not_read_pdf(self):
        run = subprocess.run([sys.executable, str(ROOT / "scripts/intake/inspect_statement.py"),
                              "--file", str(self.pdf)], capture_output=True, text=True, check=True)
        result = json.loads(run.stdout)
        self.assertEqual(result["type"], "pdf")
        self.assertEqual(result["note"], PDF_NOT_SCRIPTED)
        self.assertNotIn("sample_rows", result)

    def test_no_pdf_statement_reader_remains(self):
        self.assertFalse((ROOT / "scripts/intake/pdf_lines.py").exists())
        for name in ("extract.py", "inspect_statement.py"):
            self.assertNotIn("import pdfplumber", (ROOT / "scripts/intake" / name).read_text())


if __name__ == "__main__":
    unittest.main()
