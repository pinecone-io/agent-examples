"""Postgres full-text search, written the two ways coding agents wrote it when asked to add document search.

any_words: match documents containing any word of the question, ranked by ts_rank, titles weighted above body text.
all_words: websearch_to_tsquery, which requires every word, ranked by ts_rank_cd.

Runs a local Postgres from the pgserver package. No Docker or install is needed.
"""
import os

import pgserver
import psycopg

PGDATA = os.path.join(os.path.dirname(__file__), ".pgdata")

ANY_WORDS = """
WITH q AS (SELECT replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery AS terms)
SELECT id, doc_id FROM chunks, q
WHERE search @@ q.terms
ORDER BY ts_rank(search, q.terms, 1) DESC
LIMIT %(k)s
"""

ALL_WORDS = """
WITH q AS (SELECT websearch_to_tsquery('english', %(q)s) AS terms)
SELECT id, doc_id FROM chunks, q
WHERE search @@ q.terms
ORDER BY ts_rank_cd(search, q.terms) DESC
LIMIT %(k)s
"""


class Postgres:
    def __init__(self):
        self.server = pgserver.get_server(PGDATA, cleanup_mode=None)
        self.conn = psycopg.connect(self.server.get_uri(), autocommit=True)

    def load(self, chunks):
        with self.conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS chunks")
            cur.execute("""
                CREATE TABLE chunks (
                  id text PRIMARY KEY, doc_id text, title text, body text,
                  search tsvector GENERATED ALWAYS AS (
                    setweight(to_tsvector('english', title), 'A') ||
                    setweight(to_tsvector('english', body), 'B')
                  ) STORED
                )""")
            with cur.copy("COPY chunks (id, doc_id, title, body) FROM STDIN") as copy:
                for c in chunks:
                    copy.write_row((c["id"], c["doc_id"], c["title"], c["body"]))
            cur.execute("CREATE INDEX ON chunks USING gin (search)")

    def search(self, question, how="any_words", k=5):
        sql = ANY_WORDS if how == "any_words" else ALL_WORDS
        with self.conn.cursor() as cur:
            cur.execute(sql, {"q": question, "k": k})
            return [{"id": r[0], "doc_id": r[1]} for r in cur.fetchall()]
