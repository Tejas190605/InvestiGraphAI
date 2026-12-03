import { getApiOrigin } from "@/lib/api-base";
import { ApiError } from "@/types/auth";
import { Case, CaseCreatePayload, CaseListResponse, CaseUpdatePayload } from "@/types/case";

const API_BASE = getApiOrigin();

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorData: ApiError | null = null;
    try {
      errorData = await response.json();
    } catch {
      // Ignore JSON parse failure
    }
    const message = errorData?.error?.message || `HTTP ${response.status} Error`;
    throw new Error(message);
  }
  return response.json();
}

export async function listCasesApi(
  accessToken: string,
  params?: { search?: string; status?: string; priority?: string; page?: number; page_size?: number }
): Promise<CaseListResponse> {
  const query = new URLSearchParams();
  if (params?.search) query.append("search", params.search);
  if (params?.status && params.status !== "ALL") query.append("status", params.status);
  if (params?.priority && params.priority !== "ALL") query.append("priority", params.priority);
  if (params?.page) query.append("page", params.page.toString());
  if (params?.page_size) query.append("page_size", params.page_size.toString());

  const response = await fetch(`${API_BASE}/api/v1/cases?${query.toString()}`, {
    method: "GET",
    headers: { Authorization: `Bearer ${accessToken}` },
    credentials: "include",
  });
  return handleResponse<CaseListResponse>(response);
}

export async function getCaseApi(accessToken: string, caseId: string): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/v1/cases/${encodeURIComponent(caseId)}`, {
    method: "GET",
    headers: { Authorization: `Bearer ${accessToken}` },
    credentials: "include",
  });
  return handleResponse<Case>(response);
}

export async function createCaseApi(accessToken: string, payload: CaseCreatePayload): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/v1/cases`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  return handleResponse<Case>(response);
}

export async function updateCaseApi(
  accessToken: string,
  caseId: string,
  payload: CaseUpdatePayload
): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/v1/cases/${encodeURIComponent(caseId)}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    credentials: "include",
    body: JSON.stringify(payload),
  });
  return handleResponse<Case>(response);
}

export async function archiveCaseApi(accessToken: string, caseId: string): Promise<Case> {
  const response = await fetch(`${API_BASE}/api/v1/cases/${encodeURIComponent(caseId)}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${accessToken}` },
    credentials: "include",
  });
  return handleResponse<Case>(response);
}
