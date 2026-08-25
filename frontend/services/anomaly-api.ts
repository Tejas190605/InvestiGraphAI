import {
  AnomalyScoreItem,
  AnomalySummaryResponse,
  EntityAnomalyDetailResponse,
  MLRun,
} from "@/types/anomaly";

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

export async function runAnomalyAnalysisApi(
  token: string,
  caseId: string,
  nEstimators = 200
): Promise<MLRun> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/anomalies/run`, token, {
    method: "POST",
    body: JSON.stringify({ n_estimators: nEstimators }),
  });
}

export async function getAnomalySummaryApi(
  token: string,
  caseId: string
): Promise<AnomalySummaryResponse> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/anomalies/summary`, token);
}

export async function getLatestMLRunApi(
  token: string,
  caseId: string
): Promise<MLRun | null> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/anomalies/latest`, token);
}

export async function getAnomalyScoresApi(
  token: string,
  caseId: string,
  minPriority?: string,
  topN = 50
): Promise<AnomalyScoreItem[]> {
  const query = new URLSearchParams();
  if (minPriority) query.set("min_priority", minPriority);
  query.set("top_n", topN.toString());
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/anomalies?${query.toString()}`, token);
}

export async function getEntityAnomalyDetailApi(
  token: string,
  caseId: string,
  entityId: string
): Promise<EntityAnomalyDetailResponse> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/anomalies/${entityId}`, token);
}
