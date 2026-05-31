import { NextResponse } from "next/server";

import { API_URL, backendHeadersFromRequest } from "@/lib/bff";
import type { Mode } from "@/hooks/types";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

interface TranslateRequestBody {
  input_text: string;
  mode: Mode;
}

function isValidMode(mode: unknown): mode is Mode {
  return mode === "subtext_lens" || mode === "brevity_bridge";
}

function parseRetryAfter(
  detail: Record<string, unknown> | undefined,
  response: Response,
): number {
  const fromDetail = detail?.retry_after_seconds;
  if (typeof fromDetail === "number" && fromDetail > 0) {
    return fromDetail;
  }

  const header = response.headers.get("Retry-After");
  if (header) {
    const parsed = Number(header);
    if (!Number.isNaN(parsed) && parsed > 0) {
      return parsed;
    }
  }

  return 60;
}

export async function POST(request: Request): Promise<Response> {
  let body: TranslateRequestBody;
  try {
    body = (await request.json()) as TranslateRequestBody;
  } catch {
    return NextResponse.json(
      { error: "invalid_request", message: "Request body must be valid JSON." },
      { status: 400 },
    );
  }

  if (
    typeof body.input_text !== "string" ||
    body.input_text.trim().length === 0 ||
    body.input_text.length > 2000 ||
    !isValidMode(body.mode)
  ) {
    return NextResponse.json(
      {
        error: "invalid_request",
        message: "input_text (1–2000 chars) and mode are required.",
      },
      { status: 400 },
    );
  }

  const backendHeaders = backendHeadersFromRequest(request);
  backendHeaders.set("Accept", "text/event-stream");
  backendHeaders.set("Content-Type", "application/json");

  const backendResponse = await fetch(`${API_URL}/api/v1/translate`, {
    method: "POST",
    headers: backendHeaders,
    body: JSON.stringify({
      input_text: body.input_text.trim(),
      mode: body.mode,
    }),
    signal: request.signal,
    cache: "no-store",
  });

  if (backendResponse.status === 429) {
    let detail: Record<string, unknown> | undefined;
    try {
      const payload = (await backendResponse.json()) as {
        detail?: Record<string, unknown>;
      };
      detail = payload.detail;
    } catch {
      detail = undefined;
    }

    const retryAfter = parseRetryAfter(detail, backendResponse);
    const message =
      typeof detail?.message === "string"
        ? detail.message
        : "Too many requests. Try again shortly.";

    return NextResponse.json(
      {
        error: "rate_limit_exceeded",
        message,
        retry_after: retryAfter,
        retry_after_seconds: retryAfter,
      },
      {
        status: 429,
        headers: {
          "Retry-After": String(retryAfter),
        },
      },
    );
  }

  if (!backendResponse.ok) {
    let message = `Backend error (${backendResponse.status})`;
    try {
      const payload = (await backendResponse.json()) as {
        detail?: string | { message?: string };
        message?: string;
      };
      if (typeof payload.message === "string") {
        message = payload.message;
      } else if (typeof payload.detail === "string") {
        message = payload.detail;
      } else if (
        payload.detail &&
        typeof payload.detail === "object" &&
        typeof payload.detail.message === "string"
      ) {
        message = payload.detail.message;
      }
    } catch {
      // ignore
    }

    return NextResponse.json({ error: "backend_error", message }, { status: backendResponse.status });
  }

  if (!backendResponse.body) {
    return NextResponse.json(
      { error: "stream_unavailable", message: "No stream body from backend." },
      { status: 502 },
    );
  }

  const headers = new Headers();
  headers.set("Content-Type", "text/event-stream");
  headers.set("Cache-Control", "no-cache, no-transform");
  headers.set("Connection", "keep-alive");
  headers.set("X-Accel-Buffering", "no");

  const rateLimitLimit = backendResponse.headers.get("X-RateLimit-Limit");
  const rateLimitRemaining = backendResponse.headers.get("X-RateLimit-Remaining");
  const rateLimitReset = backendResponse.headers.get("X-RateLimit-Reset");

  if (rateLimitLimit) headers.set("X-RateLimit-Limit", rateLimitLimit);
  if (rateLimitRemaining) headers.set("X-RateLimit-Remaining", rateLimitRemaining);
  if (rateLimitReset) headers.set("X-RateLimit-Reset", rateLimitReset);

  return new Response(backendResponse.body, {
    status: 200,
    headers,
  });
}
