import pytest

from backend.skills.skill_loader import load_skills, list_skillss

def test_load_skills_invalid_path():

    with pytest.raises(FileNotFoundError):
        load_skills("nonexistent-skill")  # Non-existent skill


@pytest.mark.parametrize("skill_name", [
    "",
    "Scientific-search",
    "scientific_search",
    "scientific search",
    "scientific@search",
    "scientific/search",
    "../../.env",
    "scientific.search"
])
def test_load_skill_invalid_input(skill_name):
    with pytest.raises(ValueError):
        load_skills(skill_name)

def test_load_skill_happy_path():
    # Happy Path
    result = load_skills("scientific-search")

    assert isinstance(result, str)
    assert "name: scientific-search" in result
    assert "# Scientific Search" in result

#charging multiple skills

#1. happy path
def test_load_multiple_skills_success():
    names = [
        "scientific-search",
        "query-refinement",
        "paper-evaluation"
    ]

    result = list_skillss(names)
    expected = "\n\n".join(load_skills(name) for name in names)

    assert result == expected

#2. failure path
def test_load_multiple_skills_failure():
    names = [
        "scientific-search",
        "nonexistent-skill",
        "paper-evaluation"
    ]

    with pytest.raises(FileNotFoundError):
        list_skillss(names)