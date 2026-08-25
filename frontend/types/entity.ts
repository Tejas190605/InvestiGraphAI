export type EntityStatus = "UNRESOLVED" | "CANDIDATE" | "RESOLVED" | "CONFIRMED";
export type CandidateStatus = "CANDIDATE" | "CONFIRMED" | "REJECTED" | "REVIEW_REQUIRED";
export type MatchType = "EXACT" | "NORMALIZED_EXACT" | "FUZZY" | "CROSS_EVIDENCE" | "MANUAL";

export interface EntityIdentifier {
  id: string;
  entity_id: string;
  case_id: string;
  identifier_type: string;
  normalized_value: string;
  original_value: string;
  source_evidence_id: string;
  source_record_id: string;
  confidence: number;
  created_at: string;
}

export interface EntityAlias {
  id: string;
  entity_id: string;
  case_id: string;
  alias_name: string;
  source_evidence_id: string;
  source_record_id: string;
  confidence: number;
  created_at: string;
}

export interface EntitySummary {
  id: string;
  case_id: string;
  entity_id: string;
  entity_type: string;
  canonical_name: string;
  status: EntityStatus;
  confidence: number;
}

export interface Entity {
  id: string;
  case_id: string;
  entity_id: string;
  entity_type: string;
  canonical_name: string;
  status: EntityStatus;
  confidence: number;
  metadata_json?: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
  identifiers: EntityIdentifier[];
  aliases: EntityAlias[];
  evidence_count: number;
}

export interface EntityListResponse {
  items: Entity[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface EntityCandidate {
  id: string;
  case_id: string;
  source_entity_id: string;
  target_entity_id: string;
  source_entity: EntitySummary;
  target_entity: EntitySummary;
  match_type: MatchType;
  confidence: number;
  status: CandidateStatus;
  explanation: string;
  evidence_count: number;
  created_at: string;
  reviewed_at?: string | null;
  reviewed_by_id?: string | null;
  reviewer_username?: string | null;
}

export interface CandidateListResponse {
  items: EntityCandidate[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ResolutionStats {
  total_entities: number;
  resolved_entities: number;
  unresolved_entities: number;
  review_required: number;
  high_confidence_matches: number;
}

export interface RunResolutionResult {
  entities_created: number;
  candidates_created: number;
  auto_resolved: number;
  message: string;
}
