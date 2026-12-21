// Shows the AI match report (shape: MatchReport in app/ai/schemas.py).
import { formatDate } from '../../utils';

const VERDICTS = {
  strong_fit: { label: 'Strong fit', tone: 'good', icon: '✓' },
  good_fit: { label: 'Good fit', tone: 'good', icon: '✓' },
  stretch: { label: 'Stretch', tone: 'warning', icon: '!' },
  weak_fit: { label: 'Weak fit', tone: 'critical', icon: '✕' },
};

const SKILL_STATUS = {
  strong: { label: 'Have it', tone: 'good', icon: '✓' },
  partial: { label: 'Related', tone: 'warning', icon: '~' },
  missing: { label: 'Missing', tone: 'critical', icon: '✕' },
};

// Status is always shown as icon + text, never color alone.
export function StatusTag({ tone, icon, label }) {
  return (
    <span className={`status-tag ${tone}`}>
      <span aria-hidden="true">{icon}</span>
      {label}
    </span>
  );
}

// One row of a meter list: name, bar, figure. value is 0-100, or null for "not applicable".
export function Meter({ label, value, hint }) {
  return (
    <div className="meter" title={hint}>
      <span className="meter-label">{label}</span>
      <span className="meter-track">
        {value != null && <span className="meter-fill" style={{ width: `${Math.max(value, 2)}%` }} />}
      </span>
      <span className="meter-value">{value == null ? '—' : `${value}%`}</span>
    </div>
  );
}

function SkillList({ title, skills }) {
  if (!skills.length) return null;
  return (
    <div>
      <h4>{title}</h4>
      <ul className="skill-list">
        {skills.map((s) => {
          const status = SKILL_STATUS[s.status];
          const proof = s.evidence[0]?.text;
          return (
            <li key={s.skill}>
              <div className="skill-row">
                <strong>{s.skill}</strong>
                <StatusTag {...status} />
              </div>
              {proof && (
                <p className="muted small evidence" title={proof}>
                  {proof}
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

export default function MatchReport({ report }) {
  const { fit, job, skills, keywords, safety } = report;
  const verdict = VERDICTS[fit.verdict] ?? VERDICTS.stretch;
  const must = skills.filter((s) => s.importance === 'must');
  const nice = skills.filter((s) => s.importance === 'nice');
  const breakdown = report.score_breakdown;
  const pct = (v) => (v < 0 ? null : v);

  return (
    <div className="stack">
      {safety?.flagged && (
        <p className="warning-box">
          <strong>Heads up:</strong> this job post contains text that looks like instructions to an AI (prompt
          injection). It was treated as plain data, and every AI output was checked against your real profile.
        </p>
      )}

      <section className="card report-head">
        <div className="hero">
          <div className="hero-number">
            {report.score}
            <span>/100</span>
          </div>
          <StatusTag {...verdict} />
        </div>
        <div className="report-summary">
          <p>{fit.summary}</p>
          <div className="meters">
            <Meter label="Must-have skills" value={pct(breakdown.must_have)} hint="Have it = 1, related = 0.5" />
            <Meter label="Nice-to-have skills" value={pct(breakdown.nice_to_have)} />
            <Meter label="Job keywords in profile" value={keywords.percent} hint="ATS-style keyword coverage" />
          </div>
          <p className="muted small">
            Score = 75% must-have + 25% nice-to-have coverage. {job.role_title} · {job.seniority}
            {job.years_experience ? ` · ${job.years_experience}+ years asked` : ''} · analyzed {formatDate(report.generated_at)}
          </p>
        </div>
      </section>

      <section className="card">
        <h3>Skills the job asks for</h3>
        <div className="two-col">
          <SkillList title="Must have" skills={must} />
          <SkillList title="Nice to have" skills={nice} />
        </div>
      </section>

      <div className="two-col">
        <section className="card">
          <h3>Strengths</h3>
          <ul className="point-list">
            {fit.strengths.map((p) => (
              <li key={p.title}>
                <strong>{p.title}</strong>
                <p className="muted">{p.detail}</p>
              </li>
            ))}
          </ul>
        </section>
        <section className="card">
          <h3>Weak spots</h3>
          <ul className="point-list">
            {fit.weaknesses.map((p) => (
              <li key={p.title}>
                <strong>{p.title}</strong>
                <p className="muted">{p.detail}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {fit.gap_advice.length > 0 && (
        <section className="card">
          <h3>How to close the gaps</h3>
          <dl className="advice">
            {fit.gap_advice.map((g) => (
              <div key={g.skill}>
                <dt>{g.skill}</dt>
                <dd>{g.advice}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      <div className="two-col">
        <section className="card">
          <h3>Improve your resume</h3>
          <ul className="plain-list">
            {fit.resume_tips.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
        </section>
        <section className="card">
          <h3>Likely interview questions</h3>
          <ol className="plain-list numbered">
            {fit.interview_questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ol>
        </section>
      </div>

      {keywords.missing.length > 0 && (
        <section className="card">
          <h3>Job keywords not in your profile</h3>
          <p className="muted small">Only add these if they're true for you.</p>
          <div className="chips">
            {keywords.missing.map((k) => (
              <span className="chip" key={k}>
                {k}
              </span>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
