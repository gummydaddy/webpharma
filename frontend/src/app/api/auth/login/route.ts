import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, REFRESH_COOKIE, SERVER_API_URL } from "@/lib/config";

export async function POST(req: NextRequest) {
  const body = await req.json();
  const upstream = await fetch(`${SERVER_API_URL}/auth/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    return NextResponse.json(
      { success: false, message: data.message || data.detail || "Invalid credentials" },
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
