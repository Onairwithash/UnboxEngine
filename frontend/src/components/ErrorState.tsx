import { motion } from 'framer-motion';
import { useResearchStore } from '../store/useResearchStore';

export function ErrorState() {
  const error = useResearchStore((s) => s.error);
  const query = useResearchStore((s) => s.query);
  const submit = useResearchStore((s) => s.submit);

  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      className="card mx-auto max-w-xl p-6 sm:p-8"
      role="alert"
    >
      <h2 className="text-lg font-semibold text-ink-900">The research didn’t finish</h2>
      <p className="mt-2 text-sm text-ink-600">{error}</p>
      <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-ink-500">
        <li>Check that LM Studio’s local server is running with a model loaded.</li>
        <li>Check that Chrome / the Selenium container is available.</li>
        <li>Screenshots of failed searches are saved in the backend’s screenshots folder.</li>
      </ul>
      <button
        type="button"
        onClick={() => submit(query)}
        className="mt-6 rounded-xl bg-accent-500 px-4 py-2 text-sm font-medium text-white hover:bg-accent-600"
      >
        Try again
      </button>
    </motion.section>
  );
}
