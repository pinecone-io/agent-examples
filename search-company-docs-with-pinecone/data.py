"""MultiDoc2Dial: 488 help-center documents from four US agencies, with real questions labeled by the document that answers them.

Each question is the opening line a person typed in a conversation about one document. Released by IBM under Apache 2.0:
https://doc2dial.github.io/multidoc2dial/
"""
import io
import json
import os
import urllib.request
import zipfile

URL = "https://doc2dial.github.io/multidoc2dial/file/multidoc2dial.zip"
CACHE = os.path.join(os.path.dirname(__file__), "data")
CHUNK_CHARS = 1000


def _files():
    os.makedirs(CACHE, exist_ok=True)
    docs = os.path.join(CACHE, "multidoc2dial_doc.json")
    dials = os.path.join(CACHE, "multidoc2dial_dial_validation.json")
    if not (os.path.exists(docs) and os.path.exists(dials)):
        with urllib.request.urlopen(URL) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
        for name, path in ((
            "multidoc2dial/multidoc2dial_doc.json", docs), ("multidoc2dial/multidoc2dial_dial_validation.json", dials)):
            with z.open(name) as src, open(path, "wb") as dst:
                dst.write(src.read())
    return docs, dials


def documents():
    path, _ = _files()
    with open(path) as fh:
        data = json.load(fh)["doc_data"]
    return [
        {"doc_id": doc_id, "title": d["title"].split("#")[0].strip(), "domain": domain, "text": d["doc_text"]}
        for domain, docs in data.items()
        for doc_id, d in docs.items()
    ]


def questions():
    """The first thing the user said in each validation conversation, with the document it was about."""
    _, path = _files()
    seen, out = set(), []
    with open(path) as fh:
        dial_data = json.load(fh)["dial_data"]
    for domain, dials in dial_data.items():
        for dial in dials:
            turn = next((t for t in dial["turns"] if t["role"] == "user" and t["references"]), None)
            if not turn:
                continue
            text = " ".join(turn["utterance"].split())
            key = text.lower()
            if key in seen:
                continue
            seen.add(key)
            out.append({"question": text, "doc_id": turn["references"][0]["doc_id"], "domain": domain})
    return out


def _pieces(text, size):
    """Lines, with any line longer than `size` split at sentence ends."""
    for line in text.split("\n"):
        line = " ".join(line.split())
        if len(line) <= size:
            if line:
                yield line
            continue
        sentence = ""
        for word in line.split(" "):
            if sentence and len(sentence) + len(word) + 1 > size:
                yield sentence
                sentence = ""
            sentence = f"{sentence} {word}".strip()
            if word.endswith((".", "?", "!")):
                yield sentence
                sentence = ""
        if sentence:
            yield sentence


def chunks(docs, size=CHUNK_CHARS):
    """Split each document into passages of up to `size` characters, breaking at line and sentence ends."""
    out = []
    for i, d in enumerate(docs):
        parts, cur = [], ""
        for line in _pieces(d["text"], size):
            if cur and len(cur) + len(line) + 1 > size:
                parts.append(cur)
                cur = ""
            cur = f"{cur} {line}".strip()
        if cur:
            parts.append(cur)
        for j, body in enumerate(parts):
            out.append({"id": f"d{i}-c{j}", "doc_id": d["doc_id"], "title": d["title"], "body": body})
    return out
