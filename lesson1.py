"""OMNI Knowledge Copilot — Lesson 1: tokens and context budgets."""
import argparse
import re


def make_counter(exact=False):
    """Use actual BPE tokenization when requested; otherwise teach with an estimate."""
    if exact:
        import tiktoken
        encoder = tiktoken.get_encoding("o200k_base")
        return lambda text: len(encoder.encode(text, disallowed_special=()))
    return lambda text: len(re.findall(r"\w+|[^\w\s]", text))


def build_context(system, question, chunks, window, reserve, count):
    """Keep whole chunks in priority order and reserve space for the response."""
    if not 0 < reserve < window:
        raise ValueError("Response reserve must be smaller than the context window.")
    budget = window - reserve
    base = f"Instructions: {system}\nQuestion: {question}\nSources:\n"
    if count(base) > budget:
        raise ValueError("Instructions and question already exceed the input budget.")

    prompt = base
    included, skipped = [], []
    for index, chunk in enumerate(chunks, 1):
        candidate = prompt + f"[{index}] {chunk}\n"
        if count(candidate) <= budget:
            prompt = candidate
            included.append(index)
        else:
            skipped.append(index)
    return prompt, included, skipped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", type=int, default=90)
    parser.add_argument("--reserve", type=int, default=25)
    parser.add_argument("--exact", action="store_true")
    args = parser.parse_args()
    count = make_counter(args.exact)
    chunks = [
        "An employee can reset a forgotten password through the self-service portal.",
        "If the reset fails, contact IT support with your ticket number.",
        "Never share passwords or one-time codes with another person.",
        "The cafeteria serves lunch between noon and two in the afternoon.",
    ]
    prompt, included, skipped = build_context(
        "Answer only from the sources. Cite their numbers.",
        "How do I reset my password?",
        chunks, args.window, args.reserve, count,
    )
    print("Counting mode:", "o200k_base BPE" if args.exact else "approximate word/punctuation units")
    print(f"Teaching window: {args.window}; response reserve: {args.reserve}")
    print(f"Input budget: {args.window - args.reserve}; prompt count: {count(prompt)}")
    print("Sources included:", included, "| skipped:", skipped)
    print("\n" + prompt)


if __name__ == "__main__":
    main()
