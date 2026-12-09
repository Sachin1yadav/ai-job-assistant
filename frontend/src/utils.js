export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1').replace(/\/+$/, '');

export const JOB_STATUSES = ['saved', 'applied', 'interview', 'offer', 'rejected'];

// Short error text for the UI.
export function errorMessage(error) {
  if (!error) return '';
  if (error.status === 'FETCH_ERROR') return 'Server not reachable';
  const detail = error.data?.detail;
  if (typeof detail === 'string') return detail;
  // 422 from FastAPI: show only the first problem, e.g. "email: invalid email"
  if (Array.isArray(detail) && detail[0]) {
    const field = detail[0].loc?.at(-1);
    const msg = detail[0].msg.replace(/^Value error, /, '');
    return typeof field === 'string' ? `${field}: ${msg}` : msg;
  }
  return 'Something went wrong';
}

export function formatDate(value) {
  if (!value) return '';
  return new Date(value).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
}
