---
title: AI Job Assistant
sdk: docker
app_port: 7860
pinned: false
---

# AI Job Assistant

Save your resume once. Add a job. Get an honest match report and a resume tailored to that job,
built **only from what is true about you**.

An agentic AI app: a **LangGraph** multi-agent pipeline (analyst → retriever → reviewer → writer →
guardrail → fact-checker) with **RAG on pgvector**, a **tool-calling chat agent with memory**,
prompt-injection defense, and **evals**. The backend is FastAPI + PostgreSQL, the frontend React + Redux Toolkit.

## What it does

| Feature | How it works |
|---|---|
| **Match report** | Score 0–100, skills you have / have related experience in / miss (with the proof from your profile), strengths, weak spots, how to close each gap, resume tips, likely interview questions |
| **Tailored resume** | Reorders and rewords your real content for the job. Code + a second AI check every line, and anything invented is reverted. Shows what changed and what the checks caught |
| **Resume Coach** | Chat agent that looks up your profile, saved jobs and match reports with tools. Remembers the conversation. One chat per job, plus a general one |
| **Cover letter** | Written from your profile, fact-checked, rewritten once if it claimed something untrue |
| **PDF import** | Upload your resume PDF, and the AI fills in your profile for you to review |
| **Safety** | Prompt-injection classifier on job posts and PDFs, a daily AI limit per user, per-user data isolation |
| Phase 1 basics | Register/login (JWT), master profile, jobs (search, status, pages), resumes with version history, print to PDF |

## The AI pipeline (LangGraph)

```
                ┌ safety_check (Prompt Guard) ──────────────────────┐   runs in parallel
START ──────────┤                                                   ▼
                └ analyze_jd ─▶ retrieve_evidence ─▶ assess_fit ─▶ build_report ──▶ END   ("analyze" mode)
                   LLM          hybrid RAG           LLM           plain code
                                                                        │ "tailor" mode
                                                                        ▼
                         ┌──────────────── retry with feedback ──── write_resume (LLM)
                         │                                              ▼
                         │                                         guardrail (code)
                         │                                              ▼
                         └─────────── problems found? ◀────────── fact_check (LLM judge)
                                                                        ▼ clean
                                                                    finalize ─▶ END
```

**Main rule:** the AI may reorder and reword, never add skills, jobs or numbers. That rule is enforced by
**code** (`app/ai/guardrail.py`), not by trusting a prompt.

## Tech stack

| Part | Tool | Why |
|---|---|---|
| API | FastAPI, Pydantic | typed, fast, auto docs at `/docs` |
| Database | PostgreSQL (Neon) + SQLAlchemy + Alembic | one DB for app data **and** vectors |
| Vector search | pgvector | no separate vector database to run |
| LLM | Groq (`gpt-oss-120b`, `gpt-oss-20b`) via LangChain | fast, free tier, swappable in one file |
| Agents / workflow | LangGraph | parallel steps, conditional routing, retry loops, streaming progress |
| Embeddings | `all-MiniLM-L6-v2` (local, sentence-transformers) | free, private, no rate limits |
| Injection defense | Llama Prompt Guard 2 (Groq) | classifier that scores text for hidden instructions |
| Frontend | React 19, Redux Toolkit Query, React Router, Vite | |
| Quality | pytest (guardrail unit tests), `evals/` (AI quality numbers), ruff, eslint | |

## Run it

```powershell
# Backend
cd ai-job
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # then fill DATABASE_URL, SECRET_KEY, GROQ_API_KEY
alembic upgrade head            # creates the tables + enables pgvector
fastapi dev app/main.py         # http://127.0.0.1:8000/docs

# Frontend (second terminal)
cd ai-job/frontend
npm install
npm run dev                     # http://localhost:5173
```

The first AI request after startup can take ~30–60 s while the embedding model loads (it loads in the background at startup).

## Tests and evals

```powershell
pytest -q                 # guardrail + skill matching unit tests (no API calls, < 1 s)
python -m evals.run       # runs the real pipeline on fixed cases and prints quality numbers
```

Latest eval run (3 cases: good fit, weak fit, prompt-injection JD):

| Metric | Result |
|---|---|
| Skill recall (Analyst finds the JD's skills) | 93% |
| Invented skills in final resumes | **0** |
| Invented numbers in final resumes | **0** |
| Prompt injection flagged | yes (score 0.997) |
