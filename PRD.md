# AI Job Assistant — PRD

**One line:** Save your resume once. Add a job. Get a resume for that job, built **only from what is true about you**. Edit it and download a PDF.

**Rules:** free tools only. Learning project: backend first (Phase 1), AI second (Phase 2).

## User flow

1. Sign up / log in
2. Fill in your **Master Profile** (Phase 2: upload a PDF and the AI fills it)
3. Add a job (title, company, description)
4. Create a resume for the job (Phase 2: the AI tailors it)
5. Edit it, save versions, download a PDF

## Features

| # | Feature | Phase |
|---|---|---|
| 1 | Register, login, settings, delete account | 1 |
| 2 | Master Profile (basics, summary, skills, experience, projects, education) | 1 |
| 3 | Jobs: add, edit, delete, status, search, pages | 1 |
| 4 | Resumes: create from profile, edit, versions, PDF | 1 |
| 5 | PDF upload → AI fills the profile | 2 |
| 6 | Match report: score + matched / missing skills (RAG) | 2 |
| 7 | AI-tailored resume (multi-agent + guardrail) | 2 |
| 8 | Resume coach chat (memory + tools) | 2 |
| 9 | Evals + daily AI limit | 2 |

## Main AI rule (Phase 2)

The AI may **reorder and rephrase** your content. It may **never add** skills, jobs or numbers that aren't in your profile. Plain Python code (the guardrail) checks this; it doesn't rely on the AI behaving.

## Docs

- [docs/README.md](docs/README.md): tools, tables, endpoints
- [docs/phase1-backend.md](docs/phase1-backend.md): build the backend step by step
- [docs/phase2-ai.md](docs/phase2-ai.md): the AI part
