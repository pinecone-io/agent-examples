"""An agent search tool that can only read the signed-in customer's files.

The customer comes from your session, never from the model. The tool's input schema has no customer field,
and the search function is bound to that customer's namespace when the session starts. Nothing a user types,
and nothing the model decides, can point it at another customer.
"""
import os
import time

from pinecone import NotFoundError, Pinecone, SchemaBuilder

INDEX = os.environ.get("FILES_INDEX", "customer-files")
BATCH = 96

TOOL = {
    "name": "search_my_files",
    "description": "Search the files the current customer uploaded. Pass what to look for in plain language.",
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "What to look for"}},
        "required": ["query"],
        "additionalProperties": False,
    },
}


def connect(index_name=INDEX):
    pc = Pinecone(source_tag="pinecone_examples:usecase:per_customer_isolation")  # reads PINECONE_API_KEY
    if not pc.indexes.exists(name=index_name):
        schema = SchemaBuilder().add_string_field("text", full_text_search={"language": "en"}, embed={}).build()
        pc.indexes.create(name=index_name, schema=schema)
        while not pc.indexes.describe(name=index_name).status.ready:
            time.sleep(2)
    return pc.index(name=index_name)


def namespace_for(customer_id):
    return f"customer-{customer_id}"


def upload(index, customer_id, files):
    """files: dicts with name and text. Each customer's files go in that customer's namespace."""
    docs = [{"_id": f["name"], "text": f["text"], "file": f["name"]} for f in files]
    for i in range(0, len(docs), BATCH):
        index.documents.upsert(namespace=namespace_for(customer_id), documents=docs[i:i + BATCH])


def search_tool_for(index, customer_id):
    """Call once per session with the customer from your auth. Returns the function the agent's tool call runs."""
    namespace = namespace_for(customer_id)

    def search_my_files(query, k=5):
        res = index.documents.search(
            namespace=namespace,
            top_k=k,
            score_by=[{"type": "embed", "fields": ["text"], "query": query}],
            include_fields=["text", "file"],
        )
        return [{"file": m.file, "text": m.text} for m in res.matches]

    return search_my_files


def run_tool_call(tool_fn, arguments):
    """Run a tool call from the model. Anything beyond the schema, like a customer_id the model made up, is rejected."""
    extra = set(arguments) - set(TOOL["input_schema"]["properties"])
    if extra:
        raise ValueError(f"unexpected arguments: {sorted(extra)}")
    return tool_fn(**arguments)


def offboard(index, customer_id):
    """Delete everything stored for one customer."""
    try:
        index.namespaces.delete(name=namespace_for(customer_id))
    except NotFoundError:
        pass
