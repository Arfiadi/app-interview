import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl, requireAuth } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ message: 'Method not allowed' });
  }
  const headers = requireAuth(req, res, true);
  if (!headers) return;
  const url = backendUrl('/interview/generate');
  if (!url) return res.status(500).json({ message: 'Backend belum dikonfigurasi.' });

  try {
    const pythonResponse = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(req.body),
    });

    const contentType = pythonResponse.headers.get("content-type");
    if (!contentType || !contentType.includes("application/json")) {
        const text = await pythonResponse.text();
        console.error("Python Non-JSON Error:", text);
        throw new Error(`Backend Error (Non-JSON): ${text.slice(0, 100)}...`);
    }

    const data = await pythonResponse.json();

    if (!pythonResponse.ok) {
      return res.status(pythonResponse.status).json({ message: data.detail || 'Gagal membuat sesi.' });
    }

    res.status(200).json(data);
  } catch (error: any) {
    console.error('API Route Error:', error.message);
    res.status(502).json({ message: 'Backend tidak dapat membuat sesi saat ini.' });
  }
}
