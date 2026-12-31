import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { ROOT_DOMAIN, isValidSubdomainSlug } from "@/lib/domains";

const APP_ROUTE_PREFIXES = ["/dashboard", "/admin", "/login", "/register"];

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|.*\\..*).*)"],
};

function normalizeHost(request: NextRequest): string {
  const forwarded = request.headers.get("x-forwarded-host");
  const raw = (forwarded || request.headers.get("host") || "").split(",")[0].trim();
  return raw.split(":")[0].toLowerCase();
}

export function middleware(request: NextRequest) {
  if (!ROOT_DOMAIN) {
    return NextResponse.next();
  }

  const host = normalizeHost(request);
  const { pathname } = request.nextUrl;

  if (host.endsWith(`.${ROOT_DOMAIN}`)) {
    const remainder = host.slice(0, -(ROOT_DOMAIN.length + 1));
    const label = remainder.split(".")[0];

    if (!remainder.includes(".") && isValidSubdomainSlug(label)) {
      if (APP_ROUTE_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`))) {
        return NextResponse.redirect(new URL(pathname, `https://${ROOT_DOMAIN}`));
      }
      if (pathname === "/") {
        const rewriteUrl = request.nextUrl.clone();
        rewriteUrl.pathname = `/store/${label}`;
        return NextResponse.rewrite(rewriteUrl);
      }
    }

    return NextResponse.next();
  }

  if (host === ROOT_DOMAIN) {
    const match = pathname.match(/^\/store\/([^/]+)\/?$/);
    if (match) {
      const slug = match[1].toLowerCase();
      if (isValidSubdomainSlug(slug)) {
        return NextResponse.redirect(`https://${slug}.${ROOT_DOMAIN}/`, 308);
      }
    }
  }

  return NextResponse.next();
}
