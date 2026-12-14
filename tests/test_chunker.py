import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scripts.chunker import (  # noqa: E402
    chunk_markdown,
    split_large_paragraph,
    split_section_text,
)


class ChunkerTests(unittest.TestCase):
    def test_split_large_paragraph_preserves_words(self):
        text = " ".join(f"w{i}" for i in range(25))
        chunks = split_large_paragraph(text, max_tokens=13)
        self.assertEqual(" ".join(chunks).split(), text.split())
        for chunk in chunks:
            self.assertLessEqual(len(chunk.split()), 10)

    def test_split_section_text_keeps_under_limit(self):
        paragraphs = [f"Paragraph {i} " + ("word " * 10) for i in range(4)]
        text = "\n\n".join(paragraphs)
        chunks = split_section_text(text, max_tokens=40)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk.split()) * 1.3, 40 + 1e-6)

    def test_chunk_markdown_extracts_heading_paths(self):
        md = (
            "# Handbook\n\n"
            "## Rules\n\n"
            "Be respectful.\n\n"
            "Help others.\n\n"
            "## Evaluation\n\n"
            "Peer evaluations matter.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            input_path = Path(tmp) / "handbook.md"
            output_path = Path(tmp) / "nested" / "chunks.jsonl"
            input_path.write_text(md, encoding="utf-8")

            chunks = chunk_markdown(input_path, output_path)

            self.assertTrue(output_path.exists())
            lines = output_path.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), len(chunks))
            parsed = [json.loads(line) for line in lines]
            self.assertEqual(parsed[0]["path"], ["Handbook", "Rules"])
            self.assertIn("Be respectful.", parsed[0]["content"])
            self.assertEqual(parsed[-1]["path"], ["Handbook", "Evaluation"])
            self.assertIn("Peer evaluations matter.", parsed[-1]["content"])


if __name__ == "__main__":
    unittest.main()
