const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export interface ComponentHealth {
  status: "healthy" | "degraded" | "unavailable";
  message?: string;
  latency_ms?: number;
  gds_available?: boolean;
  model?: string;
}

export interface SystemHealthResponse {
  status: "healthy" | "degraded" | "unavailable";
  version: string;
  request_id: string;
  components: {
    postgresql: ComponentHealth;
    neo4j: ComponentHealth;
    ollama: ComponentHealth;
    storage: ComponentHealth;
  };
}

export async function getSystemHealthApi(token?: string): Promise<SystemHealthResponse> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_URL}/health`, { headers });
  if (!res.ok) {
    throw new Error(`Failed to fetch system health status: ${res.statusText}`);
  }
  return res.json();
}
