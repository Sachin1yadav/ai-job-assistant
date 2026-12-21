"""Structured LLM outputs and the API's match report models.

Field descriptions are sent to the model with the schema; keep them short.
"""

from typing import Literal

from pydantic import BaseModel, Field

# ---- LLM outputs ----


class JobAnalysis(BaseModel):
    """Structured requirements extracted from a job description."""

    role_title: str
    seniority: Literal["intern", "junior", "mid", "senior", "lead", "unknown"]
    years_experience: int | None = Field(None, description="Minimum years required, only if stated")
    must_have_skills: list[str] = Field(description="Required hard skills/tools, short standard names, max 12")
    nice_to_have_skills: list[str] = Field(description="Preferred/bonus skills, max 8")
    responsibilities: list[str] = Field(description="Main duties, short phrases, max 6")
    keywords: list[str] = Field(description="Important ATS keywords/phrases from the JD, max 15")
    domain: str | None = Field(None, description="Industry/domain, e.g. fintech, healthcare")


class Point(BaseModel):
    title: str = Field(description="3-6 words")
    detail: str = Field(description="One sentence that names the concrete evidence")


class GapAdvice(BaseModel):
    skill: str
    advice: str = Field(description="How to close the gap honestly, or frame related real experience")


class FitAssessment(BaseModel):
    """Candidate fit assessment for one job."""

    verdict: Literal["strong_fit", "good_fit", "stretch", "weak_fit"]
    summary: str = Field(description="2-3 sentences, direct")
    strengths: list[Point] = Field(description="3-5 items")
    weaknesses: list[Point] = Field(description="2-4 items")
    gap_advice: list[GapAdvice] = Field(description="One per important missing or partial skill, max 5")
    resume_tips: list[str] = Field(description="3-5 specific edits to make to the resume")
    interview_questions: list[str] = Field(description="5 likely interview questions for this candidate")


class WrittenBullet(BaseModel):
    source_id: str = Field(description="id of the original bullet this rewrites")
    text: str


class WrittenEntry(BaseModel):
    id: str = Field(description="id of the experience or project in the profile")
    bullets: list[WrittenBullet]


class WrittenSkillGroup(BaseModel):
    group: str
    items: list[str]


class TailoredDraft(BaseModel):
    """Only the tailored parts; the final resume is assembled from the real profile."""

    headline: str
    summary: str
    skills: list[WrittenSkillGroup]
    experience: list[WrittenEntry]
    projects: list[WrittenEntry]
    changes: list[str] = Field(description="Up to 6 short notes: what you changed and why")


class UnsupportedClaim(BaseModel):
    id: str = Field(description="The item id: a bullet's source id, or 'summary' / 'headline'")
    reason: str = Field(description="Short: which words are not supported by the original")


class FactCheck(BaseModel):
    """Rewrites not supported by their source."""

    unsupported: list[UnsupportedClaim]


# ---- PDF import: ResumeData without ids (ids are assigned in code) ----


class ParsedLink(BaseModel):
    label: str | None = None
    url: str


class ParsedBasics(BaseModel):
    name: str
    headline: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    links: list[ParsedLink] = []


class ParsedSkillGroup(BaseModel):
    group: str
    items: list[str]


class ParsedExperience(BaseModel):
    company: str
    role: str
    location: str | None = None
    start: str | None = Field(None, description="YYYY-MM or YYYY")
    end: str | None = Field(None, description="YYYY-MM or YYYY, null if current")
    current: bool = False
    bullets: list[str] = []


class ParsedProject(BaseModel):
    name: str
    link: str | None = None
    tech: list[str] = []
    bullets: list[str] = []


class ParsedEducation(BaseModel):
    degree: str
    school: str
    start: str | None = None
    end: str | None = None
    grade: str | None = None


class ParsedResume(BaseModel):
    basics: ParsedBasics
    summary: str = ""
    skills: list[ParsedSkillGroup] = []
    experience: list[ParsedExperience] = []
    projects: list[ParsedProject] = []
    education: list[ParsedEducation] = []


# ---- API outputs (stored in jobs.analysis and resumes.match_report) ----


class Evidence(BaseModel):
    item_id: str
    kind: str
    text: str
    similarity: float | None  # None when matched by keyword


class SkillMatch(BaseModel):
    skill: str
    importance: Literal["must", "nice"]
    status: Literal["strong", "partial", "missing"]
    evidence: list[Evidence] = []


class KeywordCoverage(BaseModel):
    percent: int
    found: list[str]
    missing: list[str]


class Safety(BaseModel):
    injection_score: float | None  # None if the check didn't run
    flagged: bool


class GuardrailReport(BaseModel):
    attempts: int
    issues_caught: list[str]


class Tailoring(BaseModel):
    changes: list[str]
    guardrail: GuardrailReport
    ats_before: KeywordCoverage
    ats_after: KeywordCoverage


class MatchReport(BaseModel):
    version: int = 1
    generated_at: str
    input_hash: str  # cache key, see tailor_graph.input_hash
    job: JobAnalysis
    score: int  # 0..100
    score_breakdown: dict[str, int]
    skills: list[SkillMatch]
    keywords: KeywordCoverage
    fit: FitAssessment
    safety: Safety
    tailoring: Tailoring | None = None
