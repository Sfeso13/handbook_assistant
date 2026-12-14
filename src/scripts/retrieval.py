import json

import faiss
import numpy as np

from scripts.config import INDEX_PATH, METADATA_PATH, resolve_embed_config
from scripts.embed_client import embed_query


def load_metadata():
    with open(METADATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def validate_index_config():
    """Check that the bundled index exists and matches the embedding config."""
    if not INDEX_PATH.exists() or not METADATA_PATH.exists():
        raise RuntimeError(
            f"Vector index not found at {INDEX_PATH}. "
            "Build it with 'python3 src/prep_data.py'."
        )

    meta = load_metadata()
    config = resolve_embed_config()
    index_model = meta.get("embed_model")
    if index_model and index_model != config.model:
        raise RuntimeError(
            f"Embedding model mismatch: the index was built with '{index_model}', "
            f"but the current embedding model is '{config.model}'. "
            f"Set EMBED_MODEL={index_model} or rebuild the index with "
            f"'python3 src/prep_data.py'."
        )
    return meta


def retrieve(query, model=None, k=5):
    if not INDEX_PATH.exists() or not METADATA_PATH.exists():
        raise RuntimeError(
            f"Vector index not found at {INDEX_PATH}. "
            "Build it with 'python3 src/prep_data.py'."
        )

    index = faiss.read_index(str(INDEX_PATH))
    meta = load_metadata()
    chunks = meta["chunks"]

    config = resolve_embed_config()
    active_model = model or config.model
    index_model = meta.get("embed_model")
    if index_model and index_model != active_model:
        raise RuntimeError(
            f"Embedding model mismatch: the index was built with '{index_model}', "
            f"but the current embedding model is '{active_model}'. "
            f"Set EMBED_MODEL={index_model} or rebuild the index with "
            f"'python3 src/prep_data.py'."
        )

    embedding = embed_query(query, model=active_model)
    index_dim = meta.get("dimension", index.d)
    if len(embedding) != index_dim:
        raise RuntimeError(
            f"Embedding dimension mismatch: the index expects {index_dim} dimensions, "
            f"but '{active_model}' returned {len(embedding)}. "
            f"Rebuild the index with 'python3 src/prep_data.py'."
        )

    query_vec = np.array([embedding], dtype="float32")
    D, I = index.search(query_vec, k)

    retrieved_chunks = []
    for score, idx in zip(D[0], I[0]):
        if idx < 0:
            continue
        chunk = chunks[idx].copy()
        chunk["score"] = float(score)
        retrieved_chunks.append(chunk)

    return retrieved_chunks
