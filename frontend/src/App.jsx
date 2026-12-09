import { useDispatch, useSelector } from 'react-redux';
import { BrowserRouter, Link, Navigate, NavLink, Outlet, Route, Routes } from 'react-router-dom';
import { api, useMeQuery } from './api';
import { loggedOut } from './authSlice';
import { ErrorBox, Loading } from './components/ui';
import JobDetailPage from './pages/JobDetailPage';
import JobFormPage from './pages/JobFormPage';
import JobsPage from './pages/JobsPage';
import LoginPage from './pages/LoginPage';
import ProfilePage from './pages/ProfilePage';
import RegisterPage from './pages/RegisterPage';
import ResumeEditorPage from './pages/ResumeEditorPage';
import ResumesPage from './pages/ResumesPage';
import SettingsPage from './pages/SettingsPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<PublicOnly />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route element={<RequireAuth />}>
          <Route index element={<Navigate to="/jobs" replace />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/jobs" element={<JobsPage />} />
          <Route path="/jobs/new" element={<JobFormPage />} />
          <Route path="/jobs/:jobId" element={<JobDetailPage />} />
          <Route path="/jobs/:jobId/edit" element={<JobFormPage />} />
          <Route path="/resumes" element={<ResumesPage />} />
          <Route path="/resumes/:resumeId" element={<ResumeEditorPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>

        <Route
          path="*"
          element={
            <main className="page center">
              <h1>Page not found</h1>
              <Link to="/">Go home</Link>
            </main>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

// Logged-out users can only see login / register.
function PublicOnly() {
  const token = useSelector((state) => state.auth.token);
  return token ? <Navigate to="/" replace /> : <Outlet />;
}

// Logged-in pages: top navbar + the page.
function RequireAuth() {
  const dispatch = useDispatch();
  const token = useSelector((state) => state.auth.token);
  const { data: user, isLoading, error } = useMeQuery(undefined, { skip: !token });

  if (!token) return <Navigate to="/login" replace />;
  if (isLoading) return <Loading />;
  if (error) return <main className="page"><ErrorBox error={error} /></main>;

  const logout = () => {
    dispatch(loggedOut());
    dispatch(api.util.resetApiState());
  };

  return (
    <>
      <header className="navbar">
        <strong>AI Job Assistant</strong>
        <nav>
          <NavLink to="/jobs">Jobs</NavLink>
          <NavLink to="/resumes">Resumes</NavLink>
          <NavLink to="/profile">Profile</NavLink>
          <NavLink to="/settings">Settings</NavLink>
        </nav>
        <span className="muted">{user?.name}</span>
        <button className="btn" onClick={logout}>
          Log out
        </button>
      </header>
      <Outlet />
    </>
  );
}
