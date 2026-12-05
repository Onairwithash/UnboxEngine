import { AnimatePresence, motion } from 'framer-motion';
import { useResearchStore } from '../store/useResearchStore';
import type { Stage } from '../types';

const STEPS: { stage: Stage; label: string }[] = [
  { stage: 'orchestrating', label: 'Analyzing request with local LLM' },
  { stage: 'searching', label: 'Searching Amazon' },
  { stage: 'vision', label: 'Analyzing product pages with Vision AI' },
  { stage: 'analyzing', label: 'Comparing products against your needs' },
  { stage: 'formatting', label: 'Preparing results' },
];

export function ProgressPanel() {
  const stage = useResearchStore((s) => s.stage);
  const message = useResearchStore((s) => s.message);
  const completed = useResearchStore((s) => s.completedStages);
  const query = useResearchStore((s) => s.query);

  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className="mx-auto max-w-xl"
      aria-live="polite"
    >
      <div className="card p-6 sm:p-8">
        <div className="flex items-center gap-4">
          <Pulse />
          <div className="min-w-0">
            <AnimatePresence mode="wait">
              <motion.p
                key={message}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6 }}
                className="font-medium text-ink-800"
              >
                {message}
              </motion.p>
            </AnimatePresence>
            <p className="mt-0.5 truncate text-sm text-ink-400">“{query}”</p>
          </div>
        </div>

        <ol className="mt-6 space-y-2.5">
          {STEPS.map(({ stage: s, label }) => {
            const done = completed.includes(s);
            const active = s === stage;
            return (
              <li key={s} className="flex items-center gap-3 text-sm">
                <span
                  className={`flex h-5 w-5 items-center justify-center rounded-full border transition-colors ${
                    done
                      ? 'border-accent-500 bg-accent-500 text-white'
                      : active
                        ? 'border-accent-500 text-accent-500'
                        : 'border-ink-200 text-transparent'
                  }`}
                >
                  {done ? (
                    <svg viewBox="0 0 16 16" className="h-3 w-3" aria-hidden="true">
                      <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2" />
                    </svg>
                  ) : active ? (
                    <motion.span
                      className="h-1.5 w-1.5 rounded-full bg-accent-500"
                      animate={{ scale: [1, 1.6, 1] }}
                      transition={{ repeat: Infinity, duration: 1.2 }}
                    />
                  ) : null}
                </span>
                <span className={done ? 'text-ink-500' : active ? 'font-medium text-ink-800' : 'text-ink-400'}>
                  {label}
                </span>
              </li>
            );
          })}
        </ol>
        <p className="mt-6 text-xs text-ink-400">
          Local models and a real browser are doing the work — this usually takes 30–90 seconds.
        </p>
      </div>
    </motion.section>
  );
}

function Pulse() {
  return (
    <div className="relative h-10 w-10 shrink-0">
      {[0, 1].map((i) => (
        <motion.span
          key={i}
          className="absolute inset-0 rounded-full bg-accent-400/40"
          animate={{ scale: [0.6, 1.4], opacity: [0.7, 0] }}
          transition={{ repeat: Infinity, duration: 1.8, delay: i * 0.9, ease: 'easeOut' }}
        />
      ))}
      <span className="absolute inset-3 rounded-full bg-accent-500" />
    </div>
  );
}
