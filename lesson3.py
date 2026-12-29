"""Lesson 3: persistent vector search using SQLite and cosine similarity."""
import argparse
import json
import sqlite3
from lesson2 import TextEmbedder, DOCUMENTS, cosine


class VectorStore:
    """A small, exact-search vector store; no hosted service required."""

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.create_function(
            "similarity", 2,
            lambda stored, query: cosine(json.loads(stored), json.loads(query)),
        )
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY,
                chunk TEXT NOT NULL,
                vector TEXT NOT NULL
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS index_metadata (
                key TEXT PRIMARY KEY, value TEXT NOT NULL
            )
        """)
        self.db.commit()

    def index(self, documents, metadata=None):
        """Rebuild the index in one transaction using a shared vocabulary."""
        if not documents:
            raise ValueError("Provide at least one document.")
        embedder = TextEmbedder(documents)
        with self.db:
            self.db.execute("DELETE FROM documents")
            self.db.executemany(
                "INSERT INTO documents(id, chunk, vector) VALUES (?, ?, ?)",
                [(i, doc, json.dumps(embedder.embed(doc))) for i, doc in enumerate(documents, 1)],
            )
            self.db.execute(
                "INSERT OR REPLACE INTO index_metadata VALUES (?, ?)",
                ("embedder", json.dumps({"vocabulary": embedder.vocabulary, "idf": embedder.idf})),
            )

            if metadata is not None:
                self.db.execute(
                    "INSERT OR REPLACE INTO index_metadata VALUES (?, ?)",
                    ("workspace", json.dumps(metadata)),
                )

    def search(self, query, k=2):
        if k < 1:
            raise ValueError("k must be positive.")
        row = self.db.execute(
            "SELECT value FROM index_metadata WHERE key = ?", ("embedder",)
        ).fetchone()
        if row is None:
            return []
        # Reuse the original vector coordinate system, even after restarting.
        metadata = json.loads(row[0])
        embedder = TextEmbedder([])
        embedder.vocabulary = metadata["vocabulary"]
        embedder.idf = metadata["idf"]
        vector = json.dumps(embedder.embed(query))
        return self.db.execute("""
            SELECT id, chunk, similarity(vector, ?) AS score
            FROM documents WHERE similarity(vector, ?) > 0
            ORDER BY score DESC, id LIMIT ?
        """, (vector, vector, k)).fetchall()

    def close(self):
        self.db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="?", default="reset password")
    parser.add_argument("--db", default="knowledge.db")
    parser.add_argument("--index", action="store_true", help="Index the example documents.")
    args = parser.parse_args()
    store = VectorStore(args.db)
    try:
        if args.index:
            store.index(DOCUMENTS)
            print(f"Indexed {len(DOCUMENTS)} passages into {args.db}.")
        results = store.search(args.query)
        print(f"Query: {args.query}")
        for doc_id, chunk, score in results:
            print(f"ID {doc_id} | similarity {score:.3f} | {chunk}")
        if not results:
            print("No matching indexed passages. Use --index if this database is new.")
    finally:
        store.close()
