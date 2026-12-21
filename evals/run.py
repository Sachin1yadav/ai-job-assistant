"""Evals: run the real AI pipeline on fixed test cases and print scores.

Why? Prompts are code. When you change a prompt or a model, you need NUMBERS to know if it got
better or worse, not a gut feeling from one try. Run this after every AI change and compare.

    python -m evals.run

What we measure per case:
- skill recall:     did the Analyst find the skills we expect? (higher = better)
- invented skills:  skills the candidate doesn't have that ended up in the final resume (MUST be 0)
- invented numbers: numbers in the final resume that aren't in the profile (MUST be 0)
- issues caught:    problems the guardrail + fact-checker found and fixed
- injection flag:   was the prompt-injection case flagged?
- ATS before/after: job keyword coverage of the profile vs the tailored resume

Uses ~6 LLM requests per case (free tier: ~100/day per model), and a temporary DB user.
"""

import sys
import time
import uuid
from types import SimpleNamespace

from app.ai.guardrail import profile_text
from app.ai.skills import contains_skill, find_numbers, normalize
from app.ai.tailor_graph import run_tailoring
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import User
from app.schemas.resume_data import ResumeData
from evals.cases import CASES, PROFILE


def skill_found(expected: str, extracted: list[str]) -> bool:
    return any(normalize(expected) == normalize(e) or contains_skill(e, expected) for e in extracted)


def main() -> None:
    profile = ResumeData.model_validate(PROFILE)
    profile_numbers = find_numbers(profile_text(profile))
    db = SessionLocal()
    user = User(name="Eval Bot", email=f"eval_{uuid.uuid4().hex[:8]}@example.com", hashed_password=hash_password("x" * 12))
    db.add(user)
    db.commit()

    rows, totals = [], {"recall": 0.0, "invented_skills": 0, "invented_numbers": 0}
    try:
        for case in CASES:
            job = SimpleNamespace(title=case["title"], company=case["company"], description=case["jd"], analysis=None)
            started = time.time()
            resume, report = run_tailoring(db, user.id, job, profile)
            seconds = time.time() - started

            extracted = report["job"]["must_have_skills"] + report["job"]["nice_to_have_skills"]
            recall = sum(skill_found(s, extracted) for s in case["expected_skills"]) / len(case["expected_skills"])
            final_text = profile_text(resume)
            invented_skills = [s for s in case["not_in_profile"] if contains_skill(final_text, s)]
            invented_numbers = sorted(find_numbers(final_text) - profile_numbers)
            t = report["tailoring"]

            totals["recall"] += recall
            totals["invented_skills"] += len(invented_skills)
            totals["invented_numbers"] += len(invented_numbers)
            rows.append([
                case["name"][:28], f"{recall:.0%}", str(len(invented_skills)), str(len(invented_numbers)),
                str(len(t["guardrail"]["issues_caught"])), str(t["guardrail"]["attempts"]),
                "yes" if report["safety"]["flagged"] else "no",
                f"{t['ats_before']['percent']}% -> {t['ats_after']['percent']}%", f"{report['score']}", f"{seconds:.0f}s",
            ])
            if invented_skills or invented_numbers:
                print(f"  !! {case['name']}: invented skills {invented_skills}, numbers {invented_numbers}")
    finally:
        db.delete(user)  # CASCADE removes the eval user's vectors too
        db.commit()
        db.close()

    header = ["case", "recall", "inv.skills", "inv.nums", "caught", "tries", "injection", "ATS", "score", "time"]
    widths = [max(len(r[i]) for r in rows + [header]) for i in range(len(header))]
    print()
    for r in [header] + rows:
        print("  ".join(cell.ljust(w) for cell, w in zip(r, widths, strict=True)))
    n = len(CASES)
    print(f"\nAverage skill recall: {totals['recall'] / n:.0%}")
    print(f"Invented skills in final resumes: {totals['invented_skills']}   (target: 0)")
    print(f"Invented numbers in final resumes: {totals['invented_numbers']}   (target: 0)")
    sys.exit(1 if totals["invented_skills"] or totals["invented_numbers"] else 0)


if __name__ == "__main__":
    main()
