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
  tagTypes: ['Me', 'Profile', 'Job', 'Resume'],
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
} = api;
