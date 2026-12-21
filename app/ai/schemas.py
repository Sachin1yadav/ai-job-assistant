"""JSON shapes for the AI.

Two kinds:
1. What we ASK the LLM to return (JobAnalysis, FitAssessment, TailoredDraft, ParsedResume).
   The `description=` text is sent to the model as part of the schema, so it doubles as
   instructions. Keep them short: every word costs tokens.
2. What our API RETURNS to the frontend (MatchReport and its parts).
"""

from typing import Literal

from pydantic import BaseModel, Field

# =====================================================================
# 1. LLM outputs
# =====================================================================


class JobAnalysis(BaseModel):
    """Agent 1 (Analyst): the job description turned into structured requirements."""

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
    """Agent 3 (Reviewer): honest strengths and weaknesses for this job."""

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
    """Agent 4 (Writer): only the parts that change. Code builds the final resume from this
    plus the real profile, so the AI never touches name, contact info, dates or education."""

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
    """Agent 5 (Fact-checker): an LLM judge that compares each rewrite with its source."""

    unsupported: list[UnsupportedClaim]


# ---- PDF import: same as ResumeData but without ids (code adds ids, the LLM is bad at that) ----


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


# =====================================================================
# 2. API outputs (saved as JSON in jobs.analysis and resumes.match_report)
# =====================================================================


class Evidence(BaseModel):
    item_id: str
    kind: str
    text: str
    similarity: float | None  # 0..1 from vector search; None = found by keyword match


class SkillMatch(BaseModel):
    skill: str
    importance: Literal["must", "nice"]
    # strong  = the profile names this skill
    # partial = no exact mention, but related experience found by meaning (RAG)
    # missing = nothing found
    status: Literal["strong", "partial", "missing"]
    evidence: list[Evidence] = []


class KeywordCoverage(BaseModel):
    percent: int
    found: list[str]
    missing: list[str]


class Safety(BaseModel):
    injection_score: float | None  # 0..1 from Prompt Guard, None = check didn't run
    flagged: bool


class GuardrailReport(BaseModel):
    attempts: int  # how many times the Writer ran
    issues_caught: list[str]  # every problem the checker found (and fixed)


class Tailoring(BaseModel):
    changes: list[str]
    guardrail: GuardrailReport
    ats_before: KeywordCoverage  # keyword coverage of the master profile
    ats_after: KeywordCoverage  # ...and of the tailored resume


class MatchReport(BaseModel):
    version: int = 1
    generated_at: str
    input_hash: str  # hash of JD + profile: same inputs -> reuse this report instead of paying again
    job: JobAnalysis
    score: int  # 0..100
    score_breakdown: dict[str, int]
    skills: list[SkillMatch]
    keywords: KeywordCoverage
    fit: FitAssessment
    safety: Safety
    tailoring: Tailoring | None = None  # only on reports attached to a tailored resume
