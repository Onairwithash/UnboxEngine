/**
 * API contract types. Keep in sync with backend/app/models.py
 * (and section 4 of CLAUDE.md / docs/API.md).
 */

export type Visualization = 'percentage_tile' | 'bar_graph' | 'star_rating' | 'text';

export interface RequestSummary {
  product_type: string;
  budget: number | null;
  key_attributes: string[];
}

export interface OverallRecommendation {
  product_id: string | null;
  summary_text: string;
}

export interface KeyMetric {
  label: string;
  value: number;
  unit: string;
  visualization: Visualization;
}

export interface Product {
  id: string;
  name: string;
  price: string;
  image_url: string;
  purchase_link: string;
  source_site: string;
  rating?: number | null;
  review_count?: number | null;
  pros: string[];
  cons: string[];
  key_metrics: KeyMetric[];
}

export interface ChartDataset {
  label: string;
  data: number[];
}

export interface VisualizationHint {
  chart_id: string;
  chart_type: 'bar' | 'radar' | 'line';
  title: string;
  data: {
    labels: string[];
    datasets: ChartDataset[];
  };
}

export interface ResearchResponse {
  request_summary: RequestSummary;
  overall_recommendation: OverallRecommendation;
  products: Product[];
  visualization_hints: VisualizationHint[];
}

export type Stage = 'orchestrating' | 'searching' | 'vision' | 'analyzing' | 'formatting' | 'done';

export type StreamEvent =
  | { type: 'progress'; stage: Stage; message: string }
  | { type: 'result'; data: ResearchResponse }
  | { type: 'error'; message: string; status?: number };
