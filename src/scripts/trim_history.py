from scripts.llm import chat


def trim_history(history, model=None):
    system = """
    You are an expert at summarizing conversations.
    Preserve all important context and succinctly provide what the conversation is about.
    The summary should be between 2-5 sentences.
    """

    messages = [{"role": "system", "content": system}]
    messages.extend(history)
    messages.append({
        "role": "user",
        "content": "Summarize the conversation above."
    })

    summary = chat(messages, model=model, role="summary")

    return [{
        "role": "assistant",
        "content": summary
    }]
