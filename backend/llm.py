import os
from langgraph.prebuilt import ToolNode
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from backend.tools.research_tool import research_tool

load_dotenv()

llm = ChatOpenAI(
    model_name=os.environ("MODEL_NAME"),
    temperature=0,
    timeout= 30,
    max_retries=3)

research_tool_with_llm = llm.bind_tools(research_tool)

tool_node = ToolNode(research_tool_with_llm)