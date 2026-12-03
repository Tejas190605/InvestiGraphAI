import { getApiOrigin } from "@/lib/api-base";
import {
  GraphData,
  GraphProjectionResult,
  GraphStats,
  PathData,
} from "@/types/graph";

const API_BASE_URL = getApiOrigin();

async function getAuthHeaders(token?: string): Promise<Record<string, string>> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

export async function projectCaseGraphApi(
  caseId: string,
  token?: string
): Promise<GraphProjectionResult> {
  const headers = await getAuthHeaders(token);
  const response = await fetch(`${API_BASE_URL}/api/v1/cases/${caseId}/graph/project`, {
    method: "POST",
    headers,
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData?.error?.message || "Failed to project graph into Neo4j.");
  }
  return response.json();
}

export async function getCaseGraphApi(
  caseId: string,
  limit: number = 200,
  token?: string
): Promise<GraphData> {
  const headers = await getAuthHeaders(token);
  const response = await fetch(
    `${API_BASE_URL}/api/v1/cases/${caseId}/graph?limit=${limit}`,
    {
      method: "GET",
      headers,
    }
  );

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData?.error?.message || "Failed to load graph data.");
  }
  return response.json();
}

export async function getNeighborhoodApi(
  caseId: string,
  entityId: string,
  depth: number = 1,
  token?: string
): Promise<GraphData> {
  const headers = await getAuthHeaders(token);
  const response = await fetch(
    `${API_BASE_URL}/api/v1/cases/${caseId}/graph/neighborhood/${entityId}?depth=${depth}`,
    {
      method: "GET",
      headers,
    }
  );

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData?.error?.message || "Failed to fetch entity neighborhood.");
  }
  return response.json();
}

export async function findShortestPathApi(
  caseId: string,
  sourceEntityId: string,
  targetEntityId: string,
  maxDepth: number = 5,
  token?: string
): Promise<PathData> {
  const headers = await getAuthHeaders(token);
  const response = await fetch(
    `${API_BASE_URL}/api/v1/cases/${caseId}/graph/path?source_entity_id=${encodeURIComponent(
      sourceEntityId
    )}&target_entity_id=${encodeURIComponent(targetEntityId)}&max_depth=${maxDepth}`,
    {
      method: "GET",
      headers,
    }
  );

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData?.error?.message || "Failed to calculate shortest path.");
  }
  return response.json();
}

export async function getGraphStatsApi(
  caseId: string,
  token?: string
): Promise<GraphStats> {
  const headers = await getAuthHeaders(token);
  const response = await fetch(`${API_BASE_URL}/api/v1/cases/${caseId}/graph/stats`, {
    method: "GET",
    headers,
  });

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    throw new Error(errData?.error?.message || "Failed to load graph statistics.");
  }
  return response.json();
}
