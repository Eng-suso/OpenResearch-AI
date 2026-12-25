import requests

from backend.models import Paper
from backend.tools.openalex_model import OpenAlexPaper


def search_openalex(query: str, max_results: int = 5) -> list[Paper]:
    # 1. Input validation
    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    if not any(char.isalpha() for char in query):
        raise ValueError("Query must contain at least one letter.")

    if not 1 <= max_results <= 5:
        raise ValueError("max_results must be between 1 and 5.")

    # 2. Request configuration
    url = "https://api.openalex.org/works"

    params = {
        "search": query,
        "per_page": max_results
    }

    # 3. API call
    response = requests.get(url, params=params, timeout=10)

    # 4. Error handling
    response.raise_for_status()

    # 5. Deserialization
    data = response.json()

    # 6. External model validation
    openalex_papers = [
        OpenAlexPaper.model_validate(item)
        for item in data["results"]
    ]

    # 7. Data mapping
    return [
        map_openalex_paper(work)
        for work in openalex_papers
    ]

def map_openalex_paper(work: OpenAlexPaper) -> Paper:

    authors = [
        item["author"]["display_name"]
        for item in work.authorships
    ]

    url = (
        (work.primary_location or {}).get("landing_page_url")
        or work.id
    )

    pdf_url = (
        (work.best_oa_location or {}).get("pdf_url")
    )

    return Paper(
        id=work.id,
        title=work.title,
        authors=authors,
        abstract=reconstruct_abstract(work.abstract_inverted_index),
        year=work.publication_year,
        doi=work.doi,
        url=url,
        pdf_url=pdf_url,
        source="openalex"
    )


def reconstruct_abstract(
    inverted_index: dict[str, list[int]] | None
) -> str | None:

    if not inverted_index:
        return None

    total_words = sum(
        len(positions)
        for positions in inverted_index.values()
    )

    words = [""] * total_words

    for word, positions in inverted_index.items():
        for position in positions:
            words[position] = word

    return " ".join(words)