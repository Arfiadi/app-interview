import type { NextApiRequest, NextApiResponse } from "next";
import { backendUrl, requireAuth } from "@/lib/serverApi";

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== "GET") return res.status(405).json({ message: "Method not allowed" });
  const headers = requireAuth(req, res);
  if (!headers) return;
  const url = backendUrl("/auth/me");
  if (!url) return res.status(500).json({ message: "Backend belum dikonfigurasi." });
  try {
    const response = await fetch(url, { headers });
    const data = await response.json();
    return res.status(response.status).json(data);
  } catch {
    return res.status(502).json({ message: "Backend tidak dapat dihubungi." });
  }
}
