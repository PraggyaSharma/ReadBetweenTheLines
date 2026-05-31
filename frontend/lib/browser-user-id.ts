export const USER_ID_HEADER = "X-User-Id";
export const BROWSER_USER_ID_STORAGE_KEY = "hesaidsshesaid-browser-user-id";

function generateBrowserUserId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `browser-${crypto.randomUUID()}`;
  }
  return `browser-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

/** Persistent per-browser id stored in localStorage (client only). */
export function getOrCreateBrowserUserId(): string {
  if (typeof window === "undefined") {
    return "local-user";
  }

  const existing = window.localStorage.getItem(BROWSER_USER_ID_STORAGE_KEY);
  if (existing?.trim()) {
    return existing.trim();
  }

  const created = generateBrowserUserId();
  window.localStorage.setItem(BROWSER_USER_ID_STORAGE_KEY, created);
  return created;
}

export function getBrowserUserIdHeaders(): Record<string, string> {
  return { [USER_ID_HEADER]: getOrCreateBrowserUserId() };
}
