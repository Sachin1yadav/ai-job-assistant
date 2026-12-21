import { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { api, runAiPipeline } from '../../api';

// Runs the backend AI pipeline for one job and keeps track of the steps as they finish.
//   const ai = useAiRun(jobId);
//   await ai.run('analyze')  or  await ai.run('tailor')
//   ai.running, ai.steps (node names, in order), ai.error
export function useAiRun(jobId) {
  const dispatch = useDispatch();
  const token = useSelector((state) => state.auth.token);
  const [state, setState] = useState({ running: false, mode: null, steps: [], error: null });

  async function run(mode) {
    setState({ running: true, mode, steps: [], error: null });
    try {
      const result = await runAiPipeline({
        jobId,
        mode,
        token,
        onStep: (node) => setState((s) => ({ ...s, steps: [...s.steps, node] })),
      });
      setState((s) => ({ ...s, running: false }));
      return result;
    } catch (error) {
      setState((s) => ({ ...s, running: false, error }));
      return null;
    } finally {
      // The job (report), resumes and daily usage changed: refetch them.
      dispatch(api.util.invalidateTags(['Job', 'Resume', 'Usage']));
    }
  }

  return { ...state, run };
}
