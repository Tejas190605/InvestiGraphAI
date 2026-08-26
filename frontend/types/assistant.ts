export interface CitationItem {
  citation_type: "ENTITY" | "EVIDENCE" | "GRAPH" | "ANALYTICS" | "ANOMALY" | "TIMELINE";
  target_id: string;
  label: string;
  source?: string | null;
  row?: number | null;
  metadata?: Record<string, unknown> | null;
}

export interface AssistantResponse {
  answer: string;
  confidence: "HIGH" | "MEDIUM" | "LOW";
  grounded: boolean;
  citations: CitationItem[];
  retrieval_summary: string[];
  limitations: string[];
  intent: string;
  case_id: string;
  conversation_id: string;
  model: string;
  status: "COMPLETED" | "AI_UNAVAILABLE";
  created_at: string;
}

export interface MessageResponse {
  id: string;
  conversation_id: string;
  case_id: string;
  role: "USER" | "ASSISTANT" | "SYSTEM";
  content: string;
  intent?: string | null;
  citations_json?: CitationItem[] | null;
  model?: string | null;
  created_at: string;
}

export interface ConversationResponse {
  id: string;
  case_id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: MessageResponse[];
}
