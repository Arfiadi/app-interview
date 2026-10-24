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
2. **Test suite kontrak.** Coverage kini mencakup parsing dan validasi rubric JSON, sesi tidak lengkap, retry/idempotensi dengan pencegahan panggilan provider ganda yang diverifikasi pada PostgreSQL, filter analytics per level, serta atribut cookie BFF. Jalankan `pytest -c pytest.ini` dari `backend/`, lalu `npm test`, `npm run lint`, dan `npm run build` dari `frontend-app/`; tes PostgreSQL tetap opt-in dan harus memakai database disposable bernama `*_test`.
3. **Migrasi skema terkontrol.** Alembic mengadopsi skema lama tanpa mengubah datanya; tes kini mencakup upgrade fresh/legacy dan downgrade/reapply revisi setelah baseline sambil memeriksa data tetap utuh. Sebelum rollout, pulihkan backup ke database staging/disposable lalu uji versi PostgreSQL, migrasi, dan prosedur rollback aplikasi yang sama dengan production. Downgrade baseline memang no-op agar tidak menghapus data.
4. **Tinjau batas pemakaian dari data operasional.** Login, pembuatan sesi, dan evaluasi kini memakai kuota atomik PostgreSQL per akun dan global yang berlaku lintas replica. Sesuaikan default kuota dari biaya provider, pola pemakaian, dan feedback pengguna; tambahkan pencatatan pemakaian token/biaya provider bila tersedia.
5. **Atasi evaluasi yang terlalu lama.** Klaim evaluasi kini memakai status dan lease 30 menit, jadi transaksi tidak menahan koneksi saat provider bekerja dan klaim yang tertinggal dapat diambil kembali. Ukur p95; pindahkan evaluasi ke worker dengan polling/status job jika durasinya melewati batas UX.
6. **Privasi dan observability.** Tampilkan disclosure pemrosesan jawaban oleh provider eksternal, retensi, dan penghapusan. Log latency, request ID, versi model/rubrik, error, dan biaya tanpa menyimpan isi jawaban.
7. **Operasional.** Siapkan staging, secret manager, backup PostgreSQL, uji pemulihan backup, health/readiness checks untuk dependency, serta prosedur rollback aplikasi dan skema.

## Kriteria rilis

- Semua level telah dinilai pada kumpulan contoh yang ditinjau manusia.
- Tidak ada jawaban yang hilang saat retry, refresh, atau kegagalan provider.
- Evaluasi ulang tidak menimbulkan biaya baru setelah hasil tersimpan.
- Pengguna memahami skor sebagai feedback latihan dan mengetahui pemrosesan data AI.
- Backup dapat dipulihkan dan deploy skema dapat diulang dengan aman.
