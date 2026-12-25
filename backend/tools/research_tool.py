from langchain_core.tools import tool

from backend.tools.openalex_tool import search_openalex
from backend.tools.arxiv_tool import search_arxiv

@tool
def arxiv_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Search for research papers on arXiv.

    Args:
        query (str): The search query.
        max_results (int): The maximum number of results to return (default is 5).

    Returns:
        list[dict]: A list of dictionaries representing the search results.
    """
    papers = search_arxiv(query, max_results)

    return [
        paper.model_dump(mode='json') 
        for paper in papers
    ]


@tool
def openalex_search(query: str, max_results: int = 5) -> list[dict]:
    """
    Search for research papers on OpenAlex.

    Args:
        query (str): The search query.
        max_results (int): The maximum number of results to return (default is 5).
    
    Returns:
        list[dict]: A list of dictionaries representing the search results."""

    papers= search_openalex(query, max_results)

    return[
        paper.model_dump(mode='json') 
        for paper in papers
    ]

research_tool = [arxiv_search, openalex_search]