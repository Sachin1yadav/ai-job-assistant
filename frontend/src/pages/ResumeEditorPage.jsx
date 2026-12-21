import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  useDeleteResumeMutation,
  useGetResumeQuery,
  useGetResumeVersionsQuery,
  useLazyGetResumeVersionQuery,
  useUpdateResumeMutation,
} from '../api';
import TailoringNotes from '../components/ai/TailoringNotes';
import ResumeForm from '../components/ResumeForm';
import ResumePreview from '../components/ResumePreview';
import { ErrorBox, Loading } from '../components/ui';
import { cleanResume, withDefaults } from '../resume';
import { formatDate } from '../utils';

export default function ResumeEditorPage() {
  const { resumeId } = useParams();
  const { data: resume, isLoading, error } = useGetResumeQuery(resumeId);
  if (isLoading) return <Loading />;
  if (error) return <main className="page"><ErrorBox error={error} /></main>;
  // key: a different resume gets a fresh editor state
  return <ResumeEditor key={resume.id} resume={resume} />;
}

function ResumeEditor({ resume }) {
  const navigate = useNavigate();
  const [saved, setSaved] = useState(() => ({ title: resume.title, data: withDefaults(resume.data) }));
  const [title, setTitle] = useState(saved.title);
  const [draft, setDraft] = useState(saved.data);
  const [formKey, setFormKey] = useState(0); // bump to reset the form inputs
  const [loadedVersion, setLoadedVersion] = useState('');

  const { data: versions = [] } = useGetResumeVersionsQuery(resume.id);
  const [getVersion] = useLazyGetResumeVersionQuery();
  const [updateResume, updateState] = useUpdateResumeMutation();
  const [deleteResume, deleteState] = useDeleteResumeMutation();

  const hasChanges = title !== saved.title || JSON.stringify(draft) !== JSON.stringify(saved.data);

  function replaceDraft(data) {
    setDraft(data);
    setFormKey((k) => k + 1);
  }

  async function handleSave() {
    try {
      const res = await updateResume({ id: resume.id, title, data: cleanResume(draft) }).unwrap();
      const next = { title: res.title, data: withDefaults(res.data) };
      setSaved(next);
      setTitle(next.title);
      replaceDraft(next.data);
      setLoadedVersion('');
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  async function handleLoadVersion(versionNo) {
    if (!versionNo) {
      setLoadedVersion('');
      replaceDraft(saved.data);
      return;
    }
    const { data: version } = await getVersion({ id: resume.id, versionNo });
    if (version) {
      replaceDraft(withDefaults(version.data));
      setLoadedVersion(versionNo); // show the banner only once the data is loaded
    }
  }

  async function handleDelete() {
    if (!window.confirm('Delete this resume?')) return;
    try {
      await deleteResume(resume.id).unwrap();
      navigate('/resumes');
    } catch {
      // error is shown by <ErrorBox />
    }
  }

  return (
    <main className="page wide">
      <Link to="/resumes">← Resumes</Link>
      <div className="row-between">
        <input className="title-input" value={title} onChange={(e) => setTitle(e.target.value)} />
        <div className="row">
          <select value={loadedVersion} onChange={(e) => handleLoadVersion(e.target.value)}>
            <option value="">Latest (v{resume.current_version})</option>
            {versions
              .filter((v) => v.version_no !== resume.current_version)
              .map((v) => (
                <option key={v.version_no} value={v.version_no}>
                  v{v.version_no} · {formatDate(v.created_at)}
                </option>
              ))}
          </select>
          {hasChanges && <span className="muted">Unsaved changes</span>}
          <button className="btn primary" onClick={handleSave} disabled={!hasChanges || updateState.isLoading}>
            {updateState.isLoading ? 'Saving…' : 'Save'}
          </button>
          <button className="btn" onClick={() => window.print()}>
            Download PDF
          </button>
          <button className="btn danger" onClick={handleDelete}>
            Delete
          </button>
        </div>
      </div>

      <TailoringNotes report={resume.match_report} jobId={resume.job_id} />
      {loadedVersion && <p className="info-box">Showing v{loadedVersion}. Save to make it the latest version.</p>}
      <ErrorBox error={updateState.error || deleteState.error} />

      <div className="editor">
        <ResumeForm key={formKey} value={draft} onChange={setDraft} />
        <ResumePreview data={draft} />
      </div>
    </main>
  );
}
