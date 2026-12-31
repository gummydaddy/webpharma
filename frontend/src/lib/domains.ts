export const ROOT_DOMAIN = (process.env.NEXT_PUBLIC_ROOT_DOMAIN || "")
  .trim()
  .toLowerCase()
  .replace(/^\.+|\.+$/g, "");

export const RESERVED_SUBDOMAINS = new Set([
  "www",
  "app",
  "admin",
  "api",
  "dashboard",
  "login",
  "register",
  "store",
  "static",
  "cdn",
  "mail",
  "support",
  "billing",
  "status",
  "docs",
]);

const DNS_LABEL_RE = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;

export function isValidSubdomainSlug(slug: string): boolean {
  return (
    slug.length > 0 &&
    slug.length <= 63 &&
    DNS_LABEL_RE.test(slug) &&
    !RESERVED_SUBDOMAINS.has(slug)
  );
}

export function getStoreUrl(slug: string): string {
  if (ROOT_DOMAIN) {
    return `https://${slug}.${ROOT_DOMAIN}/`;
  }
  return `/store/${slug}`;
}
