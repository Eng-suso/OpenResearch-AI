import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode

from backend.tools.research_tool import research_tool

load_dotenv()


@lru_cache(maxsize=1)
def research_model():
    llm = ChatOpenAI(
        model=os.getenv("MODEL_NAME"),
        temperature=0,
        reasoning_effort="none",
        timeout=30,
        max_retries=3,
    )
    return llm.bind_tools(research_tool)


tool_node = ToolNode(research_tool)
