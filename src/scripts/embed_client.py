"""Unified embedding client across providers.

Supported providers: ``ollama``, ``openai`` (and OpenAI-compatible APIs), and
``google``. Nomic models on Ollama keep their task prefixes so the existing
index remains compatible.
"""

from __future__ import annotations

from dataclasses import replace

from scripts.config import EmbedConfig, resolve_embed_config


def _is_nomic(config: EmbedConfig) -> bool:
    return "nomic" in config.model.lower()


def _embed_documents(config: EmbedConfig, texts: list[str]) -> list[list[float]]:
    if config.provider == "ollama":
        from ollama import embeddings

        prefix = "search_document : " if _is_nomic(config) else ""
        vectors = []
        for text in texts:
            response = embeddings(model=config.model, prompt=prefix + text)
            vectors.append(response["embedding"])
        return vectors

    if config.provider == "openai":
        from openai import OpenAI

        client = OpenAI(api_key=config.api_key or "not-needed", base_url=config.base_url)
        vectors: list[list[float]] = []
        for start in range(0, len(texts), config.batch_size):
            batch = texts[start : start + config.batch_size]
            response = client.embeddings.create(model=config.model, input=batch)
            vectors.extend(item.embedding for item in sorted(response.data, key=lambda x: x.index))
        return vectors

    if config.provider == "google":
        from google import genai

        client = genai.Client(api_key=config.api_key)
        vectors = []
        for start in range(0, len(texts), config.batch_size):
            batch = texts[start : start + config.batch_size]
            response = client.models.embed_content(model=config.model, contents=batch)
            vectors.extend(embedding.values for embedding in response.embeddings)
        return vectors

    raise ValueError(f"Unsupported embedding provider: {config.provider}")


def _embed_query(config: EmbedConfig, text: str) -> list[float]:
    if config.provider == "ollama":
        from ollama import embeddings

        prefix = "search_query: " if _is_nomic(config) else ""
        response = embeddings(model=config.model, prompt=prefix + text)
        return response["embedding"]

    return _embed_documents(config, [text])[0]


def embed_documents(texts: list[str], *, model: str | None = None) -> list[list[float]]:
    config = resolve_embed_config()
    if model:
        config = replace(config, model=model)
    return _embed_documents(config, texts)


def embed_query(text: str, *, model: str | None = None) -> list[float]:
    config = resolve_embed_config()
    if model:
        config = replace(config, model=model)
    return _embed_query(config, text)
