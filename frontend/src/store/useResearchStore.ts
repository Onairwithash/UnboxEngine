import { create } from 'zustand';
import { researchStream } from '../api/client';
import type { ResearchResponse, Stage } from '../types';

export type Status = 'idle' | 'loading' | 'success' | 'error';

interface ResearchState {
  query: string;
  status: Status;
  stage: Stage | null;
  message: string;
  completedStages: Stage[];
  result: ResearchResponse | null;
  error: string | null;
  submit: (query: string) => Promise<void>;
  reset: () => void;
}

let controller: AbortController | null = null;

export const useResearchStore = create<ResearchState>((set, get) => ({
  query: '',
  status: 'idle',
  stage: null,
  message: '',
  completedStages: [],
  result: null,
  error: null,

  submit: async (query: string) => {
    const trimmed = query.trim();
    if (trimmed.length < 3) return;

    controller?.abort();
    controller = new AbortController();
    const { signal } = controller;

    set({
      query: trimmed,
      status: 'loading',
      stage: 'orchestrating',
      message: 'Analyzing request with local LLM...',
      completedStages: [],
      result: null,
      error: null,
    });

    try {
      const result = await researchStream(
        trimmed,
        (event) => {
          if (event.type !== 'progress' || signal.aborted) return;
          const previous = get().stage;
          set((state) => ({
            stage: event.stage,
            message: event.message,
            completedStages:
              previous && previous !== event.stage && !state.completedStages.includes(previous)
                ? [...state.completedStages, previous]
                : state.completedStages,
          }));
        },
        signal,
      );
      if (!signal.aborted) set({ status: 'success', result, stage: 'done' });
    } catch (err) {
      if (signal.aborted) return;
      const message =
        err instanceof TypeError
          ? 'Could not reach the Unbox Engine backend. Is it running?'
          : err instanceof Error
            ? err.message
            : 'Something went wrong.';
      set({ status: 'error', error: message });
    }
  },

  reset: () => {
    controller?.abort();
    set({ query: '', status: 'idle', stage: null, message: '', completedStages: [], result: null, error: null });
  },
}));
