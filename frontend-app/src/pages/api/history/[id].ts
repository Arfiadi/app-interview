import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl, requireAuth } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== 'GET') {
    return res.status(405).json({ message: 'Method not allowed' });
  }

  const { id } = req.query;
  if (!id) {
    return res.status(400).json({ message: 'Missing session ID' });
  }
  const headers = requireAuth(req, res);
  if (!headers) return;
  const url = backendUrl(`/history/${encodeURIComponent(String(id))}`);
  if (!url) return res.status(500).json({ message: 'Backend belum dikonfigurasi.' });

  try {
    const pythonResponse = await fetch(url, {
      headers
    });
    const data = await pythonResponse.json();

    if (!pythonResponse.ok) {
      return res.status(pythonResponse.status).json({ message: data.detail || 'Failed to fetch history' });
    }

    res.status(200).json(data);
  } catch (error) {
    console.error("Fetch Single History Proxy Error:", error);
    res.status(500).json({ message: 'Failed to connect to backend service' });
  }
}
