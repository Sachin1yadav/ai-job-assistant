import { useState } from 'react';
import { useDispatch } from 'react-redux';
import { Link, useLocation } from 'react-router-dom';
import { useLoginMutation } from '../api';
import { loggedIn } from '../authSlice';
import AuthLayout from '../components/AuthLayout';
import { ErrorBox, Field } from '../components/ui';

export default function LoginPage() {
  const dispatch = useDispatch();
  const location = useLocation();
  const [login, { isLoading, error }] = useLoginMutation();
  const [email, setEmail] = useState(location.state?.email ?? '');
  const [password, setPassword] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    try {
      const res = await login({ email, password }).unwrap();
      dispatch(loggedIn(res.access_token)); // PublicOnly then redirects to the app
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <AuthLayout>
      <form className="card stack" onSubmit={handleSubmit}>
        <h1>Log in</h1>
        {location.state?.registered && <p className="success-box">Account created. Please log in.</p>}
        <ErrorBox error={error} />
        <Field label="Email">
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Password">
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <button className="btn primary" disabled={isLoading}>
          {isLoading ? 'Logging in…' : 'Log in'}
        </button>
        <p className="muted center">
          No account? <Link to="/register">Sign up</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
