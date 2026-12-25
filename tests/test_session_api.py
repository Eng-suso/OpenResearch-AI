import asyncio
import sys
from time import monotonic, sleep
import logging
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from backend.graph import graph

from backend import session_api
from backend.app import app


@pytest.fixture
def client():
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    session_api.sessions.clear()


def create(client):
    response = client.post("/api/sessions")
    assert response.status_code == 201
    return response.json()


def test_session_lifecycle(client, caplog, monkeypatch):
    async def wait_for_cancel(*args, **kwargs):
        await asyncio.Event().wait()
        yield {}

    monkeypatch.setattr(graph, "astream", wait_for_cancel)
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        session = create(client)
        path = f"/api/sessions/{session['id']}"
        assert client.get(f"{path}/status").status_code == 200
        assert client.get(f"{path}/report").status_code == 409
        upload = client.post(f"{path}/files", params={"filename": "data.csv"}, content=b"a,b\n1,2")
        assert upload.status_code == 201
        assert client.post(f"{path}/files?filename=data.exe", content=b"test").status_code == 415
        assert client.post(f"{path}/research", json={"question": " "}).status_code == 422
        result = client.post(f"{path}/research", json={
            "question": "Example research", "attachment_ids": [upload.json()["id"]],
        })
        assert result.status_code == 202
        snapshot = result.json()
        assert snapshot["status"] == "queued"
        assert snapshot["messages"][0]["attachments"][0]["name"] == "data.csv"
        assert client.post(f"{path}/research", json={"question": "Duplicate"}).status_code == 409
        thread = f"{path}/threads/{session['thread_id']}"
        user_message = f"{thread}/messages/{snapshot['messages'][0]['id']}"
        assert client.post(f"{user_message}/copy").status_code == 422
        assert client.delete(user_message).status_code == 204
        assert client.post(f"{path}/cancel").json()["status"] == "cancelled"
        assert client.delete(thread).status_code == 204
        assert client.delete(path).status_code == 204
        assert client.get(f"{path}/status").status_code == 404
    assert "GET /api/sessions/{session_id}/status -> 200" in caplog.text
    assert "GET /api/sessions/{session_id}/status -> 404" in caplog.text


def test_worker_results_contract(client):
    initial = create(client)
    session = session_api.get_session(UUID(initial["id"]))
    path = f"/api/sessions/{initial['id']}"
    session.status = "awaiting_sources"
    session.source_ids = ["source-1"]
    assert client.post(f"{path}/sources/approve", json={"source_ids": ["unknown"]}).status_code == 422
    assert client.post(f"{path}/sources/approve", json={"source_ids": ["source-1"]}).status_code == 200
    assert session.approved_sources == ["source-1"]
    session.report = "Example report"
    session.status = "completed"
    message = session_api.Message(role="assistant", content="Example result")
    session.messages.append(message)
    assert client.get(f"{path}/report").json() == {"report": "Example report"}
    message_path = f"{path}/threads/{initial['thread_id']}/messages/{message.id}"
    assert client.post(f"{message_path}/copy").json() == {"content": "Example result"}
    assert client.delete(message_path).status_code == 204


@pytest.mark.parametrize("endpoint", ["status", "events", "report"])
def test_get_client_and_server_errors(client, monkeypatch, caplog, endpoint):
    path = f"/api/sessions/{uuid4()}/{endpoint}"
    assert client.get(path).status_code == 404
    assert client.get(f"/api/sessions/invalid/{endpoint}").status_code == 422

    def fail(_session_id):
        raise RuntimeError("Simulated backend failure")

    monkeypatch.setattr(session_api, "get_session", fail)
    with caplog.at_level(logging.ERROR, logger="uvicorn.error"):
        assert client.get(path).status_code == 500
    assert f"GET /api/sessions/{{session_id}}/{endpoint} -> 500" in caplog.text


@pytest.mark.parametrize("fails", [False, True])
def test_research_worker_saves_final_message_or_failure(client, monkeypatch, fails):
    node = sys.modules["backend.research_agent"]

    class FakeModel:
        async def astream(self, messages):
            assert messages[-1].content == "Example research"
            if fails:
                raise RuntimeError("Simulated model error")
            model = FakeListChatModel(responses=["Final research answer"], sleep=0.025)
            async for chunk in model.astream(messages):
                yield chunk

    monkeypatch.setattr(node, "research_model", FakeModel)
    session = create(client)
    path = f"/api/sessions/{session['id']}"
    response = client.post(f"{path}/research", json={"question": "Example research"})
    assert response.status_code == 202
    assert response.json()["status"] == "queued"

    expected = "failed" if fails else "completed"
    deadline = monotonic() + 5
    status = client.get(f"{path}/status").json()
    partial = None
    while status["status"] in {"queued", "running"} and monotonic() < deadline:
        partial = status["partial_reply"] or partial
        sleep(0.01)
        status = client.get(f"{path}/status").json()

    assert status["status"] == expected
    if fails:
        assert len(status["messages"]) == 1
        assert client.get(f"{path}/report").status_code == 409
    else:
        assert partial is not None
        assert status["partial_reply"] is None
        assert status["messages"][-1]["id"] == partial["id"]
        assert status["messages"][-1]["role"] == "assistant"
        assert status["messages"][-1]["content"] == "Final research answer"
        assert client.get(f"{path}/report").json() == {"report": "Final research answer"}
