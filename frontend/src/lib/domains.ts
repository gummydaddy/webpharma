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

export function getQRCodeUrl(slug: string, format: "svg" | "png" = "svg"): string {
  const base = getStoreUrl(slug).replace(/\/$/, "");
  return `${base}/qr/?format=${format}`;
}

export function getDirectionsUrl(latitude: number | null, longitude: number | null, label?: string): string | null {
  if (latitude === null || longitude === null) return null;
  const dest = `${latitude},${longitude}`;
  const query = label ? `?query=${encodeURIComponent(label)}` : "";
  return `https://www.google.com/maps/dir/?api=1&destination=${dest}${query}`;
}

export function getCallUrl(phone: string): string {
  const cleaned = phone.replace(/[\s\-+]/g, "");
  return `tel:${cleaned}`;
}

export function getWhatsAppUrl(phone: string, message?: string): string {
  const cleaned = phone.replace(/[\s\-+]/g, "");
  const text = message ? `&text=${encodeURIComponent(message)}` : "";
  return `https://wa.me/${cleaned}${text}`;
}

export function getShareUrl(slug: string, title?: string): { url: string; title: string } {
  const url = getStoreUrl(slug);
  const defaultTitle = title || `Check out this pharmacy on WebPharma`;
  return { url, title: defaultTitle };
}