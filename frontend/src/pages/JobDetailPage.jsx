import { Link, useNavigate, useParams } from 'react-router-dom';
import { useCreateResumeMutation, useDeleteJobMutation, useGetJobQuery, useUpdateJobMutation } from '../api';
import { ErrorBox, Loading } from '../components/ui';
import { formatDate, JOB_STATUSES } from '../utils';

export default function JobDetailPage() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const { data: job, isLoading, error } = useGetJobQuery(jobId);
  const [updateJob, updateState] = useUpdateJobMutation();
  const [deleteJob, deleteState] = useDeleteJobMutation();
  const [createResume, createState] = useCreateResumeMutation();

  if (isLoading) return <Loading />;
  if (error) return <main className="page"><ErrorBox error={error} /></main>;

  async function handleDelete() {
    if (!window.confirm('Delete this job?')) return;
    try {
      await deleteJob(job.id).unwrap();
      navigate('/jobs');
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  async function handleCreateResume() {
    try {
      const resume = await createResume({ title: `${job.title} — ${job.company}`, job_id: job.id }).unwrap();
      navigate(`/resumes/${resume.id}`);
    } catch {
      // error is shown by <ErrorBox />
    }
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
          <select value={job.status} onChange={(e) => updateJob({ id: job.id, status: e.target.value })}>
            {JOB_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <button className="btn primary" onClick={handleCreateResume} disabled={createState.isLoading}>
            Create resume
          </button>
          <Link className="btn" to={`/jobs/${job.id}/edit`}>
            Edit
          </Link>
          <button className="btn danger" onClick={handleDelete}>
            Delete
          </button>
        </div>
      </div>

      <ErrorBox error={updateState.error || deleteState.error || createState.error} />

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
    </main>
  );
}
