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
    upstream = await fetch(`${SERVER_API_URL}/auth/register/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    });
  } catch (error) {
    console.error("Registration backend request failed:", error);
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
        message: data.message || data.detail || `Registration failed (backend HTTP ${upstream.status})`,
        errors: data.errors || {},
      },
      { status: upstream.status }
    );
  }

  const res = NextResponse.json(
    {
      success: true,
      message: data.message,
      data: {
        user: data.data?.user,
        pharmacy_id: data.data?.pharmacy_id,
        pharmacy_slug: data.data?.pharmacy_slug,
      },
    },
    { status: 201 }
  );

  const tokens = data.data?.tokens;
  const secure = process.env.NODE_ENV === "production";
  if (tokens?.access) {
    res.cookies.set(ACCESS_COOKIE, tokens.access, {
      httpOnly: true,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: 60 * 30,
    });
  }
  if (tokens?.refresh) {
    res.cookies.set(REFRESH_COOKIE, tokens.refresh, {
      httpOnly: true,
      secure,
      sameSite: "lax",
      path: "/",
      maxAge: 60 * 60 * 24 * 7,
    });
  }
  return res;
}
