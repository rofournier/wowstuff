/**
 * Base URL without trailing slash.
 * - Local API: http://127.0.0.1:3001
 * - Behind Nginx: https://host/bis-api
 */
export function getApiBase(): string {
  const raw = import.meta.env.VITE_API_BASE_URL?.trim() ?? "";
  return raw.replace(/\/$/, "");
}

export async function fetchJson<T>(path: string): Promise<T> {
  const base = getApiBase();
  const url = `${base}${path.startsWith("/") ? path : `/${path}`}`;
  const res = await fetch(url);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text.slice(0, 200)}`);
  }
  return res.json() as Promise<T>;
}

export function buildListPath(): string {
  return "/api/v1/builds";
}

export function buildDetailPath(
  classSlug: string,
  specSlug: string,
  role: string,
): string {
  const c = encodeURIComponent(classSlug);
  const s = encodeURIComponent(specSlug);
  const r = encodeURIComponent(role);
  return `/api/v1/builds/${c}/${s}/${r}`;
}

export function specProbePath(classSlug: string, specSlug: string): string {
  const c = encodeURIComponent(classSlug);
  const s = encodeURIComponent(specSlug);
  return `/api/v1/builds/${c}/${s}`;
}
