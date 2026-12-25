from pydantic import BaseModel, Field

class OpenAlexPaper(BaseModel):
    id: str
    title: str
    publication_year: int | None = None
    doi: str | None = None

    authorships: list[dict] = Field(default_factory=list)

    primary_location: dict | None = None
    best_oa_location: dict | None = None

    abstract_inverted_index: dict[str, list[int]] | None = None


