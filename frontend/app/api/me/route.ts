import { proxyToBackend } from "@/lib/bff";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request): Promise<Response> {
  return proxyToBackend("/api/v1/me", { method: "GET" }, request);
}
