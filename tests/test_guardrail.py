"""Unit tests for the plain-code AI safety parts. No LLM, no database: fast and free.

    pytest -q

We hand-write a "bad" AI draft (invented skill, changed number, fake bullet...) and check the
guardrail catches and fixes every problem.
"""

from app.ai.guardrail import check, keyword_coverage
from app.ai.schemas import JobAnalysis, TailoredDraft
from app.ai.skills import contains_skill, find_numbers, key_words, normalize
from app.schemas.resume_data import ResumeData
from evals.cases import PROFILE

profile = ResumeData.model_validate(PROFILE)
MISSING = ["Kubernetes", "AWS", "LangGraph"]


def make_draft(**overrides) -> TailoredDraft:
    base = {
        "headline": "Software Engineer · Python, FastAPI",
        "summary": "Python developer with 2 years of experience building APIs.",
        "skills": [{"group": "Core", "items": ["Python", "FastAPI"]}],
        "experience": [{"id": "ex_1", "bullets": [{"source_id": "b_1", "text": "Built 15 FastAPI REST APIs for 3,000 users"}]}],
        "projects": [],
        "changes": [],
    }
    return TailoredDraft.model_validate(base | overrides)


# ---------- skills.py ----------

def test_aliases_match_different_spellings():
    assert normalize("Postgres") == "postgresql"
    assert contains_skill("Worked with PostgreSQL daily", "Postgres")
    assert contains_skill("Built with ReactJS", "React")


def test_whole_word_only():
    assert not contains_skill("I like javascript", "Java")
    assert contains_skill("C++ and C# developer", "C++")


def test_numbers_and_key_words():
    assert find_numbers("Cut time by 40% for 2,000 users") == {"40", "2000"}
    assert key_words("RAG pipelines") == ["rag"]
    assert key_words("Python") == []


# ---------- guardrail.py ----------

def test_clean_draft_has_no_issues():
    result = check(make_draft(), profile, MISSING)
    assert result.issues == []
    assert result.resume.experience[0].bullets[0].source_id == "b_1"


def test_invented_number_is_reverted():
    draft = make_draft(experience=[{"id": "ex_1", "bullets": [{"source_id": "b_1", "text": "Built 40 APIs for 3,000 users"}]}])
    result = check(draft, profile, MISSING)
    assert any("40" in issue for issue in result.issues)
    assert result.resume.experience[0].bullets[0].text == PROFILE["experience"][0]["bullets"][0]["text"]


def test_missing_skill_in_bullet_is_reverted():
    draft = make_draft(experience=[{"id": "ex_1", "bullets": [{"source_id": "b_3", "text": "Deployed services on Kubernetes"}]}])
    result = check(draft, profile, MISSING)
    assert any("Kubernetes" in issue for issue in result.issues)
    assert "kubernetes" not in result.resume.experience[0].bullets[0].text.lower()


def test_fake_bullet_is_removed():
    draft = make_draft(experience=[{"id": "ex_1", "bullets": [
        {"source_id": "b_1", "text": "Built 15 REST endpoints"},
        {"source_id": "b_999", "text": "Led a team of 50 engineers"},
    ]}])
    result = check(draft, profile, MISSING)
    texts = [b.text for b in result.resume.experience[0].bullets]
    assert texts == ["Built 15 REST endpoints"]
    assert any("no real source" in issue for issue in result.issues)


def test_invented_skill_removed_from_skills_section():
    draft = make_draft(skills=[{"group": "Cloud", "items": ["AWS", "Docker"]}])
    result = check(draft, profile, MISSING)
    assert result.resume.skills[0].items == ["Docker"]
    assert any("AWS" in issue for issue in result.issues)


def test_summary_with_missing_skill_falls_back_to_original():
    result = check(make_draft(summary="Engineer with deep AWS and Kubernetes experience."), profile, MISSING)
    assert result.resume.summary == PROFILE["summary"]


def test_contact_info_and_education_always_come_from_profile():
    result = check(make_draft(), profile, MISSING)
    assert result.resume.basics.email == PROFILE["basics"]["email"]
    assert result.resume.basics.name == PROFILE["basics"]["name"]
    assert len(result.resume.education) == 1
    # entries the AI skipped are kept as they were
    assert len(result.resume.experience) == 2
    assert len(result.resume.projects) == 2


def test_keyword_coverage():
    job = JobAnalysis(role_title="x", seniority="mid", must_have_skills=["Python", "AWS"], nice_to_have_skills=[],
                      responsibilities=[], keywords=["FastAPI"])
    cov = keyword_coverage(profile, job)
    assert cov["found"] == ["Python", "FastAPI"] and cov["missing"] == ["AWS"] and cov["percent"] == 67
