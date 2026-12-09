# AI Job Assistant — Docs

| Doc | What |
|---|---|
| [how-it-works.md](how-it-works.md) | Short guide: folders, request flow, how files link, what to write first |
| [phase1-backend.md](phase1-backend.md) | **Start here.** Python + FastAPI + SQL, step by step with code |
| [phase2-ai.md](phase2-ai.md) | Later: LLM, RAG, embeddings, agents, evals |

## Free tools

| Part | Tool |
|---|---|
| Backend | Python 3.12 + FastAPI |
| Database | Neon PostgreSQL (free) |
| Backend hosting | Render (free) |
| Frontend | React + Redux Toolkit → Vercel (free) |
| AI (Phase 2) | Gemini API (free tier) |

## How it fits

```
React (5173)  ──HTTP + JWT──▶  FastAPI (8000)  ──SQL──▶  Neon Postgres
                                     │
                                     └── Phase 2 ──▶ Gemini API
```

## Tables

| Table | Columns | Relation |
|---|---|---|
| `users` | id, name, email (unique), hashed_password, created_at | — |
| `profiles` | id, user_id (unique), data (JSON), updated_at | 1 user → 1 profile |
| `jobs` | id, user_id, title, company, location, url, description, status, notes, analysis, created_at, updated_at | 1 user → many jobs |
| `resumes` | id, user_id, job_id, title, data (JSON), current_version, match_report, created_at, updated_at | 1 user → many resumes; resume → 0 or 1 job |
| `resume_versions` | id, resume_id, version_no, data (JSON), created_at | 1 resume → many versions |

Deleting a user deletes all their rows (`ON DELETE CASCADE`). Deleting a job keeps its resumes (`SET NULL`).

## API endpoints (prefix `/api/v1`)

| Method | URL | Does |
|---|---|---|
| POST | `/auth/register` | create user + empty profile |
| POST | `/auth/login` | returns `access_token` |
| GET | `/auth/me` | current user |
| PATCH | `/users/me` | change name |
| POST | `/users/me/password` | change password |
| DELETE | `/users/me` | delete account + all data |
| GET / PUT | `/profile` | read / save profile |
| GET | `/jobs?search=&status=&page=&size=` | list my jobs |
| POST | `/jobs` | add job |
| GET / PATCH / DELETE | `/jobs/{id}` | one job |
| GET | `/resumes?page=&size=` | list my resumes |
| POST | `/resumes` | new resume (copy of profile) |
| GET / PUT / DELETE | `/resumes/{id}` | one resume (PUT = new version) |
| GET | `/resumes/{id}/versions` | version list |
| GET | `/resumes/{id}/versions/{n}` | one old version |

**Security rule:** the user id always comes from the token, never from the URL or body. Another user's item returns **404**.
