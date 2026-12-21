# AI Job Assistant

An AI app that compares your profile with a job description, shows how well you match, and writes a resume tailored to that job, using only facts from your profile.

## Features

- **Match report**: a score from 0 to 100, matched and missing skills with proof from your profile, strengths, weaknesses and tips.
- **Tailored resume**: reorders and rewords your real experience for the job. Anything the AI invents is detected and reverted.
- **Resume Coach**: a chat agent that can look up your profile, saved jobs and match reports, and remembers the conversation.
- **Cover letter**: written from your profile and fact-checked before it's shown.
- **PDF import**: upload an existing resume and it fills in your profile.
- **Core app**: login, a master profile, job tracking, resumes with version history, and PDF export.

## Architecture

```mermaid
flowchart LR
    U(["User"]) --> FE["React frontend<br/>(Vercel)"]
    FE -- "HTTPS + JWT" --> API

    subgraph BE["FastAPI backend (Render)"]
        direction TB
        API["REST API<br/>auth, profile, jobs, resumes"]
        AI["AI layer<br/>LangGraph pipeline<br/>coach agent, guardrails"]
        EMB["Embedding model<br/>(runs locally)"]
        API --> AI --> EMB
    end

    API --> PG[("Neon PostgreSQL<br/>+ pgvector")]
    AI --> GROQ["Groq API<br/>LLMs + Prompt Guard"]
```

The browser only talks to the FastAPI backend. The backend stores data and vectors in one Postgres database and calls Groq for the language models. Embeddings are computed inside the backend, so profile text isn't sent to an embedding service.

## How the AI pipeline works

```mermaid
flowchart TD
    S([Start]) --> SAFE["Safety check<br/>prompt-injection classifier"]
    S --> JD["Analyze JD<br/>LLM extracts required skills"]
    JD --> EV["Find evidence<br/>keyword + vector search over profile"]
    EV --> FIT["Assess fit<br/>LLM: strengths, weaknesses, gaps"]
    SAFE --> REP["Build report<br/>score computed in code"]
    FIT --> REP
    REP -->|"analyze mode"| R([Match report])
    REP -->|"tailor mode"| W["Write resume<br/>LLM rewrites bullets"]
    W --> G["Guardrail<br/>code checks skills, numbers, sources"]
    G --> FC["Fact-check<br/>second LLM reviews each claim"]
    FC -->|"problems found, max 2 tries"| W
    FC -->|"clean"| OUT([Tailored resume])
```

The steps run as a **LangGraph** workflow, and each finished step streams to the UI as live progress. If a saved report already matches the same job and profile, the analysis steps are skipped. The AI may reword and reorder, but it can never add skills, jobs or numbers. Plain code enforces that rule, not a prompt.

## Tech stack

- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, JWT auth
- **Database:** PostgreSQL (Neon) with pgvector
- **AI:** LangChain, LangGraph, Groq LLMs, fastembed (local embeddings), Llama Prompt Guard
- **Frontend:** React, Redux Toolkit Query, React Router, Vite
- **Quality:** pytest, LLM evals, ruff, eslint

## Run locally

```bash
# Backend
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # set DATABASE_URL, SECRET_KEY, GROQ_API_KEY
alembic upgrade head
fastapi dev app/main.py     # http://localhost:8000/docs

# Frontend
cd frontend
npm install
npm run dev                 # http://localhost:5173
```

## Tests

```bash
pytest -q             # unit tests for the guardrail and skill matching
python -m evals.run   # runs the AI pipeline on sample jobs and reports quality metrics
```
