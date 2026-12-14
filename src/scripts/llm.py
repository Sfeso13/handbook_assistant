"""Unified chat completion client across LLM providers.

Supported providers:
- ``ollama``: local models, no API key required
- ``openai`` (and OpenAI-compatible providers such as OpenRouter, Groq,
  DeepSeek, Together, Mistral, xAI, Fireworks, Perplexity, Cerebras)
- ``anthropic``
- ``google`` (Gemini)
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

from scripts.config import ModelConfig, resolve_llm_config


def chat(
    messages: list[dict],
    *,
    model: str | None = None,
    role: str = "llm",
    stream: bool = False,
) -> str | Iterator[str]:
    """Generate a chat response.

    Returns an iterator of text chunks when ``stream=True``, otherwise the
    full response as a string.
    """
    config = resolve_llm_config(role)
    if model:
        config = replace(config, model=model)

    if config.provider == "ollama":
        return _ollama_chat(config, messages, stream)
    if config.provider == "openai":
        return _openai_chat(config, messages, stream)
    if config.provider == "anthropic":
        return _anthropic_chat(config, messages, stream)
    if config.provider == "google":
        return _google_chat(config, messages, stream)

    raise ValueError(f"Unsupported LLM provider: {config.provider}")


def _ollama_chat(config: ModelConfig, messages: list[dict], stream: bool):
    from ollama import chat as ollama_chat

    response = ollama_chat(model=config.model, messages=messages, stream=stream)
    if not stream:
        return response["message"]["content"] or ""

    def generate() -> Iterator[str]:
        for chunk in response:
            content = chunk["message"]["content"]
            if content:
                yield content

    return generate()


def _openai_chat(config: ModelConfig, messages: list[dict], stream: bool):
    from openai import OpenAI

    client = OpenAI(api_key=config.api_key or "not-needed", base_url=config.base_url)
    if not stream:
        response = client.chat.completions.create(
            model=config.model,
            messages=messages,
            stream=False,
        )
        return response.choices[0].message.content or ""

    def generate() -> Iterator[str]:
        # Create the stream inside the generator so the client stays alive.
        response = client.chat.completions.create(
            model=config.model,
            messages=messages,
            stream=True,
        )
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                yield content

    return generate()


def _split_system(messages: list[dict]) -> tuple[str | None, list[dict]]:
    system_parts = []
    conversation = []
    for msg in messages:
        if msg["role"] == "system":
            system_parts.append(msg["content"])
        else:
            conversation.append({"role": msg["role"], "content": msg["content"]})
    system = "\n\n".join(system_parts) if system_parts else None
    return system, conversation


def _merge_consecutive(messages: list[dict], assistant_role: str) -> list[dict]:
    merged: list[dict] = []
    for msg in messages:
        role = assistant_role if msg["role"] == "assistant" else "user"
        if merged and merged[-1]["role"] == role:
            merged[-1]["content"] += "\n\n" + msg["content"]
        else:
            merged.append({"role": role, "content": msg["content"]})
    return merged


def _anthropic_chat(config: ModelConfig, messages: list[dict], stream: bool):
    import anthropic

    client = anthropic.Anthropic(api_key=config.api_key)
    system, conversation = _split_system(messages)
    conversation = _merge_consecutive(conversation, "assistant")

    # Anthropic requires the conversation to start with a user message.
    if not conversation:
        conversation = [{"role": "user", "content": ""}]
    elif conversation[0]["role"] != "user":
        conversation.insert(0, {"role": "user", "content": "(Conversation summary)"})

    kwargs = {
        "model": config.model,
        "max_tokens": config.max_tokens,
        "messages": conversation,
    }
    if system:
        kwargs["system"] = system

    if not stream:
        response = client.messages.create(**kwargs)
        return "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )

    def generate() -> Iterator[str]:
        # Create the stream inside the generator so the client stays alive.
        with client.messages.stream(**kwargs) as response_stream:
            for text in response_stream.text_stream:
                yield text

    return generate()


def _google_chat(config: ModelConfig, messages: list[dict], stream: bool):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=config.api_key)
    system, conversation = _split_system(messages)
    conversation = _merge_consecutive(conversation, "model")

    if not conversation:
        conversation = [{"role": "user", "content": ""}]
    elif conversation[0]["role"] != "user":
        conversation.insert(0, {"role": "user", "content": "(Conversation summary)"})

    contents = [
        types.Content(
            role="user" if msg["role"] == "user" else "model",
            parts=[types.Part(text=msg["content"])],
        )
        for msg in conversation
    ]

    kwargs = {"model": config.model, "contents": contents}
    if system:
        kwargs["config"] = types.GenerateContentConfig(system_instruction=system)

    if not stream:
        response = client.models.generate_content(**kwargs)
        return response.text or ""

    def generate() -> Iterator[str]:
        # Create the stream inside the generator so the client stays alive.
        response_stream = client.models.generate_content_stream(**kwargs)
        for chunk in response_stream:
            text = getattr(chunk, "text", None)
            if text:
                yield text

    return generate()
