# How the backend works (simple version)

For a frontend developer who is new to Python and backends.

## 1. The folders, compared to frontend

| Folder / file | What it is | Frontend comparison |
|---|---|---|
| `app/main.py` | Starts the app, plugs in routers | `main.tsx` / `App.tsx` |
| `app/core/config.py` | Reads `.env` | `import.meta.env` |
| `app/core/db.py` | Connects to Postgres | an API client setup (like an axios instance) |
| `app/core/security.py` | Hash passwords, make/read tokens | auth helper utils |
| `app/models/` | **Database tables** as classes | (no frontend match: this is the DB) |
| `app/schemas/` | **JSON shapes** for requests and responses | TypeScript `type` / `interface` |
| `app/api/routers/` | **Endpoints** (URLs) | Express routes / React Router routes |
| `app/api/deps.py` | Things every endpoint needs: DB session, logged-in user | React hooks like `useAuth()` |
| `app/services/` | Shared logic used by more than one router | shared `utils/` |
| `alembic/versions/` | Database changes over time ("migrations") | git history, but for tables |

**Model vs schema:** a model is how data is **stored** (a table). A schema is how data is **sent** (JSON).
`User` (model) has `hashed_password`, but `UserOut` (schema) doesn't, so the password never leaves the server.

## 2. What happens on one request

Example: React calls `GET /api/v1/profile` with the header `Authorization: Bearer <token>`.

```
React
  │  GET /api/v1/profile  + token
  ▼
main.py           finds the router: profile.router handles "/profile"
  ▼
deps.py           runs first, before your endpoint:
                    get_db()           -> opens a DB session
                    get_current_user() -> token -> user id -> User row (or 401)
  ▼
routers/profile.py   get_profile(user, db) runs, with user and db already filled in
  ▼
services/profile_service.py   get_or_create_profile() -> SELECT from "profiles" table
  ▼
schemas/profile.py   ProfileOut decides which fields go back as JSON
  ▼
React gets JSON:  { id, user_id, data: {...}, updated_at }
```

If the body is wrong (for example, a missing field), FastAPI rejects it with **422** before your code runs. The schema does that check.

## 3. The login flow

1. **Register**: `POST /auth/register` saves the user (password hashed) and an empty profile.
2. **Login**: `POST /auth/login` checks the password and returns an `access_token`.
3. **React** stores the token and sends `Authorization: Bearer <token>` on every request.
4. **Protected endpoint**: `CurrentUser` reads the token and gives the endpoint the user.
   The user id **always comes from the token**, never from the URL or body.

## 4. How the tables are linked

```
users (id)  1 ──── 1  profiles (user_id -> users.id)
```

- `profiles.user_id` is a **foreign key**: it must be an existing user's id.
- It's `unique`, so there is one profile per user.
- `ON DELETE CASCADE`: deleting a user deletes their profile.
- `profiles.data` holds the whole resume as JSON. Its shape is `ResumeData` in `schemas/resume_data.py`.

## 5. Adding a new feature: write files in this order

Use the same order every time (for example, for Jobs):

1. **Model:** `app/models/job.py` (the table)
2. **Register the model:** add it to `app/models/__init__.py`
3. **Migration:** create the table in the database
   ```powershell
   alembic revision --autogenerate -m "create jobs"
   alembic upgrade head
   ```
4. **Schemas:** `app/schemas/job.py` (`JobCreate` for input, `JobOut` for output)
5. **Router:** `app/api/routers/jobs.py` (the endpoints)
6. **Plug it in:** `app.include_router(jobs.router, prefix="/api/v1")` in `main.py`
7. **Try it:** open http://127.0.0.1:8000/docs and test it there

Changed a model later (for example, added a column)? Run step 3 again.

## 6. Status

| Part | Status |
|---|---|
| Register, login, `/auth/me` | done |
| Profile (`GET`/`PUT /profile`) | done |
| Users: change name/password, delete account (Step 9) | next. Empty file: `routers/users.py` |
| Jobs (Step 11) | later. Empty files: `models/job.py`, `schemas/job.py`, `routers/jobs.py` |
| Resumes | later. Empty files: `models/resume.py`, `schemas/resume.py`, `routers/resume.py` |

## 7. Run it

```powershell
cd ai-job
.\.venv\Scripts\Activate.ps1     # use ai-job's own venv
fastapi dev app/main.py           # http://127.0.0.1:8000/docs
```
