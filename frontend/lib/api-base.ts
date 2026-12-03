export function getApiOrigin(): string {
  const raw =
    process.env.NEXT_PUBLIC_API_URL ||
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    "http://localhost:8000";
  return raw.replace(/\/+$/, "").replace(/\/api\/v1$/, "");
}

export function getApiV1Base(): string {
  return `${getApiOrigin()}/api/v1`;
}
