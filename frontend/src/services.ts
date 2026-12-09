export interface Transcript {
  id: string;
  title: string;
  content: string;
  duration_ms: number;
  status: string;
  created_at: string;
  language_hint: string;
  version: number;
}
const API_BASE = import.meta.env.VITE_API_URL || "/api/v1";
let token = "";
export async function api(path: string, method = "GET", body?: unknown) {
  const res = await fetch(API_BASE + "/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-CSRF-Token": token },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(15000),
    credentials: "include",
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw Error(
      data.error?.message ||
        (typeof data.detail === "string"
          ? data.detail
          : "Request failed (" + res.status + ")."),
    );
  }
  return res.status === 204 ? undefined : res.json();
}
export async function session() {
  const data = await api("session", "POST");
  token = data.csrf;
  return Number(data.retention_days);
}
