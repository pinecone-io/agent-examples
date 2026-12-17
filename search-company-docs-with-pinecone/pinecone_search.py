"""Pinecone search over the same passages: by meaning, by keyword (BM25), and both merged with reciprocal rank fusion.

One text field is embedded for search by meaning and indexed for full-text search. Pinecone embeds the
text on write and on search (integrated embedding).
"""
import os
import time

from pinecone import NotFoundError, Pinecone, RateLimitError, SchemaBuilder

INDEX = os.environ.get("DOCS_INDEX", "company-docs")
NAMESPACE = "docs"
BATCH = 96


def connect(index_name=INDEX):
    pc = Pinecone(source_tag="pinecone_examples:usecase:agent_doc_search")  # reads PINECONE_API_KEY
    if not pc.indexes.exists(name=index_name):
        schema = (
            SchemaBuilder()
            .add_string_field("text", full_text_search={"language": "en"}, embed={})
            .build()
        )
        pc.indexes.create(name=index_name, schema=schema)
        while not pc.indexes.describe(name=index_name).status.ready:
            time.sleep(2)
    return pc.index(name=index_name)


class PineconeDocs:
    def __init__(self, index=None):
        self.index = index or connect()

    def load(self, chunks):
        for i in range(0, len(chunks), BATCH):
            batch = [
                {"_id": c["id"], "text": f'{c["title"]}\n\n{c["body"]}', "doc_id": c["doc_id"], "title": c["title"]}
                for c in chunks[i:i + BATCH]
            ]
            for attempt in range(8):
                try:
                    self.index.documents.upsert(namespace=NAMESPACE, documents=batch)
                    break
                except RateLimitError:
                    time.sleep(min(60, 5 * 2 ** attempt))  # embedding is capped per minute on Starter
            else:
                raise RuntimeError(f"upsert kept hitting the rate limit at batch {i // BATCH}")

    def count(self):
        try:
            return getattr(self.index.namespaces.describe(name=NAMESPACE), "record_count", 0) or 0
        except NotFoundError:
            return 0  # the namespace appears once its first write is indexed

    def reset(self):
        """Empty the namespace, for when the passages change."""
        if self.count():
            self.index.namespaces.delete(name=NAMESPACE)
            while self.count():
                time.sleep(3)

    def _search(self, kind, question, k):
        res = self.index.documents.search(
            namespace=NAMESPACE,
            top_k=k,
            score_by=[{"type": kind, "fields": ["text"], "query": question}],
            include_fields=["doc_id"],
        )
        return [{"id": m.id, "doc_id": m.doc_id} for m in res.matches]

    def search(self, question, how="meaning", k=5):
        if how == "meaning":
            return self._search("embed", question, k)
        if how == "keyword":
            return self._search("text", question, k)
        # hybrid: merge the two rankings with reciprocal rank fusion
        scores, docs = {}, {}
        for hits in (self._search("embed", question, 20), self._search("text", question, 20)):
            for rank, h in enumerate(hits):
                scores[h["id"]] = scores.get(h["id"], 0) + 1 / (60 + rank + 1)
                docs[h["id"]] = h
        best = sorted(scores, key=scores.get, reverse=True)[:k]
        return [docs[i] for i in best]

    def delete(self):
        Pinecone().indexes.delete(name=INDEX)
