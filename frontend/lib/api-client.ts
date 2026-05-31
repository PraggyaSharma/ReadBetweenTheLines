import type { Mode, RateLimitErrorResponse } from "@/hooks/types";
import { apiFetch } from "@/lib/api-fetch";

export interface TranslateStreamRequest {
  input_text: string;
  mode: Mode;
}

export interface StreamTranslateOptions {
  signal?: AbortSignal;
}

export class RateLimitError extends Error {
  readonly retryAfter: number;

  constructor(message: string, retryAfter: number) {
    super(message);
    this.name = "RateLimitError";
    this.retryAfter = retryAfter;
  }
}

/**
 * POST to the Next.js BFF translate route and return the SSE response stream.
 */
export async function streamTranslate(
  body: TranslateStreamRequest,
  options: StreamTranslateOptions = {},
): Promise<Response> {
  const response = await apiFetch("/api/translate", {
    method: "POST",
    headers: {
      Accept: "text/event-stream",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
    signal: options.signal,
  });

  if (response.status === 429) {
    const payload = (await response.json()) as RateLimitErrorResponse;
    const retryAfter =
      payload.retry_after ??
      payload.retry_after_seconds ??
      (Number(response.headers.get("Retry-After")) || 60);
    throw new RateLimitError(
      payload.message ?? "Too many requests. Please wait and try again.",
      retryAfter,
    );
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const payload = (await response.json()) as { message?: string; detail?: unknown };
      if (typeof payload.message === "string") {
        message = payload.message;
      } else if (typeof payload.detail === "string") {
        message = payload.detail;
      }
    } catch {
      // ignore JSON parse errors
    }
    throw new Error(message);
  }

  return response;
}
