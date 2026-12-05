import { motion } from 'framer-motion';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { VisualizationHint } from '../types';

const ACCENT = '#4a6cf0';
const MUTED = '#b7c6fb';

/**
 * Renders the backend's `visualization_hints` as Recharts bar charts.
 * Only "bar" charts are produced by the backend today; other types fall back to bars.
 */
export function ComparisonCharts({ charts }: { charts: VisualizationHint[] }) {
  return (
    <section>
      <h2 className="mb-4 text-lg font-semibold text-ink-900">Side-by-side comparison</h2>
      <div className="grid gap-5 lg:grid-cols-2">
        {charts.map((chart, i) => (
          <motion.div
            key={chart.chart_id}
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: '-40px' }}
            transition={{ delay: i * 0.06 }}
            className="card p-5"
          >
            <ChartCard chart={chart} />
          </motion.div>
        ))}
      </div>
    </section>
  );
}

function ChartCard({ chart }: { chart: VisualizationHint }) {
  const dataset = chart.data.datasets[0];
  if (!dataset) return null;
  const rows = chart.data.labels.map((label, i) => ({ label, value: dataset.data[i] ?? 0 }));
  const isPrice = chart.chart_id === 'price_comparison';
  const best = isPrice ? Math.min(...rows.map((r) => r.value)) : Math.max(...rows.map((r) => r.value));
  const height = Math.max(160, rows.length * 44);

  return (
    <>
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <h3 className="font-medium text-ink-800">{chart.title}</h3>
        <span className="text-xs text-ink-400">{dataset.label}</span>
      </div>
      <div style={{ height }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} layout="vertical" margin={{ top: 0, right: 16, bottom: 0, left: 0 }}>
            <CartesianGrid horizontal={false} stroke="#eeeef1" />
            <XAxis
              type="number"
              domain={isPrice ? [0, 'auto'] : [0, 100]}
              tick={{ fontSize: 11, fill: '#8e8fa1' }}
              axisLine={false}
              tickLine={false}
              tickFormatter={(v: number) => (isPrice ? `$${v}` : `${v}`)}
            />
            <YAxis
              type="category"
              dataKey="label"
              width={150}
              tick={{ fontSize: 12, fill: '#484959' }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              cursor={{ fill: 'rgba(74,108,240,0.06)' }}
              formatter={(v: number) => (isPrice ? `$${v.toFixed(2)}` : Math.round(v))}
              contentStyle={{ borderRadius: 12, border: '1px solid #eeeef1', fontSize: 12 }}
            />
            <Bar dataKey="value" radius={[0, 6, 6, 0]} barSize={18} animationDuration={900}>
              {rows.map((row) => (
                <Cell key={row.label} fill={row.value === best ? ACCENT : MUTED} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </>
  );
}
