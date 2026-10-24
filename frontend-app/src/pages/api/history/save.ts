import type { NextApiRequest, NextApiResponse } from 'next';
import { backendUrl, requireAuth } from '@/lib/serverApi';

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ message: 'Method not allowed' });
  }
  const headers = requireAuth(req, res, true);
  if (!headers) return;
  const url = backendUrl('/history/save');
  if (!url) return res.status(500).json({ message: 'Backend belum dikonfigurasi.' });

  try {
    const pythonResponse = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(req.body),
    });

    const data = await pythonResponse.json();

    if (!pythonResponse.ok) {
      return res.status(pythonResponse.status).json({ message: data.detail || 'Gagal menyimpan riwayat.' });
    }

    res.status(200).json(data);
  } catch (error: any) {
    console.error('API Error:', error);
    res.status(502).json({ message: 'Backend tidak dapat menyimpan riwayat saat ini.' });
  }
}
