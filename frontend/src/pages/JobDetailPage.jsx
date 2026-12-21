import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  useCreateResumeMutation,
  useDeleteJobMutation,
  useGetJobQuery,
  useUpdateJobMutation,
  useWriteCoverLetterMutation,
} from '../api';
import CoachChat from '../components/ai/CoachChat';
import MatchReport from '../components/ai/MatchReport';
import PipelineProgress from '../components/ai/PipelineProgress';
import { useAiRun } from '../components/ai/useAiRun';
import { ErrorBox, Loading } from '../components/ui';
import { formatDate, JOB_STATUSES } from '../utils';

const TABS = [
  { id: 'report', label: 'Match report' },
  { id: 'description', label: 'Job description' },
  { id: 'letter', label: 'Cover letter' },
  { id: 'coach', label: 'Ask the coach' },
];

export default function JobDetailPage() {
  const { jobId } = useParams();
  const { data: job, isLoading, error } = useGetJobQuery(jobId);
  if (isLoading) return <Loading />;
  if (error) return <main className="page"><ErrorBox error={error} /></main>;
  return <JobDetail key={job.id} job={job} />;
}

function JobDetail({ job }) {
  const navigate = useNavigate();
  const [tab, setTab] = useState(job.analysis ? 'report' : 'description');
  const [updateJob, updateState] = useUpdateJobMutation();
  const [deleteJob, deleteState] = useDeleteJobMutation();
  const [createResume, createState] = useCreateResumeMutation();
  const ai = useAiRun(job.id);
  const reportIsFresh = job.analysis && !job.analysis_stale;

  async function handleDelete() {
    if (!window.confirm('Delete this job? Its resumes are kept.')) return;
    try {
      await deleteJob(job.id).unwrap();
      navigate('/jobs');
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  async function handleCopyProfile() {
    try {
      const resume = await createResume({ title: `${job.title} — ${job.company}`, job_id: job.id }).unwrap();
      navigate(`/resumes/${resume.id}`);
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  async function handleAnalyze() {
    setTab('report');
    await ai.run('analyze');
  }

  async function handleTailor() {
    setTab('report');
    const result = await ai.run('tailor');
    if (result?.resume_id) navigate(`/resumes/${result.resume_id}`);
  }

  return (
    <main className="page">
      <Link to="/jobs">← Jobs</Link>

      <div className="row-between">
        <div>
          <h1>{job.title}</h1>
          <p className="muted">
            {job.company}
            {job.location && ` · ${job.location}`} · added {formatDate(job.created_at)}
            {job.url && (
              <>
                {' · '}
                <a href={job.url} target="_blank" rel="noreferrer">
                  posting
                </a>
              </>
            )}
          </p>
        </div>
        <div className="row">
          <select
            aria-label="Status"
            value={job.status}
            onChange={(e) => updateJob({ id: job.id, status: e.target.value })}
          >
            {JOB_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <Link className="btn" to={`/jobs/${job.id}/edit`}>
            Edit
          </Link>
          <button className="btn danger" onClick={handleDelete}>
            Delete
          </button>
        </div>
      </div>

      <section className="ai-bar">
        <div>
          <strong>Tailor your application</strong>
          <p className="muted small">
            The AI only reorders and rewords what's already in your profile. It never adds skills, jobs or numbers.
          </p>
        </div>
        <div className="row">
          <button className="btn" onClick={handleAnalyze} disabled={ai.running}>
            {job.analysis ? 'Re-analyze' : 'Analyze match'}
          </button>
          <button className="btn primary" onClick={handleTailor} disabled={ai.running}>
            Tailor resume with AI
          </button>
          <button className="btn ghost" onClick={handleCopyProfile} disabled={createState.isLoading || ai.running}>
            Plain copy of profile
          </button>
        </div>
      </section>

      <ErrorBox error={ai.error || updateState.error || deleteState.error || createState.error} />

      <nav className="tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            aria-selected={tab === t.id}
            className={tab === t.id ? 'active' : ''}
            onClick={() => setTab(t.id)}
          >
            {t.label}
            {t.id === 'report' && job.match_score != null && <span className="tab-count">{job.match_score}</span>}
          </button>
        ))}
      </nav>

      {tab === 'report' && (
        <>
          {ai.running ? (
            <PipelineProgress mode={ai.mode} steps={ai.steps} reuseReport={ai.mode === 'tailor' && reportIsFresh} />
          ) : job.analysis ? (
            <>
              {job.analysis_stale && (
                <p className="info-box">
                  The job description or your profile changed since this report was made.{' '}
                  <button className="link-button" onClick={handleAnalyze}>
                    Re-analyze
                  </button>
                </p>
              )}
              <MatchReport report={job.analysis} />
            </>
          ) : (
            <div className="card empty">
              <h3>No match report yet</h3>
              <p className="muted">
                Get a score, the skills you have and miss, honest strengths and weak spots, and likely interview
                questions. Takes about 10 seconds.
              </p>
              <button className="btn primary" onClick={handleAnalyze}>
                Analyze match
              </button>
            </div>
          )}
        </>
      )}

      {tab === 'description' && (
        <>
          <section className="card">
            <h3>Job description</h3>
            <p className="pre-wrap">{job.description}</p>
          </section>
          {job.notes && (
            <section className="card">
              <h3>Notes</h3>
              <p className="pre-wrap">{job.notes}</p>
            </section>
          )}
        </>
      )}

      {tab === 'letter' && <CoverLetter job={job} />}
      {tab === 'coach' && <CoachChat jobId={job.id} />}
    </main>
  );
}

function CoverLetter({ job }) {
  const [writeLetter, { isLoading, error }] = useWriteCoverLetterMutation();
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(job.cover_letter);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <section className="card stack">
      <div className="row-between">
        <h3>Cover letter</h3>
        <div className="row">
          {job.cover_letter && (
            <button className="btn small" onClick={copy}>
              {copied ? 'Copied' : 'Copy'}
            </button>
          )}
          <button className="btn small primary" onClick={() => writeLetter(job.id)} disabled={isLoading}>
            {isLoading ? 'Writing…' : job.cover_letter ? 'Write a new one' : 'Write with AI'}
          </button>
        </div>
      </div>
      <ErrorBox error={error} />
      {isLoading && (
        <p className="muted">
          <span className="spinner" aria-hidden="true" /> Writing, then fact-checking against your profile…
        </p>
      )}
      {!isLoading && job.cover_letter && <p className="pre-wrap letter">{job.cover_letter}</p>}
      {!isLoading && !job.cover_letter && (
        <p className="muted">A short letter built from your real profile, fact-checked before you see it.</p>
      )}
    </section>
  );
}
