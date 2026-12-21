import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useGetJobsQuery } from '../api';
import { ErrorBox, Loading, Pagination, StatusBadge } from '../components/ui';
import { formatDate, JOB_STATUSES } from '../utils';

export default function JobsPage() {
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');

  const params = { page, size: 10 };
  if (search) params.search = search;
  if (status) params.status = status;
  const { data, isLoading, error } = useGetJobsQuery(params);

  function handleSearch(e) {
    e.preventDefault();
    setSearch(searchInput.trim());
    setPage(1);
  }

  return (
    <main className="page">
      <div className="row-between">
        <h1>Jobs</h1>
        <Link className="btn primary" to="/jobs/new">
          + Add job
        </Link>
      </div>

      <form className="row" onSubmit={handleSearch}>
        <input placeholder="Search title or company" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} />
        <button className="btn">Search</button>
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          {JOB_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </form>

      <ErrorBox error={error} />
      {isLoading && <Loading />}
      {data && data.items.length === 0 && <p className="muted center">No jobs found.</p>}

      {data && data.items.length > 0 && (
        <table className="table">
          <thead>
            <tr>
              <th>Job</th>
              <th>Location</th>
              <th>Status</th>
              <th>Match</th>
              <th>Added</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((job) => (
              <tr key={job.id}>
                <td>
                  <Link to={`/jobs/${job.id}`}>{job.title}</Link>
                  <div className="muted">{job.company}</div>
                </td>
                <td>{job.location || '—'}</td>
                <td>
                  <StatusBadge status={job.status} />
                </td>
                <td>{job.match_score != null ? <span className="score-pill">{job.match_score}</span> : <span className="muted">—</span>}</td>
                <td>{formatDate(job.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {data && <Pagination page={data.page} pages={data.pages} onChange={setPage} />}
    </main>
  );
}
