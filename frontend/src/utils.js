export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1').replace(/\/+$/, '');
export const API_ORIGIN = API_URL.replace(/\/api\/v\d+$/, '');

// This demo runs on free hosting and a free AI tier, so say so when the server or AI is unavailable.
const SERVER_ASLEEP =
  "Can't reach the server right now. This demo runs on free hosting, which sleeps when idle and can take up to a minute to wake up. Please try again shortly.";

export const JOB_STATUSES = ['saved', 'applied', 'interview', 'offer', 'rejected'];

// Short error text for the UI.
export function errorMessage(error) {
  if (!error) return '';
  if (error.status === 'FETCH_ERROR' || error.status === 'TIMEOUT_ERROR') return SERVER_ASLEEP;
  const detail = error.data?.detail;
  if (typeof detail === 'string') return detail;
  // Hosting proxy errors (no JSON body) while the server starts or restarts.
  if ([502, 503, 504].includes(error.status) || error.status === 'PARSING_ERROR') return SERVER_ASLEEP;
  // 422 from FastAPI: show only the first problem, e.g. "email: invalid email"
  if (Array.isArray(detail) && detail[0]) {
    const field = detail[0].loc?.at(-1);
    const msg = detail[0].msg.replace(/^Value error, /, '');
    return typeof field === 'string' ? `${field}: ${msg}` : msg;
  }
  if (typeof error.status === 'number' && error.status >= 500) {
    return 'The server hit an unexpected error. Please try again in a moment.';
  }
  return 'Something went wrong. Please try again.';
}

export function formatDate(value) {
  if (!value) return '';
  return new Date(value).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
}
