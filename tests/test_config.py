import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scripts import config  # noqa: E402

ENV_PREFIXES = ("LLM_", "EMBED_", "ROUTER_", "SUMMARY_", "MEMORY_")


class ConfigTestCase(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        for key in list(os.environ):
            if key.startswith(ENV_PREFIXES):
                del os.environ[key]


class LlmConfigTests(ConfigTestCase):
    def test_defaults_to_local_ollama(self):
        cfg = config.resolve_llm_config()
        self.assertEqual(cfg.provider, "ollama")
        self.assertEqual(cfg.model, config.DEFAULT_OLLAMA_MODEL)
        self.assertIsNone(cfg.api_key)

    def test_explicit_openai_config(self):
        os.environ.update(
            LLM_PROVIDER="openai",
            LLM_MODEL="gpt-4o-mini",
            LLM_API_KEY="sk-test",
        )
        cfg = config.resolve_llm_config()
        self.assertEqual(cfg.provider, "openai")
        self.assertEqual(cfg.model, "gpt-4o-mini")
        self.assertEqual(cfg.api_key, "sk-test")

    def test_openrouter_alias_sets_base_url(self):
        os.environ.update(
            LLM_PROVIDER="openrouter",
            LLM_MODEL="meta-llama/llama-3.3-70b-instruct",
            LLM_API_KEY="sk-or-test",
        )
        cfg = config.resolve_llm_config()
        self.assertEqual(cfg.provider, "openai")
        self.assertEqual(cfg.base_url, "https://openrouter.ai/api/v1")

    def test_provider_inferred_from_anthropic_key(self):
        os.environ.update(
            LLM_MODEL="claude-3-5-haiku-latest",
            LLM_API_KEY="sk-ant-test",
        )
        cfg = config.resolve_llm_config()
        self.assertEqual(cfg.provider, "anthropic")

    def test_gemini_alias(self):
        os.environ.update(
            LLM_PROVIDER="gemini",
            LLM_MODEL="gemini-2.5-flash",
            LLM_API_KEY="AIza-test",
        )
        cfg = config.resolve_llm_config()
        self.assertEqual(cfg.provider, "google")

    def test_role_override_inherits_llm_defaults(self):
        os.environ.update(
            LLM_PROVIDER="openai",
            LLM_MODEL="gpt-4o-mini",
            LLM_API_KEY="sk-test",
            ROUTER_PROVIDER="groq",
            ROUTER_MODEL="llama-3.3-70b-versatile",
            ROUTER_API_KEY="gsk-test",
        )
        llm_cfg = config.resolve_llm_config()
        router_cfg = config.resolve_llm_config("router")
        self.assertEqual(llm_cfg.provider, "openai")
        self.assertEqual(router_cfg.provider, "openai")
        self.assertEqual(router_cfg.model, "llama-3.3-70b-versatile")
        self.assertEqual(router_cfg.base_url, "https://api.groq.com/openai/v1")

        summary_cfg = config.resolve_llm_config("summary")
        self.assertEqual(summary_cfg.provider, "openai")
        self.assertEqual(summary_cfg.model, "gpt-4o-mini")

    def test_missing_api_key_raises(self):
        os.environ.update(LLM_PROVIDER="openai", LLM_MODEL="gpt-4o-mini")
        with self.assertRaisesRegex(ValueError, "LLM_API_KEY"):
            config.resolve_llm_config()

    def test_missing_model_for_hosted_provider_raises(self):
        os.environ.update(LLM_PROVIDER="openai", LLM_API_KEY="sk-test")
        with self.assertRaisesRegex(ValueError, "LLM_MODEL"):
            config.resolve_llm_config()

    def test_unknown_provider_raises(self):
        os.environ.update(
            LLM_PROVIDER="not-a-provider",
            LLM_MODEL="some-model",
            LLM_API_KEY="key",
        )
        with self.assertRaisesRegex(ValueError, "Unsupported provider"):
            config.resolve_llm_config()


class EmbedConfigTests(ConfigTestCase):
    def test_defaults_to_ollama_nomic(self):
        cfg = config.resolve_embed_config()
        self.assertEqual(cfg.provider, "ollama")
        self.assertEqual(cfg.model, config.DEFAULT_OLLAMA_EMBED_MODEL)

    def test_inherits_openai_provider_when_configured(self):
        os.environ.update(
            LLM_PROVIDER="openai",
            LLM_MODEL="gpt-4o-mini",
            LLM_API_KEY="sk-test",
        )
        cfg = config.resolve_embed_config()
        self.assertEqual(cfg.provider, "openai")
        self.assertEqual(cfg.model, config.DEFAULT_OPENAI_EMBED_MODEL)
        self.assertEqual(cfg.api_key, "sk-test")

    def test_anthropic_falls_back_to_ollama_embeddings(self):
        os.environ.update(
            LLM_PROVIDER="anthropic",
            LLM_MODEL="claude-3-5-haiku-latest",
            LLM_API_KEY="sk-ant-test",
        )
        cfg = config.resolve_embed_config()
        self.assertEqual(cfg.provider, "ollama")

    def test_explicit_google_embeddings(self):
        os.environ.update(
            LLM_PROVIDER="openai",
            LLM_MODEL="gpt-4o-mini",
            LLM_API_KEY="sk-test",
            EMBED_PROVIDER="google",
            EMBED_MODEL="gemini-embedding-001",
            EMBED_API_KEY="AIza-test",
        )
        cfg = config.resolve_embed_config()
        self.assertEqual(cfg.provider, "google")
        self.assertEqual(cfg.model, "gemini-embedding-001")

    def test_custom_openai_compatible_endpoint_without_key(self):
        os.environ.update(
            LLM_PROVIDER="openai-compatible",
            LLM_MODEL="local-model",
            LLM_BASE_URL="http://localhost:8080/v1",
        )
        cfg = config.resolve_llm_config()
        self.assertEqual(cfg.provider, "openai")
        self.assertEqual(cfg.base_url, "http://localhost:8080/v1")


class MiscConfigTests(ConfigTestCase):
    def test_data_paths_are_absolute_under_project_root(self):
        self.assertTrue(config.DATA_DIR.is_absolute())
        self.assertEqual(config.DATA_DIR, config.PROJECT_ROOT / "data")
        self.assertEqual(config.INDEX_PATH, config.DATA_DIR / "index" / "handbook.faiss")

    def test_memory_token_limit_env_override(self):
        self.assertEqual(config.max_memory_tokens(), 300)
        os.environ["MEMORY_MAX_TOKENS"] = "500"
        self.assertEqual(config.max_memory_tokens(), 500)


if __name__ == "__main__":
    unittest.main()
