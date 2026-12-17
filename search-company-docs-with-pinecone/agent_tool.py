"""A search tool for an agent. Give the model this definition, then run search_docs() when it calls the tool."""
from pinecone_search import PineconeDocs

TOOL = {
    "name": "search_docs",
    "description": (
        "Search the company's help documents. Use it before answering any question about our policies, "
        "products, or procedures. Pass the user's question in their own words."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "What to look for, in plain language"}},
        "required": ["query"],
    },
}

_docs = None


def search_docs(query, k=5):
    """Return the top passages as text the model can cite, each with the document it came from."""
    global _docs
    _docs = _docs or PineconeDocs()
    res = _docs.index.documents.search(
        namespace="docs",
        top_k=k,
        score_by=[{"type": "embed", "fields": ["text"], "query": query}],
        include_fields=["text", "title"],
    )
    return "\n\n".join(f"[{m.title}]\n{m.text}" for m in res.matches)
