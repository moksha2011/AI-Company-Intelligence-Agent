"""Offline tests: a fake server answers the real Anthropic library, so nothing is billed."""
import json

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from agent import AgentError, generate_report, to_markdown
from agent.demo import demo_result
from api import app


def message(content, stop="end_turn", searches=0):
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "test",
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 5,
                      "server_tool_use": {"web_search_requests": searches,
                                          "web_fetch_requests": 0}}}


def cited(text, url):
    return {"type": "text", "text": text, "citations": [{
        "type": "web_search_result_location", "url": url, "title": "Title",
        "cited_text": "quote", "encrypted_index": "abc"}]}


SEARCH = [
    {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search",
     "input": {"query": "acme company"}},
    {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": [{
        "type": "web_search_result", "url": "https://a.example", "title": "A",
        "encrypted_content": "xyz", "page_age": None}]},
]


def report_json():
    report = demo_result()["report"]
    report["overview"][0]["source_ids"] = [1, 99]  # 99 does not exist
    return [{"type": "text", "text": json.dumps(report)}]


def fake_client(*replies):
    sent, queue = [], list(replies)

    def handler(request):
        sent.append(json.loads(request.content))
        reply = queue.pop(0)
        if isinstance(reply, int):
            return httpx2.Response(reply, json={"type": "error", "error": {
                "type": "error", "message": "nope"}})
        return httpx2.Response(200, json=reply)

    client = anthropic.Anthropic(api_key="test", max_retries=0,
                                 http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    return client, sent


def test_full_flow_with_pause():
    client, sent = fake_client(
        message(SEARCH, "pause_turn", 1),
        message([cited("Acme makes tools.", "https://a.example"),
                 cited(" It has rivals.", "https://b.example"),
                 cited(" Same page.", "https://a.example")]),
        message(report_json()))
    result = generate_report("Acme", offering="Chatbots", client=client)

    assert [s["url"] for s in result["sources"]] == ["https://a.example", "https://b.example"]
    assert result["report"]["overview"][0]["source_ids"] == [1]
    assert result["queries"] == ["acme company"]
    assert result["usage"] == {"input_tokens": 30, "output_tokens": 15, "searches": 1}
    first, second, third = sent
    assert first["tools"][0]["type"] == "web_search_20250305"
    assert [m["role"] for m in second["messages"]] == ["user", "assistant"]
    assert second["messages"][1]["content"][1]["content"][0]["encrypted_content"] == "xyz"
    assert "tools" not in third and third["output_config"]["format"]["type"] == "json_schema"
    assert "Chatbots" in third["messages"][0]["content"]
    assert "[2]" in third["messages"][0]["content"]
    assert "Sources" in to_markdown(result)


@pytest.mark.parametrize("replies, expected", [
    ([message([{"type": "text", "text": "Nothing.", "citations": None}])], "No cited web"),
    ([message([{"type": "web_search_tool_result", "tool_use_id": "s", "content": {
        "type": "web_search_tool_result_error", "error_code": "unavailable"}}])], "unavailable"),
    ([message([], "refusal")], "declined"),
    ([401], "API key"),
    ([429], "Rate limit"),
    ([400], "API error 400"),
    ([message([cited("x", "https://a.example")]), message(report_json(), "max_tokens")],
     "cut off"),
    ([message([cited("x", "https://a.example")]),
      message([{"type": "text", "text": "{bad"}])], "incomplete report"),
])
def test_failures_are_readable(replies, expected):
    client, _ = fake_client(*replies)
    with pytest.raises(AgentError, match=expected):
        generate_report("Acme", client=client)


@pytest.mark.parametrize("name", ["", " a ", "x" * 101])
def test_input_validation(name):
    with pytest.raises(AgentError):
        generate_report(name, client=object())


def test_markdown_neutralises_untrusted_text():
    result = demo_result()
    result["report"]["pitch"] = "![x](https://evil.example/p.png) <script>"
    text = to_markdown(result)
    assert "![x](https://evil" not in text and "<script>" not in text


def test_web_api(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "1")
    client = TestClient(app, base_url="http://localhost")
    assert "Company Intelligence" in client.get("/").text
    assert client.get("/api/config").json() == {"demo": True}
    body = client.post("/api/report", json={"company": "Acme"}).json()
    assert body["demo"] and "DEMO MODE" in body["markdown"]
    assert client.post("/api/report", json={"company": "a"}).status_code == 400
    assert client.post("/api/report", json={}).status_code == 422
    assert client.get("/api/config", headers={"host": "evil.example"}).status_code == 400
