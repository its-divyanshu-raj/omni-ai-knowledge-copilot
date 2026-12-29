"""Lesson 2: learn embeddings with a transparent local TF-IDF baseline."""
from collections import Counter
import math
import re

DOCUMENTS = [
    "Reset a forgotten password through the account portal.",
    "Contact IT support if the password reset fails.",
    "Submit your travel expenses with the receipt.",
    "The cafeteria serves lunch at noon.",
]


def words(text):
    return re.findall(r"\b\w+\b", text.lower())


class TextEmbedder:
    """Turn text into a TF-IDF vector using the same learned vocabulary."""

    def __init__(self, documents):
        term_sets = [set(words(doc)) for doc in documents]
        self.vocabulary = sorted(set().union(*term_sets))
        n = len(documents)
        self.idf = [
            1 + math.log((1 + n) / (1 + sum(term in ts for ts in term_sets)))
            for term in self.vocabulary
        ]

    def embed(self, text):
        counts = Counter(words(text))
        return [counts[term] * weight for term, weight in zip(self.vocabulary, self.idf)]


def cosine(a, b):
    """Similarity: 1 means the same direction; 0 means no shared direction."""
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (norm_a * norm_b)


def search(query, documents, k=2):
    embedder = TextEmbedder(documents)
    query_vector = embedder.embed(query)
    ranked = sorted(
        [(cosine(query_vector, embedder.embed(doc)), doc) for doc in documents],
        key=lambda item: item[0], reverse=True,
    )
    return [(similarity, doc) for similarity, doc in ranked if similarity > 0][:k]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="?", default="How do I reset my password?")
    args = parser.parse_args()
    embedder = TextEmbedder(DOCUMENTS)
    query_vector = embedder.embed(args.query)
    print("Mode: local TF-IDF vectors (not a neural semantic model)")
    print("Vocabulary size:", len(embedder.vocabulary))
    print("Query vector (nonzero entries):", {
        word: round(value, 2) for word, value in zip(embedder.vocabulary, query_vector) if value
    })
    print("\nTop matching documents:")
    results = search(args.query, DOCUMENTS)
    for score, doc in results:
        print(f"{score:.3f} | {doc}")
    if not results:
        print("No lexical matches.")
