import { motion } from 'framer-motion';

export function Logo({ size = 'sm' }: { size?: 'sm' | 'lg' }) {
  const box = size === 'lg' ? 'h-12 w-12 rounded-2xl' : 'h-8 w-8 rounded-xl';
  return (
    <motion.div layoutId="logo" className="flex items-center gap-2.5">
      <div className={`${box} flex items-center justify-center bg-accent-500 shadow-soft`}>
        <svg viewBox="0 0 32 32" className="h-3/5 w-3/5" aria-hidden="true">
          <path d="M9 12l7-4 7 4v8l-7 4-7-4z" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinejoin="round" />
          <path d="M9 12l7 4 7-4M16 16v8" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinejoin="round" />
        </svg>
      </div>
      {size === 'sm' && <span className="hidden font-semibold tracking-tight text-ink-800 sm:inline">Unbox</span>}
    </motion.div>
  );
}
