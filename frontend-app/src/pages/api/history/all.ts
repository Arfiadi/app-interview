import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl, requireAuth } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== 'GET') return res.status(405).json({ message: 'Method not allowed' });
  const headers = requireAuth(req, res);
  if (!headers) return;
  const url = backendUrl('/history/all');
  if (!url) return res.status(500).json({ message: 'Backend belum dikonfigurasi.' });

  try {
    const pythonResponse = await fetch(url, { headers });
    const data = await pythonResponse.json();
    res.status(pythonResponse.status).json(data);
  } catch (error: any) {
    res.status(500).json({ message: error.message });
  }
}
