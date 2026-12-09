import { createSlice } from '@reduxjs/toolkit';

// Only the token lives in Redux. The user object comes from the /auth/me query.
const authSlice = createSlice({
  name: 'auth',
  initialState: { token: localStorage.getItem('token') },
  reducers: {
    loggedIn(state, action) {
      state.token = action.payload;
      localStorage.setItem('token', action.payload);
    },
    loggedOut(state) {
      state.token = null;
      localStorage.removeItem('token');
    },
  },
});

export const { loggedIn, loggedOut } = authSlice.actions;
export default authSlice.reducer;
