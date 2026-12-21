import { useRef, useState } from 'react';
import { useGetProfileQuery, useImportProfilePdfMutation, useUpdateProfileMutation } from '../api';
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

function hasContent(data) {
  return Boolean(data.summary || data.skills.length || data.experience.length || data.projects.length);
}

function ProfileEditor({ profile }) {
  const [saved, setSaved] = useState(() => withDefaults(profile.data));
  const [draft, setDraft] = useState(saved);
  const [formKey, setFormKey] = useState(0); // bump to reset the form inputs after an import
  const [imported, setImported] = useState(null); // { warnings } after a PDF import
  const [updateProfile, { isLoading, error }] = useUpdateProfileMutation();
  const [importPdf, importState] = useImportProfilePdfMutation();
  const fileInput = useRef(null);
  const hasChanges = JSON.stringify(draft) !== JSON.stringify(saved);

  async function handleSave() {
    try {
      const res = await updateProfile(cleanResume(draft)).unwrap();
      const data = withDefaults(res.data);
      setSaved(data);
      setDraft(data);
      setImported(null);
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  async function handleFile(e) {
    const file = e.target.files?.[0];
    e.target.value = ''; // so picking the same file again still triggers onChange
    if (!file) return;
    if (hasContent(draft) && !window.confirm('Replace the form with the imported resume? Nothing is saved until you click Save.')) {
      return;
    }
    try {
      const res = await importPdf(file).unwrap();
      setDraft(withDefaults(res.data));
      setFormKey((k) => k + 1);
      setImported({ warnings: res.warnings });
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <main className="page wide">
      <div className="row-between">
        <div>
          <h1>Master Profile</h1>
          <p className="muted">Everything true about you. Every tailored resume is built only from this.</p>
        </div>
        <div className="row">
          {hasChanges && <span className="muted">Unsaved changes</span>}
          <input ref={fileInput} type="file" accept="application/pdf" hidden onChange={handleFile} />
          <button className="btn" onClick={() => fileInput.current.click()} disabled={importState.isLoading}>
            {importState.isLoading ? 'Reading PDF…' : 'Import from PDF'}
          </button>
          <button className="btn primary" onClick={handleSave} disabled={!hasChanges || isLoading}>
            {isLoading ? 'Saving…' : 'Save'}
          </button>
        </div>
      </div>

      {imported && (
        <p className="info-box">
          Imported from your PDF. Check every section, fix anything the AI misread, then click <strong>Save</strong>.
        </p>
      )}
      {imported?.warnings.map((w) => (
        <p className="warning-box" key={w}>
          {w}
        </p>
      ))}
      <ErrorBox error={error || importState.error} />

      <div className="editor">
        <ResumeForm key={formKey} value={draft} onChange={setDraft} />
        <ResumePreview data={draft} />
      </div>
    </main>
  );
}
