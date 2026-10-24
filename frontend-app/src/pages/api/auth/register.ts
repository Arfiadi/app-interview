import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== "POST") return res.status(405).json({ message: "Method not allowed" });

  const url = backendUrl('/auth/register');
  if (!url) return res.status(500).json({ message: 'Backend belum dikonfigurasi.' });

  try {
    const pythonRes = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req.body),
    });

    const data = await pythonRes.json();

    if (!pythonRes.ok) {
      return res.status(pythonRes.status).json(data);
    }

    res.status(200).json(data);
  } catch (e) {
    res.status(500).json({ message: "Server error" });
  }
}
