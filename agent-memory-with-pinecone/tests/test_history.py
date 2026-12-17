from history import customer_history


def test_same_history_every_run():
    assert customer_history(3) == customer_history(3)


def test_five_facts_planted_early():
    for c in range(20):
        messages, questions = customer_history(c)
        facts = [m for m in messages if m.get("kind") == "fact"]
        assert len(facts) == 5
        assert len(questions) == 5
        assert all(m["session"] < 10 for m in facts)


def test_recent_window_holds_no_fact():
    for c in range(20):
        messages, _ = customer_history(c)
        assert not any(m.get("kind") == "fact" for m in messages[-20:])
