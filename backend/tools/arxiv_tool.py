from backend.models import Paper
import arxiv


def search_arxiv(query: str, max_results: int = 5) -> list[Paper]:
    """
    Search for papers on arXiv based on a query string.

    Args:
        query (str): The search query.
        max_results (int): The maximum number of results to return.

    Returns:
        list[Paper]: A list of Paper objects representing the search results.

    Raises:
        ValueError: If the query is empty or max_results is not positive.
    """

    # 1. Input validation
    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    if not any(char.isalpha() for char in query):
        raise ValueError("Query must contain at least one letter.")

    if not 1 <= max_results <= 5:
        raise ValueError("max_results must be at least 1 and at most 5.")

    # 2. Client Initialization
    client = arxiv.Client()

    # 3. Search Configuration
    search = arxiv.Search(
        query=query, max_results=max_results, sort_by=arxiv.SortCriterion.Relevance
    )

    # api call and data normalization

    papers: list[Paper] = []

    for result in client.results(search):
        paper_id = result.get_short_id()

        paper = Paper(
            id=paper_id,
            title=result.title,
            authors=[author.name for author in result.authors],
            abstract=result.summary,
            year=result.published.year,
            url=f"https://arxiv.org/abs/{paper_id}",
            pdf_url=f"https://arxiv.org/pdf/{paper_id}",
            source="arxiv"
        )
        papers.append(paper)

    return papers

