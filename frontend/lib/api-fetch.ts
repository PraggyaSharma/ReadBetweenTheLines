"use client";

import { getBrowserUserIdHeaders } from "@/lib/browser-user-id";

/** Client fetch to Next.js BFF routes with per-browser X-User-Id. */
export async function apiFetch(input: RequestInfo, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  for (const [name, value] of Object.entries(getBrowserUserIdHeaders())) {
    if (!headers.has(name)) {
      headers.set(name, value);
    }
  }
  return fetch(input, { ...init, headers });
}
