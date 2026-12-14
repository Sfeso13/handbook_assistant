from scripts.llm import chat


def generate(prompt, model=None, stream=False, role="llm"):
    """Generate an answer using the configured LLM provider.

    ``role`` selects the model configuration (e.g. ``llm``, ``router``,
    ``summary``). When ``stream=True`` an iterator of text chunks is returned.
    """
    return chat(prompt, model=model, stream=stream, role=role)
