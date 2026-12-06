"""Export original built-in instructions as portable Agent Skills."""
from pathlib import Path

from .core import Registry



def export_skills(destination):
    """Create a new directory at an explicitly chosen path."""
    destination = Path(destination)
    destination.mkdir(mode=0o755, exist_ok=False)
    skills = Registry.builtin().skills
    for skill in skills:
        directory = destination / skill.id
        directory.mkdir()
        document = [
            "---",
            f"name: {skill.id}",
            f'description: "Use this skill for {skill.title.lower()}. Select when the task matches this topic."',
            "---",
            "",
            f"# {skill.title}",
            "",
            "Use only capabilities and data authorized for this task.",
            "",
            *[f"{number}. {step}" for number, step in enumerate(skill.steps, 1)],
            "",
            "## Acceptance",
            "",
            skill.acceptance,
        ]
        (directory / "SKILL.md").write_text("\n".join(document) + "\n", encoding="utf-8")
    return len(skills)
