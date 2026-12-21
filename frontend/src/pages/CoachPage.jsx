import CoachChat from '../components/ai/CoachChat';

// A general chat (not tied to one job). Each job page also has its own chat tab.
export default function CoachPage() {
  return (
    <main className="page narrow-wide">
      <div>
        <h1>Resume Coach</h1>
        <p className="muted">
          An AI agent that can read your profile and saved jobs. Ask it to compare jobs, improve bullets, or prep you
          for an interview.
        </p>
      </div>
      <CoachChat />
    </main>
  );
}
