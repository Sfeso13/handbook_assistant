def calculate_tokens(prompt):
    """Rough token estimate (words * 1.3) requiring no tokenizer download."""
    prompt = str(prompt)
    return len(prompt.split()) * 1.3
