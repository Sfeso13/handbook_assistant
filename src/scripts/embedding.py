import json
from dataclasses import replace

import faiss
import numpy as np

from scripts.config import INDEX_PATH, METADATA_PATH, resolve_embed_config
from scripts.embed_client import embed_documents


def embed(chunks, model=None):
    config = resolve_embed_config()
    if model:
        config = replace(config, model=model)

    texts = [c["content"] for c in chunks]
    vectors = embed_documents(texts, model=config.model)

    embeddings_np = np.array(vectors, dtype="float32")
    dim = embeddings_np.shape[1]

    index = faiss.IndexFlatIP(dim)
    index.add(embeddings_np)

    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_PATH))

    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "embed_provider": config.provider,
                "embed_model": config.model,
                "dimension": dim,
                "chunks": chunks
            },
            f,
            ensure_ascii=False,
            indent=2
        )
