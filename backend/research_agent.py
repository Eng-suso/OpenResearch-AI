from datetime import datetime, UTC
from time import perf_counter

from langchain_core.messages import SystemMessage

from backend.state import ResearchState
from backend.llm import research_llm_with_tool

System