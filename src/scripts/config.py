"""Environment-driven configuration for LLM and embedding providers.

All settings are read from environment variables (a project-root ``.env`` file
is loaded automatically). See ``.env.example`` for the available options.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

# Data paths are resolved from the project root so the app works from any cwd.
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
CLEANED_DATA_DIR = DATA_DIR / "cleaned"
CHUNKED_DATA_DIR = DATA_DIR / "chunked"
INDEX_DIR = DATA_DIR / "index"

HANDBOOK_PDF = RAW_DATA_DIR / "handbook.pdf"
HANDBOOK_MD = PROCESSED_DATA_DIR / "handbook.md"
HANDBOOK_CLEAN_MD = CLEANED_DATA_DIR / "handbook_clean.md"
HANDBOOK_CHUNKED = CHUNKED_DATA_DIR / "handbook_chunked.jsonl"
INDEX_PATH = INDEX_DIR / "handbook.faiss"
METADATA_PATH = INDEX_DIR / "metadata.json"

DEFAULT_OLLAMA_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
DEFAULT_OLLAMA_EMBED_MODEL = "nomic-embed-text-v2-moe"
DEFAULT_OPENAI_EMBED_MODEL = "text-embedding-3-small"
DEFAULT_GOOGLE_EMBED_MODEL = "gemini-embedding-001"

# Provider names that speak the OpenAI chat-completions/embeddings API.
OPENAI_COMPATIBLE_PROVIDERS = {
    "openai": None,
    "openai-compatible": None,
    "openai_compatible": None,
    "openrouter": "https://openrouter.ai/api/v1",
    "groq": "https://api.groq.com/openai/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "together": "https://api.together.xyz/v1",
    "mistral": "https://api.mistral.ai/v1",
    "xai": "https://api.x.ai/v1",
    "fireworks": "https://api.fireworks.ai/inference/v1",
    "perplexity": "https://api.perplexity.ai",
    "cerebras": "https://api.cerebras.ai/v1",
}

PROVIDER_ALIASES = {
    "claude": "anthropic",
    "gemini": "google",
    "google-genai": "google",
}


@dataclass(frozen=True)
class ModelConfig:
    provider: str  # canonical: ollama | openai | anthropic | google
    model: str
    api_key: str | None = None
    base_url: str | None = None
    max_tokens: int = 2048


@dataclass(frozen=True)
class EmbedConfig:
    provider: str  # canonical: ollama | openai | google
    model: str
    api_key: str | None = None
    base_url: str | None = None
    batch_size: int = 64


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip()


def _canonicalize_provider(provider: str, base_url: str | None) -> tuple[str, str | None]:
    """Map a provider name/alias to (canonical_provider, base_url)."""
    name = provider.strip().lower()

    if name in OPENAI_COMPATIBLE_PROVIDERS:
        default_base = OPENAI_COMPATIBLE_PROVIDERS[name]
        return "openai", base_url or default_base

    name = PROVIDER_ALIASES.get(name, name)
    if name in {"ollama", "openai", "anthropic", "google"}:
        return name, base_url

    supported = sorted(
        {"ollama", "openai", "anthropic", "google", *OPENAI_COMPATIBLE_PROVIDERS, *PROVIDER_ALIASES}
    )
    raise ValueError(
        f"Unsupported provider '{provider}'. Supported providers: {', '.join(supported)}."
    )


def _infer_provider(model: str | None, api_key: str | None) -> str:
    """Best-effort provider inference when *_PROVIDER is not set."""
    if not api_key:
        return "ollama"

    model_name = (model or "").lower()
    if api_key.startswith("sk-ant-") or model_name.startswith("claude"):
        return "anthropic"
    if api_key.startswith("AIza") or model_name.startswith("gemini"):
        return "google"
    return "openai"


def _require_api_key(provider: str, api_key: str | None, base_url: str | None, prefix: str) -> str | None:
    if provider == "ollama":
        return None
    if not api_key and not base_url:
        raise ValueError(
            f"{prefix}_API_KEY is not set. Add it to your .env file "
            f"(or LLM_API_KEY for shared configuration), "
            f"or use provider 'ollama' for local models."
        )
    return api_key


def resolve_llm_config(role: str = "llm") -> ModelConfig:
    """Resolve a chat model configuration.

    ``role`` is one of ``llm`` (main assistant), ``router`` (intent
    classification), or ``summary`` (history summarization). Role-specific
    variables such as ``ROUTER_MODEL`` override the ``LLM_*`` defaults.
    """
    prefix = role.upper()
    if role.lower() == "llm":
        def get(key: str) -> str | None:
            return _env(f"LLM_{key}")
    else:
        def get(key: str) -> str | None:
            value = _env(f"{prefix}_{key}")
            return value if value is not None else _env(f"LLM_{key}")

    provider_raw = get("PROVIDER")
    model = get("MODEL")
    api_key = get("API_KEY")
    base_url = get("BASE_URL")

    if provider_raw:
        provider, base_url = _canonicalize_provider(provider_raw, base_url)
    else:
        provider, base_url = _canonicalize_provider(
            _infer_provider(model, api_key), base_url
        )

    if not model:
        if provider == "ollama":
            model = DEFAULT_OLLAMA_MODEL
        else:
            raise ValueError(
                f"LLM_MODEL is not set. Specify the model name to use with provider "
                f"'{provider}' (e.g. LLM_MODEL=gpt-4o-mini) in your .env file."
            )

    api_key = _require_api_key(provider, api_key, base_url, prefix)

    max_tokens = int(_env("LLM_MAX_TOKENS", "2048"))
    return ModelConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        base_url=base_url,
        max_tokens=max_tokens,
    )


def resolve_embed_config() -> EmbedConfig:
    """Resolve embedding model configuration.

    Embeddings default to Ollama for backwards compatibility with the bundled
    index. If an OpenAI or Google LLM API key is configured and no ``EMBED_*``
    variables are set, the embedding provider follows the LLM provider.
    """
    provider_raw = _env("EMBED_PROVIDER")
    model = _env("EMBED_MODEL")
    api_key = _env("EMBED_API_KEY")
    base_url = _env("EMBED_BASE_URL")

    llm_provider_raw = _env("LLM_PROVIDER")
    llm_api_key = _env("LLM_API_KEY")
    llm_model = _env("LLM_MODEL")

    llm_base_url = _env("LLM_BASE_URL")
    if provider_raw:
        provider, base_url = _canonicalize_provider(provider_raw, base_url)
    elif api_key or model:
        inferred = _infer_provider(model, api_key or llm_api_key)
        provider, base_url = _canonicalize_provider(inferred, base_url)
    elif llm_api_key:
        llm_provider_name = (llm_provider_raw or "").strip().lower()
        canonical, resolved_base = _canonicalize_provider(
            llm_provider_raw or _infer_provider(llm_model, llm_api_key),
            base_url or llm_base_url,
        )
        if canonical in {"openai", "google"} and (
            not llm_provider_raw
            or llm_provider_name in {"openai", "gemini", "google", "google-genai"}
        ):
            provider = canonical
            base_url = base_url or resolved_base
        else:
            provider = "ollama"
    else:
        provider = "ollama"

    if provider == "anthropic":
        provider = "ollama"

    if not api_key and provider in {"openai", "google"}:
        api_key = llm_api_key
    if not base_url and provider == "openai":
        base_url = llm_base_url

    if not model:
        if provider == "ollama":
            model = DEFAULT_OLLAMA_EMBED_MODEL
        elif provider == "openai":
            model = DEFAULT_OPENAI_EMBED_MODEL
        elif provider == "google":
            model = DEFAULT_GOOGLE_EMBED_MODEL

    api_key = _require_api_key(provider, api_key, base_url, "EMBED")
    batch_size = int(_env("EMBED_BATCH_SIZE", "64"))
    return EmbedConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        base_url=base_url,
        batch_size=batch_size,
    )


def max_memory_tokens() -> int:
    return int(_env("MEMORY_MAX_TOKENS", "300"))
