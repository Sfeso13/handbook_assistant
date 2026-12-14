import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scripts.clean_md import clean_file, clean_markdown, normalize_headers  # noqa: E402


class CleanMarkdownTests(unittest.TestCase):
    def test_removes_page_image_refs_and_collapses_newlines(self):
        raw = "Intro\n\n\n\n![](_page_3_Picture_2.jpeg)\n\n\nBody"
        cleaned = clean_markdown(raw)
        self.assertNotIn("_page_3_Picture_2", cleaned)
        self.assertNotIn("\n\n\n", cleaned)
        self.assertEqual(cleaned, "Intro\nBody")

    def test_normalizes_numeric_and_alpha_headings(self):
        md = "1. Main Section\n\na. Subsection\n\n# **2. Other**\n\n# **b. Sub**"
        normalized = normalize_headers(md)
        self.assertIn("## 1. Main Section", normalized)
        self.assertIn("### a. Subsection", normalized)
        self.assertIn("## **2. Other**", normalized)
        self.assertIn("### **b. Sub**", normalized)

    def test_clean_file_writes_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / "raw.md"
            output_path = Path(tmp) / "out" / "clean.md"
            input_path.write_text("1. Rules\n\n\n\nText", encoding="utf-8")

            result = clean_file(input_path, output_path)

            self.assertEqual(result, output_path)
            content = output_path.read_text(encoding="utf-8")
            self.assertIn("## 1. Rules", content)
            self.assertNotIn("\n\n\n", content)


if __name__ == "__main__":
    unittest.main()
