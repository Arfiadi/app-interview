import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/router";
import ProtectedRoute from "@/components/auth/ProtectedRoute";
import { useApi } from "@/hooks/useApi"; 
import Layout from "@/components/common/Layout";
import Button from "@/components/ui/Button";
import HistoryItem from "@/components/history/HistoryItem";

export default function HistoryPage() {
  const router = useRouter();
  const { getHistory, deleteHistory, deleteAllHistory, loading, error } = useApi();
  const [historyList, setHistoryList] = useState<any[]>([]);

  const refreshHistory = useCallback(async () => {
      try {
        const data = await getHistory(); 
        const sorted = Array.isArray(data) ? data.reverse() : [];
        setHistoryList(sorted);
      } catch (err) { 
        console.error("Gagal load history:", err);
      }
  }, [getHistory]);

  useEffect(() => {
    let active = true;
    const loadHistory = async () => {
      try {
        const data = await getHistory();
        if (active) setHistoryList(Array.isArray(data) ? data.reverse() : []);
      } catch (err) {
        console.error("Gagal load history:", err);
      }
    };
    void loadHistory();
    return () => { active = false; };
  }, [getHistory]);

  const handleDelete = async (sessionId: string) => {
      if(!confirm("Apakah Anda yakin ingin menghapus riwayat ini?")) return;
      try {
          await deleteHistory(sessionId);
          await refreshHistory();
      } catch(e: any) {
          console.error(e);
          alert(`Gagal menghapus: ${e.message}`);
      }
  };

  const handleDeleteAll = async () => {
    if (!confirm("Hapus semua sesi, jawaban, dan feedback, termasuk sesi yang belum selesai? Tindakan ini tidak dapat dibatalkan.")) return;
    try {
      await deleteAllHistory();
      setHistoryList([]);
    } catch (err: any) {
      alert(`Gagal menghapus data latihan: ${err.message}`);
    }
  };

  return (
    <ProtectedRoute>
      <Layout title="Riwayat Sesi">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
          
          <div className="flex flex-wrap justify-between items-center gap-3 mb-8 animate-slide-up">
            <div>
              <h1 className="text-3xl font-bold text-primary">Riwayat Sesi</h1>
              <p className="text-text-sub mt-1">Arsip perjalanan latihan wawancara Anda.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" onClick={handleDeleteAll} className="text-red-600 border-red-200">
                Hapus Semua Data Latihan
              </Button>
              <Button variant="outline" onClick={() => router.push('/pre-interview')} className="hidden sm:flex">
                + Sesi Baru
              </Button>
            </div>
          </div>

          {loading && historyList.length === 0 ? (
             <div className="flex justify-center py-20">
               <div className="w-8 h-8 border-4 border-gray-200 border-t-primary rounded-full animate-spin"></div>
             </div>
          ) : error ? (
             <div className="bg-red-50 text-red-600 p-4 rounded-lg text-center border border-red-100">
               Gagal memuat riwayat. Pastikan backend berjalan.
             </div>
          ) : historyList.length === 0 ? (
             <div className="text-center py-20 bg-surface rounded-2xl border border-dashed border-gray-300">
               <p className="text-text-muted mb-4">Belum ada riwayat wawancara.</p>
               <Button onClick={() => router.push('/pre-interview')}>Mulai Sekarang</Button>
             </div>
          ) : (
             <div className="grid gap-4 animate-fade-in">
               {historyList.map((item) => (
                 <HistoryItem 
                   key={item.session_id} 
                   item={item} 
                   onDelete={handleDelete} 
                 />
               ))}
             </div>
          )}
        </div>
      </Layout>
    </ProtectedRoute>
  );
}
