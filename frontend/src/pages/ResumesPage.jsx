import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useCreateResumeMutation, useGetJobsQuery, useGetResumesQuery } from '../api';
import { ErrorBox, Loading, Pagination } from '../components/ui';
import { formatDate } from '../utils';

export default function ResumesPage() {
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const { data, isLoading, error } = useGetResumesQuery({ page, size: 10 });
  const { data: jobs } = useGetJobsQuery({ page: 1, size: 50 });
  const [createResume, createState] = useCreateResumeMutation();
  const [title, setTitle] = useState('');
  const [jobId, setJobId] = useState('');

  async function handleCreate(e) {
    e.preventDefault();
    try {
      const resume = await createResume({ title, job_id: jobId || null }).unwrap();
      navigate(`/resumes/${resume.id}`);
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <main className="page">
      <h1>Resumes</h1>

      <form className="card row" onSubmit={handleCreate}>
        <input placeholder="New resume title" required value={title} onChange={(e) => setTitle(e.target.value)} />
        <select value={jobId} onChange={(e) => setJobId(e.target.value)}>
          <option value="">No job</option>
          {jobs?.items.map((job) => (
            <option key={job.id} value={job.id}>
              {job.title} — {job.company}
            </option>
          ))}
        </select>
        <button className="btn primary" disabled={createState.isLoading}>
          Create from profile
        </button>
      </form>

      <ErrorBox error={error || createState.error} />
      {isLoading && <Loading />}
      {data && data.items.length === 0 && <p className="muted center">No resumes yet.</p>}

      {data && data.items.length > 0 && (
        <table className="table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Job</th>
              <th>Version</th>
              <th>Updated</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((r) => (
              <tr key={r.id}>
                <td>
                  <Link to={`/resumes/${r.id}`}>{r.title}</Link>
                </td>
                <td>{r.job_id ? <Link to={`/jobs/${r.job_id}`}>{r.job_title}</Link> : '—'}</td>
                <td>v{r.current_version}</td>
                <td>{formatDate(r.updated_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {data && <Pagination page={data.page} pages={data.pages} onChange={setPage} />}
    </main>
  );
}
