import { useState } from 'react';
import { useGetProfileQuery, useUpdateProfileMutation } from '../api';
import ResumeForm from '../components/ResumeForm';
import ResumePreview from '../components/ResumePreview';
import { ErrorBox, Loading } from '../components/ui';
import { cleanResume, withDefaults } from '../resume';

export default function ProfilePage() {
  const { data: profile, isLoading, error } = useGetProfileQuery();
  if (isLoading) return <Loading />;
  if (error) return <main className="page"><ErrorBox error={error} /></main>;
  return <ProfileEditor profile={profile} />;
}

function ProfileEditor({ profile }) {
  const [saved, setSaved] = useState(() => withDefaults(profile.data));
  const [draft, setDraft] = useState(saved);
  const [updateProfile, { isLoading, error }] = useUpdateProfileMutation();
  const hasChanges = JSON.stringify(draft) !== JSON.stringify(saved);

  async function handleSave() {
    try {
      const res = await updateProfile(cleanResume(draft)).unwrap();
      const data = withDefaults(res.data);
      setSaved(data);
      setDraft(data);
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <main className="page wide">
      <div className="row-between">
        <h1>Master Profile</h1>
        <div className="row">
          {hasChanges && <span className="muted">Unsaved changes</span>}
          <button className="btn primary" onClick={handleSave} disabled={!hasChanges || isLoading}>
            {isLoading ? 'Saving…' : 'Save'}
          </button>
        </div>
      </div>
      <ErrorBox error={error} />
      <div className="editor">
        <ResumeForm value={draft} onChange={setDraft} />
        <ResumePreview data={draft} />
      </div>
    </main>
  );
}
