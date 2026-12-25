from datetime import datetime, UTC
from time import perf_counter

from langchain_core.messages import SystemMessage

from backend.state import ResearchState
from backend.llm import research_llm_with_tool
from backend.skills.skill_loader import list_skillss

skills = list_skillss([
    "scientific-search", "query-refinement", "paper-evaluation"
])

SYSTEM_PROMPT = "you are a scientific research assistant. \n\n" + skills

def research_agent( state: ResearchState) -> dict:

    start= perf_counter()
    response = research_llm_with_tool.invoke([SystemMessage(content=SYSTEM_PROMPT, role="system"), *state['messages']])

    return {
        "messages": [response],
        "llm_calls": 1,
        "llm_latency_seconds": perf_counter() - start,
        "updated_at": datetime.now(UTC),
        "status": "running"
    }
   