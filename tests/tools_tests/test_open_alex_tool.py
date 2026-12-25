import pytest
from unittest.mock import patch, Mock

import pytest
import requests
from backend.tools.openalex_tool import (search_openalex,map_openalex_paper,reconstruct_abstract)

from backend.tools.openalex_model import OpenAlexPaper

#input validation 
@pytest.mark.parametrize(
    "query, max_results",
    [
        ("", 3),
        ("   ", 3),
        ("12345", 3),
        ("!@#", 3),
        ("RAG", 0),
        ("RAG", -1),
        ("RAG", 6),
    ]
)

def test_invalid_inputs(query, max_results):
    with pytest.raises(ValueError):
        search_openalex(query, max_results)

#reconstruct_abstract tests
def test_reconstruct_abstract():
    inverted_index = {
        "This": [0],
        "is": [1],
        "a": [2],
        "test": [3]
    }
    result=reconstruct_abstract(inverted_index)
    assert result == "This is a test"

@pytest.mark.parametrize("inverted_index", [None, {}])
def test_missing_abstract(inverted_index):
    assert reconstruct_abstract(inverted_index) is None


#empty response handling
def test_empty_results():
    with patch("backend.tools.openalex_tool.requests.get") as mock_get:
        mock_response = Mock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        papers = search_openalex("Nonexistent Query", max_results=3)

        assert papers == []

#api failure handling

def test_api_failure():
    with patch("backend.tools.openalex_tool.requests.get") as mock_get:
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = (requests.exceptions.HTTPError("API failure"))
        mock_get.return_value = mock_response

        with pytest.raises(requests.exceptions.HTTPError):
            search_openalex("Valid Query", max_results=3)