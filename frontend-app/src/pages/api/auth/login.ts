import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl, setSessionCookie } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== "POST") return res.status(405).json({ message: "Method not allowed" });

  const { username, password } = req.body;

  const url = backendUrl('/auth/token');
  if (!url) return res.status(500).json({ message: "Backend belum dikonfigurasi." });

  try {
    const formData = new URLSearchParams();
    formData.append("username", username);
    formData.append("password", password);

    const pythonRes = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: formData,
    });

    const data = await pythonRes.json();

    if (!pythonRes.ok) {
      const status = pythonRes.status === 401 ? 401 : pythonRes.status >= 500 ? 502 : pythonRes.status;
      return res.status(status).json({ message: status === 401 ? "Login gagal. Periksa username/password." : "Layanan login sedang tidak tersedia." });
    }

    if (!data.access_token) return res.status(502).json({ message: "Backend tidak mengembalikan sesi yang valid." });
    setSessionCookie(res, data.access_token);
    res.status(200).json({ username });
  } catch (e) {
    res.status(502).json({ message: "Layanan login sedang tidak tersedia." });
  }
}
