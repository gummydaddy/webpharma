import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, REFRESH_COOKIE, SERVER_API_URL } from "@/lib/config";

export async function POST(req: NextRequest) {
  const body = await req.json();
  const upstream = await fetch(`${SERVER_API_URL}/auth/register/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    return NextResponse.json(data, { status: upstream.status });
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
