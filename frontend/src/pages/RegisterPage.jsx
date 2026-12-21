import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useRegisterMutation } from '../api';
import AuthLayout from '../components/AuthLayout';
import { ErrorBox, Field } from '../components/ui';

export default function RegisterPage() {
  const navigate = useNavigate();
  const [register, { isLoading, error }] = useRegisterMutation();
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  async function handleSubmit(e) {
    e.preventDefault();
    try {
      await register(form).unwrap();
      navigate('/login', { state: { registered: true, email: form.email } });
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <AuthLayout>
      <form className="card stack" onSubmit={handleSubmit}>
        <h1>Create account</h1>
        <ErrorBox error={error} />
        <Field label="Full name">
          <input name="name" required value={form.name} onChange={change} />
        </Field>
        <Field label="Email">
          <input name="email" type="email" required value={form.email} onChange={change} />
        </Field>
        <Field label="Password (min 8 characters)">
          <input name="password" type="password" required minLength={8} value={form.password} onChange={change} />
        </Field>
        <button className="btn primary" disabled={isLoading}>
          {isLoading ? 'Creating…' : 'Create account'}
        </button>
        <p className="muted center">
          Have an account? <Link to="/login">Log in</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
