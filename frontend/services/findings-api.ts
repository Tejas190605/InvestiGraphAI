import {
  FindingGenerateRequest,
  FindingListResponse,
  FindingReviewRequest,
  FindingUpdateRequest,
  InvestigationFinding,
} from "@/types/findings";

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

export async function generateFindingsApi(
  token: string,
  caseId: string,
  data: FindingGenerateRequest = {}
): Promise<FindingListResponse> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/findings/generate`, token, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function listFindingsApi(
  token: string,
  caseId: string,
  params: {
    finding_type?: string;
    severity?: string;
    status?: string;
    search?: string;
    min_confidence?: number;
    page?: number;
    limit?: number;
  } = {}
): Promise<FindingListResponse> {
  const query = new URLSearchParams();
  if (params.finding_type) query.set("finding_type", params.finding_type);
  if (params.severity) query.set("severity", params.severity);
  if (params.status) query.set("status", params.status);
  if (params.search) query.set("search", params.search);
  if (params.min_confidence !== undefined) query.set("min_confidence", params.min_confidence.toString());
  if (params.page) query.set("page", params.page.toString());
  if (params.limit) query.set("limit", params.limit.toString());

  const url = `${API_BASE}/cases/${caseId}/findings${query.toString() ? `?${query.toString()}` : ""}`;
  return fetchWithAuth(url, token);
}

export async function getFindingDetailApi(
  token: string,
  caseId: string,
  findingId: string
): Promise<InvestigationFinding> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/findings/${findingId}`, token);
}

export async function updateFindingApi(
  token: string,
  caseId: string,
  findingId: string,
  data: FindingUpdateRequest
): Promise<InvestigationFinding> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/findings/${findingId}`, token, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export async function reviewFindingApi(
  token: string,
  caseId: string,
  findingId: string,
  data: FindingReviewRequest
): Promise<InvestigationFinding> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/findings/${findingId}/review`, token, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function archiveFindingApi(
  token: string,
  caseId: string,
  findingId: string
): Promise<InvestigationFinding> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/findings/${findingId}`, token, {
    method: "DELETE",
  });
}
