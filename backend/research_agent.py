from datetime import datetime, UTC
from time import perf_counter

from langchain_core.messages import SystemMessage, message_chunk_to_message

from backend.state import ResearchState
from backend.llm import research_model
from backend.skills.skill_loader import list_skillss

skills = list_skillss([
    "scientific-search", "query-refinement", "paper-evaluation"
])

SYSTEM_PROMPT = "you are a scientific research assistant. \n\n" + skills

async def research_agent(state: ResearchState) -> dict:

    start = perf_counter()
    combined = None
    async for chunk in research_model().astream([
        SystemMessage(content=SYSTEM_PROMPT), *state["messages"],
    ]):
        combined = chunk if combined is None else combined + chunk

    if combined is None:
        raise ValueError("The model returned an empty stream")
    response = message_chunk_to_message(combined)

    return {
        "messages": [response],
        "llm_calls": 1,
        "llm_latency_seconds": perf_counter() - start,
        "updated_at": datetime.now(UTC),
        "status": "running"
    }
