from langgraph.graph import MessagesState
from backend.models import Paper
from typing import Annotated, Literal
import operator

class ResearchState(MessagesState):
    """
    A state that holds the research papers and their metadata.
    """

    papers: Annotated[list[Paper], operator.add] 
    #execution counters
    llm_calls: Annotated[int, operator.add] 
    tool_calls: Annotated[int, operator.add]
    #execution timestamps
    started_at: Annotated[float, operator.add]
    uptaded_at: Annotated[float, operator.add]
    finished_at: Annotated[float, operator.add]
    # Failure counters
    llm_failures: Annotated[int, operator.add]
    tool_failures: Annotated[int, operator.add]
    retry_count: Annotated[int, operator.add]
     # Execution latency
    llm_latency_seconds: Annotated[float, operator.add]
    tool_latency_seconds: Annotated[float, operator.add]

    status: Literal['pending', 'running', 'completed', 'failed']