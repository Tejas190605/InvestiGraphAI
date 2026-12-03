import { getApiOrigin } from "@/lib/api-base";
import { ApiError, SessionResponse, User } from "@/types/auth";

const API_BASE = getApiOrigin();

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorData: ApiError | null = null;
    try {
      errorData = await response.json();
    } catch {
      // Ignore JSON parsing failure
    }
    const message = errorData?.error?.message || `HTTP ${response.status} Error`;
    throw new Error(message);
  }
  if (response.status === 204) {
    return {} as T;
  }
  return response.json();
}

export async function loginApi(identifier: string, password: string): Promise<SessionResponse> {
  const response = await fetch(`${API_BASE}/api/v1/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ identifier, password }),
  });
  return handleResponse<SessionResponse>(response);
}

export async function demoSessionApi(): Promise<SessionResponse> {
  const response = await fetch(`${API_BASE}/api/v1/auth/demo-session`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
  });
  return handleResponse<SessionResponse>(response);
}

export async function refreshApi(): Promise<SessionResponse> {
  const response = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
  });
  return handleResponse<SessionResponse>(response);
}

export async function logoutApi(): Promise<void> {
  const response = await fetch(`${API_BASE}/api/v1/auth/logout`, {
    method: "POST",
    credentials: "include",
  });
  if (!response.ok && response.status !== 204) {
    throw new Error("Logout failed");
  }
}

export async function getMeApi(accessToken: string): Promise<User> {
  const response = await fetch(`${API_BASE}/api/v1/auth/me`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    credentials: "include",
  });
  return handleResponse<User>(response);
}
