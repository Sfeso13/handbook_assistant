from scripts.embed_client import embed_query
from scripts.llm import chat
import numpy as np


def normalize(v):
    v = np.asarray(v, dtype="float32")
    norm = np.linalg.norm(v)
    return v / norm if norm else v


def cosine(a, b):
    return float(np.dot(a, b))


def llm_decide(query):
    system = """You classify user intent. The system you are working on is created to answer queries about official handbook rules and policies as well as the life in a coding school called '1337'.

If the question requires factual information about the school and its systems, official handbook rules or policies, output:
RETRIEVAL

Otherwise output:
CHAT
"""

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": query},
    ]
    response = chat(messages, role="router")
    return "retrieval" if "retrieval" in response.strip().lower() else "chat"


def route_query(query, model=None):
    """Decide whether the query needs retrieval or not."""
    retrieval_intent = normalize(
        embed_query(
            "Questions about 1337 coding school, official rules, policies, procedures, requirements or overall enquiries about the life in 1337 campus",
            model=model,
        )
    )
    chat_intent = normalize(
        embed_query(
            "Greetings, Casual conversation, explanations, summaries, or general discussion",
            model=model,
        )
    )
    query_embed = normalize(embed_query(query, model=model))

    s_retrieve = cosine(query_embed, retrieval_intent)
    s_chat = cosine(query_embed, chat_intent)

    margin = abs(s_retrieve - s_chat)

    if margin > 0.15:
        return "retrieval" if s_retrieve > s_chat else "chat"
    return llm_decide(query)
