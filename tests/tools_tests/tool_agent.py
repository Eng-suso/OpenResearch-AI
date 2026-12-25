import pytest
from unittest.mock import patch
from langchain_core.messages import AIMessage
from backend.llm import tool_node

def execute_tool(n):
    return tool_node.invoke({"messages": [
        AIMessage(content="", tool_calls=[{
            "name": "arxiv_search",
            "args": {"query": "process mining", "max_results": n},
            "id": "test-1"
        }])
    ]})["messages"][-1]

@patch("backend.tools.research_tools.search_arxiv", return_value=[])
def test_valid_input(mock):
    assert execute_tool(3).status == "success"
    mock.assert_called_once()

@pytest.mark.parametrize("n", [10, 0])
def test_invalid_input(n):
    assert execute_tool(n).status == "error"

@patch("backend.tools.research_tools.search_arxiv",
       side_effect=RuntimeError("API unavailable"))
def test_api_failure(mock):
    assert execute_tool(3).status == "error"