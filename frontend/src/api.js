import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';
import { loggedOut } from './authSlice';
import { API_URL } from './utils';

const baseQuery = fetchBaseQuery({
  baseUrl: API_URL,
  prepareHeaders: (headers, { getState }) => {
    const token = getState().auth.token;
    if (token) headers.set('Authorization', `Bearer ${token}`);
    return headers;
  },
});

// If the token is expired or invalid (401), log out. A failed login is not a logout.
async function baseQueryWithLogout(args, apiCtx, extra) {
  const result = await baseQuery(args, apiCtx, extra);
  if (result.error?.status === 401 && apiCtx.endpoint !== 'login') {
    apiCtx.dispatch(loggedOut());
    apiCtx.dispatch(api.util.resetApiState());
  }
  return result;
}

export const api = createApi({
  baseQuery: baseQueryWithLogout,
  tagTypes: ['Me', 'Profile', 'Job', 'Resume', 'Usage', 'Chat'],
  endpoints: (build) => ({
    // Auth + account
    register: build.mutation({ query: (body) => ({ url: '/auth/register', method: 'POST', body }) }),
    login: build.mutation({ query: (body) => ({ url: '/auth/login', method: 'POST', body }) }),
    me: build.query({ query: () => '/auth/me', providesTags: ['Me'] }),
    updateMe: build.mutation({
      query: (body) => ({ url: '/users/me', method: 'PATCH', body }),
      invalidatesTags: ['Me'],
    }),
    changePassword: build.mutation({ query: (body) => ({ url: '/users/me/password', method: 'POST', body }) }),
    deleteAccount: build.mutation({ query: () => ({ url: '/users/me', method: 'DELETE' }) }),

    // Profile
    getProfile: build.query({ query: () => '/profile', providesTags: ['Profile'] }),
    updateProfile: build.mutation({
      query: (data) => ({ url: '/profile', method: 'PUT', body: { data } }),
      invalidatesTags: ['Profile'],
    }),

    // Jobs
    getJobs: build.query({ query: (params) => ({ url: '/jobs', params }), providesTags: ['Job'] }),
    getJob: build.query({ query: (id) => `/jobs/${id}`, providesTags: ['Job'] }),
    createJob: build.mutation({ query: (body) => ({ url: '/jobs', method: 'POST', body }), invalidatesTags: ['Job'] }),
    updateJob: build.mutation({
      query: ({ id, ...body }) => ({ url: `/jobs/${id}`, method: 'PATCH', body }),
      invalidatesTags: ['Job'],
    }),
    deleteJob: build.mutation({
      query: (id) => ({ url: `/jobs/${id}`, method: 'DELETE' }),
      invalidatesTags: ['Job', 'Resume'], // resumes show the job title
    }),

    // Resumes
    getResumes: build.query({ query: (params) => ({ url: '/resumes', params }), providesTags: ['Resume'] }),
    getResume: build.query({ query: (id) => `/resumes/${id}`, providesTags: ['Resume'] }),
    createResume: build.mutation({
      query: (body) => ({ url: '/resumes', method: 'POST', body }),
      invalidatesTags: ['Resume'],
    }),
    updateResume: build.mutation({
      query: ({ id, ...body }) => ({ url: `/resumes/${id}`, method: 'PUT', body }),
      invalidatesTags: ['Resume'],
    }),
    deleteResume: build.mutation({
      query: (id) => ({ url: `/resumes/${id}`, method: 'DELETE' }),
      invalidatesTags: ['Resume'],
    }),
    getResumeVersions: build.query({ query: (id) => `/resumes/${id}/versions`, providesTags: ['Resume'] }),
    getResumeVersion: build.query({ query: ({ id, versionNo }) => `/resumes/${id}/versions/${versionNo}` }),

    // AI (Phase 2). Every AI call changes the daily usage count, so it invalidates 'Usage'.
    getAiUsage: build.query({ query: () => '/ai/usage', providesTags: ['Usage'] }),
    importProfilePdf: build.mutation({
      query: (file) => {
        const body = new FormData(); // multipart upload; the browser sets the Content-Type
        body.append('file', file);
        return { url: '/profile/import', method: 'POST', body };
      },
      invalidatesTags: ['Usage'],
    }),
    writeCoverLetter: build.mutation({
      query: (jobId) => ({ url: `/jobs/${jobId}/cover-letter`, method: 'POST' }),
      invalidatesTags: ['Job', 'Usage'],
    }),
    getChat: build.query({
      query: (jobId) => ({ url: '/coach/messages', params: jobId ? { job_id: jobId } : {} }),
      providesTags: (result, error, jobId) => [{ type: 'Chat', id: jobId || 'general' }],
    }),
    sendChat: build.mutation({
      query: (body) => ({ url: '/coach/messages', method: 'POST', body }),
      invalidatesTags: (result, error, { job_id }) => [{ type: 'Chat', id: job_id || 'general' }, 'Usage'],
    }),
    clearChat: build.mutation({
      query: (jobId) => ({ url: '/coach/messages', method: 'DELETE', params: jobId ? { job_id: jobId } : {} }),
      invalidatesTags: (result, error, jobId) => [{ type: 'Chat', id: jobId || 'general' }],
    }),
  }),
});

export const {
  useRegisterMutation,
  useLoginMutation,
  useMeQuery,
  useUpdateMeMutation,
  useChangePasswordMutation,
  useDeleteAccountMutation,
  useGetProfileQuery,
  useUpdateProfileMutation,
  useGetJobsQuery,
  useGetJobQuery,
  useCreateJobMutation,
  useUpdateJobMutation,
  useDeleteJobMutation,
  useGetResumesQuery,
  useGetResumeQuery,
  useCreateResumeMutation,
  useUpdateResumeMutation,
  useDeleteResumeMutation,
  useGetResumeVersionsQuery,
  useLazyGetResumeVersionQuery,
  useGetAiUsageQuery,
  useImportProfilePdfMutation,
  useWriteCoverLetterMutation,
  useGetChatQuery,
  useSendChatMutation,
  useClearChatMutation,
} = api;

// Runs the LangGraph pipeline on the backend and reports each step as it finishes.
// RTK Query can't read a streamed response, so this one uses fetch() directly.
// The server sends one JSON object per line (NDJSON): {type:"step"}, then {type:"done"} or {type:"error"}.
export async function runAiPipeline({ jobId, mode, token, onStep }) {
  const res = await fetch(`${API_URL}/jobs/${jobId}/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
    body: JSON.stringify({ mode }),
  });
  if (!res.ok) {
    // Errors before the stream starts (404, 429 daily limit, empty profile) are normal JSON errors.
    const data = await res.json().catch(() => ({}));
    throw { status: res.status, data };
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop(); // the last piece may be an incomplete line: keep it for the next chunk
    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line);
      if (event.type === 'step') onStep?.(event.node);
      if (event.type === 'error') throw { status: 500, data: { detail: event.detail } };
      if (event.type === 'done') return event;
    }
  }
  throw { status: 500, data: { detail: 'The connection closed before the AI finished. Please try again.' } };
}
