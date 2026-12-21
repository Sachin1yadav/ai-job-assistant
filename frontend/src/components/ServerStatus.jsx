import { useCallback, useEffect, useRef, useState } from 'react';
import { API_ORIGIN } from '../utils';

const SLOW_AFTER_MS = 2500;
const GIVE_UP_AFTER_MS = 90_000;
const RETRY_EVERY_MS = 4000;

// Free hosting sleeps when idle. Tell the visitor while the backend wakes up, instead of failing silently.
export default function ServerStatus() {
  const [state, setState] = useState('checking'); // checking | waking | ready | down
  const run = useRef(0);

  const check = useCallback(async () => {
    const id = ++run.current;
    const started = Date.now();
    const slowTimer = setTimeout(() => id === run.current && setState('waking'), SLOW_AFTER_MS);
    setState('checking');
    while (id === run.current) {
      try {
        const res = await fetch(`${API_ORIGIN}/ping`, { cache: 'no-store', signal: AbortSignal.timeout(15000) });
        if (res.ok) break;
      } catch {
        // still waking up
      }
      if (Date.now() - started > GIVE_UP_AFTER_MS) {
        clearTimeout(slowTimer);
        if (id === run.current) setState('down');
        return;
      }
      await new Promise((r) => setTimeout(r, RETRY_EVERY_MS));
    }
    clearTimeout(slowTimer);
    if (id === run.current) setState('ready');
  }, []);

  useEffect(() => {
    check();
    return () => {
      run.current += 1; // cancel on unmount
    };
  }, [check]);

  if (state === 'waking') {
    return (
      <div className="server-status" role="status">
        <span className="spinner" aria-hidden="true" />
        <span>
          <strong>Starting the server…</strong> This demo runs on free hosting that sleeps when idle. The first load can
          take up to a minute.
        </span>
      </div>
    );
  }
  if (state === 'down') {
    return (
      <div className="server-status down" role="alert">
        <span>
          <strong>The server isn’t responding.</strong> Free hosting can have short outages. Please try again in a few
          minutes.
        </span>
        <button className="btn" onClick={check}>
          Retry
        </button>
      </div>
    );
  }
  return null;
}
