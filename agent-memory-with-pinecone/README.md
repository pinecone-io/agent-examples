# Give a support agent memory across conversations

Because every language-model call starts stateless, a support agent only remembers whatever your application puts back into the prompt, forcing returning customers to repeat their setup every time.

This example stores each customer's messages in their own [Pinecone](https://docs.pinecone.io/) namespace and, before every reply, recalls the ones closest in meaning to the new question. It also measures that against the two usual fixes on synthetic support histories with facts planted early.

## Quickstart

You need Python 3.10 or later, [uv](https://docs.astral.sh/uv/), and a Pinecone API key. The free Starter plan is enough.

```bash
git clone https://github.com/pinecone-io/agent-examples.git
cd agent-examples/agent-memory-with-pinecone
export PINECONE_API_KEY="YOUR_API_KEY"
uv run python compare.py --customers 20
```

The first run creates an index named `agent-memory`, writes each customer into a dedicated namespace, and deletes those namespaces when finished (about two minutes end to end).

## Results

Twenty customers, 30 support sessions each, five facts planted in the first third of every history. One question per fact, worded so it shares few words with the fact. A fact counts as found when it reaches the prompt.

```text
method                  fact in prompt   median history in prompt
last 20 messages          0 of 100          about 240 tokens
whole history           100 of 100          about 2,200 tokens
Pinecone recall, top 8   71 of 100          about 95 tokens
```

With 300 sessions for each of five customers (`--customers 5 --sessions 300`), the whole history grows to about 21,750 tokens a turn. Recall found 20 of 25 facts in about 104 tokens. Every fact recall found came back as the top result. Raw results are in [`results/`](results/).

Token counts are characters divided by four, an approximation. The routine messages repeat from a small set, which makes a planted fact stand out more than it would in a real support history. Expect lower recall on your own data, and measure it the same way.

## What recall misses

Each customer's five facts come from a set of eight. Six of the eight came back for every question about them. Two never did. Both need a step of reasoning rather than a match in meaning:

- "Where can our data be stored?" has to connect to "we have to keep all customer data in the EU".
- "Is the new inbox layout going to work for everyone?" has to connect to "two of our agents use screen readers".

For constraints that should shape every answer (data location, accessibility, sign-in restrictions), store them as notes and load them on every turn alongside what recall returns.

## How it's built

- `memory.py`: `remember()`, `recall()`, and `forget()`. One namespace per customer; Pinecone embeds the text on write and on search ([integrated embedding](https://docs.pinecone.io/guides/get-started/quickstart)).
- `history.py`: the synthetic histories, from templates and a fixed seed. Every run is the same.
- `compare.py`: loads each customer, asks the questions, and scores the three approaches.

Each namespace is [stored separately](https://docs.pinecone.io/guides/data/implement-multitenancy), every search reads only the namespace you pass in, and deleting a namespace removes everything stored for that customer. The Starter plan allows 100 namespaces per index.

## Remix this example with agents

To add memory to your own agent, clone the repo and give your coding agent this prompt:

```text
Read README.md and memory.py in agent-memory-with-pinecone. In my project, find where the agent
builds its prompt for each reply. Store each customer message with remember(), keyed by the
customer ID from sign-in. Add what recall() returns to the prompt as background. Keep the
current conversation in the prompt as it is now.
```

## Clean up

Delete the index when you're done:

```python
from pinecone import Pinecone
Pinecone().indexes.delete(name="agent-memory")
```
