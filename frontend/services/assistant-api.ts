import {
  AssistantResponse,
  ConversationResponse,
} from "@/types/assistant";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

async function fetchWithAuth(url: string, token: string, options: RequestInit = {}) {
  const headers = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
    ...options.headers,
  };

  const response = await fetch(url, { ...options, headers });
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const message = errorData.error?.message || `Request failed with status ${response.status}`;
    throw new Error(message);
  }
  return response.json();
}

export async function chatWithAssistantApi(
  token: string,
  caseId: string,
  question: string,
  conversationId?: string
): Promise<AssistantResponse> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/assistant/chat`, token, {
    method: "POST",
    body: JSON.stringify({
      question,
      conversation_id: conversationId || null,
    }),
  });
}

export async function getConversationsApi(
  token: string,
  caseId: string
): Promise<ConversationResponse[]> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/assistant/conversations`, token);
}

export async function getConversationHistoryApi(
  token: string,
  caseId: string,
  conversationId: string
): Promise<ConversationResponse> {
  return fetchWithAuth(
    `${API_BASE}/cases/${caseId}/assistant/conversations/${conversationId}`,
    token
  );
}

export async function deleteConversationApi(
  token: string,
  caseId: string,
  conversationId: string
): Promise<void> {
  await fetchWithAuth(
    `${API_BASE}/cases/${caseId}/assistant/conversations/${conversationId}`,
    token,
    { method: "DELETE" }
  );
}
