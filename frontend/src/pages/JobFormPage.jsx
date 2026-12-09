import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useCreateJobMutation, useGetJobQuery, useUpdateJobMutation } from '../api';
import { ErrorBox, Field, Loading } from '../components/ui';
import { JOB_STATUSES } from '../utils';

// Used for both /jobs/new and /jobs/:jobId/edit
export default function JobFormPage() {
  const { jobId } = useParams();
  const { data: job, isLoading, error } = useGetJobQuery(jobId, { skip: !jobId });

  if (jobId && isLoading) return <Loading />;
  if (error) return <main className="page"><ErrorBox error={error} /></main>;
  return <JobForm job={job} />;
}

function JobForm({ job }) {
  const navigate = useNavigate();
  const [createJob, createState] = useCreateJobMutation();
  const [updateJob, updateState] = useUpdateJobMutation();
  const { isLoading, error } = job ? updateState : createState;

  const [form, setForm] = useState({
    title: job?.title ?? '',
    company: job?.company ?? '',
    location: job?.location ?? '',
    url: job?.url ?? '',
    status: job?.status ?? 'saved',
    description: job?.description ?? '',
    notes: job?.notes ?? '',
  });
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function handleSubmit(e) {
    e.preventDefault();
    // Empty optional fields are sent as null.
    const body = { ...form, location: form.location || null, url: form.url || null, notes: form.notes || null };
    try {
      const saved = job ? await updateJob({ id: job.id, ...body }).unwrap() : await createJob(body).unwrap();
      navigate(`/jobs/${saved.id}`);
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <main className="page narrow">
      <h1>{job ? 'Edit job' : 'Add job'}</h1>
      <form className="card stack" onSubmit={handleSubmit}>
        <ErrorBox error={error} />
        <div className="grid">
          <Field label="Job title">
            <input name="title" required value={form.title} onChange={change} />
          </Field>
          <Field label="Company">
            <input name="company" required value={form.company} onChange={change} />
          </Field>
          <Field label="Location">
            <input name="location" value={form.location} onChange={change} />
          </Field>
          <Field label="Status">
            <select name="status" value={form.status} onChange={change}>
              {JOB_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </Field>
        </div>
        <Field label="Job posting URL">
          <input name="url" type="url" value={form.url} onChange={change} />
        </Field>
        <Field label="Job description">
          <textarea name="description" rows={10} required value={form.description} onChange={change} />
        </Field>
        <Field label="Notes">
          <textarea name="notes" rows={3} value={form.notes} onChange={change} />
        </Field>
        <div className="row">
          <button className="btn primary" disabled={isLoading}>
            {isLoading ? 'Saving…' : 'Save'}
          </button>
          <button type="button" className="btn" onClick={() => navigate(-1)}>
            Cancel
          </button>
        </div>
      </form>
    </main>
  );
}
