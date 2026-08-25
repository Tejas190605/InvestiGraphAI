import { EvidenceItem, EvidenceListResponse, EvidenceRecordListResponse } from "@/types/evidence";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export async function uploadEvidenceApi(
  token: string,
  caseId: string,
  file: File,
  evidenceTypeHint?: string,
  sourceTypeHint?: string
): Promise<EvidenceItem> {
  const formData = new FormData();
  formData.append("file", file);
  if (evidenceTypeHint) formData.append("evidence_type", evidenceTypeHint);
  if (sourceTypeHint) formData.append("source_type", sourceTypeHint);

  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/evidence`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to upload evidence file.");
  }
  return data;
}

export async function listCaseEvidenceApi(
  token: string,
  caseId: string,
  params?: {
    evidence_type?: string;
    processing_status?: string;
    validation_status?: string;
    page?: number;
    page_size?: number;
  }
): Promise<EvidenceListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.evidence_type) searchParams.append("evidence_type", params.evidence_type);
  if (params?.processing_status) searchParams.append("processing_status", params.processing_status);
  if (params?.validation_status) searchParams.append("validation_status", params.validation_status);
  if (params?.page) searchParams.append("page", params.page.toString());
  if (params?.page_size) searchParams.append("page_size", params.page_size.toString());

  const queryString = searchParams.toString() ? `?${searchParams.toString()}` : "";
  const response = await fetch(`${API_BASE_URL}/cases/${caseId}/evidence${queryString}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to list evidence items.");
  }
  return data;
}

export async function getEvidenceApi(token: string, evidenceId: string): Promise<EvidenceItem> {
  const response = await fetch(`${API_BASE_URL}/evidence/${evidenceId}`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to get evidence details.");
  }
  return data;
}

export async function listEvidenceRecordsApi(
  token: string,
  evidenceId: string,
  page: number = 1,
  pageSize: number = 50
): Promise<EvidenceRecordListResponse> {
  const response = await fetch(
    `${API_BASE_URL}/evidence/${evidenceId}/records?page=${page}&page_size=${pageSize}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to list evidence records.");
  }
  return data;
}

export async function archiveEvidenceApi(token: string, evidenceId: string): Promise<EvidenceItem> {
  const response = await fetch(`${API_BASE_URL}/evidence/${evidenceId}`, {
    method: "DELETE",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.error?.message || "Failed to archive evidence.");
  }
  return data;
}
