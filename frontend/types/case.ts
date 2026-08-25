export type CaseStatus = "NEW" | "ACTIVE" | "UNDER_REVIEW" | "COMPLETED" | "ARCHIVED";
export type CasePriority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface CaseMember {
  user_id: string;
  username: string;
  email: string;
  role: string;
  joined_at: string;
}

export interface Case {
  id: string;
  case_id: string;
  name: string;
  description: string | null;
  investigation_type: string;
  priority: CasePriority;
  status: CaseStatus;
  created_by_id: string;
  creator_username: string;
  creator_email: string;
  created_at: string;
  updated_at: string;
  members: CaseMember[];
}

export interface CaseListResponse {
  items: Case[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface CaseCreatePayload {
  name: string;
  description?: string;
  investigation_type?: string;
  priority?: CasePriority;
  status?: CaseStatus;
  case_id?: string;
}

export interface CaseUpdatePayload {
  name?: string;
  description?: string;
  investigation_type?: string;
  priority?: CasePriority;
  status?: CaseStatus;
}
