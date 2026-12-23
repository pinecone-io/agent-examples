# Agent examples

Working code for problems developers hit when they build AI agents, using [Pinecone Database](https://docs.pinecone.io/). Each folder is a self-contained example with its own README and Python project. Clone the repo and run any one of them on its own.

## Available examples

| Example | What it shows |
|---|---|
| [agent-memory-with-pinecone](agent-memory-with-pinecone/) | A support agent forgets returning customers. Reloading the last 20 messages brought back none of 100 facts customers mentioned in earlier sessions. Recalling by meaning from each customer's own Pinecone namespace brought back 71, in about 95 tokens of prompt. |
| [search-company-docs-with-pinecone](search-company-docs-with-pinecone/) | An agent answering from help documents. On 642 questions from a public dataset, Postgres full-text search put the right document in the top 5 for 447, and only 159 when the query required every word. Pinecone's search by meaning found 537. |
| [customer-isolated-agent-search](customer-isolated-agent-search/) | An agent that searches each customer's files and can't reach another customer's. Eight requests aimed at another customer's files returned none of them, because the tool is bound to the signed-in customer's namespace. |

## Contributing

Built something with Pinecone for an agent, or want us to build an example? Open an issue. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache 2.0. See [LICENSE](LICENSE).
