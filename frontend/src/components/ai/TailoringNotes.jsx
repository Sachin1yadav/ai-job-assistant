// Shown above an AI-tailored resume: what the AI changed, and what the safety checks caught.
import { Link } from 'react-router-dom';

export default function TailoringNotes({ report, jobId }) {
  const t = report?.tailoring;
  if (!t) return null;
  const issues = t.guardrail.issues_caught;

  return (
    <details className="card notes">
      <summary>
        <strong>AI tailoring notes</strong>
        <span className="muted">
          Job keywords {t.ats_before.percent}% → {t.ats_after.percent}% · {issues.length} problem
          {issues.length === 1 ? '' : 's'} caught and fixed · match score {report.score}/100
        </span>
      </summary>

      <div className="two-col">
        <div>
          <h4>What changed</h4>
          <ul className="plain-list">
            {t.changes.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4>Truth checks</h4>
          <p className="muted small">
            Code and a second AI checked every line against your profile. Anything unsupported was put back to your
            original wording{t.guardrail.attempts > 1 ? `, and the writer had ${t.guardrail.attempts} tries` : ''}.
          </p>
          {issues.length === 0 ? (
            <p>No problems found.</p>
          ) : (
            <ul className="plain-list">
              {issues.map((i) => (
                <li key={i}>{i}</li>
              ))}
            </ul>
          )}
        </div>
      </div>
      {jobId && (
        <p className="small">
          <Link to={`/jobs/${jobId}`}>See the full match report →</Link>
        </p>
      )}
    </details>
  );
}
