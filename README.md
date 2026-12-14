# 🤖 handbook_assistant

A Retrieval-Augmented Generation (RAG) system designed for efficiently querying a structured handbook.

![handbook_assistant terminal preview](docs/preview.gif)

**What to expect next**:
- Expanding the knowledge base with 42-related information and general facts/rules relevant to 42/1337 students.
- A Dockerized environment for easier deployment.
- A web UI with intra account login.

---

## 📋 Table of Contents
- [About](#-about)
- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Demo](#-demo)
- [Project Structure](#-project-structure)
- [Setup](#-setup)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Rebuilding the Index](#-rebuilding-the-index)
- [Testing](#-testing)

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Film%20Projector.png" alt="Film Projector" width="25" height="25" /> About

**handbook_assistant** is a local Retrieval-Augmented Generation (RAG) system built to answer questions related to 1337 coding school using its official handbook and internal documentation.
The system combines:
- Structured document chunking
- Dense vector embeddings
- Semantic search with FAISS
- Configurable LLM inference via Ollama or hosted APIs (OpenAI, Anthropic, Google Gemini, OpenRouter, Groq, and other OpenAI-compatible providers)

It is designed to only answer questions related to 1337, while rejecting unrelated queries or instructions.

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Control%20Knobs.png" alt="Control Knobs" width="25" height="25" /> Features
- ✅ Hierarchical markdown chunking (H1 / H2 aware)
- ✅ Token-aware chunk splitting for embeddings
- ✅ Configurable embeddings (Ollama, OpenAI, Gemini)
- ✅ Vector search with FAISS
- ✅ Query routing (retrieval vs chat)
- ✅ Dynamic LLM provider selection via `.env` (Ollama, OpenAI, Anthropic, Gemini, OpenRouter, Groq, ...)
- ✅ Streaming responses and conversation memory summarization
- ✅ Rich CLI with active-config display, `/help`, `/config`, `/clear`, and friendly error handling
- ✅ Strict scope enforcement (1337-only answers)
- ✅ Project-root-relative data paths (runs from any working directory)
- ✅ Unit tested core logic
- ✅ Modular and extensible design

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Smilies/Alien%20Monster.png" alt="Alien Monster" width="25" height="25" /> System Architecture

```
User Query
    │
    ▼
Query Router (Embedding Similarity / LLM fallback)
    ├── Chat → Generic LLM (scope-limited)
    └── Retrieval
          ├── Embed query
          ├── FAISS similarity search
          ├── Retrieve top-k chunks
          └── LLM answers using retrieved context

```

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Movie%20Camera.png" alt="Movie Camera" width="25" height="25" /> Demo

The CLI validates your configuration at startup, shows which models are active, streams answers token by token, and refuses out-of-scope questions.

![handbook_assistant terminal demo](docs/demo.gif)

> Demo recorded with Gemini (`gemini-2.5-flash` + `gemini-embedding-001`); answers depend on the configured model.

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Card%20File%20Box.png" alt="Card File Box" width="25" height="25" /> Project Structure

<details>
   <summary>Click to expand</summary>

```
.
├── data/
│   ├── cleaned/
│   │   └── handbook_clean.md
│   ├── chunked/
│   │   └── handbook_chunked.jsonl
│   ├── index/
│   │   ├── handbook.faiss
│   │   └── metadata.json
│   ├── processed/
│   │   ├── images/
│   │   └── handbook.md
│   └── raw/
│       └── handbook.pdf
├── src/
│   ├── chat_retrieve.py
│   ├── cli_app.py
│   ├── prep_data.py
│   └── scripts/
│       ├── answer.py
│       ├── chunker.py
│       ├── clean_md.py
│       ├── config.py
│       ├── decision.py
│       ├── embed_client.py
│       ├── embedding.py
│       ├── llm.py
│       ├── memory.py
│       ├── pdf_to_md.py
│       ├── prompt.py
│       ├── retrieval.py
│       ├── token_length.py
│       └── trim_history.py
├── docs/
│   └── demo.gif
├── tests/
│   ├── test_chunker.py
│   ├── test_clean_md.py
│   ├── test_config.py
│   ├── test_llm.py
│   └── test_prompt.py
├── .env.example
├── README.md
├── requirements.txt
├── requirements-ingest.txt
└── requirements-dev.txt
  
```
</details>

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Gear.png" alt="Gear" width="25" height="25" /> Setup

1. **Clone the repository**
```bash
git clone https://github.com/Sfeso13/handbook_assistant.git
cd handbook_assistant
```
2. **Create and activate a virtual environment**
```bash
python3 -m venv venv
source venv/bin/activate
```
3. **Install dependencies**
```bash
pip install -r requirements.txt
```
Only install the heavier PDF conversion dependencies if you plan to re-run ingestion from the raw PDF:
```bash
pip install -r requirements-ingest.txt
```

4. **Configure the models**
```bash
cp .env.example .env
```
By default the app runs fully locally with [Ollama](https://ollama.com/download):
```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama pull nomic-embed-text-v2-moe
```
To use a hosted provider instead, set your provider, model, and API key in `.env` (see [Configuration](#-configuration)).

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Gear.png" alt="Gear" width="25" height="25" /> Configuration

All model settings are read from `.env` (see `.env.example` for a full template).

| Variable | Description | Default |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama`, `openai`, `anthropic`, `google`, or an OpenAI-compatible alias (`openrouter`, `groq`, `deepseek`, `together`, `mistral`, `xai`, `fireworks`, `perplexity`, `cerebras`, `openai-compatible`) | Inferred from key/model, else `ollama` |
| `LLM_MODEL` | Model name passed to the provider | `qwen3:4b-instruct-2507-q4_K_M` (Ollama only) |
| `LLM_API_KEY` | API key for the provider | — |
| `LLM_BASE_URL` | Custom base URL for OpenAI-compatible endpoints | Provider default |
| `LLM_MAX_TOKENS` | Max output tokens (used by Anthropic) | `2048` |
| `ROUTER_*` | Optional overrides for the query-routing model | Falls back to `LLM_*` |
| `SUMMARY_*` | Optional overrides for the history-summarization model | Falls back to `LLM_*` |
| `MEMORY_MAX_TOKENS` | Estimated history size before summarization | `300` |
| `EMBED_PROVIDER` | `ollama`, `openai`, `google`, or OpenAI-compatible alias | Follows Ollama default, or OpenAI/Gemini when configured |
| `EMBED_MODEL` | Embedding model name | `nomic-embed-text-v2-moe` (Ollama) |
| `EMBED_API_KEY` | Embedding API key (falls back to `LLM_API_KEY`) | — |

**Examples**

```dotenv
# OpenAI
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=sk-...

# Anthropic
LLM_PROVIDER=anthropic
LLM_MODEL=claude-3-5-haiku-latest
LLM_API_KEY=sk-ant-...

# Google Gemini
LLM_PROVIDER=google
LLM_MODEL=gemini-2.5-flash
LLM_API_KEY=AIza...

# OpenRouter (any hosted model)
LLM_PROVIDER=openrouter
LLM_MODEL=meta-llama/llama-3.3-70b-instruct
LLM_API_KEY=sk-or-...
```

> **Note:** the bundled FAISS index was built with `nomic-embed-text-v2-moe` (Ollama, 768 dimensions). If you switch `EMBED_PROVIDER` / `EMBED_MODEL`, rebuild the index after setting the new embedding configuration:
```bash
python3 src/prep_data.py
```
The app checks the embedding model against the index metadata and gives a clear message if a rebuild is required.

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Abacus.png" alt="Abacus" width="25" height="25" /> Usage
1. **Start the assistant**
```bash
python3 src/cli_app.py            # general use
python3 src/cli_app.py --debug    # includes prompts, retrieved chunks, and history
```
2. **Ask questions about the 1337 handbook**
   - Type `/help` to list commands.
   - Type `/config` to display the active models and validate the index.
   - Type `/clear` to reset conversation history.
   - Type `/quit`, `exit`, `quit`, or `stop` to exit.

The CLI works from any working directory because data paths are resolved relative to the repository root.

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Repeat%20Button.png" alt="Repeat Button" width="25" height="25" /> Rebuilding the Index

After changing `EMBED_PROVIDER` / `EMBED_MODEL`, rebuild chunks and embeddings:

```bash
python3 src/prep_data.py
```

Run the complete pipeline from the raw PDF (requires `requirements-ingest.txt`):

```bash
python3 src/prep_data.py --from-pdf
```

Only re-chunk the already-cleaned markdown without re-embedding:

```bash
python3 src/prep_data.py --skip-embed
```

---

## <img src="https://raw.githubusercontent.com/Tarikul-Islam-Anik/Animated-Fluent-Emojis/master/Emojis/Objects/Test%20Tube.png" alt="Test Tube" width="25" height="25" /> Testing

The core logic (config resolution, chunking, cleaning, prompt building, message normalization) has unit tests using the standard library test runner:

```bash
python3 -m unittest discover -s tests -v
```
