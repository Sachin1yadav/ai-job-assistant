import { Link } from 'react-router-dom';
import { GITHUB_URL } from '../pages/HowItWorksPage';

const FEATURES = [
  ['Match report', 'A 0–100 score with the skills you have, the ones you lack, and proof from your profile.'],
  ['Tailored resume', 'Your real experience, reordered and reworded for the job. Nothing invented.'],
  ['Resume coach', 'Ask about a job, your gaps, or how to phrase a bullet.'],
  ['Cover letter', 'Written from your profile and fact-checked.'],
];

export default function AuthLayout({ children }) {
  return (
    <main className="auth">
      <section className="auth-intro">
        <p className="auth-brand">AI Job Assistant</p>
        <h2 className="auth-title">See how you match a job, then apply with a resume built for it.</h2>
        <p className="auth-lead">
          Save your profile once. Paste a job description. Get an honest fit report and a tailored resume in about a
          minute.
        </p>
        <ul className="auth-features">
          {FEATURES.map(([title, text]) => (
            <li key={title}>
              <strong>{title}</strong>
              <span>{text}</span>
            </li>
          ))}
        </ul>
        <p className="auth-links">
          <Link to="/how-it-works">How it’s built</Link>
          <span aria-hidden="true">·</span>
          <a href={GITHUB_URL} target="_blank" rel="noreferrer">
            GitHub
          </a>
        </p>
      </section>
      <section className="auth-panel">
        <div className="auth-panel-inner">
          {children}
          <p className="auth-note">
            Demo on free hosting and a free AI tier: the first request after a quiet period can take up to a minute, and
            AI features have daily limits.
          </p>
        </div>
      </section>
    </main>
  );
}
