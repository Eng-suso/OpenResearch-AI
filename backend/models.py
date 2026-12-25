from pydantic import BaseModel, Field, HttpUrl, UrlConstraints
from typing import Literal, Annotated


HttpsUrl = Annotated[ HttpUrl, UrlConstraints(allowed_schemes=["https"])]

class Paper(BaseModel):
    title: str = Field(min_length=3, description="The title of the paper")
    id: str = Field(min_length=1, description="The unique identifier of the paper")
    authors: list[str] = Field(min_length=1, description="A list of authors of the paper")
    abstract: str | None = Field(None, description="The abstract of the paper")
    year: int | None = Field(gt=1980, description="The year the paper was published")
    doi: str | None = Field(None, description="The DOI of the paper")
    url: HttpsUrl = Field(..., description="The URL of the paper")
    pdf_url: HttpsUrl | None = Field(None, description="The URL of the PDF of the paper")
    source: Literal["arxiv", "openalex", "other"] = Field(..., description="The source of the paper")

