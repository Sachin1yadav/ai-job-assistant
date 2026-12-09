import { useState } from 'react';
import { NEW_ITEM, newBullet } from '../resume';
import { Field } from './ui';

// Editor for one ResumeData object. Used by the Profile page and the Resume editor.
export default function ResumeForm({ value, onChange }) {
  const set = (key, v) => onChange({ ...value, [key]: v });
  const setBasics = (key, v) => set('basics', { ...value.basics, [key]: v });
  const basics = value.basics;

  return (
    <div className="stack">
      <section className="card">
        <h3>Basics</h3>
        <div className="grid">
          <TextInput label="Full name" value={basics.name} onChange={(v) => setBasics('name', v)} />
          <TextInput label="Headline" value={basics.headline} onChange={(v) => setBasics('headline', v)} />
          <TextInput label="Email" type="email" value={basics.email} onChange={(v) => setBasics('email', v)} />
          <TextInput label="Phone" value={basics.phone} onChange={(v) => setBasics('phone', v)} />
          <TextInput label="Location" value={basics.location} onChange={(v) => setBasics('location', v)} />
        </div>
        <Links links={basics.links} onChange={(v) => setBasics('links', v)} />
      </section>

      <section className="card">
        <h3>Summary</h3>
        <textarea rows={4} maxLength={2000} value={value.summary ?? ''} onChange={(e) => set('summary', e.target.value)} />
      </section>

      <ListSection
        title="Skills"
        items={value.skills}
        onChange={(v) => set('skills', v)}
        newItem={NEW_ITEM.skills}
        render={(item, update) => (
          <div className="grid">
            <TextInput label="Group" placeholder="Frontend" value={item.group} onChange={(v) => update({ group: v })} />
            <CommaInput label="Skills (comma separated)" value={item.items} onChange={(v) => update({ items: v })} />
          </div>
        )}
      />

      <ListSection
        title="Experience"
        items={value.experience}
        onChange={(v) => set('experience', v)}
        newItem={NEW_ITEM.experience}
        render={(item, update) => (
          <>
            <div className="grid">
              <TextInput label="Role" value={item.role} onChange={(v) => update({ role: v })} />
              <TextInput label="Company" value={item.company} onChange={(v) => update({ company: v })} />
              <TextInput label="Location" value={item.location} onChange={(v) => update({ location: v })} />
              <TextInput label="Start" type="month" value={item.start} onChange={(v) => update({ start: v })} />
              {!item.current && <TextInput label="End" type="month" value={item.end} onChange={(v) => update({ end: v })} />}
            </div>
            <label className="checkbox">
              <input type="checkbox" checked={item.current ?? false} onChange={(e) => update({ current: e.target.checked })} />
              I currently work here
            </label>
            <Bullets bullets={item.bullets} onChange={(v) => update({ bullets: v })} />
          </>
        )}
      />

      <ListSection
        title="Projects"
        items={value.projects}
        onChange={(v) => set('projects', v)}
        newItem={NEW_ITEM.projects}
        render={(item, update) => (
          <>
            <div className="grid">
              <TextInput label="Name" value={item.name} onChange={(v) => update({ name: v })} />
              <TextInput label="Link" type="url" value={item.link} onChange={(v) => update({ link: v })} />
            </div>
            <CommaInput label="Tech (comma separated)" value={item.tech} onChange={(v) => update({ tech: v })} />
            <Bullets bullets={item.bullets} onChange={(v) => update({ bullets: v })} />
          </>
        )}
      />

      <ListSection
        title="Education"
        items={value.education}
        onChange={(v) => set('education', v)}
        newItem={NEW_ITEM.education}
        render={(item, update) => (
          <div className="grid">
            <TextInput label="Degree" value={item.degree} onChange={(v) => update({ degree: v })} />
            <TextInput label="School" value={item.school} onChange={(v) => update({ school: v })} />
            <TextInput label="Start year" placeholder="2018" value={item.start} onChange={(v) => update({ start: v })} />
            <TextInput label="End year" placeholder="2022" value={item.end} onChange={(v) => update({ end: v })} />
            <TextInput label="Grade" value={item.grade} onChange={(v) => update({ grade: v })} />
          </div>
        )}
      />
    </div>
  );
}

function TextInput({ label, value, onChange, ...props }) {
  return (
    <Field label={label}>
      <input value={value ?? ''} onChange={(e) => onChange(e.target.value)} {...props} />
    </Field>
  );
}

// Shows "React, Redux" but stores ["React", "Redux"].
function CommaInput({ label, value, onChange }) {
  const [text, setText] = useState((value ?? []).join(', '));
  return (
    <Field label={label}>
      <input
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          onChange(e.target.value.split(',').map((s) => s.trim()).filter(Boolean));
        }}
      />
    </Field>
  );
}

// A card with a list of items: add, move up, remove. `render` draws the fields of one item.
function ListSection({ title, items, onChange, newItem, render }) {
  const update = (index, patch) => onChange(items.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  const remove = (index) => onChange(items.filter((_, i) => i !== index));
  const moveUp = (index) => {
    const next = [...items];
    [next[index - 1], next[index]] = [next[index], next[index - 1]];
    onChange(next);
  };

  return (
    <section className="card">
      <div className="row-between">
        <h3>{title}</h3>
        <button type="button" className="btn small" onClick={() => onChange([...items, newItem()])}>
          + Add
        </button>
      </div>
      {items.map((item, i) => (
        <div className="item" key={item.id}>
          {render(item, (patch) => update(i, patch))}
          <div className="row">
            <button type="button" className="btn small" disabled={i === 0} onClick={() => moveUp(i)}>
              Move up
            </button>
            <button type="button" className="btn small danger" onClick={() => remove(i)}>
              Remove
            </button>
          </div>
        </div>
      ))}
    </section>
  );
}

function Bullets({ bullets, onChange }) {
  return (
    <div className="stack-sm">
      <span className="label">Bullet points</span>
      {bullets.map((b, i) => (
        <div className="row" key={b.id}>
          <textarea
            rows={2}
            maxLength={500}
            value={b.text ?? ''}
            onChange={(e) => onChange(bullets.map((x, j) => (j === i ? { ...x, text: e.target.value } : x)))}
          />
          <button type="button" className="btn small danger" onClick={() => onChange(bullets.filter((_, j) => j !== i))}>
            ✕
          </button>
        </div>
      ))}
      <button type="button" className="btn small" onClick={() => onChange([...bullets, newBullet()])}>
        + Bullet
      </button>
    </div>
  );
}

function Links({ links, onChange }) {
  const update = (index, patch) => onChange(links.map((l, i) => (i === index ? { ...l, ...patch } : l)));
  return (
    <div className="stack-sm">
      <span className="label">Links</span>
      {links.map((link, i) => (
        <div className="row" key={i}>
          <input placeholder="GitHub" value={link.label ?? ''} onChange={(e) => update(i, { label: e.target.value })} />
          <input placeholder="https://" value={link.url ?? ''} onChange={(e) => update(i, { url: e.target.value })} />
          <button type="button" className="btn small danger" onClick={() => onChange(links.filter((_, j) => j !== i))}>
            ✕
          </button>
        </div>
      ))}
      <button type="button" className="btn small" onClick={() => onChange([...links, { label: '', url: '' }])}>
        + Link
      </button>
    </div>
  );
}
