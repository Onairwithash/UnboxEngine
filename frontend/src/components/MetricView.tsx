import { motion } from 'framer-motion';
import type { KeyMetric } from '../types';

/** Renders a key metric according to its `visualization` hint from the backend. */
export function MetricView({ metric }: { metric: KeyMetric }) {
  switch (metric.visualization) {
    case 'percentage_tile':
      return <PercentageRing metric={metric} />;
    case 'star_rating':
      return <Stars metric={metric} />;
    case 'text':
      return (
        <div className="flex justify-between text-sm">
          <span className="text-ink-500">{metric.label}</span>
          <span className="font-medium text-ink-800">
            {metric.value}
            {metric.unit}
          </span>
        </div>
      );
    default:
      return <Bar metric={metric} />;
  }
}

function scoreColor(value: number) {
  if (value >= 80) return 'bg-accent-500';
  if (value >= 60) return 'bg-accent-400';
  return 'bg-ink-300';
}

function Bar({ metric }: { metric: KeyMetric }) {
  const pct = metric.unit === '%' ? metric.value : Math.min(100, metric.value);
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs">
        <span className="text-ink-500">{metric.label}</span>
        <span className="font-medium tabular-nums text-ink-700">
          {Math.round(metric.value)}
          {metric.unit}
        </span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-ink-100">
        <motion.div
          className={`h-full rounded-full ${scoreColor(pct)}`}
          initial={{ width: 0 }}
          animate={{ width: `${Math.max(0, Math.min(100, pct))}%` }}
          transition={{ duration: 0.9, ease: 'easeOut', delay: 0.2 }}
        />
      </div>
    </div>
  );
}

function PercentageRing({ metric }: { metric: KeyMetric }) {
  const radius = 20;
  const circumference = 2 * Math.PI * radius;
  const pct = Math.max(0, Math.min(100, metric.value));
  return (
    <div
      className="flex flex-col items-center rounded-xl bg-white/90 p-1.5 shadow-soft backdrop-blur"
      title={`${metric.label}: ${Math.round(pct)}${metric.unit}`}
    >
      <svg viewBox="0 0 48 48" className="h-12 w-12 -rotate-90">
        <circle cx="24" cy="24" r={radius} fill="none" strokeWidth="4" className="stroke-ink-100" />
        <motion.circle
          cx="24"
          cy="24"
          r={radius}
          fill="none"
          strokeWidth="4"
          strokeLinecap="round"
          className="stroke-accent-500"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: circumference * (1 - pct / 100) }}
          transition={{ duration: 1, ease: 'easeOut', delay: 0.25 }}
        />
      </svg>
      <span className="-mt-[34px] mb-[14px] text-xs font-semibold tabular-nums text-ink-800">{Math.round(pct)}</span>
      <span className="text-[10px] font-medium uppercase tracking-wide text-ink-400">{metric.label.replace(' Score', '')}</span>
    </div>
  );
}

function Stars({ metric }: { metric: KeyMetric }) {
  const pct = Math.max(0, Math.min(100, (metric.value / 5) * 100));
  return (
    <div className="flex items-center justify-between text-xs">
      <span className="text-ink-500">{metric.label}</span>
      <span className="flex items-center gap-1.5">
        <span className="relative inline-block text-sm leading-none tracking-tight text-ink-200" aria-hidden="true">
          ★★★★★
          <span className="absolute inset-0 overflow-hidden text-amber-400" style={{ width: `${pct}%` }}>
            ★★★★★
          </span>
        </span>
        <span className="font-medium tabular-nums text-ink-700">{metric.value.toFixed(1)}</span>
      </span>
    </div>
  );
}
