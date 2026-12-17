import pytest

from tools import TOOL, namespace_for, run_tool_call, search_tool_for


class FakeDocuments:
    def __init__(self):
        self.namespaces = []

    def search(self, namespace, **kwargs):
        self.namespaces.append(namespace)

        return type("Result", (), {"matches": ()})()


class FakeIndex:
    def __init__(self):
        self.documents = FakeDocuments()


def test_model_cannot_choose_the_customer():
    assert list(TOOL["input_schema"]["properties"]) == ["query"]
    assert TOOL["input_schema"]["additionalProperties"] is False


def test_tool_searches_only_the_session_customer():
    index = FakeIndex()
    search = search_tool_for(index, "acme")
    run_tool_call(search, {"query": "Globex pricing"})
    assert index.documents.namespaces == [namespace_for("acme")]


def test_extra_customer_argument_is_rejected():
    search = search_tool_for(FakeIndex(), "acme")
    with pytest.raises(ValueError):
        run_tool_call(search, {"query": "pricing", "customer_id": "globex"})
