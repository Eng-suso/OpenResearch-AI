from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition
from backend.state import ResearchState
from backend.research_agent import research_agent
from backend.llm import tool_node
from langgraph.checkpoint.postgres import PostgresSaver

builder = StateGraph(ResearchState)

builder.add_node('research_agent', research_agent)
builder.add_node('tools', tool_node)

builder.add_edge(START, 'research_agent')
builder.add_conditional_edges('research_agent', tools_condition)
builder.add_edge('tools', 'research_agent')

graph = builder.compile()


