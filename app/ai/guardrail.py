"""Deterministic validation of the writer's draft against the real profile.

Rules: bullets must reference a real source_id, numbers must exist in the source bullet,
missing skills may not appear, and the skills section is limited to the profile's skills.
Contact info, companies, dates and education always come from the profile.
Violations are reverted and returned as issues for the retry loop.
"""

import uuid
from dataclasses import dataclass, field

from app.ai.schemas import JobAnalysis, TailoredDraft, WrittenEntry
from app.ai.skills import contains_skill, find_numbers, normalize
from app.schemas.resume_data import Bullet, ResumeData


@dataclass
class GuardrailResult:
    resume: ResumeData
    issues: list[str] = field(default_factory=list)


def _new_id() -> str:
    return f"b_{uuid.uuid4().hex[:8]}"


def profile_text(profile: ResumeData) -> str:
    """All profile text, lowercased."""
    parts = [profile.summary, profile.basics.headline or ""]
    parts += [f"{g.group} {' '.join(g.items)}" for g in profile.skills]
    for e in profile.experience:
        parts += [e.role, e.company] + [b.text for b in e.bullets]
    for p in profile.projects:
        parts += [p.name, " ".join(p.tech)] + [b.text for b in p.bullets]
    parts += [f"{ed.degree} {ed.school} {ed.grade or ''}" for ed in profile.education]
    return "\n".join(parts).lower()


def check(draft: TailoredDraft, profile: ResumeData, missing_skills: list[str]) -> GuardrailResult:
    """Return a safe resume built from the draft. `missing_skills` must not appear anywhere."""
    issues: list[str] = []
    all_text = profile_text(profile)
    forbidden = [s for s in missing_skills if not contains_skill(all_text, s)]

    def bad_skills_in(text: str, original: str = "") -> list[str]:
        return [s for s in forbidden if contains_skill(text, s) and not contains_skill(original, s)]

    def safe_bullets(entry_name: str, originals: list[Bullet], written: WrittenEntry | None) -> list[Bullet]:
        if written is None:
            return originals
        by_id = {b.id: b for b in originals}
        used: set[str] = set()
        result: list[Bullet] = []
        for wb in written.bullets:
            source = by_id.get(wb.source_id)
            if source is None:
                issues.append(f'{entry_name}: bullet "{wb.text[:60]}..." has no real source bullet, removed')
                continue
            if wb.source_id in used:
                continue  # duplicate source
            used.add(wb.source_id)

            text = wb.text.strip()
            new_numbers = find_numbers(text) - find_numbers(source.text)
            invented = bad_skills_in(text, source.text)
            if new_numbers:
                issues.append(f"{entry_name}: number(s) {', '.join(sorted(new_numbers))} not in the original bullet, reverted")
                text = source.text
            elif invented:
                issues.append(f"{entry_name}: mentioned {', '.join(invented)} which is not in the profile, reverted")
                text = source.text
            result.append(Bullet(id=_new_id(), text=text, source_id=source.id))
        return result or originals  # never leave an entry empty

    # Experience keeps the profile's entries and order; only bullets are rewritten.
    written_exp = {w.id: w for w in draft.experience}
    experience = [
        exp.model_copy(update={"bullets": safe_bullets(f"{exp.role} at {exp.company}", exp.bullets, written_exp.get(exp.id))})
        for exp in profile.experience
    ]

    # Projects may be reordered; unknown ids are ignored.
    projects_by_id = {p.id: p for p in profile.projects}
    written_proj = {w.id: w for w in draft.projects}
    order = [w.id for w in draft.projects if w.id in projects_by_id]
    order += [p.id for p in profile.projects if p.id not in order]
    projects = [
        projects_by_id[pid].model_copy(
            update={"bullets": safe_bullets(f"Project {projects_by_id[pid].name}", projects_by_id[pid].bullets, written_proj.get(pid))}
        )
        for pid in dict.fromkeys(order)
    ]

    # Only real skills, spelled as in the profile.
    real_skills: dict[str, str] = {}
    for g in profile.skills:
        for s in g.items:
            real_skills.setdefault(normalize(s), s)
    for p in profile.projects:
        for s in p.tech:
            real_skills.setdefault(normalize(s), s)

    skills = []
    seen: set[str] = set()
    for i, group in enumerate(draft.skills):
        items = []
        for s in group.items:
            key = normalize(s)
            if key not in real_skills:
                issues.append(f'Skills: "{s}" is not in the profile, removed')
            elif key not in seen:
                seen.add(key)
                items.append(real_skills[key])
        if items:
            skills.append({"id": f"sk_{i}_{uuid.uuid4().hex[:4]}", "group": group.group.strip() or "Skills", "items": items})
    if not skills:
        skills = [g.model_dump() for g in profile.skills]

    summary = draft.summary.strip()
    bad = bad_skills_in(summary)
    bad_numbers = {n for n in find_numbers(summary) if n not in all_text}
    if bad or bad_numbers:
        issues.append(f"Summary: mentioned {', '.join(bad + sorted(bad_numbers))} which is not in the profile, kept the original")
        summary = profile.summary
    headline = draft.headline.strip()
    if bad_skills_in(headline) or not headline:
        if headline:
            issues.append(f"Headline: mentioned {', '.join(bad_skills_in(headline))}, kept the original")
        headline = profile.basics.headline or ""

    resume = ResumeData(
        basics=profile.basics.model_copy(update={"headline": headline or None}),
        summary=summary,
        skills=skills,
        experience=experience,
        projects=projects,
        education=profile.education,
    )
    return GuardrailResult(resume=resume, issues=issues)


def keyword_coverage(resume: ResumeData, job: JobAnalysis) -> dict:
    """Share of the job's skills and keywords present in the resume text."""
    text = profile_text(resume)
    terms = list(dict.fromkeys(job.must_have_skills + job.nice_to_have_skills + job.keywords))
    found = [t for t in terms if contains_skill(text, t)]
    missing = [t for t in terms if t not in found]
    return {"percent": round(100 * len(found) / max(len(terms), 1)), "found": found, "missing": missing}
