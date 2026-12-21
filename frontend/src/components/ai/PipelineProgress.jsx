// Live checklist of what the AI pipeline is doing. The names match the LangGraph nodes
// in app/ai/tailor_graph.py, and each line appears when the backend says that step finished.

const LABELS = {
  safety_check: 'Checked the job post for hidden instructions',
  analyze_jd: 'Read the job description',
  retrieve_evidence: 'Found evidence in your profile',
  assess_fit: 'Reviewed strengths and gaps',
  build_report: 'Scored the match',
  write_resume: 'Rewrote your resume for this job',
  guardrail: 'Checked for invented skills and numbers',
  fact_check: 'Fact-checked every rewritten line',
  finalize: 'Finished',
};

const ANALYZE = ['analyze_jd', 'retrieve_evidence', 'assess_fit', 'build_report'];
const WRITE = ['write_resume', 'guardrail', 'fact_check', 'finalize'];

const NOW = {
  analyze_jd: 'Reading the job description…',
  retrieve_evidence: 'Searching your profile for evidence…',
  assess_fit: 'Reviewing strengths and gaps…',
  build_report: 'Scoring the match…',
  write_resume: 'Rewriting your resume…',
  guardrail: 'Checking for invented skills and numbers…',
  fact_check: 'Fact-checking the rewrite…',
  finalize: 'Finishing up…',
};

// What runs next? Good enough for a progress line: the real order is decided by the graph.
function nextStep(mode, steps, reuseReport) {
  if (steps.at(-1) === 'fact_check') return 'finalize_or_retry';
  const plan = mode === 'analyze' ? ANALYZE : reuseReport ? WRITE : [...ANALYZE, ...WRITE];
  // safety_check runs in parallel and can finish at any time, so ignore it here.
  const last = steps.filter((s) => plan.includes(s)).at(-1);
  const index = last ? plan.indexOf(last) + 1 : 0;
  return plan[index] ?? null;
}

export default function PipelineProgress({ mode, steps, reuseReport }) {
  const next = nextStep(mode, steps, reuseReport);
  let writes = 0;

  return (
    <div className="card pipeline" aria-live="polite">
      <h3>{mode === 'tailor' ? 'Tailoring your resume' : 'Analyzing the match'}</h3>
      <p className="muted small">This usually takes 10–40 seconds on the free AI tier.</p>
      <ol className="steps">
        {mode === 'tailor' && reuseReport && (
          <li className="step done">
            <span className="step-icon">✓</span>Reused your saved match report
          </li>
        )}
        {steps.map((node, i) => {
          if (node === 'write_resume') writes += 1;
          const retry = node === 'write_resume' && writes > 1;
          return (
            <li key={i} className="step done">
              <span className="step-icon">✓</span>
              {retry ? 'Rewrote again, fixing the problems the checks found' : LABELS[node] || node}
            </li>
          );
        })}
        {next && (
          <li className="step active">
            <span className="spinner" aria-hidden="true" />
            {next === 'finalize_or_retry' ? 'Reviewing the check results…' : NOW[next]}
          </li>
        )}
      </ol>
    </div>
  );
}
