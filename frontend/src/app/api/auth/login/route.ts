import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, REFRESH_COOKIE, SERVER_API_URL } from "@/lib/config";

async function readJson(res: Response) {
  const text = await res.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    return {};
  }
}

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  if (!body) {
    return NextResponse.json({ success: false, message: "Invalid request body" }, { status: 400 });
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${SERVER_API_URL}/auth/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    });
  } catch (error) {
    console.error("Login backend request failed:", error);
    return NextResponse.json(
      { success: false, message: "Backend unavailable. Check the API URL and Render service." },
      { status: 502 }
    );
  }

  const data = await readJson(upstream);
  if (!upstream.ok) {
    return NextResponse.json(
      {
        success: false,
        message: data.message || data.detail || `Sign in failed (backend HTTP ${upstream.status})`,
        errors: data.errors || {},
      },
      { status: upstream.status }
    );
  }

  const res = NextResponse.json({ success: true, message: "Signed in" });
  const secure = process.env.NODE_ENV === "production";
  res.cookies.set(ACCESS_COOKIE, data.access, {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 30,
  });
  res.cookies.set(REFRESH_COOKIE, data.refresh, {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 7,
  });
  return res;
}
