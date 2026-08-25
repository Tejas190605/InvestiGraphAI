export interface RiskIndicatorItem {
  code: string;
  label: string;
  severity: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  explanation: string;
  feature: string;
  value: number | string;
  threshold: number | string;
}

export interface FeatureDeviationItem {
  feature: string;
  label: string;
  observed_value: number;
  case_baseline: number;
  deviation_percent: number;
  explanation: string;
}

export interface AnomalyScoreItem {
  id: string;
  ml_run_id: string;
  case_id: string;
  entity_id: string;
  canonical_name: string;
  entity_type: string;
  entity_display_id: string;
  anomaly_score: number;
  investigation_score: number;
  priority: "LOW" | "MODERATE" | "HIGH" | "VERY_HIGH";
  raw_score: number;
  feature_snapshot: Record<string, number>;
  explanations: string[];
  indicators: RiskIndicatorItem[];
  created_at: string;
}

export interface MLRun {
  id: string;
  case_id: string;
  model_name: string;
  model_version: string;
  algorithm: string;
  parameters: Record<string, string | number>;
  feature_names: string[];
  entity_count: number;
  status: "PENDING" | "COMPLETED" | "FAILED" | "INSUFFICIENT_DATA";
  error_message?: string | null;
  created_by_id: string;
  created_at: string;
  completed_at?: string | null;
}

export interface PriorityDistributionItem {
  priority: string;
  count: number;
  percentage: number;
}

export interface AnomalySummaryResponse {
  case_id: string;
  latest_run?: MLRun | null;
  total_entities_analyzed: number;
  anomalous_entities_count: number;
  high_priority_count: number;
  very_high_priority_count: number;
  priority_distribution: PriorityDistributionItem[];
  top_anomalous_entities: AnomalyScoreItem[];
  has_insufficient_data: boolean;
  message?: string | null;
}

export interface EntityAnomalyDetailResponse {
  entity_id: string;
  canonical_name: string;
  entity_type: string;
  entity_display_id: string;
  anomaly_score: number;
  investigation_score: number;
  priority: "LOW" | "MODERATE" | "HIGH" | "VERY_HIGH";
  rank?: number | null;
  feature_deviations: FeatureDeviationItem[];
  risk_indicators: RiskIndicatorItem[];
  explanations: string[];
  feature_snapshot: Record<string, number>;
  ml_run?: MLRun | null;
}
