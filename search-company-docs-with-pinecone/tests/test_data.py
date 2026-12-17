from data import chunks, documents, questions


def test_corpus_and_questions():
    docs = documents()
    qs = questions()
    assert len(docs) == 488
    assert len(qs) > 600
    ids = {d["doc_id"] for d in docs}
    assert all(q["doc_id"] in ids for q in qs)


def test_chunks_stay_under_limit_and_keep_their_document():
    docs = documents()
    parts = chunks(docs)
    assert max(len(p["body"]) for p in parts) <= 1000
    assert {p["doc_id"] for p in parts} == {d["doc_id"] for d in docs}
