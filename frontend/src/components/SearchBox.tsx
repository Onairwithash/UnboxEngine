import { motion } from 'framer-motion';
import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from 'react';
import { useResearchStore } from '../store/useResearchStore';

interface Props {
  variant: 'hero' | 'compact';
}

/**
 * The prompt box. Both variants share a Framer Motion `layoutId`, so when the app
 * switches from the landing page to results the hero box visibly shrinks and
 * glides into the header search bar.
 */
export function SearchBox({ variant }: Props) {
  const storeQuery = useResearchStore((s) => s.query);
  const status = useResearchStore((s) => s.status);
  const submit = useResearchStore((s) => s.submit);
  const [value, setValue] = useState(storeQuery);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const isHero = variant === 'hero';
  const busy = status === 'loading';

  useEffect(() => setValue(storeQuery), [storeQuery]);
  useEffect(() => {
    if (isHero) inputRef.current?.focus();
  }, [isHero]);

  const onSubmit = (e?: FormEvent) => {
    e?.preventDefault();
    if (value.trim().length >= 3 && !busy) submit(value);
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      onSubmit();
    }
  };

  return (
    <motion.form
      layoutId="search-box"
      onSubmit={onSubmit}
      transition={{ type: 'spring', stiffness: 260, damping: 30 }}
      className={
        isHero
          ? 'card flex w-full max-w-2xl items-end gap-3 p-3 focus-within:shadow-lift'
          : 'card flex w-full items-center gap-2 px-3 py-1.5'
      }
    >
      <motion.textarea
        layout="position"
        ref={inputRef}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={onKeyDown}
        rows={isHero ? 3 : 1}
        maxLength={500}
        aria-label="Describe the product you are looking for"
        placeholder={isHero ? 'e.g. I need a quiet, reliable coffee grinder for espresso that costs less than $200.' : 'Search again…'}
        className={`flex-1 resize-none bg-transparent text-ink-900 placeholder:text-ink-400 focus:outline-none ${
          isHero ? 'px-2 py-1.5 text-lg leading-relaxed' : 'py-1 text-sm'
        }`}
      />
      <motion.button
        layout="position"
        type="submit"
        disabled={busy || value.trim().length < 3}
        whileTap={{ scale: 0.96 }}
        className={`shrink-0 rounded-xl bg-accent-500 font-medium text-white transition hover:bg-accent-600 disabled:cursor-not-allowed disabled:bg-ink-200 disabled:text-ink-400 ${
          isHero ? 'px-5 py-2.5' : 'px-3 py-1.5 text-sm'
        }`}
      >
        {busy ? 'Researching…' : 'Research'}
      </motion.button>
    </motion.form>
  );
}
