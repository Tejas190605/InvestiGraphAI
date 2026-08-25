export type FindingType =
  | "ENTITY_CLUSTER"
  | "HIGH_CENTRALITY"
  | "TRANSACTION_PATTERN"
  | "RAPID_TRANSACTION_CHAIN"
  | "HIGH_VALUE_ACTIVITY"
  | "UNUSUAL_ACTIVITY_PATTERN"
  | "ENTITY_RESOLUTION"
  | "SHARED_IDENTIFIER"
  | "TIMELINE_CONCENTRATION"
  | "GRAPH_BRIDGE"
  | "ANOMALY_SIGNAL"
  | "EVIDENCE_GAP"
  | "DATA_QUALITY"
  | "OTHER";

export type FindingSeverity = "INFO" | "LOW" | "MODERATE" | "HIGH";

export type FindingStatus = "DRAFT" | "PENDING_REVIEW" | "CONFIRMED" | "REJECTED" | "ARCHIVED";

export type FindingSourceType =
  | "EVIDENCE"
  | "ENTITY"
  | "RELATIONSHIP"
  | "ANALYTICS"
  | "ANOMALY"
  | "TIMELINE"
  | "AI_ANALYSIS";

export interface FindingSource {
  id: string;
  source_type: FindingSourceType | string;
  reference_id: string;
  source_metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface FindingReview {
  id: string;
  reviewer_id: string;
  reviewer_username: string | null;
  action: string;
  notes: string | null;
  created_at: string;
}

export interface FindingStatusHistory {
  id: string;
  from_status: string;
  to_status: string;
  changed_by_id: string | null;
  changed_by_username: string | null;
  reason: string | null;
  created_at: string;
}

export interface InvestigationFinding {
  id: string;
  case_id: string;
  finding_id: string;
  title: string;
  summary: string;
  finding_type: FindingType | string;
  severity: FindingSeverity;
  confidence: number;
  status: FindingStatus;
  fingerprint: string | null;
  analytical_basis: Record<string, unknown> | null;
  recommended_review: string | null;
  is_ai_generated: boolean;
  created_by_id: string | null;
  reviewed_by_id: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
  sources: FindingSource[];
  reviews: FindingReview[];
  status_history: FindingStatusHistory[];
}

export interface FindingSummary {
  id: string;
  case_id: string;
  finding_id: string;
  title: string;
  summary: string;
  finding_type: FindingType | string;
  severity: FindingSeverity;
  confidence: number;
  status: FindingStatus;
  is_ai_generated: boolean;
  created_at: string;
  source_count: number;
}

export interface FindingListResponse {
  findings: FindingSummary[];
  total: number;
  total_pending: number;
  total_confirmed: number;
  total_rejected: number;
  total_high_severity: number;
}

export interface FindingGenerateRequest {
  include_ai_drafts?: boolean;
  max_findings?: number;
}

export interface FindingUpdateRequest {
  title?: string;
  summary?: string;
  recommended_review?: string;
  severity?: FindingSeverity;
}

export interface FindingReviewRequest {
  action: "CONFIRM" | "REJECT" | "SUBMIT_FOR_REVIEW" | string;
  notes?: string;
}
