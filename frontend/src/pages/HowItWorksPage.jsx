import { useEffect } from 'react';
import { useSelector } from 'react-redux';
import { Link } from 'react-router-dom';

export const GITHUB_URL = 'https://github.com/Sachin1yadav/ai-job-assistant';

const PIPELINE = [
  ['Safety check', 'Classifier scores the job post for prompt injection. Runs in parallel.', 'Model'],
  ['Analyze job', 'Extracts required and nice-to-have skills as structured JSON.', 'LLM'],
  ['Find evidence', 'Hybrid search over the profile: keywords first, then pgvector similarity.', 'Code'],
  ['Assess fit', 'Writes strengths, weaknesses and gap advice from the evidence table.', 'LLM'],
  ['Build report', 'Score = 75% must-have + 25% nice-to-have coverage. Computed, not guessed.', 'Code'],
  ['Write resume', 'Reorders and rewords real bullets. Each bullet must cite its source id.', 'LLM'],
  ['Guardrail', 'Rejects new skills, numbers or bullets that are not in the profile.', 'Code'],
  ['Fact-check', 'A second model flags unsupported claims. If anything is flagged, it retries (max 2).', 'LLM'],
];

const DECISIONS = [
  ['Graph, not one prompt', 'LangGraph runs small focused steps with parallel branches, conditional routing and a retry loop. Each step can be tested, cached and given the right model size.'],
  ['Facts enforced by code', 'A prompt asks the model not to invent; code guarantees it. The final resume is assembled from the real profile, and the model only supplies wording and order.'],
  ['Hybrid retrieval', 'A small embedding model misses acronyms such as "RAG", so exact and keyword matches run first and vector search catches synonyms. The 0.45 threshold was measured, not guessed.'],
  ['One database', 'App data, JSON documents and vectors all live in PostgreSQL with pgvector. No separate vector store to run or keep in sync.'],
  ['Streamed progress', 'The backend streams one event per finished step (NDJSON), so the user sees real progress instead of a 30-second spinner.'],
  ['Built for free tiers', 'Two model sizes, compact prompts, cached reports and a per-user daily quota keep it inside Groq’s free limits. Embeddings run locally on ONNX (~270 MB).'],
];

const SECURITY = [
  'Passwords hashed with argon2; stateless JWT auth.',
  'Every query is scoped to the user from the token. Other users’ items return 404, not 403.',
  'Job posts and PDFs are wrapped as data, scored by Llama Prompt Guard, and limited by the output guardrail.',
  'Agent tools are read-only and bound to the current user. No tool accepts a user id.',
  'Daily AI quota per user, using an atomic Postgres upsert. Refunded if the provider fails.',
];

const STACK = [
  ['Frontend', 'React 19, Redux Toolkit Query, React Router, Vite'],
  ['Backend', 'Python, FastAPI, Pydantic, SQLAlchemy 2, Alembic'],
  ['AI', 'LangChain, LangGraph, Groq (gpt-oss-120b / 20b), Llama Prompt Guard 2, fastembed'],
  ['Data', 'PostgreSQL (Neon), pgvector, JSONB'],
  ['Quality', 'pytest, LLM eval suite, ruff, eslint'],
  ['Hosting', 'Vercel (frontend), Render (backend, Docker), Neon (database)'],
];

export default function HowItWorksPage() {
  const loggedIn = useSelector((state) => Boolean(state.auth.token));

  useEffect(() => {
    const previous = document.title;
    document.title = 'How it’s built · AI Job Assistant';
    return () => {
      document.title = previous;
    };
  }, []);

  return (
    <div className="hiw">
      <header className="hiw-top">
        <Link to="/" className="hiw-brand">
          AI Job Assistant
        </Link>
        <div className="row">
          <a className="btn" href={GITHUB_URL} target="_blank" rel="noreferrer">
            GitHub
          </a>
          <Link className="btn primary" to={loggedIn ? '/jobs' : '/login'}>
            {loggedIn ? 'Back to app' : 'Try the app'}
          </Link>
        </div>
      </header>

      <main className="hiw-main">
        <section className="hiw-hero">
          <p className="hiw-eyebrow">For engineers and hiring managers</p>
          <h1>How this app is built</h1>
          <p className="hiw-lead">
            A full-stack AI app that compares a candidate’s profile with a job description, explains the fit, and
            writes a tailored resume. The core rule: the AI may reword and reorder, but it can never add skills, jobs
            or numbers. Code checks every line.
          </p>
          <div className="hiw-stats">
            <Stat value="9" label="node LangGraph pipeline" />
            <Stat value="0" label="invented skills or numbers in evals" />
            <Stat value="93%" label="skill extraction recall" />
            <Stat value="$0" label="hosting, all free tiers" />
          </div>
        </section>

        <Section title="Architecture" lead="The browser only talks to the API. The API owns all data and every AI call.">
          <div className="arch">
            <ArchCol title="Frontend" host="Vercel">
              <ArchBox name="React app" note="Pages, RTK Query cache, JWT in Redux" />
            </ArchCol>
            <Arrow label="HTTPS + JWT" />
            <ArchCol title="Backend" host="Render · Docker">
              <ArchBox name="REST API" note="FastAPI, auth, ownership checks" />
              <ArchBox name="AI layer" note="LangGraph pipeline, coach agent, guardrails" accent />
              <ArchBox name="Embeddings" note="MiniLM on ONNX, runs in-process" />
            </ArchCol>
            <Arrow label="SQL · HTTPS" />
            <ArchCol title="Services" host="Managed">
              <ArchBox name="PostgreSQL + pgvector" note="Neon · app data and vectors" />
              <ArchBox name="Groq API" note="LLMs and Prompt Guard" />
            </ArchCol>
          </div>
        </Section>

        <Section
          title="What happens when you click “Tailor resume”"
          lead="One request, end to end."
        >
          <ol className="hiw-flow">
            <li>The React app opens a streaming request with the user’s JWT.</li>
            <li>FastAPI verifies the token, checks that the job belongs to this user, and charges one AI credit.</li>
            <li>If a report already exists for the same job and profile, the analysis steps are skipped.</li>
            <li>The LangGraph pipeline runs. Each finished step streams back and ticks off a live checklist in the UI.</li>
            <li>The checked resume and the full report are saved in one transaction as a new resume, version 1.</li>
            <li>The editor opens with notes on what changed and what the checks caught.</li>
          </ol>
        </Section>

        <Section title="The AI pipeline" lead="Small, focused steps. Language models where judgement is needed, plain code where guarantees are needed.">
          <ol className="pipe">
            {PIPELINE.map(([name, text, kind], i) => (
              <li key={name} className="pipe-step">
                <span className="pipe-n">{i + 1}</span>
                <div>
                  <div className="pipe-head">
                    <strong>{name}</strong>
                    <span className={`pipe-kind ${kind.toLowerCase()}`}>{kind}</span>
                  </div>
                  <p>{text}</p>
                </div>
              </li>
            ))}
          </ol>
          <p className="muted hiw-note">
            Steps 6–8 run only in “tailor” mode. Issues from steps 7–8 go back to step 6 as feedback (self-correction).
            Anything still wrong after two tries is reverted to the original text.
          </p>
        </Section>

        <Section title="Key design decisions">
          <div className="hiw-grid">
            {DECISIONS.map(([title, text]) => (
              <div key={title} className="card">
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            ))}
          </div>
        </Section>

        <div className="hiw-two">
          <Section title="Security">
            <ul className="hiw-list">
              {SECURITY.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          </Section>
          <Section title="Quality">
            <ul className="hiw-list">
              <li>Unit tests prove the guardrail catches invented skills, numbers and fake bullets. No LLM needed.</li>
              <li>An eval suite runs the real pipeline on fixed cases, including a prompt-injection job post.</li>
              <li>Results: 93% skill recall, 0 invented skills, 0 invented numbers, injection flagged (score 0.997).</li>
              <li>The eval exits non-zero if anything is invented, so it can gate CI.</li>
            </ul>
          </Section>
        </div>

        <Section title="Tech stack">
          <dl className="hiw-stack">
            {STACK.map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </Section>

        <section className="hiw-cta card">
          <div>
            <h2>Read the code</h2>
            <p className="muted">The README has setup steps, diagrams and the full project layout.</p>
          </div>
          <a className="btn primary" href={GITHUB_URL} target="_blank" rel="noreferrer">
            Open on GitHub
          </a>
        </section>
      </main>
    </div>
  );
}

function Section({ title, lead, children }) {
  return (
    <section className="hiw-section">
      <h2>{title}</h2>
      {lead && <p className="muted hiw-section-lead">{lead}</p>}
      {children}
    </section>
  );
}

function Stat({ value, label }) {
  return (
    <div className="hiw-stat">
      <strong>{value}</strong>
      <span>{label}</span>
    </div>
  );
}

function ArchCol({ title, host, children }) {
  return (
    <div className="arch-col">
      <div className="arch-title">
        <strong>{title}</strong>
        <span>{host}</span>
      </div>
      {children}
    </div>
  );
}

function ArchBox({ name, note, accent }) {
  return (
    <div className={`arch-box${accent ? ' accent' : ''}`}>
      <strong>{name}</strong>
      <span>{note}</span>
    </div>
  );
}

function Arrow({ label }) {
  return (
    <div className="arch-arrow" aria-hidden="true">
      <span>{label}</span>
    </div>
  );
}
