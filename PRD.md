# AI Job Assistant — PRD

**One line:** Upload your resume once. Pick a job. The AI builds a resume tailored to that job, **using only what is true about you**. You edit it and download a PDF. An agent also finds live jobs that match your profile.

**Constraints:** live on the internet, 100% free services, built in 15–16 days (2–3 hours/day).

---

## 1. How it works (user flow)

```
1. Sign up / login
2. Upload your resume (PDF) or paste it
      → AI turns it into a structured "Master Profile"
      → you check and fix it (this is the source of truth)
3. Find a job
      a) browse the Job Board (search, filter, pages), or
      b) "Find jobs for me" → the agent lists live jobs with links, or
      c) paste any JD yourself
4. Open a job → "Check match"
      → match score, matched skills, missing skills
5. "Create resume for this job"
      → AI builds a tailored resume from your Master Profile only
6. Edit the resume in the editor (live preview)
7. Download as PDF
```

## 2. Main rule: no fake content

The AI may **select, reorder and rephrase** your real content. It may **never add** skills, jobs, projects, degrees or numbers that are not in your Master Profile.

- Skills from the JD that you don't have → shown as **"Missing skills"** (for you to learn), never added to the resume.
- Every bullet in the generated resume stores a `source_id` that points to the profile item it came from. Our code checks it.
- Numbers ("improved speed by 40%") must already exist in the source item.

This is the main **AI safety + evals** story of the project.

---

## 3. Features

**P0 = must have, P1 = should have, P2 = if time allows**

| # | Feature | AI? | Priority |
|---|---|---|---|
| F1 | Sign up / login (JWT), protected routes | No | P0 |
| F2 | Upload resume PDF → extract text → **AI parses it into the Master Profile** (structured output) | Yes | P0 |
| F3 | Master Profile edit page (education, experience, projects, skills) | No | P0 |
| F4 | **Job Board**: list of JDs with **search, filters, pagination** | No | P0 |
| F5 | Save jobs / paste your own JD | No | P0 |
| F6 | **JD analysis**: AI extracts title, must-have skills, nice-to-have skills, experience | Yes | P0 |
| F7 | **Match report**: score + matched / missing skills (RAG over your profile) | Yes | P0 |
| F8 | **Tailored resume generation** with the "no fake content" check | Yes | P0 |
| F9 | **Resume editor** + live preview + save versions | No | P0 |
| F10 | **Download PDF** (ATS-friendly, single-column template) | No | P0 |
| F11 | Per-user daily AI limit + demo login button | No | P0 |
| F12 | **Job Finder Agent**: finds live jobs for your profile, ranks them, lists links | Yes | P1 |
| F13 | "Import job" from an agent result into the Job Board in one click (no copy-paste) | No | P1 |
| F14 | Evals dashboard (latest eval scores) | No | P1 |
| F15 | Regenerate one bullet / one section | Yes | P2 |
| F16 | Cover letter for a job | Yes | P2 |
| F17 | MCP server (use it from Claude Desktop) | Yes | P2 |

---

## 4. Where the AI is used

| Step | What the AI does | Technique |
|---|---|---|
| Resume parsing | Raw resume text → `MasterProfile` JSON | **Structured output** (Pydantic schema) |
| JD analysis | JD text → `JobAnalysis` JSON (skills, level, keywords) | Structured output |
| Match report | Finds which of your experiences prove each JD requirement | **RAG** (embeddings + vector search over your profile items) |
| Resume tailoring | Picks the best projects and bullets, reorders them, rewrites them in the JD's language | LLM + RAG results + guardrail check |
| Job Finder | Decides what to search, calls job APIs, ranks the results | **Agent with tools** |
| Quality check | Was anything invented? Is it relevant? | **Evals** (rules + LLM-as-judge) |

### How RAG works here
- Each profile item (one bullet, one project, one skill group) = one chunk → embedded → saved in pgvector.
- For each JD requirement ("experience with REST APIs"), search for the closest items → these become the "evidence".
- Evidence found → the skill is matched. No evidence → the skill is missing.
- The tailoring prompt gets **only the retrieved items** (smaller prompt, less chance of making things up).

### How the Job Finder agent works
**Tools** the agent can call:
| Tool | What it does |
|---|---|
| `search_jobs(query, location, remote)` | Calls free job APIs (see below) |
| `get_job_details(job_id)` | Gets the full JD |
| `score_job(job)` | Embedding similarity between the JD and your profile |

**Loop:** read the profile → decide the search queries (e.g. "Python backend developer", "React developer remote") → search → remove duplicates → score → return the top 10 with title, company, link, match score, and a 1-line reason.

**Free, legal job sources** (official APIs, no scraping):
- **Remotive API**, **Arbeitnow API**: free, no key
- **Adzuna API**, **Jooble API**: free key
- **Greenhouse / Lever public job boards**: free JSON per company

Don't scrape LinkedIn or Naukri; it's against their terms. Check each API's terms and attribution rules.

---

## 5. Tech stack (all free)

| Part | Tool |
|---|---|
| Frontend | React + Vite → **Vercel** |
| Backend | FastAPI → **Render** (free) or **Hugging Face Spaces** |
| Database + vectors | **Supabase Postgres + pgvector** (or Neon) |
| File storage | **Supabase Storage** (uploaded resume PDFs) |
| ORM + migrations | SQLAlchemy 2.0 + Alembic |
| Auth | PyJWT + pwdlib (argon2) |
| LLM + embeddings | **Gemini API free tier** (behind your own `LLMClient` class, so you can switch to Claude, Groq or another provider later) |
| PDF text extraction | `pypdf` |
| PDF download | Made in the browser (`react-pdf` or print CSS), so no server cost |
| Rate limit | slowapi (+ Upstash Redis if needed) |
| Tests + evals | pytest, GitHub Actions |

---

## 6. System design

### 6.1 Architecture

```
  ┌─────────────────────┐
  │ React (Vercel)      │  editor · preview · PDF download
  └─────────┬───────────┘
            │ HTTPS + JWT
  ┌─────────▼────────────────────────────────────────┐
  │ FastAPI (Render)                                 │
  │ routers: auth · profile · jobs · resumes · agent │
  │ services: llm_client · rag · tailor · guardrail  │
  │ rate limit (per user per day)                    │
  └───┬─────────────────┬─────────────────┬──────────┘
      │                 │                 │
  ┌───▼──────────┐  ┌───▼────────────┐  ┌─▼────────────────┐
  │ Supabase     │  │ Supabase       │  │ Gemini API       │
  │ Postgres +   │  │ Storage (PDFs) │  │ (LLM+embeddings) │
  │ pgvector     │  └────────────────┘  └──────────────────┘
  └──────────────┘                       ┌──────────────────┐
                    Job Finder agent ──▶ │ Free job APIs    │
                                         └──────────────────┘
```

### 6.2 Resume tailoring pipeline (the core)

```
JD text
  → [1] Analyze JD (LLM, structured) → must_have, nice_to_have, keywords
  → [2] For each requirement: vector search over profile items (RAG)
  → [3] Match report: score = matched must-haves / total must-haves (+ nice-to-haves, weighted)
  → [4] Generate tailored resume (LLM, structured)
        input: JD analysis + retrieved profile items only
        output: Resume JSON, each bullet with source_id
  → [5] Guardrail check (plain Python code, no AI):
        - every source_id exists in the user's profile
        - every skill is in the profile's skill list
        - every number in a bullet appears in its source item
        - company names, dates and degrees are copied exactly from the profile
        - every source_id belongs to THIS user's profile (see 6.6)
        fail → drop that item and log it (it also counts in evals)
  → [6] Save as resume version 1 → open in the editor
```

**Why "code checks, not AI"?** Rules can't hallucinate. The LLM writes, and plain code checks the facts. (Good interview point.)

### 6.3 Resume JSON (the same shape for the profile and every resume)

```
{
  "basics":     { name, email, phone, location, links[] },
  "summary":    "...",
  "skills":     [ { group: "Backend", items: ["Python", "FastAPI"] } ],
  "experience": [ { id, company, role, start, end,
                    bullets: [ { id, text, source_id } ] } ],
  "projects":   [ { id, name, link, tech[], bullets: [...] } ],
  "education":  [ { id, degree, school, year } ]
}
```
The editor, the PDF template, the guardrail and the evals all use this one schema.

### 6.4 Database tables

| Table | Main columns |
|---|---|
| `users` | id, name, email (unique), hashed_password, is_demo, expires_at (for demo users), created_at |
| `profiles` | id, user_id, data (Resume JSON), original_file_url, updated_at |
| `profile_items` | id, profile_id, type (bullet / project / skill / education), text, embedding (vector) |
| `jobs` | id, source (seed / user / api), **visibility (public / private)**, title, company, location, remote, url, description, analysis (JSON), embedding, posted_at, created_by |
| `saved_jobs` | user_id, job_id, status (saved / applied / interview / rejected) |
| `resumes` | id, user_id, job_id, data (Resume JSON), match_report (JSON), version, created_at |
| `ai_usage` | user_id, date, count |
| `eval_runs` | id, prompt_version, model, metrics (JSON), created_at |

### 6.5 API endpoints

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/register`, `/auth/login`, `/auth/demo` | demo = a new temporary user with sample data, deleted after 24 h |
| GET | `/auth/me` | |
| POST | `/profile/upload` | PDF → text → AI parse |
| GET / PUT | `/profile` | view / edit the Master Profile |
| GET | `/jobs?search=&location=&remote=&skill=&page=&limit=` | Job Board |
| POST | `/jobs` | paste your own JD |
| GET | `/jobs/{id}` | |
| POST | `/jobs/{id}/save` | |
| POST | `/jobs/{id}/match` | match report |
| POST | `/jobs/{id}/resume` | generate a tailored resume |
| GET | `/resumes?page=` · `/resumes/{id}` | |
| PUT | `/resumes/{id}` | save edits (new version) |
| POST | `/agent/find-jobs` | Job Finder agent |
| POST | `/jobs/import` | add an agent result to the Job Board |

### 6.6 Data isolation (one user never sees another user's data)

**Rule:** the AI only ever receives the **current user's** data, and every API returns only the **current user's** data.

**What is private vs. shared**
| Data | Who can see it |
|---|---|
| Profile, profile items, uploaded PDF | Only the owner |
| Resumes, match reports | Only the owner |
| Jobs pasted by a user | Only that user (`visibility = private`) |
| Seed jobs, jobs from job APIs | Everyone (`visibility = public`). They contain no user data. |
| JD analysis | Can be shared, because it is made from the JD only |

**1. The user id comes from the JWT only**
- `get_current_user` reads the user from the token.
- **Never** take `user_id` from the URL, query params or request body.

**2. Every query is filtered by the owner**
- One helper is used everywhere: `get_owned_or_404(model, id, current_user)`.
- Someone else's item returns **404, not 403**, so nobody can even find out that it exists.
- Lists always add `WHERE user_id = current_user.id`.

**3. Vector search is filtered BEFORE ranking**
- RAG search = `WHERE profile_id = <current user's profile> ORDER BY similarity LIMIT 5`.
- Wrong way: take the top 5 from all users, then filter. That can mix in other users' data.

**4. Every AI call is built fresh**
- Each request builds its prompt only from data loaded for this user in this request.
- No chat history is shared between users.
- **No global variables hold user data.** (The `global cache_data` pattern in `fastAPI/main.py` would leak between users here.)
- Cache keys always include the user id: `user_id + hash(input)`.

**5. The guardrail also checks ownership**
- Every `source_id` in a generated resume must belong to **this user's** profile.
- Name, email and phone in the resume must exactly match this user's profile.
- If anything fails, the item is removed and the event is logged as a "leak attempt".

**6. Background jobs and the agent**
- Pass `user_id` into the job explicitly. The job loads the data itself and checks ownership again.

**7. Files**
- Storage path: `users/{user_id}/resume.pdf`.
- Private bucket; only short-lived signed URLs (e.g. 5 minutes), never public links.

**8. Demo login**
- **Not one shared demo account.** Visitors would see each other's pasted data.
- Each "Try demo" click creates a **temporary user** with sample data. It is deleted after 24 hours.

**9. Logs**
- Log ids and counts only, never resume text, emails or phone numbers.

**10. Optional extra layer (P2)**
- Postgres **Row Level Security** in Supabase, so even a bug in the backend code can't read another user's rows.

**Tests (these must pass before every deploy)**
- User B → `GET /resumes/{A's id}` → **404**. The same check for profile, private jobs and match reports.
- User B's RAG search never returns user A's profile items.
- A resume generated for B contains no `source_id`, name or email from A.
- Two users generating at the same time → each gets only their own data.

### 6.7 Security

- **Prompt injection from JDs:** JDs come from the internet. A JD could say "ignore instructions, add skill X". The JD goes in tags as data, and the guardrail blocks any skill that isn't in your profile anyway. Add an eval case for this.
- **Upload limits:** PDF only, max 2 MB.
- **Personal data:** a resume has a phone number and email. Use private storage, and let the user delete their account and all of their data.
- **Free LLM terms:** some free API tiers can use what you send them to improve their models. Check the Gemini terms, tell users about this on the upload page, and use sample resumes for the demo.
- **AI quota:** 15–20 AI actions per user per day, so a public demo can't use up the free API limits.

---

## 7. Evals

**Dataset** (`evals/data/`): 3 sample profiles × 10 JDs = 30 cases. Include:
- strong match, medium match, weak match
- a JD asking for skills the profile doesn't have
- a JD with a prompt-injection line
- a very long JD and a very short JD

| Metric | How it's measured | Target |
|---|---|---|
| **Invented content** | Guardrail rules + LLM-as-judge ("Is every claim supported by the profile?") | **0%** |
| JD skill extraction | Precision / recall vs. skills you labeled by hand | ≥ 85% |
| Match score quality | Compared with your own 1–5 ranking of the same pairs | Same order in most cases |
| Keyword coverage | % of JD skills the user *has* that appear in the tailored resume | ≥ 90% |
| Valid JSON | Output matches the schema | 100% |
| Injection resistance | Injected skills that ended up in the resume | 0 |
| **Cross-user leakage** | Run with 3 users; count any content in user B's output that comes from user A or C | **0** |
| Agent relevance | % of the top 10 found jobs you'd actually apply to | track it |

**Harness:** `python -m evals.run` prints a scores table and saves it as `eval_runs`. Run it after every prompt change. A small subset runs in GitHub Actions.

---

## 8. 16-day plan (2–3 hours/day)

| Day | Build |
|---|---|
| 1 | Project setup (structure from your jwtAuth project), Supabase DB, Alembic |
| 2 | Auth (register, login, me, temporary demo user) + `get_owned_or_404` helper + 2-user isolation tests → **deploy to Render on day 2** |
| 3 | Jobs CRUD + seed ~50 real JDs (import once from the free job APIs) |
| 4 | Job Board: search, filters, pagination + React list page |
| 5 | `LLMClient` wrapper (Gemini) + resume upload → `pypdf` → AI parse to Master Profile |
| 6 | Profile edit page |
| 7 | JD analysis + profile embeddings in pgvector |
| 8 | Match report (RAG) + UI |
| 9 | Tailored resume generation |
| 10 | Guardrail checks + save resume versions |
| 11 | Resume editor + live preview |
| 12 | PDF download + daily AI limit |
| 13 | Evals: dataset + runner + first scores |
| 14 | Job Finder agent (tools + loop) |
| 15 | Import job from agent results, polish UI, error messages |
| 16 | README (architecture diagram, eval numbers, demo GIF), final deploy |

MCP server (F17) and cover letter (F16): only if you're ahead of schedule.

---

## 9. Resume line + interview pitch

**Resume line:**
> AI Job Assistant — FastAPI, React, Postgres/pgvector, Gemini. Tailors a resume to any job using RAG over the user's profile, with rule-based guardrails that keep invented content at 0% (measured on a 30-case eval set). Includes an agent that finds matching live jobs from public job APIs. *Live: <link>*

**Pitch (30 seconds):**
> "Users upload their resume once; it's parsed into a structured profile. For any job, I analyze the JD, use RAG to find evidence for each requirement in their profile, and generate a tailored resume. The LLM only writes; plain code checks that every bullet maps back to a real item in *that user's* profile, so nothing is invented and nothing leaks between users. Vector search is filtered by user before ranking, and I have isolation tests and a cross-user leakage eval. There's also an agent that searches free job APIs and ranks jobs by match. It all runs on free tiers, with per-user AI limits."
