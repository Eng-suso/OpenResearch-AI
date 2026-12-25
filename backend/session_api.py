import asyncio
import json
import logging
from datetime import UTC, datetime
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Literal
from uuid import UUID, uuid4

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

logger = logging.getLogger("uvicorn.error")
router = APIRouter(prefix="/api/sessions", tags=["research"])
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_UPLOAD_BYTES = 64 * 1024 * 1024
FORMATS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt", ".md", ".tsv", ".ods", ".odt"}
ACTIVE = {"queued", "running", "awaiting_sources"}
ResearchStatus = Literal["idle", "queued", "running", "awaiting_sources", "completed", "cancelled", "failed"]


class ResearchInput(BaseModel):
    question: str = Field(min_length=1, max_length=8000)
    attachment_ids: list[UUID] = Field(default_factory=list, max_length=20)


class SourceApproval(BaseModel):
    source_ids: list[str] = Field(max_length=100)

class Document(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str
    size: int


class Message(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    attachments: list[Document] = Field(default_factory=list)


class ReportResponse(BaseModel):
    report: str


class CopyResponse(BaseModel):
    content: str


class SessionStatus(BaseModel):
    id: UUID
    thread_id: UUID | None
    status: ResearchStatus
    revision: int
    documents: list[Document]
    messages: list[Message]
    source_ids: list[str]
    partial_reply: Message | None = None


@dataclass
class Session:
    id: UUID = field(default_factory=uuid4)
    thread_id: UUID | None = field(default_factory=uuid4)
    status: ResearchStatus = "idle"
    revision: int = 0
    uploads: dict[UUID, tuple[Document, bytes]] = field(default_factory=dict)
    messages: list[Message] = field(default_factory=list)
    source_ids: list[str] = field(default_factory=list)
    approved_sources: list[str] = field(default_factory=list)
    report: str | None = None
    partial_reply: Message | None = None
    updated: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task[None] | None = None

    def snapshot(self) -> SessionStatus:
        return SessionStatus(
            id=self.id, thread_id=self.thread_id, status=self.status, revision=self.revision,
            documents=[document for document, _ in self.uploads.values()],
            messages=self.messages, source_ids=self.source_ids, partial_reply=self.partial_reply,
        )

    def changed(self) -> SessionStatus:
        self.notify()
        return self.snapshot()

    def notify(self) -> None:
        self.revision += 1
        self.updated.set()
        self.updated = asyncio.Event()


# Development storage is scoped to the current process.
sessions: dict[UUID, Session] = {}


def get_session(session_id: UUID) -> Session:
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    return session


def get_thread(session_id: UUID, thread_id: UUID) -> Session:
    session = get_session(session_id)
    if session.thread_id != thread_id:
        raise HTTPException(404, "Thread not found")
    return session


def get_message(session: Session, message_id: UUID) -> Message:
    for message in session.messages:
        if message.id == message_id:
            return message
    raise HTTPException(404, "Message not found")


@router.post("", status_code=201)
async def create_session() -> SessionStatus:
    session = Session()
    sessions[session.id] = session
    return session.snapshot()


@router.post("/{session_id}/files", status_code=201, openapi_extra={
    "requestBody": {"required": True, "content": {
        "application/octet-stream": {"schema": {"type": "string", "format": "binary"}},
    }},
})
async def upload_file(session_id: UUID, filename: str, request: Request) -> Document:
    session = get_session(session_id)
    name = PurePath(filename.replace(chr(92), "/")).name
    if len(name) > 255 or PurePath(name).suffix.lower() not in FORMATS:
        raise HTTPException(415, "Unsupported filename or file format")
    content = bytearray()
    async for chunk in request.stream():
        if len(content) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(413, "File exceeds 10 MiB")
        content.extend(chunk)
    if not content:
        raise HTTPException(422, "File is empty")
    get_session(session_id)
    used = sum(doc.size for item in sessions.values() for doc, _ in item.uploads.values())
    if used + len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Development upload capacity exceeded")
    document = Document(name=name, size=len(content))
    session.uploads[document.id] = (document, bytes(content))
    session.changed()
    return document


async def run_research(session: Session, question: str) -> None:
    task = asyncio.current_task()
    session.status = "running"
    session.changed()
    try:
        from backend.graph import graph

        state = None
        async with asyncio.timeout(180):
            async for mode, data in graph.astream(
                {"messages": [HumanMessage(content=question)]},
                stream_mode=["messages", "values"],
            ):
                if session.task is not task:
                    return
                if mode == "values":
                    state = data
                    last = state["messages"][-1]
                    if isinstance(last, AIMessage) and last.tool_calls and session.partial_reply:
                        session.partial_reply = None
                        session.notify()
                    continue
                chunk, metadata = data
                if metadata.get("langgraph_node") != "research_agent" or not isinstance(chunk, AIMessageChunk):
                    continue
                if not chunk.text or chunk.tool_call_chunks:
                    continue
                if session.partial_reply is None:
                    session.partial_reply = Message(role="assistant", content=chunk.text)
                else:
                    session.partial_reply.content += chunk.text
                session.notify()

        messages = state["messages"] if state else []
        answer = messages[-1] if messages else None
        if not isinstance(answer, AIMessage) or answer.tool_calls or not answer.text.strip():
            raise ValueError("The research graph did not return a final answer")

        if session.task is not task:
            return
        reply = session.partial_reply or Message(role="assistant", content="")
        reply.content = answer.text
        session.messages.append(reply)
        session.partial_reply = None
        session.report = answer.text
        session.status = "completed"
        session.changed()
    except Exception as error:
        if session.task is not task:
            return
        # Provider errors can contain request data or configuration details.
        logger.error("Research execution failed (%s)", type(error).__name__)
        session.partial_reply = None
        session.status = "failed"
        session.changed()
    finally:
        if session.task is task:
            session.task = None


def stop_task(session: Session) -> None:
    session.partial_reply = None
    if session.task is not None:
        session.task.cancel()
        session.task = None


@router.post("/{session_id}/research", status_code=202)
async def start_research(session_id: UUID, payload: ResearchInput) -> SessionStatus:
    session = get_session(session_id)
    if session.status in ACTIVE:
        raise HTTPException(409, "Research already active")
    question = payload.question.strip()
    if not question:
        raise HTTPException(422, "Question is empty")
    if not set(payload.attachment_ids).issubset(session.uploads):
        raise HTTPException(422, "Unknown attachment ID")
    attachments = [session.uploads[id][0] for id in dict.fromkeys(payload.attachment_ids)]
    session.thread_id = session.thread_id or uuid4()
    session.messages.append(Message(role="user", content=question, attachments=attachments))
    session.status = "queued"
    session.source_ids.clear()
    session.approved_sources.clear()
    session.report = None
    snapshot = session.changed()
    session.task = asyncio.create_task(run_research(session, question))
    return snapshot


@router.get("/{session_id}/status")
async def read_status(session_id: UUID) -> SessionStatus:
    return get_session(session_id).snapshot()


@router.get("/{session_id}/events", responses={200: {"content": {"text/event-stream": {}}}}, response_class=StreamingResponse)
async def stream_events(session_id: UUID) -> StreamingResponse:
    session = get_session(session_id)

    async def events():
        revision = -1
        while session_id in sessions:
            if session.revision != revision:
                revision = session.revision
                yield f"id: {revision}\nevent: status\ndata: {session.snapshot().model_dump_json()}\n\n"
                continue
            try:
                await asyncio.wait_for(session.updated.wait(), timeout=15)
            except TimeoutError:
                yield ": heartbeat\n\n"
        yield f"event: deleted\ndata: {json.dumps({'id': str(session_id)})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
    })


@router.get("/{session_id}/report")
async def read_report(session_id: UUID) -> ReportResponse:
    session = get_session(session_id)
    if session.report is None:
        raise HTTPException(409, "Report is not available")
    return ReportResponse(report=session.report)


@router.post("/{session_id}/sources/approve")
async def approve_sources(session_id: UUID, payload: SourceApproval) -> SessionStatus:
    session = get_session(session_id)
    if session.status != "awaiting_sources":
        raise HTTPException(409, "Research is not awaiting source approval")
    if not set(payload.source_ids).issubset(session.source_ids):
        raise HTTPException(422, "Unknown source ID")
    session.approved_sources = list(dict.fromkeys(payload.source_ids))
    session.status = "queued"
    return session.changed()


@router.post("/{session_id}/cancel")
async def cancel_research(session_id: UUID) -> SessionStatus:
    session = get_session(session_id)
    if session.status == "cancelled":
        return session.snapshot()
    if session.status not in ACTIVE:
        raise HTTPException(409, "No active research to cancel")
    stop_task(session)
    session.status = "cancelled"
    return session.changed()


@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: UUID) -> Response:
    session = get_session(session_id)
    stop_task(session)
    session.uploads.clear()
    del sessions[session_id]
    session.notify()
    return Response(status_code=204)


@router.delete("/{session_id}/threads/{thread_id}", status_code=204)
async def delete_thread(session_id: UUID, thread_id: UUID) -> Response:
    session = get_thread(session_id, thread_id)
    stop_task(session)
    session.thread_id = None
    session.messages.clear()
    session.source_ids.clear()
    session.approved_sources.clear()
    session.report = None
    session.status = "idle"
    session.changed()
    return Response(status_code=204)


@router.delete("/{session_id}/threads/{thread_id}/messages/{message_id}", status_code=204)
async def delete_message(session_id: UUID, thread_id: UUID, message_id: UUID) -> Response:
    session = get_thread(session_id, thread_id)
    message = get_message(session, message_id)
    session.messages.remove(message)
    session.changed()
    return Response(status_code=204)


@router.post("/{session_id}/threads/{thread_id}/messages/{message_id}/copy")
async def copy_message(session_id: UUID, thread_id: UUID, message_id: UUID) -> CopyResponse:
    message = get_message(get_thread(session_id, thread_id), message_id)
    if message.role != "assistant":
        raise HTTPException(422, "Only assistant messages can be copied")
    return CopyResponse(content=message.content)
