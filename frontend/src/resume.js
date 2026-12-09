// Helpers for ResumeData — the one shape used by the profile and every resume.
// See docs/01-system-design.md §5.

export const newId = (prefix) => `${prefix}_${crypto.randomUUID().slice(0, 8)}`;

export const newBullet = () => ({ id: newId('b'), text: '', source_id: null });

export const NEW_ITEM = {
  skills: () => ({ id: newId('sk'), group: '', items: [] }),
  experience: () => ({
    id: newId('ex'),
    company: '',
    role: '',
    location: '',
    start: '',
    end: '',
    current: false,
    bullets: [newBullet()],
  }),
  projects: () => ({ id: newId('pr'), name: '', link: '', tech: [], bullets: [newBullet()] }),
  education: () => ({ id: newId('ed'), degree: '', school: '', start: '', end: '', grade: '' }),
};

const EMPTY = { basics: { name: '', links: [] }, summary: '', skills: [], experience: [], projects: [], education: [] };

// API → form: make sure every list exists.
export function withDefaults(data) {
  return { ...EMPTY, ...data, basics: { ...EMPTY.basics, ...data?.basics } };
}

// Trim every string and turn '' into null.
function trimAll(value) {
  if (typeof value === 'string') return value.trim() || null;
  if (Array.isArray(value)) return value.map(trimAll);
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, trimAll(v)]));
  }
  return value;
}

// Form → API: trim, empty optional strings become null, empty rows are dropped.
export function cleanResume(data) {
  const d = trimAll(data);
  d.summary = d.summary ?? '';
  d.basics.links = d.basics.links.filter((l) => l.url);
  d.skills = d.skills.map((s) => ({ ...s, items: s.items.filter(Boolean) }));
  d.experience = d.experience.map((e) => ({
    ...e,
    end: e.current ? null : e.end,
    bullets: e.bullets.filter((b) => b.text),
  }));
  d.projects = d.projects.map((p) => ({ ...p, tech: p.tech.filter(Boolean), bullets: p.bullets.filter((b) => b.text) }));
  return d;
}
