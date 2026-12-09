# AI Job Assistant — Frontend

React + Vite + Redux Toolkit (RTK Query) + React Router. Plain CSS.

```bash
npm install
cp .env.example .env     # VITE_API_URL=http://localhost:8000/api/v1
npm run dev              # http://localhost:5173
```

## Files

| File | What it does |
|---|---|
| `src/api.js` | Every API call, in one place (RTK Query) |
| `src/authSlice.js` | Login token (also saved in localStorage) |
| `src/App.jsx` | Routes, login guard and navbar |
| `src/pages/` | One file per page |
| `src/components/ResumeForm.jsx` | Editor shared by the Profile page and the Resume editor |
| `src/components/ResumePreview.jsx` | Resume layout; "Download PDF" prints only this |
| `src/resume.js` | Helpers for the resume data shape |

The API it calls is listed in [../docs/README.md](../docs/README.md).

Deploy on Vercel: root directory `frontend`, env `VITE_API_URL=https://<render-app>.onrender.com/api/v1`.
