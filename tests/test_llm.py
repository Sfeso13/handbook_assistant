import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scripts.llm import _merge_consecutive, _split_system  # noqa: E402


class LlmMessageTests(unittest.TestCase):
    def test_split_system_separates_system_prompt(self):
        messages = [
            {"role": "system", "content": "Sys one"},
            {"role": "system", "content": "Sys two"},
            {"role": "user", "content": "Hello"},
        ]
        system, conversation = _split_system(messages)
        self.assertEqual(system, "Sys one\n\nSys two")
        self.assertEqual(conversation, [{"role": "user", "content": "Hello"}])

    def test_merge_consecutive_messages(self):
        messages = [
            {"role": "assistant", "content": "Summary"},
            {"role": "assistant", "content": "More"},
            {"role": "user", "content": "Question"},
        ]
        merged = _merge_consecutive(messages, "assistant")
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged[0]["role"], "assistant")
        self.assertEqual(merged[0]["content"], "Summary\n\nMore")
        self.assertEqual(merged[1], {"role": "user", "content": "Question"})

    def test_merge_maps_assistant_to_provider_role(self):
        messages = [
            {"role": "assistant", "content": "Summary"},
            {"role": "user", "content": "Question"},
        ]
        merged = _merge_consecutive(messages, "model")
        self.assertEqual([m["role"] for m in merged], ["model", "user"])


if __name__ == "__main__":
    unittest.main()
