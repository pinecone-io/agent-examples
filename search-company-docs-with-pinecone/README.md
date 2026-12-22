# Let an agent search your company's documents

An agent that answers from your help docs is only as good as the search behind it. Teams whose data already sits in Postgres usually start with Postgres full-text search. This example scores two standard Postgres full-text queries against Pinecone on 642 real questions, then gives you the search tool to hand your agent.

## Quickstart

You need Python 3.10 to 3.12, [uv](https://docs.astral.sh/uv/), and a Pinecone API key. The free Starter plan is enough. Postgres runs locally from the `pgserver` package. There's nothing else to install.

```bash
git clone https://github.com/pinecone-io/agent-examples.git
cd agent-examples/search-company-docs-with-pinecone
export PINECONE_API_KEY="YOUR_API_KEY"
uv run python compare.py
```

The first run downloads the dataset (7 MB) and loads 2,929 passages into an index named `company-docs`. Loading takes about two and a half minutes on the Starter plan, which caps how many tokens it embeds per minute. Later runs reuse the index.

## The data

[MultiDoc2Dial](https://doc2dial.github.io/multidoc2dial/) from IBM (Apache 2.0): 488 help-center documents from the DMV, Social Security, Veterans Affairs, and Federal Student Aid. Each question is the first thing a person typed in a conversation about one document, labeled with that document. People wrote them in their own words, such as "My insurance ended so what should i do", which the DMV answers in a page titled "Top 5 DMV Mistakes and How to Avoid Them".

## Results

A method finds the answer when a passage from the labeled document is in its top 5.

```text
method                            answer in top 5   no results
Postgres full-text, any word        447 of 642            0
Postgres full-text, every word      159 of 642          402
Pinecone keyword (BM25)             455 of 642            1
Pinecone by meaning                 537 of 642            0
Pinecone hybrid                     530 of 642            0
```

The two Postgres rows test the two standard ways to write a Postgres full-text query. One matches any word of the question (`plainto_tsquery` with its terms joined by OR, ranked by `ts_rank`). The other uses `websearch_to_tsquery`, which requires every word and returned nothing for 402 of the questions. Both weight titles above body text.

Search by meaning found the answer for 109 questions that the better Postgres query missed, such as "I happen to own a Chinese driver license, can I use it" (answered by "Resources for non US citizens"). Postgres found 19 that search by meaning missed, mostly queries anchored on exact program names like "I'm here for plus loan info?" (answered by "Parent PLUS Loans"). Other misses were too vague for any search engine, such as "how do I apply?". On this dataset, merging both rankings (hybrid) scored slightly under search by meaning alone; test both on your own questions before choosing a default. Raw results are in [`results/top5.json`](results/top5.json).

Each question is labeled with one document, though a few could be answered by more than one. That lowers every row by the same rule.

## Give it to your agent

`agent_tool.py` has a tool definition and the function behind it. Add `TOOL` to the tools you pass your model. When the model calls `search_docs`, run the function and send the passages back. The [knowledge retrieval agent guide](https://docs.pinecone.io/guides/agents/build-a-knowledge-agent) shows the full loop with Claude or OpenAI.

## How it's built

- `data.py` downloads MultiDoc2Dial, picks the questions, and splits documents into passages of up to 1,000 characters.
- `postgres_search.py` loads the passages into a local Postgres with a weighted `tsvector` column and a GIN index, then runs both queries.
- `pinecone_search.py` loads the same passages into a Pinecone index with one text field that is embedded for search by meaning and indexed for keyword search. Hybrid merges the two rankings with reciprocal rank fusion.
- `compare.py` asks every question five ways and scores them.

## Remix this example with agents

```text
Read README.md and agent_tool.py in search-company-docs-with-pinecone. In my project, find the
documents the agent should answer from. Load them into Pinecone the way pinecone_search.py does,
then add search_docs as a tool the agent calls before answering.
```

## Clean up

```bash
uv run python -c "from pinecone import Pinecone; Pinecone().indexes.delete(name='company-docs')"
rm -rf .pgdata data
```
