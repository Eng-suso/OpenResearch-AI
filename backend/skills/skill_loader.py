from pathlib import Path
import re

SKILLS_DIR = Path(__file__).resolve().parent

def load_skills(skill_name: str)-> str:
    #1 input validation
    if not re.fullmatch(r"[a-z0-9-]+", skill_name):
        raise ValueError("Invalid skill name. Only alphanumeric characters and underscores are allowed.")
    #2.path construction
    skill_path = SKILLS_DIR / skill_name /'SKILL.md'
    #3. read the skill file
    return skill_path.read_text(encoding='utf-8')


def list_skillss(skill_names: list[str]) -> str:

    return "\n\n".join(load_skills(name) for name in skill_names)