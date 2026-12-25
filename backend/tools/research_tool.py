from langchain_core.tools import tool

from backend.tools.openalex_tool import search_openalex
from backend.tools.arxiv_tool import search_arxiv
from pydantic import BaseModel, Field


class SearchInput(BaseModel):
    query: str = Field(min_length=1, description="The search query.")
    max_results: int = Field(default=5, ge=1, le=5, description="The maximum number of results to return.")



@tool(args_schema=SearchInput, description="Search for research papers on arXiv and OpenAlex.")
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


@tool(args_schema=SearchInput, description="Search for research papers on arXiv and OpenAlex.")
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