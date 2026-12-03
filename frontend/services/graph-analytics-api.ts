import { getApiV1Base } from "@/lib/api-base";
import {
  AnalyticsOverviewResponse,
  CommunityItem,
  DegreeCentralityItem,
  EntityAnalyticsDetailResponse,
  EntityMetricItem,
  TimelineAnalyticsResponse,
  TransactionPatternsResponse,
} from "../types/graph_analytics";

const API_BASE_URL = getApiV1Base();

function buildHeaders(token?: string): Record<string, string> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

export async function fetchAnalyticsOverview(
  caseId: string,
  token?: string
): Promise<AnalyticsOverviewResponse> {
  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/overview`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch analytics overview.");
  }
  return res.json();
}

export async function fetchPageRank(
  caseId: string,
  topN = 10,
  minScore = 0,
  entityType?: string,
  token?: string
): Promise<EntityMetricItem[]> {
  const params = new URLSearchParams({ top_n: String(topN), min_score: String(minScore) });
  if (entityType) params.append("entity_type", entityType);

  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/pagerank?${params.toString()}`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch PageRank analytics.");
  }
  return res.json();
}

export async function fetchCentrality(
  caseId: string,
  topN = 10,
  entityType?: string,
  token?: string
): Promise<{ degree_centrality: DegreeCentralityItem[]; betweenness_centrality: EntityMetricItem[] }> {
  const params = new URLSearchParams({ top_n: String(topN) });
  if (entityType) params.append("entity_type", entityType);

  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/centrality?${params.toString()}`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch centrality analytics.");
  }
  return res.json();
}

export async function fetchCommunities(caseId: string, token?: string): Promise<CommunityItem[]> {
  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/communities`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch communities.");
  }
  return res.json();
}

export async function fetchTransactionPatterns(
  caseId: string,
  highValueThreshold = 10000,
  chainWindowHours = 24,
  token?: string
): Promise<TransactionPatternsResponse> {
  const params = new URLSearchParams({
    high_value_threshold: String(highValueThreshold),
    chain_window_hours: String(chainWindowHours),
  });

  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/transactions?${params.toString()}`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch transaction patterns.");
  }
  return res.json();
}

export async function fetchTimelineAnalytics(
  caseId: string,
  startDate?: string,
  endDate?: string,
  token?: string
): Promise<TimelineAnalyticsResponse> {
  const params = new URLSearchParams();
  if (startDate) params.append("start_date", startDate);
  if (endDate) params.append("end_date", endDate);

  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/timeline?${params.toString()}`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch timeline analytics.");
  }
  return res.json();
}

export async function fetchEntityAnalyticsDetail(
  caseId: string,
  entityId: string,
  token?: string
): Promise<EntityAnalyticsDetailResponse> {
  const res = await fetch(`${API_BASE_URL}/cases/${caseId}/analytics/entities/${entityId}`, {
    headers: buildHeaders(token),
    credentials: "include",
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData?.detail || errorData?.error?.message || "Failed to fetch entity analytics detail.");
  }
  return res.json();
}
