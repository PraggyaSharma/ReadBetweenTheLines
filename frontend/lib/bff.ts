import { USER_ID_HEADER } from "@/lib/browser-user-id";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export const API_URL =
  process.env.API_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

export function backendHeadersFromRequest(
  request: Request,
  init: RequestInit = {},
): Headers {
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const userId = request.headers.get(USER_ID_HEADER)?.trim();
  if (userId) {
    headers.set(USER_ID_HEADER, userId);
  }

  return headers;
}

export async function proxyToBackend(
  path: string,
  init: RequestInit = {},
  request?: Request,
): Promise<Response> {
  const headers = request
    ? backendHeadersFromRequest(request, init)
    : new Headers({
        "Content-Type": "application/json",
        ...(init.headers as Record<string, string> | undefined),
      });

  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers,
  });

  const body = await response.text();
  return new Response(body, {
    status: response.status,
    headers: {
      "Content-Type": response.headers.get("Content-Type") ?? "application/json",
    },
  });
}
