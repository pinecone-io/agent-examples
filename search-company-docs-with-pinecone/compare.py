"""Score five ways to search the same help documents on real questions.

For each question, a method counts as finding the answer when a passage from the labeled document is in its top 5.

    uv run python compare.py
"""
import argparse
import json
import time

from data import chunks, documents, questions
from pinecone_search import PineconeDocs
from postgres_search import Postgres

METHODS = [
    ("postgres", "any_words", "Postgres full-text, any word"),
    ("postgres", "all_words", "Postgres full-text, every word"),
    ("pinecone", "keyword", "Pinecone keyword (BM25)"),
    ("pinecone", "meaning", "Pinecone by meaning"),
    ("pinecone", "hybrid", "Pinecone hybrid"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--limit", type=int, default=0, help="score only the first N questions")
    ap.add_argument("--out", default="results.json")
    a = ap.parse_args()

    docs = documents()
    passages = chunks(docs)
    qs = questions()[: a.limit or None]
    print(f"{len(docs)} documents, {len(passages)} passages, {len(qs)} questions")

    pg = Postgres()
    pg.load(passages)
    pc = PineconeDocs()
    if pc.count() != len(passages):
        print("loading passages into Pinecone (a few minutes on the Starter plan)")
        pc.reset()
        pc.load(passages)
        while pc.count() < len(passages):
            time.sleep(5)
        time.sleep(10)  # the count is eventually consistent; search can lag it

    engines = {"postgres": pg, "pinecone": pc}
    rows = []
    for q in qs:
        row = {"question": q["question"], "doc_id": q["doc_id"]}
        for engine, how, _ in METHODS:
            hits = engines[engine].search(q["question"], how=how, k=a.k)
            row[f"{engine}_{how}_found"] = any(h["doc_id"] == q["doc_id"] for h in hits)
            row[f"{engine}_{how}_empty"] = not hits
        rows.append(row)

    summary = {}
    print(f"\n{'method':34} {'answer in top ' + str(a.k):>16} {'no results':>11}")
    for engine, how, label in METHODS:
        found = sum(r[f"{engine}_{how}_found"] for r in rows)
        empty = sum(r[f"{engine}_{how}_empty"] for r in rows)
        summary[label] = {"found": found, "empty": empty, "questions": len(rows)}
        print(f"{label:34} {found:>7} of {len(rows):<6} {empty:>11}")
    with open(a.out, "w") as fh:
        json.dump({"k": a.k, "summary": summary, "rows": rows}, fh, indent=1)


if __name__ == "__main__":
    main()
