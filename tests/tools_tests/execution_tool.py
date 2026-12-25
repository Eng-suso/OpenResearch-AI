from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode, tools_condition

#set up

@tool
def search_tool(query: str) -> str:
    """
    A tool that searches for research papers based on a query.
    """
    # Mock implementation of the search tool
    if query == "fail":
        raise RuntimeError("Search tool failed")
    return f"Search results for query: {query}"

node = ToolNode([search_tool], handle_tool_errors=True)

def make_state(query):
    return {"messages": [AIMessage(content="", tool_calls=[
        {"name": "search", "args": {"query": query}, "id": "1"}
    ])]}

#1.happy_path
def test_tool_execution_success():
    result = node.invoke(make_state("RAG"))["messages"][0]
    assert isinstance(result, ToolMessage)
    assert result.content == "Search results for query: RAG"
#2.failure_path
def test_tool_execution_failure():
    result = node.invoke(make_state("fail"))["messages"][0]
    assert result.status == "error"
