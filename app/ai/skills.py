"""Plain-code text matching. No AI here: fast, free, and the same answer every time.

Used to check "does the profile mention this skill?" and by the guardrail to catch
numbers or skills the AI tried to add.
"""

import re

# Different spellings of the same skill -> one standard name.
# Without this, a JD asking for "Postgres" wouldn't match a profile that says "PostgreSQL".
ALIASES: dict[str, str] = {
    "postgres": "postgresql",
    "psql": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "node": "node.js",
    "nextjs": "next.js",
    "vuejs": "vue",
    "vue.js": "vue",
    "k8s": "kubernetes",
    "gcp": "google cloud",
    "amazon web services": "aws",
    "mongo": "mongodb",
    "sklearn": "scikit-learn",
    "ml": "machine learning",
    "llms": "llm",
    "large language models": "llm",
    "genai": "generative ai",
    "gen ai": "generative ai",
    "restful": "rest api",
    "rest": "rest api",
    "rest apis": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "ci cd": "ci/cd",
    "cicd": "ci/cd",
    "golang": "go",
    "c sharp": "c#",
    "rag": "retrieval augmented generation",
    "retrieval-augmented generation": "retrieval augmented generation",
    "github actions": "github actions",
    "tailwindcss": "tailwind",
    "tailwind css": "tailwind",
}

# Reverse map: standard name -> every spelling we accept for it.
_VARIANTS: dict[str, set[str]] = {}
for alias, canonical in ALIASES.items():
    _VARIANTS.setdefault(canonical, {canonical}).add(alias)


def normalize(skill: str) -> str:
    """'  ReactJS ' -> 'react'"""
    s = re.sub(r"\s+", " ", skill.strip().lower())
    return ALIASES.get(s, s)


def _pattern(term: str) -> re.Pattern:
    # Whole-word match that still works for "c++", "c#", "node.js", "ci/cd".
    return re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9+#])")


def contains_skill(text: str, skill: str) -> bool:
    """Does `text` mention `skill` (or any spelling of it)?"""
    text = text.lower()
    canonical = normalize(skill)
    variants = _VARIANTS.get(canonical, set()) | {canonical, skill.strip().lower()}
    return any(_pattern(v).search(text) for v in variants if v)


# Words too generic to count as evidence on their own ("databases" in "vector databases").
_GENERIC = {
    "pipeline", "pipelines", "database", "databases", "experience", "development", "developer", "systems",
    "system", "design", "framework", "frameworks", "tools", "tool", "engineering", "services", "service",
    "skills", "strong", "knowledge", "ability", "team", "teams", "management", "applications", "application",
    "platform", "platforms", "solutions", "data", "based", "modern", "using", "and", "with", "the", "for",
}


def key_words(skill: str) -> list[str]:
    """The specific words of a multi-word skill: 'RAG pipelines' -> ['rag'], 'vector databases' -> ['vector']."""
    words = re.findall(r"[a-z0-9+#.]+", skill.lower())
    if len(words) < 2:
        return []  # single-word skills are handled by contains_skill()
    return [w for w in words if w not in _GENERIC and len(w) >= 2]


def find_numbers(text: str) -> set[str]:
    """'Cut load time by 40% for 2,000 users' -> {'40', '2000'}"""
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
