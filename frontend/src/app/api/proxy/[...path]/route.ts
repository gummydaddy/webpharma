import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, SERVER_API_URL } from "@/lib/config";

async function forward(req: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const joined = path.join("/");
  const search = req.nextUrl.search || "";
  const trailing = joined.endsWith("/") ? "" : "/";
  const targetUrl = `${SERVER_API_URL}/${joined}${trailing}${search}`;

  const token = req.cookies.get(ACCESS_COOKIE)?.value;
  const headers: Record<string, string> = {
    "Content-Type": req.headers.get("content-type") || "application/json",
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const hasBody = !["GET", "HEAD"].includes(req.method);
  const upstream = await fetch(targetUrl, {
    method: req.method,
    headers,
    body: hasBody ? await req.text() : undefined,
    cache: "no-store",
  });

  const text = await upstream.text();
  return new NextResponse(text, {
    status: upstream.status,
    headers: {
      "Content-Type": upstream.headers.get("content-type") || "application/json",
    },
  });
}

export const GET = forward;
export const POST = forward;
export const PUT = forward;
export const PATCH = forward;
export const DELETE = forward;
