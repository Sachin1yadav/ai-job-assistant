import { useState } from 'react';
import { useDispatch } from 'react-redux';
import { api, useChangePasswordMutation, useDeleteAccountMutation, useMeQuery, useUpdateMeMutation } from '../api';
import { loggedOut } from '../authSlice';
import { ErrorBox, Field } from '../components/ui';

export default function SettingsPage() {
  const dispatch = useDispatch();
  const { data: user } = useMeQuery();
  const [updateMe, updateState] = useUpdateMeMutation();
  const [changePassword, passwordState] = useChangePasswordMutation();
  const [deleteAccount, deleteState] = useDeleteAccountMutation();

  const [name, setName] = useState(user?.name ?? '');
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' });

  async function handleName(e) {
    e.preventDefault();
    await updateMe({ name }).unwrap().catch(() => {});
  }

  async function handlePassword(e) {
    e.preventDefault();
    try {
      await changePassword(passwords).unwrap();
      setPasswords({ current_password: '', new_password: '' });
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  async function handleDelete() {
    if (!window.confirm('Delete your account?')) return;
    try {
      await deleteAccount().unwrap();
      dispatch(loggedOut());
      dispatch(api.util.resetApiState());
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <main className="page narrow">
      <h1>Settings</h1>

      <form className="card stack" onSubmit={handleName}>
        <h3>Account</h3>
        <p className="muted">{user?.email}</p>
        <ErrorBox error={updateState.error} />
        <Field label="Name">
          <input required value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <button className="btn primary" disabled={updateState.isLoading}>
          Save name
        </button>
      </form>

      <form className="card stack" onSubmit={handlePassword}>
        <h3>Change password</h3>
        <ErrorBox error={passwordState.error} />
        {passwordState.isSuccess && <p className="success-box">Password changed.</p>}
        <Field label="Current password">
          <input
            type="password"
            required
            value={passwords.current_password}
            onChange={(e) => setPasswords({ ...passwords, current_password: e.target.value })}
          />
        </Field>
        <Field label="New password (min 8 characters)">
          <input
            type="password"
            required
            minLength={8}
            value={passwords.new_password}
            onChange={(e) => setPasswords({ ...passwords, new_password: e.target.value })}
          />
        </Field>
        <button className="btn primary" disabled={passwordState.isLoading}>
          Change password
        </button>
      </form>

      <section className="card stack">
        <h3>Delete account</h3>
        <ErrorBox error={deleteState.error} />
        <button className="btn danger" onClick={handleDelete} disabled={deleteState.isLoading}>
          Delete my account
        </button>
      </section>
    </main>
  );
}
