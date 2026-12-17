# Agent guide

Every Pinecone call lives in `memory.py`. `PINECONE_API_KEY` must be set for anything except the tests.

## Setup

```bash
uv sync
```

## Run

```bash
uv run python compare.py --customers 20
```

## Test

```bash
uv run ruff check .
uv run pytest
```

The tests need no API key. They check that the synthetic histories are the same on every run and that every customer has five planted facts.

## Teardown

```bash
uv run python -c "from pinecone import Pinecone; Pinecone().indexes.delete(name='agent-memory')"
```
