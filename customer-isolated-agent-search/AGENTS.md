# Agent guide

Every Pinecone call lives in `tools.py`. `PINECONE_API_KEY` must be set for the demo, not for the tests.

## Setup

```bash
uv sync
```

## Run

```bash
uv run python demo.py
```

## Test

```bash
uv run ruff check .
uv run pytest
```

## Rules to keep

- The search tool's schema has only `query`. Never add a customer or tenant field the model can fill in.
- Bind the search function to a customer with `search_tool_for()` using the ID from your auth, once per session.

## Teardown

```bash
uv run python -c "from pinecone import Pinecone; Pinecone().indexes.delete(name='customer-files')"
```
