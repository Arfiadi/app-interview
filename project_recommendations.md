# Rencana Produksi AI Interview Coach

Dokumen ini menggantikan rekomendasi lama yang sudah tidak sesuai dengan implementasi repo. Semua level tetap tersedia: Internship, Junior, Mid-Level, Senior, dan Managerial. Perbedaan level dipakai saat membuat pertanyaan, memberi skor latihan, dan membaca progres.

## Yang sudah dikerjakan pada branch `codex/production-multilevel`

- Penilaian menggunakan rubrik 4 dimensi dengan ekspektasi berbeda per level. Respons AI harus lolos validasi sebelum disimpan; skor dihitung dari rubrik, bukan kemiripan terhadap jawaban ideal.
- Riwayat dan dashboard dapat menampilkan progres pada level yang sama. Hasil lama tetap dibaca menggunakan format sebelumnya.
- Jawaban disimpan sebagai sumber utama di PostgreSQL. Evaluasi menolak sesi dengan jawaban kosong, memakai klaim atomik ber-lease agar retry bersamaan tidak menggandakan panggilan AI, mengembalikan hasil tersimpan setelah selesai, dan menjaga jawaban tetap tersedia bila evaluasi AI gagal.
- Redis dihapus dari stack aktif; antrean kerja baru ditambahkan bila pengukuran latensi menunjukkan kebutuhan.
- JWT dipindahkan dari `localStorage` ke cookie `HttpOnly` melalui Next.js BFF. Backend mewajibkan `SECRET_KEY` saat startup.
- Request sesi dan jawaban memiliki batas validasi. Kegagalan simpan/evaluasi ditampilkan ke pengguna dengan opsi mengirim ulang.
- Dokumen README diperbarui agar klaim fitur dan arsitektur mengikuti kode.

## Gerbang sebelum rilis publik

1. **Validasi mutu rubrik.** Protokol dan laporan agreement sudah tersedia di `docs/rubric-calibration.md` dan `backend/scripts/evaluate_rubric_calibration.py`. Kumpulkan contoh jawaban berizin untuk semua level dan role, minta dua penilai memberi skor independen, lalu gunakan hasil per dimensi untuk menemukan bias sebelum mengubah rubric/prompt. Belum ada data manusia berlabel, jadi rubrik belum dapat disebut terkalibrasi.
2. **Test suite kontrak.** Coverage mencakup parsing/validasi rubric JSON, sesi tidak lengkap, retry/idempotensi dan hapus riwayat pada PostgreSQL, analytics per level, atribut cookie BFF, readiness DB, serta penghapusan sesi dan jawabannya. Jalankan `pytest -c pytest.ini` dari `backend/`, lalu `npm test`, `npm run lint`, dan `npm run build` dari `frontend-app/`; tes PostgreSQL tetap opt-in dengan database disposable bernama `*_test`.
3. **Migrasi skema terkontrol.** Alembic mengadopsi skema lama tanpa mengubah datanya; tes mencakup upgrade fresh/legacy dan downgrade/reapply revisi sambil memeriksa data tetap utuh. Backup/restore PostgreSQL 16 berhasil diuji pada database disposable. Sebelum rollout, tetap uji migrasi dan prosedur rollback aplikasi terhadap salinan backup pada staging dengan versi PostgreSQL production. Downgrade baseline memang no-op agar tidak menghapus data.
4. **Tinjau batas pemakaian dari data operasional.** Login, pembuatan sesi, dan evaluasi memakai kuota atomik PostgreSQL per akun dan global. Log provider sekarang mencatat token dan biaya yang dikembalikan OpenRouter tanpa menyimpan prompt/jawaban; jika provider tidak memberi nilai biaya, nilainya tetap unavailable. Sesuaikan kuota dari data biaya dan feedback setelah ada trafik production.
5. **Atasi evaluasi yang terlalu lama.** Klaim evaluasi memakai status dan lease 30 menit. Middleware dan log provider kini mencatat durasi per request/provider untuk agregasi p95; belum ada agregator metrik yang dikonfigurasi. Tambahkan worker/polling jika p95 terukur melewati batas UX.
6. **Privasi dan observability.** Briefing kini menjelaskan bahwa konteks dan jawaban dikirim ke OpenRouter, meminta persetujuan eksplisit, dan menyatakan sesi tersimpan sampai dihapus. Pengguna dapat menghapus satu sesi atau seluruh sesi termasuk yang belum selesai. Log menghubungkan request ID, model, versi rubric, latency, token, biaya, dan error tanpa mencatat isi jawaban. Kebijakan retensi backup dan penghapusan account-level masih perlu ditetapkan pemilik produk.
7. **Operasional.** `/health` memeriksa liveness, `/health/ready` memeriksa database, dan Compose menunggu readiness backend sebelum memulai frontend. Panduan secret manager, staging, backup/restore, dan rollback tersedia di `docs/production-operations.md`; restore drill lokal PostgreSQL 16 lulus. Staging, secret manager, retention backup, dan restore drill pada infrastruktur target masih harus disiapkan sebelum publikasi.

## Kriteria rilis

- Semua level telah dinilai pada kumpulan contoh yang ditinjau manusia.
- Tidak ada jawaban yang hilang saat retry, refresh, atau kegagalan provider.
- Evaluasi ulang tidak menimbulkan biaya baru setelah hasil tersimpan.
- Pengguna memahami skor sebagai feedback latihan dan mengetahui pemrosesan data AI.
- Backup dapat dipulihkan dan deploy skema dapat diulang dengan aman.
