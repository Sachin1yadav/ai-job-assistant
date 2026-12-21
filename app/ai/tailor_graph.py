"""The main AI pipeline, built with LangGraph.

What is LangGraph? A library for building AI workflows as a GRAPH:
- nodes = steps (plain Python functions; some call an LLM, some don't)
- edges = which step runs next (can be conditional, can loop, can run steps in parallel)
- state = one dict every node reads from and writes to (like a Redux store for the workflow)

Why a graph instead of one big prompt? Each step does ONE small job, so each prompt is short
and focused (better answers, fewer tokens), each step can be tested alone, and we can add
logic between AI steps: plain-code checks, retries, skipping work we already did.

The graph (each box is one "agent" or step):

                 ┌──────────────┐
      START ───▶ │ safety_check │ ─────────────────────────────┐   (runs in parallel
        │        └──────────────┘                              │    with the analysis)
        │        ┌────────────┐    ┌───────────────────┐       ▼
        ├──────▶ │ analyze_jd │ ─▶ │ retrieve_evidence │ ─▶ assess_fit ─▶ build_report
        │        └────────────┘    └───────────────────┘    LLM (big)      plain code
        │          LLM (small)       RAG, no LLM                               │
        │                                        mode == "analyze"? ── yes ──▶ END
        │                                                                      │ no
        │  saved report for the same JD + profile?                             ▼
        └──────────────────────────────────────────────────────────▶ ┌──────────────┐
                                                                      │ write_resume │ ◀──┐
                                                                      └──────────────┘    │
                                                                         LLM (big)        │ problems found
                                                                             ▼            │ and tries < 2:
                                                                      ┌───────────┐       │ retry, with the
                                                                      │ guardrail │       │ list of problems
                                                                      └───────────┘       │ as feedback
                                                                       plain code         │ ("self-correction")
                                                                             ▼            │
                                                                      ┌────────────┐      │
                                                                      │ fact_check │ ─────┘
                                                                      └────────────┘
                                                                       LLM (small) judge
                                                                             ▼
                                                                         finalize ─▶ END
"""

import hashlib
import operator
import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai.embeddings import embed_texts
from app.ai.guardrail import check, keyword_coverage, profile_text
from app.ai.llm import ask_json
from app.ai.rag import profile_to_chunks, search, sync_profile_items
from app.ai.safety import INJECTION_THRESHOLD, injection_score, wrap
from app.ai.schemas import (
    FactCheck,
    FitAssessment,
    JobAnalysis,
    MatchReport,
    SkillMatch,
    TailoredDraft,
)
from app.ai.skills import contains_skill, key_words
from app.schemas.resume_data import ResumeData

MAX_WRITER_ATTEMPTS = 2
# Similarity (0..1) above which related experience counts as "partial" evidence for a skill.
# Tuned by hand for all-MiniLM-L6-v2 on our eval data: real matches score ~0.45+,
# unrelated items up to ~0.38. Change the embedding model -> re-tune this.
PARTIAL_MATCH_SIMILARITY = 0.45


class TailorState(TypedDict, total=False):
    # ---- inputs ----
    mode: Literal["analyze", "tailor"]
    user_id: uuid.UUID
    job_title: str
    company: str
    jd_text: str
    profile: ResumeData
    cached_report: dict | None  # a saved report for the same JD + profile (skips the analysis steps)
    # ---- filled in by the nodes ----
    injection_score: float | None
    job: JobAnalysis
    skills: list[SkillMatch]
    fit: FitAssessment
    report: dict
    draft: TailoredDraft
    resume: ResumeData
    attempts: int
    issues: list[str]  # issues from the LAST guardrail run (feedback for the next writer try)
    # Annotated[..., operator.add] = a "reducer": new values are APPENDED instead of replacing.
    all_issues: Annotated[list[str], operator.add]


def _db(config: RunnableConfig) -> Session:
    """The DB session is passed in `config` (not in state): state should hold data, not connections."""
    return config["configurable"]["db"]


def input_hash(jd_text: str, profile: ResumeData) -> str:
    """Same JD + same profile = same hash. Used to reuse a saved report instead of paying again."""
    raw = jd_text.strip() + "|" + profile.model_dump_json()
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def compact_profile(profile: ResumeData) -> str:
    """The profile as short text with ids. Shorter than JSON = fewer tokens (we have 8k/minute)."""
    lines = [f"Name: {profile.basics.name}", f"Headline: {profile.basics.headline or '-'}", f"Summary: {profile.summary or '-'}"]
    lines.append("Skills: " + "; ".join(f"{g.group}: {', '.join(g.items)}" for g in profile.skills))
    for e in profile.experience:
        dates = f"{e.start or '?'} to {'present' if e.current else e.end or '?'}"
        lines.append(f"\nEXPERIENCE id={e.id} | {e.role} at {e.company} | {dates}")
        lines += [f"  - [{b.id}] {b.text}" for b in e.bullets]
    for p in profile.projects:
        lines.append(f"\nPROJECT id={p.id} | {p.name} | tech: {', '.join(p.tech) or '-'}")
        lines += [f"  - [{b.id}] {b.text}" for b in p.bullets]
    for ed in profile.education:
        lines.append(f"\nEDUCATION: {ed.degree}, {ed.school} ({ed.end or ''})")
    return "\n".join(lines)


# =====================================================================
# Nodes. Each one takes the state and returns ONLY the keys it changes.
# =====================================================================


def safety_check(state: TailorState) -> dict:
    """Layer 2 of the injection defense (see safety.py). Never blocks, only flags."""
    return {"injection_score": injection_score(state["jd_text"])}


def analyze_jd(state: TailorState) -> dict:
    """Agent 1, the Analyst: JD text -> structured requirements. Small, fast model is enough."""
    job = ask_json(
        JobAnalysis,
        prompts.ANALYST,
        f"Job title: {state['job_title']}\nCompany: {state['company']}\n{wrap('jd', state['jd_text'])}",
        fast=True,
    )
    return {"job": job}


def retrieve_evidence(state: TailorState, config: RunnableConfig) -> dict:
    """Agent 2, the Retriever (RAG, no LLM): for every skill the job wants, find proof in the profile.

    "Hybrid search" = keyword search + vector search together. Each one covers the other's weak spot:
    - keywords are exact but miss synonyms ("REST APIs" vs "built endpoints")
    - vectors understand meaning but a small model misses acronyms and rare tools ("RAG", "LangGraph")

    Per skill, first match wins:
    1. strong:  the profile names the skill        ("Postgres" == "PostgreSQL" via aliases)
    2. partial: the profile names its key word     ("RAG pipelines" -> "RAG chatbot")
    3. partial: a profile item is close in meaning (pgvector similarity >= PARTIAL_MATCH_SIMILARITY)
    4. missing
    """
    db, profile, job = _db(config), state["profile"], state["job"]
    sync_profile_items(db, state["user_id"], profile)  # make sure the vectors match the current profile
    text = profile_text(profile)
    chunks = profile_to_chunks(profile)

    wanted = [(s, "must") for s in job.must_have_skills] + [(s, "nice") for s in job.nice_to_have_skills]
    vectors = embed_texts([f"Experience with {skill}" for skill, _ in wanted])  # one batch = fast

    def keyword_evidence(test) -> list[dict]:
        return [{"item_id": c.item_id, "kind": c.kind, "text": c.text, "similarity": None} for c in chunks if test(c.text)][:2]

    matches: list[SkillMatch] = []
    for (skill, importance), vector in zip(wanted, vectors, strict=True):
        words = key_words(skill)
        if contains_skill(text, skill):
            status, evidence = "strong", keyword_evidence(lambda t, s=skill: contains_skill(t, s))
        elif words and any(contains_skill(text, w) for w in words):
            status, evidence = "partial", keyword_evidence(lambda t, ws=words: any(contains_skill(t, w) for w in ws))
        else:
            hits = search(db, state["user_id"], vector, limit=2)  # vector search in Postgres (pgvector)
            close = [(item, sim) for item, sim in hits if sim >= PARTIAL_MATCH_SIMILARITY]
            status = "partial" if close else "missing"
            evidence = [{"item_id": i.item_id, "kind": i.kind, "text": i.text, "similarity": sim} for i, sim in close]
        matches.append(SkillMatch(skill=skill, importance=importance, status=status, evidence=evidence))
    return {"skills": matches}


def assess_fit(state: TailorState) -> dict:
    """Agent 3, the Reviewer: honest strengths, weaknesses, gaps and tips, based on the evidence."""
    table = "\n".join(
        f"- {m.skill} ({m.importance}): {m.status.upper()}"
        + (f" | evidence: {m.evidence[0].text[:140]}" if m.evidence else "")
        for m in state["skills"]
    )
    job = state["job"]
    user = (
        f"JOB: {job.role_title} at {state['company']} | seniority: {job.seniority} | "
        f"years asked: {job.years_experience or 'not stated'}\n"
        f"Responsibilities: {'; '.join(job.responsibilities)}\n\n"
        f"EVIDENCE TABLE:\n{table}\n\n{wrap('profile', compact_profile(state['profile']))}"
    )
    return {"fit": ask_json(FitAssessment, prompts.REVIEWER, user)}


def build_report(state: TailorState) -> dict:
    """Plain code: combine everything into one report with a score anyone can recompute.

    score = 75% must-have coverage + 25% nice-to-have coverage
    where a "strong" skill counts 1, "partial" counts 0.5, "missing" counts 0.
    We compute the score in code (not by asking the LLM for a number) so it's consistent and explainable.
    """
    skills = state["skills"]

    def coverage(importance: str) -> float | None:
        group = [m for m in skills if m.importance == importance]
        if not group:
            return None
        return sum(1 if m.status == "strong" else 0.5 if m.status == "partial" else 0 for m in group) / len(group)

    must, nice = coverage("must"), coverage("nice")
    if must is None and nice is None:
        score = 0
    elif nice is None or must is None:
        score = round(100 * (must if must is not None else nice))
    else:
        score = round(100 * (0.75 * must + 0.25 * nice))

    inj = state.get("injection_score")
    report = MatchReport(
        generated_at=datetime.now(UTC).isoformat(),
        input_hash=input_hash(state["jd_text"], state["profile"]),
        job=state["job"],
        score=score,
        score_breakdown={
            "must_have": round(100 * must) if must is not None else -1,
            "nice_to_have": round(100 * nice) if nice is not None else -1,
        },
        skills=skills,
        keywords=keyword_coverage(state["profile"], state["job"]),
        fit=state["fit"],
        safety={"injection_score": inj, "flagged": bool(inj is not None and inj >= INJECTION_THRESHOLD)},
    )
    return {"report": report.model_dump(mode="json")}


def write_resume(state: TailorState) -> dict:
    """Agent 4, the Writer: reorder and rephrase the profile for this job. Big model, more thinking."""
    report = MatchReport.model_validate(state.get("report") or state["cached_report"])
    relevant = [m.skill for m in report.skills if m.status != "missing"]
    missing = [m.skill for m in report.skills if m.status == "missing"]

    feedback = ""
    if state.get("issues"):  # this is a retry: tell the Writer exactly what was wrong last time
        feedback = "\n\nYOUR PREVIOUS DRAFT BROKE THESE RULES. Fix them:\n" + "\n".join(f"- {i}" for i in state["issues"])

    user = (
        f"TARGET JOB: {report.job.role_title} at {state['company']}\n"
        f"Key responsibilities: {'; '.join(report.job.responsibilities)}\n"
        f"Job keywords: {', '.join(report.job.keywords)}\n"
        f"Candidate HAS (emphasize): {', '.join(relevant) or '-'}\n"
        f"MISSING (never mention): {', '.join(missing) or '-'}\n\n"
        f"{wrap('profile', compact_profile(state['profile']))}{feedback}"
    )
    draft = ask_json(TailoredDraft, prompts.WRITER, user, effort="medium")
    return {"draft": draft, "attempts": state.get("attempts", 0) + 1}


def guardrail(state: TailorState) -> dict:
    """Plain-code check of the Writer's draft (see guardrail.py)."""
    report = MatchReport.model_validate(state.get("report") or state["cached_report"])
    missing = [m.skill for m in report.skills if m.status == "missing"]
    result = check(state["draft"], state["profile"], missing)
    return {"resume": result.resume, "issues": result.issues, "all_issues": result.issues}


def fact_check(state: TailorState) -> dict:
    """Agent 5, the Fact-checker (LLM as a judge). The code guardrail catches invented skills and
    numbers, but not invented CLAIMS ("led the team", "microservices", copying the job's duties).
    A second model compares each rewrite with its original and flags anything unsupported.
    Flagged items are reverted to the original text, and the list goes back to the Writer."""
    resume, profile = state["resume"], state["profile"]
    originals = {b.id: b.text for e in profile.experience + profile.projects for b in e.bullets}
    # Context per bullet, so "LangChain" isn't flagged when it's in the project's tech list.
    context = {b.id: f"{e.role} at {e.company}" for e in profile.experience for b in e.bullets}
    context |= {b.id: f"project {p.name}, tech: {', '.join(p.tech) or '-'}" for p in profile.projects for b in p.bullets}
    pairs = [
        f"[{b.source_id}] ({context[b.source_id]})\n  ORIGINAL: {originals[b.source_id]}\n  REWRITE: {b.text}"
        for e in resume.experience + resume.projects
        for b in e.bullets
        if b.source_id in originals and b.text != originals[b.source_id]
    ]
    titles = list(dict.fromkeys([profile.basics.headline or ""] + [e.role for e in profile.experience]))
    user = (
        f"PROFILE (source for summary and headline):\n{wrap('profile', compact_profile(profile))}\n"
        f"The candidate's real titles: {', '.join(t for t in titles if t)}\n\n"
        f"[headline] REWRITE: {resume.basics.headline or '-'}\n[summary] REWRITE: {resume.summary}\n\n"
        "BULLETS:\n" + "\n".join(pairs)
    )
    result = ask_json(FactCheck, prompts.FACT_CHECKER, user, fast=True)

    bad = {c.id: c.reason for c in result.unsupported}
    if not bad:
        return {}
    issues = [f"Unsupported claim in {'bullet ' + i if i.startswith('b') else i}: {reason}" for i, reason in bad.items()]

    # Fix: put the original (true) text back for everything the checker flagged.
    def revert(entry):
        bullets = [b.model_copy(update={"text": originals[b.source_id]}) if b.source_id in bad else b for b in entry.bullets]
        return entry.model_copy(update={"bullets": bullets})

    fixed = resume.model_copy(update={
        "summary": profile.summary if "summary" in bad else resume.summary,
        "basics": profile.basics if "headline" in bad else resume.basics,
        "experience": [revert(e) for e in resume.experience],
        "projects": [revert(p) for p in resume.projects],
    })
    # Add to the guardrail's issues, so the retry router sees both lists.
    return {"resume": fixed, "issues": state.get("issues", []) + issues, "all_issues": issues}


def finalize(state: TailorState) -> dict:
    """Attach the tailoring details (what changed, what the guardrail caught, ATS before/after)."""
    report = dict(state.get("report") or state["cached_report"])
    job = JobAnalysis.model_validate(report["job"])
    report["tailoring"] = {
        "changes": state["draft"].changes,
        "guardrail": {"attempts": state["attempts"], "issues_caught": list(dict.fromkeys(state.get("all_issues", [])))},
        "ats_before": keyword_coverage(state["profile"], job),
        "ats_after": keyword_coverage(state["resume"], job),
    }
    return {"report": report}


# =====================================================================
# Routing functions: look at the state, return the name of the next node.
# =====================================================================


def route_start(state: TailorState) -> list[str]:
    if state["mode"] == "tailor" and state.get("cached_report"):
        return ["write_resume"]  # the analysis is already done and saved: skip straight to writing
    return ["safety_check", "analyze_jd"]  # a list = run both in parallel


def route_after_fit(state: TailorState) -> str:
    return "done" if state["mode"] == "analyze" else "write"


def route_after_checks(state: TailorState) -> str:
    if state["issues"] and state["attempts"] < MAX_WRITER_ATTEMPTS:
        return "retry"  # self-correction loop: the Writer gets the list of issues and tries again
    return "finalize"  # clean, or out of tries (issues are already fixed by the guardrail anyway)


def build_graph():
    g = StateGraph(TailorState)
    for name, fn in [
        ("safety_check", safety_check),
        ("analyze_jd", analyze_jd),
        ("retrieve_evidence", retrieve_evidence),
        ("assess_fit", assess_fit),
        ("build_report", build_report),
        ("write_resume", write_resume),
        ("guardrail", guardrail),
        ("fact_check", fact_check),
        ("finalize", finalize),
    ]:
        g.add_node(name, fn)

    g.add_conditional_edges(START, route_start, ["safety_check", "analyze_jd", "write_resume"])
    g.add_edge("analyze_jd", "retrieve_evidence")
    g.add_edge("retrieve_evidence", "assess_fit")
    # A list of sources = wait for ALL of them (join). safety_check ran in parallel, meet here.
    g.add_edge(["assess_fit", "safety_check"], "build_report")
    g.add_conditional_edges("build_report", route_after_fit, {"done": END, "write": "write_resume"})
    g.add_edge("write_resume", "guardrail")
    g.add_edge("guardrail", "fact_check")
    g.add_conditional_edges("fact_check", route_after_checks, {"retry": "write_resume", "finalize": "finalize"})
    g.add_edge("finalize", END)
    return g.compile()


graph = build_graph()  # compiled once when the app starts, reused for every request


# =====================================================================
# What the routers call
# =====================================================================


def _inputs(mode: str, user_id: uuid.UUID, job, profile: ResumeData) -> dict:
    state = {"mode": mode, "user_id": user_id, "job_title": job.title, "company": job.company,
             "jd_text": job.description, "profile": profile}
    if mode == "tailor":
        # Reuse the saved match report if it was made for this exact JD + profile (saves 2 LLM calls).
        same = job.analysis and job.analysis.get("input_hash") == input_hash(job.description, profile)
        state["cached_report"] = job.analysis if same else None
    return state


def run_analysis(db: Session, user_id: uuid.UUID, job, profile: ResumeData) -> dict:
    """Match report only (score, strengths, weaknesses, gaps). 2 LLM calls."""
    state = graph.invoke(_inputs("analyze", user_id, job, profile), config={"configurable": {"db": db}})
    return state["report"]


def run_tailoring(db: Session, user_id: uuid.UUID, job, profile: ResumeData) -> tuple[ResumeData, dict]:
    """Full pipeline: report (reused if saved) + tailored resume. 2-6 LLM calls."""
    state = graph.invoke(_inputs("tailor", user_id, job, profile), config={"configurable": {"db": db}})
    return state["resume"], state["report"]


def stream_pipeline(db: Session, user_id: uuid.UUID, job, profile: ResumeData, mode: str):
    """Same as above, but yields progress while it runs, so the UI can show each step live.

    Yields ("step", node_name) after each node finishes, then ("result", final_state).
    stream_mode: "updates" = what each node just changed, "values" = the full state after each step.
    """
    final = None
    for kind, chunk in graph.stream(
        _inputs(mode, user_id, job, profile), config={"configurable": {"db": db}}, stream_mode=["updates", "values"]
    ):
        if kind == "updates":
            for node in chunk:
                yield "step", node
        else:
            final = chunk
    yield "result", final


def graph_diagram() -> str:
    """The graph as a Mermaid diagram (shown in the docs). LangGraph draws it for us."""
    return graph.get_graph().draw_mermaid()

