import {
  InvestigationReport,
  ReportCreateRequest,
  ReportListResponse,
  ReportSummary,
} from "@/types/reports";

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

export async function createReportApi(
  token: string,
  caseId: string,
  data: ReportCreateRequest
): Promise<InvestigationReport> {
  return fetchWithAuth(`${API_BASE}/cases/${caseId}/reports`, token, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function listReportsApi(
  token: string,
  caseId: string,
  includeArchived: boolean = false
): Promise<ReportListResponse> {
  const url = `${API_BASE}/cases/${caseId}/reports?include_archived=${includeArchived}`;
  return fetchWithAuth(url, token);
}

export async function getReportApi(
  token: string,
  reportId: string
): Promise<InvestigationReport> {
  return fetchWithAuth(`${API_BASE}/reports/${reportId}`, token);
}

export async function downloadReportPdfApi(
  token: string,
  reportId: string,
  filename: string
): Promise<void> {
  const url = `${API_BASE}/reports/${reportId}/download`;
  const response = await fetch(url, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.error?.message || "Failed to download PDF report");
  }

  const blob = await response.blob();
  const downloadUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = downloadUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(downloadUrl);
}

export async function archiveReportApi(
  token: string,
  reportId: string
): Promise<InvestigationReport> {
  return fetchWithAuth(`${API_BASE}/reports/${reportId}`, token, {
    method: "DELETE",
  });
}
