from scripts.config import max_memory_tokens
from scripts.trim_history import trim_history
from scripts.token_length import calculate_tokens


def update_history(history, query, response, MAX_MEMORY_TOKENS=None, model=None):
    mem = history

    mem.append({"role": "user", "content": query})
    mem.append({"role": "assistant", "content": response})

    if MAX_MEMORY_TOKENS is None:
        MAX_MEMORY_TOKENS = max_memory_tokens()

    if calculate_tokens(mem) >= MAX_MEMORY_TOKENS:
        mem = trim_history(mem, model)

    return mem
