import { motion } from 'framer-motion';
import { useState } from 'react';
import type { Product } from '../types';
import { MetricView } from './MetricView';

const item = {
  hidden: { opacity: 0, y: 18, scale: 0.98 },
  show: { opacity: 1, y: 0, scale: 1, transition: { type: 'spring', stiffness: 220, damping: 24 } },
};

export function ProductTile({ product, recommended }: { product: Product; recommended: boolean }) {
  const [imageFailed, setImageFailed] = useState(false);
  const primary = product.key_metrics.find((m) => m.visualization === 'percentage_tile');
  const others = product.key_metrics.filter((m) => m !== primary);

  return (
    <motion.article
      variants={item}
      whileHover={{ y: -4 }}
      className={`card flex flex-col overflow-hidden transition-shadow hover:shadow-lift ${
        recommended ? 'ring-2 ring-accent-400' : ''
      }`}
    >
      <div className="relative flex h-44 items-center justify-center bg-white p-4">
        {product.image_url && !imageFailed ? (
          <img
            src={product.image_url}
            alt={product.name}
            loading="lazy"
            onError={() => setImageFailed(true)}
            className="max-h-full max-w-full object-contain"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center rounded-xl bg-ink-100 text-ink-300">
            <svg viewBox="0 0 24 24" className="h-10 w-10" aria-hidden="true">
              <path d="M4 8l8-4 8 4v8l-8 4-8-4z" fill="none" stroke="currentColor" strokeWidth="1.5" />
            </svg>
          </div>
        )}
        {recommended && (
          <span className="absolute left-3 top-3 rounded-full bg-accent-500 px-2.5 py-0.5 text-xs font-semibold text-white shadow-soft">
            Best pick
          </span>
        )}
        {primary && (
          <div className="absolute right-3 top-3">
            <MetricView metric={primary} />
          </div>
        )}
      </div>

      <div className="flex flex-1 flex-col gap-4 border-t border-ink-100 p-5">
        <div>
          <h3 className="line-clamp-2 font-medium leading-snug text-ink-900" title={product.name}>
            {product.name}
          </h3>
          <div className="mt-1.5 flex items-baseline gap-2">
            <span className="text-lg font-semibold text-ink-900">{product.price}</span>
            {product.review_count != null && (
              <span className="text-xs text-ink-400">{product.review_count.toLocaleString()} reviews</span>
            )}
          </div>
        </div>

        {others.length > 0 && (
          <div className="space-y-2.5">
            {others.map((m) => (
              <MetricView key={m.label} metric={m} />
            ))}
          </div>
        )}

        {(product.pros.length > 0 || product.cons.length > 0) && (
          <ul className="space-y-1 text-sm">
            {product.pros.map((p) => (
              <li key={`pro-${p}`} className="flex gap-2 text-ink-600">
                <span className="text-emerald-500" aria-label="Pro">
                  +
                </span>
                {p}
              </li>
            ))}
            {product.cons.map((c) => (
              <li key={`con-${c}`} className="flex gap-2 text-ink-500">
                <span className="text-rose-400" aria-label="Con">
                  −
                </span>
                {c}
              </li>
            ))}
          </ul>
        )}

        {product.purchase_link && (
          <a
            href={product.purchase_link}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-auto inline-flex items-center justify-center rounded-xl border border-ink-200 px-4 py-2 text-sm font-medium text-ink-700 transition hover:border-accent-400 hover:text-accent-600"
          >
            View on {product.source_site === 'amazon' ? 'Amazon' : product.source_site} ↗
          </a>
        )}
      </div>
    </motion.article>
  );
}
