"""Document-scoped skill names; no global, hardcoded skill vocabulary."""

import re
import unicodedata

from pydantic import BaseModel, Field


class SkillName(BaseModel):
    canonical: str = Field(min_length=1, max_length=150)
    aliases: list[str] = Field(default_factory=list, max_length=12)


SKILL_INSTRUCTION = (
    " Split grouped skills into individual skills. Use widely recognized canonical names in the skill lists. "
    "Also return skill_forms with one canonical name and its valid spelling variants, expanded forms, "
    "and established short forms for each extracted skill. Do not invent abbreviations. "
    "Resolve abbreviations only when the document supports their meaning; otherwise preserve the original term. "
    "Aliases must mean the same skill, not a related product, broader category, prerequisite, or version. "
    "Do not infer proficiency or add skills absent from the document."
)


def normalize(value):
    # Keep meaningful symbols, e.g. C++, C#, .NET, and hyphens.
    return " ".join(unicodedata.normalize("NFKC", value).split()).casefold()


def skill_index(*documents):
    candidates = {}
    canonical_names = set()
    for document in documents:
        listed = document.get("skills", []) + document.get("required", []) + document.get("preferred", [])
        listed_keys = {normalize(value) for value in listed}
        for form in document.get("skill_forms", []):
            canonical = normalize(form["canonical"])
            if canonical not in listed_keys:
                continue
            canonical_names.add(canonical)
            for alias in [form["canonical"], *form.get("aliases", [])]:
                key = normalize(alias)
                if key:
                    candidates.setdefault(key, set()).add(canonical)
    # Conflicting aliases remain unmatched; never let an alias override another
    # explicitly listed canonical skill. Each user's documents have their own index.
    return {key: next(iter(names)) for key, names in candidates.items()
            if len(names) == 1 and (key not in canonical_names or key in names)}


def demo_skills(text):
    """Only parse explicit lists in demo fixtures; this is not AI extraction."""
    skills = []
    for match in re.finditer(r"(?:skills|technical skills|required|preferred|optional|nice.to.have)\s*:\s*([^\n]+)", text, re.I):
        for item in re.split(r",|;|\band\b", match.group(1), flags=re.I):
            item = item.strip().rstrip(".")
            if item and normalize(item) not in {normalize(value) for value in skills}:
                skills.append(item)
    return skills
