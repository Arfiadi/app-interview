# Rencana Produksi AI Interview Coach

Dokumen ini menggantikan rekomendasi lama yang sudah tidak sesuai dengan implementasi repo. Semua level tetap tersedia: Internship, Junior, Mid-Level, Senior, dan Managerial. Perbedaan level dipakai saat membuat pertanyaan, memberi skor latihan, dan membaca progres.

## Yang sudah dikerjakan pada branch `codex/production-multilevel`

- Penilaian menggunakan rubrik 4 dimensi dengan ekspektasi berbeda per level. Respons AI harus lolos validasi sebelum disimpan; skor dihitung dari rubrik, bukan kemiripan terhadap jawaban ideal.
- Riwayat dan dashboard dapat menampilkan progres pada level yang sama. Hasil lama tetap dibaca menggunakan format sebelumnya.
- Jawaban disimpan sebagai sumber utama di PostgreSQL. Evaluasi menolak sesi dengan jawaban kosong, mengunci row sesi selama evaluasi agar retry bersamaan tidak menggandakan panggilan AI, mengembalikan hasil tersimpan setelah selesai, dan menjaga jawaban tetap tersedia bila evaluasi AI gagal.
- Redis dihapus dari stack aktif; antrean kerja baru ditambahkan bila pengukuran latensi menunjukkan kebutuhan.
- JWT dipindahkan dari `localStorage` ke cookie `HttpOnly` melalui Next.js BFF. Backend mewajibkan `SECRET_KEY` saat startup.
- Request sesi dan jawaban memiliki batas validasi. Kegagalan simpan/evaluasi ditampilkan ke pengguna dengan opsi mengirim ulang.
- Dokumen README diperbarui agar klaim fitur dan arsitektur mengikuti kode.

## Gerbang sebelum rilis publik

1. **Validasi mutu rubrik.** Kumpulkan contoh jawaban untuk semua level dan role; minta penilai manusia meninjau kesesuaian skor, bukti, dan feedback. Perbaiki rubric/prompt berdasarkan perbedaan sistematis.
2. **Lengkapi test suite yang ada.** Tambahkan kontrak untuk rubric JSON, validasi, sesi tidak lengkap, retry/idempotensi, level analytics, dan cookie BFF. Tes SQLite tidak membuktikan penguncian row PostgreSQL; verifikasi perilaku lock dengan tes integrasi PostgreSQL sebelum rilis.
3. **Migrasi skema terkontrol.** Gunakan Alembic untuk semua perubahan skema berikutnya. Baseline awal tidak mengubah tabel lama: migrasi memeriksa tabel dan indeks wajib, lalu hanya mencatat versi; jalankan dulu pada salinan backup database sebelum rollout.
4. **Lindungi endpoint dari abuse.** Terapkan rate limit pada login, pembuatan sesi, dan evaluasi; beri batas biaya/token per akun; batasi konkurensi provider dan jumlah retry.
5. **Atasi evaluasi yang terlalu lama.** Saat ini transaksi dan lock row sesi dipertahankan selama panggilan AI. Ukur p95 dan penggunaan koneksi; pindahkan evaluasi ke worker dengan status job dan pemulihan setelah restart sebelum menaikkan beban atau jumlah worker.
6. **Privasi dan observability.** Tampilkan disclosure pemrosesan jawaban oleh provider eksternal, retensi, dan penghapusan. Log latency, request ID, versi model/rubrik, error, dan biaya tanpa menyimpan isi jawaban.
7. **Operasional.** Siapkan staging, secret manager, backup PostgreSQL, uji pemulihan backup, health/readiness checks untuk dependency, serta prosedur rollback aplikasi dan skema.

## Kriteria rilis

- Semua level telah dinilai pada kumpulan contoh yang ditinjau manusia.
- Tidak ada jawaban yang hilang saat retry, refresh, atau kegagalan provider.
- Evaluasi ulang tidak menimbulkan biaya baru setelah hasil tersimpan.
- Pengguna memahami skor sebagai feedback latihan dan mengetahui pemrosesan data AI.
- Backup dapat dipulihkan dan deploy skema dapat diulang dengan aman.
