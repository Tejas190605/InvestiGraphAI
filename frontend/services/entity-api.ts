import {
  CandidateListResponse,
  Entity,
  EntityCandidate,
  EntityListResponse,
  ResolutionStats,
  RunResolutionResult,
} from "@/types/entity";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function runEntityResolutionApi(
  token: string,
  caseId: string
): Promise<RunResolutionResult> {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/entity-resolution/run`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to run entity resolution.");
  }
  return data;
}

export async function listCaseEntitiesApi(
  token: string,
  caseId: string,
  params?: {
    entity_type?: string;
    status?: string;
    search?: string;
    min_confidence?: number;
    page?: number;
    page_size?: number;
  }
): Promise<EntityListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.entity_type) searchParams.append("entity_type", params.entity_type);
  if (params?.status) searchParams.append("status", params.status);
  if (params?.search) searchParams.append("search", params.search);
  if (params?.min_confidence !== undefined) searchParams.append("min_confidence", params.min_confidence.toString());
  if (params?.page) searchParams.append("page", params.page.toString());
  if (params?.page_size) searchParams.append("page_size", params.page_size.toString());

  const queryString = searchParams.toString() ? `?${searchParams.toString()}` : "";
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/entities${queryString}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to list entities.");
  }
  return data;
}

export async function getResolutionStatsApi(
  token: string,
  caseId: string
): Promise<ResolutionStats> {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/entities/stats`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to fetch entity resolution stats.");
  }
  return data;
}

export async function getEntityDetailApi(
  token: string,
  caseId: string,
  entityId: string
): Promise<Entity> {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/entities/${entityId}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to get entity details.");
  }
  return data;
}

export async function listEntityCandidatesApi(
  token: string,
  caseId: string,
  params?: {
    status?: string;
    page?: number;
    page_size?: number;
  }
): Promise<CandidateListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.append("status", params.status);
  if (params?.page) searchParams.append("page", params.page.toString());
  if (params?.page_size) searchParams.append("page_size", params.page_size.toString());

  const queryString = searchParams.toString() ? `?${searchParams.toString()}` : "";
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/entity-candidates${queryString}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to list entity candidates.");
  }
  return data;
}

export async function reviewCandidateApi(
  token: string,
  candidateId: string,
  status: "CONFIRMED" | "REJECTED"
): Promise<EntityCandidate> {
  const response = await fetch(`${API_BASE_URL}/entity-candidates/${candidateId}`, {
    method: "PATCH",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ status }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to submit candidate match review.");
  }
  return data;
}

export async function mergeEntitiesApi(
  token: string,
  caseId: string,
  primaryEntityId: string,
  secondaryEntityId: string
): Promise<Entity> {
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/entities/${primaryEntityId}/merge`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ secondary_entity_id: secondaryEntityId }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to merge entities.");
  }
  return data;
}
