import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scripts.prompt import build_prompt  # noqa: E402


class PromptTests(unittest.TestCase):
    def test_builds_prompt_with_context_and_history(self):
        history = [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello"},
        ]
        chunks = [
            {"content": "Rule one."},
            {"content": "Rule two."},
        ]
        messages = build_prompt(
            query="What are the rules?",
            system="System prompt",
            chunks=chunks,
            history=history,
        )

        self.assertEqual(messages[0], {"role": "system", "content": "System prompt"})
        self.assertEqual(messages[1], {"role": "user", "content": "Hi"})
        self.assertEqual(messages[2], {"role": "assistant", "content": "Hello"})
        self.assertEqual(messages[-1]["role"], "user")
        self.assertIn("[1] Rule one.", messages[-1]["content"])
        self.assertIn("[2] Rule two.", messages[-1]["content"])
        self.assertIn("Question:\nWhat are the rules?", messages[-1]["content"])

    def test_builds_prompt_without_context_or_history(self):
        messages = build_prompt(query="Hello", system="System prompt")
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[1]["role"], "user")
        self.assertIn("Hello", messages[1]["content"])
        self.assertNotIn("[1]", messages[1]["content"])


if __name__ == "__main__":
    unittest.main()
