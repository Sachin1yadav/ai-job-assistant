// Single-column, ATS-friendly resume. This same markup is printed to PDF (see @media print in index.css).

function dateRange(start, end, current) {
  return [start, current ? 'Present' : end].filter(Boolean).join(' – ');
}

function Bullets({ bullets }) {
  const items = bullets.filter((b) => b.text?.trim());
  if (!items.length) return null;
  return (
    <ul>
      {items.map((b) => (
        <li key={b.id}>{b.text}</li>
      ))}
    </ul>
  );
}

export default function ResumePreview({ data }) {
  const { basics, summary, skills, experience, projects, education } = data;
  const contact = [basics.email, basics.phone, basics.location].filter(Boolean);

  return (
    <article className="resume">
      <h1>{basics.name || 'Your Name'}</h1>
      {basics.headline && <p>{basics.headline}</p>}
      <p className="resume-contact">
        {contact.join(' · ')}
        {basics.links
          .filter((l) => l.url)
          .map((l, i) => (
            <a key={i} href={l.url}>
              {l.label || l.url}
            </a>
          ))}
      </p>

      {summary && (
        <section>
          <h2>Summary</h2>
          <p>{summary}</p>
        </section>
      )}

      {skills.length > 0 && (
        <section>
          <h2>Skills</h2>
          {skills.map((s) => (
            <p key={s.id}>
              <strong>{s.group}:</strong> {s.items.join(', ')}
            </p>
          ))}
        </section>
      )}

      {experience.length > 0 && (
        <section>
          <h2>Experience</h2>
          {experience.map((e) => (
            <div className="resume-entry" key={e.id}>
              <div className="row-between">
                <strong>
                  {e.role}
                  {e.company && ` — ${e.company}`}
                </strong>
                <span>{dateRange(e.start, e.end, e.current)}</span>
              </div>
              <Bullets bullets={e.bullets} />
            </div>
          ))}
        </section>
      )}

      {projects.length > 0 && (
        <section>
          <h2>Projects</h2>
          {projects.map((p) => (
            <div className="resume-entry" key={p.id}>
              <strong>{p.name}</strong>
              {p.tech.length > 0 && <span> | {p.tech.join(', ')}</span>}
              <Bullets bullets={p.bullets} />
            </div>
          ))}
        </section>
      )}

      {education.length > 0 && (
        <section>
          <h2>Education</h2>
          {education.map((e) => (
            <div className="row-between" key={e.id}>
              <span>
                <strong>{e.degree}</strong>
                {e.school && ` — ${e.school}`}
                {e.grade && ` (${e.grade})`}
              </span>
              <span>{dateRange(e.start, e.end)}</span>
            </div>
          ))}
        </section>
      )}
    </article>
  );
}
