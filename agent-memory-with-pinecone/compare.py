"""Compare three ways a support agent can remember earlier conversations.

  recent: load the last RECENT messages into the prompt (the usual first fix)
  full:   load the customer's whole history into the prompt
  recall: search the customer's Pinecone namespace for the K messages closest to the question

For each planted fact we check whether it reaches the prompt. We also count how much text the prompt carries.
Token counts are approximate (characters / 4).

    uv run python compare.py --customers 20
"""
import argparse
import json
import statistics
import time

from pinecone import NotFoundError

from history import customer_history
from memory import Memory

RECENT = 20
K = 8


def tokens(items):
    return sum(len(i["text"]) for i in items) // 4


def wait_for(memory, namespace, expected, timeout=180):
    start = time.time()
    while time.time() - start < timeout:
        try:
            desc = memory.index.namespaces.describe(name=namespace)
            if (getattr(desc, "record_count", 0) or 0) >= expected:
                return
        except NotFoundError:
            pass  # the namespace appears once its first write is indexed
        time.sleep(3)
    raise TimeoutError(f"{namespace} did not reach {expected} documents in {timeout}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--customers", type=int, default=20)
    ap.add_argument("--sessions", type=int, default=30, help="support sessions per customer")
    ap.add_argument("--out", default="results.json")
    ap.add_argument("--keep", action="store_true", help="keep the namespaces afterwards")
    a = ap.parse_args()

    memory = Memory()
    rows = []
    for c in range(a.customers):
        ns = f"demo-customer-{c}"
        messages, questions = customer_history(c, sessions=a.sessions)
        memory.remember(ns, messages)
        wait_for(memory, ns, len(messages))
        time.sleep(5)  # the count is eventually consistent; search can lag it by a few seconds
        recent = messages[-RECENT:]
        for q in questions:
            hits = memory.recall(ns, q["question"], k=K)
            rows.append({
                "customer": c,
                "question": q["question"],
                "history_messages": len(messages),
                "recent_has_fact": any(m["text"] == q["fact"] for m in recent),
                "full_has_fact": True,
                "recall_has_fact": any(h["text"] == q["fact"] for h in hits),
                "recall_rank": next((i + 1 for i, h in enumerate(hits) if h["text"] == q["fact"]), None),
                "tokens_recent": tokens(recent),
                "tokens_full": tokens(messages),
                "tokens_recall": tokens(hits),
            })
        if not a.keep:
            memory.forget(ns)

    n = len(rows)
    summary = {
        "customers": a.customers,
        "sessions": a.sessions,
        "questions": n,
        "recent_window": RECENT,
        "recall_k": K,
        "found": {
            "recent": sum(r["recent_has_fact"] for r in rows) / n,
            "full": 1.0,
            "recall": sum(r["recall_has_fact"] for r in rows) / n,
        },
        "median_tokens": {
            "recent": statistics.median(r["tokens_recent"] for r in rows),
            "full": statistics.median(r["tokens_full"] for r in rows),
            "recall": statistics.median(r["tokens_recall"] for r in rows),
        },
        "median_history_messages": statistics.median(r["history_messages"] for r in rows),
    }
    with open(a.out, "w") as fh:
        json.dump({"summary": summary, "rows": rows}, fh, indent=1)

    print(f"{n} questions about facts from early sessions, {a.customers} customers, {a.sessions} sessions each")
    print(f"{'method':8} {'fact in prompt':>15} {'median tokens':>14}")
    for m in ("recent", "full", "recall"):
        print(f"{m:8} {summary['found'][m]:>14.0%} {summary['median_tokens'][m]:>14,.0f}")


if __name__ == "__main__":
    main()
