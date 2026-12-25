from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent

def load_skills(skill_name: str)-> str:

    if not skill_name