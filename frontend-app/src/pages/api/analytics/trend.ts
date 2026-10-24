import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl, requireAuth } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== 'GET') return res.status(405).json({ message: 'Method not allowed' });
  const headers = requireAuth(req, res);
  if (!headers) return;
  const limitValue = Array.isArray(req.query.limit) ? req.query.limit[0] : req.query.limit || '10';
  const limit = Number(limitValue);
  if (!Number.isInteger(limit) || limit < 1 || limit > 50) {
    return res.status(400).json({ message: 'Limit harus berupa bilangan bulat antara 1 dan 50.' });
  }
  const levelValue = Array.isArray(req.query.experience_level) ? req.query.experience_level[0] : req.query.experience_level;
  const levelQuery = levelValue ? `&experience_level=${encodeURIComponent(levelValue)}` : '';
  const url = backendUrl(`/analytics/trend?limit=${limit}${levelQuery}`);
  if (!url) return res.status(500).json({ message: 'Backend belum dikonfigurasi.' });

  try {
    const pythonResponse = await fetch(url, { headers });
    const data = await pythonResponse.json();
    res.status(pythonResponse.status).json(data);
  } catch (error: any) {
    res.status(500).json({ message: error.message });
  }
}
