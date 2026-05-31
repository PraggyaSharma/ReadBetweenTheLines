import { NextResponse } from "next/server";

import { proxyToBackend } from "@/lib/bff";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const MAX_CONTEXT_NOTES = 5000;

export async function GET(request: Request): Promise<Response> {
  return proxyToBackend("/api/v1/profile", { method: "GET" }, request);
}

export async function PUT(request: Request): Promise<Response> {
  let body: { context_notes?: unknown };
  try {
    body = (await request.json()) as { context_notes?: unknown };
  } catch {
    return NextResponse.json(
      { error: "invalid_request", message: "Request body must be valid JSON." },
      { status: 400 },
    );
  }

  if (typeof body.context_notes !== "string") {
    return NextResponse.json(
      { error: "invalid_request", message: "context_notes must be a string." },
      { status: 400 },
    );
  }

  if (body.context_notes.length > MAX_CONTEXT_NOTES) {
    return NextResponse.json(
      {
        error: "validation_error",
        message: `context_notes must be at most ${MAX_CONTEXT_NOTES} characters.`,
      },
      { status: 422 },
    );
  }

  return proxyToBackend(
    "/api/v1/profile",
    {
      method: "PUT",
      body: JSON.stringify({ context_notes: body.context_notes }),
    },
    request,
  );
}
