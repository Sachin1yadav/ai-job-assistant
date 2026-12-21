// Resume Coach chat. The backend agent (app/ai/coach.py) decides which tools to use.
// jobId: optional. With a job, the chat is about that job and has its own history.
import { useEffect, useRef, useState } from 'react';
import Markdown from 'react-markdown';
import { useClearChatMutation, useGetChatQuery, useSendChatMutation } from '../../api';
import { ErrorBox, Loading } from '../ui';

const TOOL_NAMES = {
  get_my_profile: 'your profile',
  search_my_experience: 'searched your experience',
  list_my_jobs: 'your saved jobs',
  get_job_details: 'job details',
};

const SUGGESTIONS = {
  general: ['Which of my saved jobs fits me best?', 'How can I make my bullets stronger?', 'What should I learn next?'],
  job: ['What are my biggest gaps for this job?', 'Help me answer "Tell me about yourself"', 'Which project should I talk about?'],
};

export default function CoachChat({ jobId }) {
  const { data: messages = [], isLoading, error } = useGetChatQuery(jobId);
  const [sendChat, sendState] = useSendChatMutation();
  const [clearChat] = useClearChatMutation();
  const [text, setText] = useState('');
  const [pending, setPending] = useState(null); // the message being sent, shown right away
  const [lastTools, setLastTools] = useState([]);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [messages.length, pending]);

  async function send(message) {
    const value = message.trim();
    if (!value || sendState.isLoading) return;
    setPending(value);
    setText('');
    try {
      const res = await sendChat({ message: value, job_id: jobId || null }).unwrap();
      setLastTools(res.tools_used);
    } catch {
      setText(value); // give the text back so the user can retry
    } finally {
      setPending(null);
    }
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault(); // Enter sends, Shift+Enter makes a new line
      send(text);
    }
  }

  if (isLoading) return <Loading />;

  return (
    <div className="chat card">
      <div className="row-between">
        <h3>Resume Coach</h3>
        {messages.length > 0 && (
          <button className="btn small" onClick={() => window.confirm('Clear this conversation?') && clearChat(jobId)}>
            Clear
          </button>
        )}
      </div>

      <div className="chat-log">
        {messages.length === 0 && !pending && (
          <div className="chat-empty">
            <p className="muted">
              Ask about your resume, a job, or interview prep. The coach reads your real profile and saved jobs, and won't
              make things up about you.
            </p>
            <div className="chips">
              {SUGGESTIONS[jobId ? 'job' : 'general'].map((s) => (
                <button key={s} className="chip button" onClick={() => send(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.role === 'assistant' ? <Markdown>{m.content}</Markdown> : <p>{m.content}</p>}
            {m.role === 'assistant' && i === messages.length - 1 && lastTools.length > 0 && !pending && (
              <p className="msg-tools">Looked at: {lastTools.map((t) => TOOL_NAMES[t] || t).join(' · ')}</p>
            )}
          </div>
        ))}

        {pending && (
          <>
            <div className="msg user">
              <p>{pending}</p>
            </div>
            <div className="msg assistant thinking">
              <span className="spinner" aria-hidden="true" /> Thinking…
            </div>
          </>
        )}
        <div ref={endRef} />
      </div>

      <ErrorBox error={error || sendState.error} />

      <form
        className="chat-input"
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
      >
        <textarea
          rows={2}
          maxLength={2000}
          placeholder="Ask the coach…  (Enter to send, Shift+Enter for a new line)"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKeyDown}
        />
        <button className="btn primary" disabled={!text.trim() || sendState.isLoading}>
          Send
        </button>
      </form>
    </div>
  );
}
