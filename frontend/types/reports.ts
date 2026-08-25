export type ReportStatus = "DRAFT" | "GENERATING" | "COMPLETED" | "FAILED" | "ARCHIVED";

export interface ReportCreateRequest {
  title?: string;
  include_ai_summary?: boolean;
  entity_limit?: number;
}

export interface ReportSummary {
  id: string;
  case_id: string;
  report_id: string;
  version: number;
  status: ReportStatus;
  title: string;
  generated_at: string;
  completed_at: string | null;
  model_name: string | null;
  report_hash: string | null;
  file_size: number | null;
  is_stale: boolean;
}

export interface ReportListResponse {
  reports: ReportSummary[];
  total: number;
}

export interface InvestigationReport {
  id: string;
  case_id: string;
  report_id: string;
  version: number;
  status: ReportStatus;
  title: string;
  generated_by_id: string;
  generated_at: string;
  completed_at: string | null;
  model_name: string | null;
  model_version: string | null;
  report_hash: string | null;
  methodology_version: string;
  data_snapshot: Record<string, unknown> | null;
  configuration_json: Record<string, unknown> | null;
  storage_path: string | null;
  file_size: number | null;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}
