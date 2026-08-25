export type EvidenceType =
  | "PERSON"
  | "PHONE"
  | "EMAIL"
  | "DEVICE"
  | "IP"
  | "SOCIAL_ACCOUNT"
  | "WALLET"
  | "TRANSACTION"
  | "LOCATION"
  | "EVENT"
  | "UNKNOWN";

export type SourceType =
  | "CDR"
  | "IP_LOG"
  | "TRANSACTION"
  | "SOCIAL_MEDIA"
  | "DEVICE"
  | "LOCATION"
  | "GENERIC";

export type ProcessingStatus =
  | "UPLOADED"
  | "VALIDATING"
  | "PROCESSING"
  | "PROCESSED"
  | "FAILED";

export type ValidationStatus = "PENDING" | "SUCCESS" | "FAILED";

export interface ValidationSummary {
  total_records: number;
  valid_records: number;
  invalid_records: number;
  duplicate_records: number;
  errors: { row: number; errors: string[] }[];
}

export interface EvidenceItem {
  id: string;
  case_id: string;
  evidence_id: string;
  filename: string;
  evidence_type: EvidenceType;
  source_type: SourceType;
  file_hash: string;
  file_size: number;
  mime_type: string;
  processing_status: ProcessingStatus;
  validation_status: ValidationStatus;
  validation_summary: ValidationSummary | null;
  record_count: number;
  uploaded_by_id: string;
  uploader_username: string;
  is_archived: boolean;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface EvidenceListResponse {
  items: EvidenceItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface EvidenceRecordItem {
  id: string;
  evidence_id: string;
  case_id: string;
  source: string;
  source_type: string;
  timestamp: string | null;
  entity: string;
  entity_type: string;
  target: string;
  target_type: string;
  relationship: string;
  confidence: number;
  metadata_json: Record<string, unknown> | null;
  source_row: number;
  source_record_id: string | null;
  created_at: string;
}

export interface EvidenceRecordListResponse {
  items: EvidenceRecordItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
