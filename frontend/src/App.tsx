import { AnimatePresence, LayoutGroup, motion } from 'framer-motion';
import { SearchBox } from './components/SearchBox';
import { ProgressPanel } from './components/ProgressPanel';
import { Results } from './components/Results';
import { ErrorState } from './components/ErrorState';
import { Logo } from './components/Logo';
import { useResearchStore } from './store/useResearchStore';

const EXAMPLES = [
  'A quiet, reliable coffee grinder for espresso under $200',
  'Noise-cancelling headphones for flights, under $300',
  'A lightweight carry-on suitcase that survives rough handling',
];

export default function App() {
  const status = useResearchStore((s) => s.status);
  const submit = useResearchStore((s) => s.submit);
  const reset = useResearchStore((s) => s.reset);
  const isLanding = status === 'idle';

  return (
    <LayoutGroup>
      <div className="mx-auto flex min-h-screen max-w-6xl flex-col px-4 sm:px-6">
        {isLanding ? (
          <main className="flex flex-1 flex-col items-center justify-center pb-24">
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, ease: 'easeOut' }}
              className="mb-10 flex flex-col items-center text-center"
            >
              <Logo size="lg" />
              <h1 className="mt-6 text-4xl font-semibold tracking-tight text-ink-900 sm:text-5xl">
                What are you looking for today?
              </h1>
              <p className="mt-3 max-w-xl text-ink-500">
                Describe what you need in plain words. A team of local AI agents will research, compare and explain
                the best options.
              </p>
            </motion.div>

            <SearchBox variant="hero" />

            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.3 }}
              className="mt-6 flex max-w-2xl flex-wrap justify-center gap-2"
            >
              {EXAMPLES.map((example) => (
                <button
                  key={example}
                  type="button"
                  onClick={() => submit(example)}
                  className="rounded-full border border-ink-200 bg-white/70 px-3.5 py-1.5 text-sm text-ink-600 transition hover:border-accent-400 hover:text-accent-600"
                >
                  {example}
                </button>
              ))}
            </motion.div>
          </main>
        ) : (
          <>
            <header className="sticky top-0 z-20 -mx-4 flex items-center gap-4 border-b border-ink-100 bg-ink-50/80 px-4 py-3 backdrop-blur sm:-mx-6 sm:px-6">
              <button type="button" onClick={reset} aria-label="Start a new search" className="shrink-0">
                <Logo size="sm" />
              </button>
              <SearchBox variant="compact" />
            </header>

            <main className="flex-1 py-8">
              <AnimatePresence mode="wait">
                {status === 'loading' && <ProgressPanel key="progress" />}
                {status === 'error' && <ErrorState key="error" />}
                {status === 'success' && <Results key="results" />}
              </AnimatePresence>
            </main>
          </>
        )}

        <footer className="py-6 text-center text-xs text-ink-400">
          Unbox Engine · Local LLM research via LM Studio · Product data from Amazon search results
        </footer>
      </div>
    </LayoutGroup>
  );
}
