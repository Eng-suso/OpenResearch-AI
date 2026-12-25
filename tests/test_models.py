from backend.models import Paper
import pytest
from pydantic import ValidationError

from backend.models import Paper
def test_valid_paper():
    # Arrange
    data = {
        "id": "2005.11401",
        "title": "Retrieval-Augmented Generation",
        "authors": ["Patrick Lewis"],
        "year": 2020,
        "url": "https://arxiv.org/abs/2005.11401",
        "source": "arxiv"
    }

    # Act
    paper = Paper(**data)

    # Assert
    assert paper.id == "2005.11401"
    assert paper.year == 2020
    assert paper.source == "arxiv"


def test_reject_http_url():
    # Arrange
    data = {
        "id": "2005.11401",
        "title": "Retrieval-Augmented Generation",
        "authors": ["Patrick Lewis"],
        "year": 2020,
        "url": "http://arxiv.org/abs/2005.11401",  # Invalid URL (not HTTPS)
        "source": "arxiv"
    }
    
    with pytest.raises(ValidationError):
        paper = Paper(**data)




@pytest.mark.parametrize("field, value", [
    ("title", ""),
    ("id", ""),
    ("year", -1),
    ("year", 0),
    ("year", "unknown"),
    ("source", "google"),
    ("url", "http://arxiv.org/abs/1234"),
    ("url", "invalid-url"),
    ("pdf_url", "http://arxiv.org/pdf/1234"),
    ("authors", "Patrick Lewis"),
])

def test_invalid_paper(field, value):
    # Arrange
    data = {
        "id": "2005.11401",
        "title": "Retrieval-Augmented Generation",
        "authors": ["Patrick Lewis"],
        "year": 2020,
        "url": "https://arxiv.org/abs/2005.11401",
        "source": "arxiv"
    }

    data[field] = value

    # Act & Assert
    with pytest.raises(ValidationError):
        Paper(**data)
