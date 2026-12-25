export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export const SERVER_API_URL =
  process.env.INTERNAL_API_URL || API_BASE_URL;

export const ACCESS_COOKIE = "wp_access";
export const REFRESH_COOKIE = "wp_refresh";
