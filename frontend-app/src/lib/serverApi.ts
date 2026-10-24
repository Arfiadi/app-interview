import type { NextApiRequest, NextApiResponse } from "next";

export const AUTH_COOKIE_NAME = "interview_session";
const SESSION_MAX_AGE_SECONDS = 60 * 60 * 24;

export function backendUrl(path: string): string | null {
  const base = process.env.PYTHON_API_URL;
  if (!base) return null;
  return `${base.replace(/\/$/, "")}${path}`;
}

export function authHeaders(req: NextApiRequest, json = false): Record<string, string> | null {
  const token = req.cookies[AUTH_COOKIE_NAME];
  if (!token) return null;
  return {
    ...(json ? { "Content-Type": "application/json" } : {}),
    Authorization: `Bearer ${token}`,
  };
}

export function setSessionCookie(res: NextApiResponse, token: string): void {
  const secure = process.env.NODE_ENV === "production" ? "; Secure" : "";
  res.setHeader(
    "Set-Cookie",
    `${AUTH_COOKIE_NAME}=${encodeURIComponent(token)}; HttpOnly; SameSite=Lax; Path=/; Max-Age=${SESSION_MAX_AGE_SECONDS}${secure}`,
  );
}

export function clearSessionCookie(res: NextApiResponse): void {
  const secure = process.env.NODE_ENV === "production" ? "; Secure" : "";
  res.setHeader(
    "Set-Cookie",
    `${AUTH_COOKIE_NAME}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0${secure}`,
  );
}

export function requireAuth(req: NextApiRequest, res: NextApiResponse, json = false) {
  const headers = authHeaders(req, json);
  if (!headers) {
    res.status(401).json({ message: "Silakan login kembali." });
    return null;
  }
  return headers;
}
