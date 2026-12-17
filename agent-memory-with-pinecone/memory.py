"""Long-term memory for a support agent: one Pinecone namespace per customer.

remember() stores a message or a fact, recall() finds the ones that matter for the current question,
forget() deletes everything about one customer. Pinecone embeds the text on write and on search
(integrated embedding). There is no separate embedding API to call.
"""
import os
import time
import uuid

from pinecone import Pinecone, SchemaBuilder

INDEX = os.environ.get("MEMORY_INDEX", "agent-memory")
BATCH = 96  # documents per upsert on an index with an embed field


def connect(index_name=INDEX):
    pc = Pinecone(source_tag="pinecone_examples:usecase:agent_memory")  # reads PINECONE_API_KEY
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


class Memory:
    def __init__(self, index=None):
        self.index = index or connect()

    def remember(self, customer_id, items):
        """items: dicts with text, plus any of session, role, kind. Returns the stored ids."""
        docs = []
        for item in items:
            doc = {"_id": item.get("id") or str(uuid.uuid4()), "text": item["text"]}
            for key in ("session", "role", "kind"):
                if key in item:
                    doc[key] = item[key]
            docs.append(doc)
        for i in range(0, len(docs), BATCH):
            self.index.documents.upsert(namespace=customer_id, documents=docs[i:i + BATCH])
        return [d["_id"] for d in docs]

    def recall(self, customer_id, question, k=8):
        """The k stored items closest in meaning to the question, from this customer's namespace only."""
        res = self.index.documents.search(
            namespace=customer_id,
            top_k=k,
            score_by=[{"type": "embed", "fields": ["text"], "query": question}],
            include_fields=["text", "session", "role"],
        )
        return [{"id": m.id, "score": m.score, "text": m.text, "session": getattr(m, "session", None)}
                for m in res.matches]

    def forget(self, customer_id):
        self.index.namespaces.delete(name=customer_id)
