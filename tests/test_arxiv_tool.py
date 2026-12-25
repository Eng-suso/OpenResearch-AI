from backend.tools.arxiv_tool import search_arxiv
import pytest
from unittest.mock import patch, Mock
papers = search_arxiv("Retrieval-Augmented Generation", max_results=3)

print("Search Results:", len(papers))

for paper in papers:

    print(f"Title: {paper.title}")
    print(f"Authors: {', '.join(paper.authors)}")
    print(f"Year: {paper.year}")
    print(f"URL: {paper.url}")
    print(f"PDF URL: {paper.pdf_url}")
    print(f"Source: {paper.source}")
    print("-" * 40)


def test_empty_query():
    with pytest.raises(ValueError):
        search_arxiv("", max_results=3)

def test_invalid_max_results():
    with pytest.raises(ValueError):
        search_arxiv("Retrieval-Augmented Generation", max_results=0)

    with pytest.raises(ValueError):
        search_arxiv("Retrieval-Augmented Generation", max_results=6)

@pytest.mark.parametrize("query, max_results", [
    ("", 3),
    ("   ", 3),
    ("12345", 3),
    ("!@#", 3),
    ("RAG", 0),
    ("RAG", -1),
    ("RAG", 6),
])

def test_invalid_inputs(query, max_results):
    with pytest.raises(ValueError):
        search_arxiv(query, max_results)            




#empty response handling

def test_empty_results():
    # Arrange preparation of the test conditions
    with patch("backend.tools.arxiv_tool.arxiv.Client") as mock_client:
        # Mock the results method to return an empty list
        mock_client.return_value.results.return_value = []

        # Act
        papers = search_arxiv("Nonexistent Query", max_results=3)

        # Assert
        assert papers == []

def test_mocked_results():

    with patch("backend.tools.arxiv_tool.arxiv.Client") as mock_client:
    # ARRANGE
        fake_results = Mock()

        fake_results.get_short_id.return_value = "2201.56789"
        fake_results.title = "Mocked Paper Title"

        author_1 = Mock()
        author_1.name = "Author 1"

        author_2 = Mock()
        author_2.name = "Author 2"

        fake_results.authors = [author_1, author_2]
        fake_results.summary = "This is a mocked abstract."
        fake_results.published.year = 2022
        fake_results.doi = None

        mock_client.return_value.results.return_value = [fake_results]

        # ACT
        papers = search_arxiv("Mocked Query", max_results=1)

        # ASSERT

        expected = {
            "id": "2201.56789",
            "title": "Mocked Paper Title",
            "authors": ["Author 1", "Author 2"],
            "abstract": "This is a mocked abstract.",
            "year": 2022,
            "doi": None,
            "url": "https://arxiv.org/abs/2201.56789",
            "pdf_url": "https://arxiv.org/pdf/2201.56789",
            "source": "arxiv"
            }

        assert len(papers) == 1
        assert papers[0].model_dump(mode="json") == expected


#side effect api call simulation

def test_api_failure():
    #ARRANGE
    with patch("backend.tools.arxiv_tool.arxiv.Client") as mock_client:
        # Simulate a ConnectionError when calling the results method
        mock_client.return_value.results.side_effect = ConnectionError("arxiv API is down")

    # ACT & ASSERT

        with pytest.raises(ConnectionError):
            search_arxiv("RAG", max_results=3)


