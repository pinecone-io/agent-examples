# Agent guide

Every Pinecone call lives in `pinecone_search.py` and `agent_tool.py`. Every Postgres call lives in `postgres_search.py`. `PINECONE_API_KEY` must be set for anything except the tests.

## Setup

```bash
uv sync
```

## Run

```bash
uv run python compare.py
```

## Test

```bash
uv run ruff check .
uv run pytest
```

The tests download the dataset on first run and need no API key.

## Teardown

```bash
uv run python -c "from pinecone import Pinecone; Pinecone().indexes.delete(name='company-docs')"
rm -rf .pgdata data
```
