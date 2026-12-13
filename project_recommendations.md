# Rencana Produk dan Kesiapan Rilis AI Interview Coach

## Objektif utama

Menyiapkan AI Interview Coach sebagai produk latihan wawancara multi-level yang aman dan dapat dioperasikan: pengguna bebas memilih Internship, Junior, Mid-Level, Senior, atau Managerial; feedback memakai rubrik yang tervalidasi; jawaban tidak hilang atau diproses berulang tanpa perlu; dan privasi, biaya, serta pemulihan layanan dapat dikelola sebelum rilis publik.

Skor adalah feedback latihan, bukan prediksi atau keputusan perekrutan.

## Status saat ini

`[x]` selesai di repo atau sudah diverifikasi lokal · `[ ]` belum selesai · `[!]` menunggu data, keputusan, atau akses di luar repo.

### Sudah dikerjakan

- [x] Semua level pengalaman tersedia di alur pembuatan pertanyaan, penilaian, riwayat, dan analytics.
- [x] Rubrik empat dimensi menerapkan ekspektasi sesuai level, memvalidasi respons AI, dan menghitung skor secara konsisten.
- [x] Jawaban tersimpan di PostgreSQL; sesi tidak lengkap ditolak; hasil evaluasi yang sudah selesai dikembalikan saat retry.
- [x] Klaim evaluasi memakai lease agar retry bersamaan tidak menggandakan panggilan provider; kegagalan provider tidak menghapus jawaban.
- [x] Alembic menjadi jalur migrasi. Tes mencakup skema baru/legacy dan downgrade/reapply tanpa kehilangan data baseline.
- [x] Timestamp disimpan sebagai UTC timezone-aware; migrasi 0004 mengonversi kolom lama dengan asumsi nilainya UTC.
- [x] Kuota login, pembuatan sesi, dan evaluasi atomik per akun/global; OpenRouter mencatat token dan biaya bila provider mengirim nilainya.
- [x] Tes kontrak mencakup rubrik JSON, sesi tidak lengkap, retry, analytics per level, cookie BFF, readiness, serta penghapusan sesi dan jawabannya.
- [x] Harness kalibrasi menolak field di luar skema (termasuk raw answer), memvalidasi pasangan reviewer anonim yang konsisten per level dan skor adjudikasi, lalu melaporkan kesepakatan antar-reviewer serta model-versus-adjudikasi.
- [x] Logging mencakup request ID, durasi request/provider, model, versi rubrik, status/error, dan penggunaan provider tanpa mencatat prompt atau jawaban.
- [x] Briefing menyebut OpenRouter sebagai provider eksternal dan meminta persetujuan sebelum sesi. Pengguna dapat menghapus satu sesi atau seluruh sesi, termasuk yang belum selesai.
- [x] `/health` memeriksa liveness; `/health/ready` memeriksa koneksi database; Compose menunggu backend siap sebelum frontend.
- [x] Runbook operasi tersedia di `docs/production-operations.md`. Backup/restore PostgreSQL 16 berhasil diuji pada database disposable.
- [x] Arsitektur sistem terdokumentasi di `docs/architecture.md`, mencakup batas komponen, alur request, status sesi, penyimpanan, kegagalan, observability, dan batasan operasional saat ini.
- [x] Verifikasi lokal terakhir: backend 35 lulus/1 dilewati, tes PostgreSQL terpisah lulus, frontend 4 lulus, lint/build dan konfigurasi Compose lulus.

### Rencana pengerjaan berikutnya

Kerjakan berurutan. Item bertanda `[!]` memerlukan keputusan atau sumber daya dari pemilik produk/operasi.

1. **[!] Tetapkan kebijakan privasi dan retensi.** Putuskan masa simpan data sesi dan backup, cakupan penghapusan akun, serta apakah bukti persetujuan perlu disimpan. Setelah keputusan ada, samakan disclosure UI, perilaku penghapusan, dan runbook dengan kebijakan tersebut.
   - **Selesai jika:** kebijakan retensi/penghapusan disetujui dan perilaku aplikasi serta backup sesuai kebijakan.
   - **Ketergantungan:** keputusan pemilik produk/privasi; repo belum menetapkan durasi retensi atau penghapusan akun.
2. **[!] Kalibrasikan rubrik dengan penilai manusia.** Kumpulkan jawaban berizin dan dianonimkan dari semua lima level dan beberapa keluarga role. Minta dua reviewer memberi skor independen, adjudikasi perbedaan, lalu jalankan `backend/scripts/evaluate_rubric_calibration.py` untuk meninjau inter-rater dan model-versus-adjudicated agreement.
   - **Selesai jika:** minimal 20 contoh per level memiliki label hasil adjudikasi, laporan agreement ditinjau, dan perubahan rubric/prompt didukung bukti serta menaikkan `RUBRIC_VERSION`.
   - **Ketergantungan:** dataset berizin dan reviewer; belum ada label manusia sehingga rubrik belum terkalibrasi.
3. **Siapkan staging dan rehearsal rilis.** Buat environment/database terisolasi, inject secret melalui secret manager, gunakan kredensial non-development, lalu uji migrasi, smoke test seluruh alur, backup/restore, dan rollback aplikasi.
   - **[x] Rehearsal lokal disposable:** image backend/frontend berhasil dibangun; migrasi PostgreSQL berjalan; health/readiness, halaman frontend, register/login/me lulus; backup dapat di-restore ke database lain; downgrade/reapply migrasi mempertahankan data.
   - **[ ] Belum setara staging rilis:** belum ada environment deployment/secret manager, kredensial staging, atau uji alur AI dengan provider sandbox. Uji lokal tidak memanggil provider berbayar.
   - **Selesai jika:** staging menjalankan versi kandidat dengan secret manager, alur ujung ke ujung lulus, backup dapat dipulihkan, dan rollback aplikasi terdokumentasi.
   - **Ketergantungan:** akses dan pemilik environment deployment serta kredensial provider sandbox.
4. **Tuning biaya dan kuota.** Kumpulkan token/biaya provider dan pola penggunaan dari staging/production; sesuaikan batas akun/global berdasarkan budget dan feedback. Jangan menganggap biaya tersedia bila provider tidak mengembalikannya.
   - **Selesai jika:** budget, kuota, dan alert disetujui pemilik operasi serta diuji pada trafik yang representatif.
   - **Ketergantungan:** data trafik dan biaya nyata; nilai default sekarang adalah guardrail awal.
5. **Ukur p95 dan putuskan kebutuhan worker.** Agregasikan log durasi request/provider di platform observability. Bandingkan p95 evaluasi dengan target UX dan pantau error/biaya.
   - **Selesai jika:** target p95 ditetapkan dan terukur; worker/polling hanya dibuat jika hasil pengukuran menunjukkan kebutuhan.
   - **Ketergantungan:** platform agregasi metrik dan trafik yang cukup; saat ini aplikasi mencatat durasi tetapi belum mengagregasikan p95.
6. **Triage advisori dependency frontend sebelum rilis publik.** Build image pada rehearsal melaporkan 18 advisori keseluruhan; audit dependency production melaporkan 6 (1 critical, 4 high, 1 moderate). Tinjau jalur dependency dan versi perbaikan, lalu update lockfile secara terarah.
   - **Selesai jika:** advisori kritis/tinggi telah diperbaiki atau memiliki mitigasi yang disetujui, lalu lint, test, dan build kembali lulus.

## Checklist penerimaan rilis publik

- [ ] Rubrik sudah ditinjau manusia untuk seluruh level dan memenuhi minimum sampel yang ditetapkan.
- [ ] Backend, frontend, tes integrasi PostgreSQL, lint, dan build lulus pada commit kandidat.
- [ ] Tidak ada jawaban hilang saat retry, refresh, kegagalan provider, atau penghapusan yang diminta pengguna.
- [ ] Disclosure, bukti persetujuan (jika diwajibkan), retensi, dan penghapusan mengikuti kebijakan yang disetujui.
- [ ] Secret manager, kuota, alert biaya, dan observability sudah dikonfigurasi di staging/production.
- [ ] Migrasi, backup/restore, health/readiness, dan rollback sudah direhearsal pada staging.
- [ ] Target p95 ditetapkan; keputusan memakai worker didasarkan pada pengukuran.
