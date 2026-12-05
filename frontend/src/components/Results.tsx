import { motion } from 'framer-motion';
import { useResearchStore } from '../store/useResearchStore';
import { ProductTile } from './ProductTile';
import { ComparisonCharts } from './ComparisonCharts';

const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08, delayChildren: 0.15 } },
};

export function Results() {
  const result = useResearchStore((s) => s.result);
  if (!result) return null;

  const { request_summary: summary, overall_recommendation: rec, products, visualization_hints: charts } = result;
  const best = products.find((p) => p.id === rec.product_id);

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-8">
      {/* Request summary */}
      <section className="flex flex-wrap items-center gap-2 text-sm">
        <span className="font-medium text-ink-800">{summary.product_type}</span>
        {summary.budget != null && <span className="chip">Budget ≤ ${summary.budget.toLocaleString()}</span>}
        {summary.key_attributes.map((a) => (
          <span key={a} className="chip capitalize">
            {a}
          </span>
        ))}
        <span className="ml-auto text-ink-400">
          {products.length} product{products.length === 1 ? '' : 's'} analysed
        </span>
      </section>

      {/* Overall recommendation */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="card relative overflow-hidden border-accent-100 bg-gradient-to-br from-white to-accent-50 p-6"
      >
        <p className="text-xs font-semibold uppercase tracking-wider text-accent-600">Our recommendation</p>
        {best && <h2 className="mt-1 text-xl font-semibold text-ink-900">{best.name}</h2>}
        <p className="mt-2 max-w-3xl leading-relaxed text-ink-600">{rec.summary_text}</p>
      </motion.section>

      {/* Product tiles */}
      {products.length === 0 ? (
        <p className="text-center text-ink-500">No products matched this request. Try rephrasing it.</p>
      ) : (
        <motion.section
          variants={container}
          initial="hidden"
          animate="show"
          className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"
        >
          {products.map((product) => (
            <ProductTile key={product.id} product={product} recommended={product.id === rec.product_id} />
          ))}
        </motion.section>
      )}

      {charts.length > 0 && <ComparisonCharts charts={charts} />}
    </motion.div>
  );
}
