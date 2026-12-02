# Short-auto

Generator batch YouTube Shorts berbahasa Indonesia yang berjalan di GitHub Actions dan dapat menerbitkan hasilnya langsung ke YouTube sebagai **PUBLIK**.

## Cara kerja
1. Workflow berjalan otomatis setiap hari pukul **07.00 WIB** (00:00 UTC), atau bisa dijalankan manual dari **Actions → Shorts Auto → Run workflow**.
2. Jadwal otomatis membuat 1 video per hari. Run manual dapat membuat 1–5 video.
3. Generator membuat video vertikal 9:16, voice-over Indonesia, subtitle, thumbnail, dan metadata.
4. Setelah render berhasil, `upload_youtube.py` mengunggah MP4 ke channel YouTube yang terhubung dengan OAuth dan menerbitkannya sebagai **PUBLIC**.
5. Riwayat video yang sudah diunggah disimpan di `youtube_uploaded.json` untuk mencegah unggah ulang saat workflow dijalankan kembali.
6. ZIP batch tetap disimpan sebagai GitHub Actions Artifact selama 3 hari sebagai salinan cadangan.

## Wajib disiapkan satu kali

### 1. Login Google satu kali dari HP/komputer
Google mewajibkan OAuth Client ID untuk aplikasi yang meminta izin upload. Password Google tidak pernah dimasukkan ke repo.

1. Buka [Google Cloud Console](https://console.cloud.google.com/), buat/pilih project, lalu aktifkan **YouTube Data API v3**.
2. Saat konfigurasi audiens aplikasi, pilih **Personal** jika opsi itu tersedia dan project ini hanya untuk akun Google milikmu. Mode Personal tidak terkena masa kedaluwarsa token uji 7 hari. Jika harus memakai External + Testing, tambahkan akun channel sebagai test user; otorisasi test akan kedaluwarsa setelah 7 hari.
3. Buat OAuth Client ID bertipe **Desktop app**, lalu unduh file JSON.
4. Simpan file hasil unduhan dengan nama `client_secret.json` di folder repo Short-auto (jangan upload/commit file ini ke GitHub).
5. Di Termux, masuk ke folder repo, install dependensi dengan `pip install -r requirements.txt`, lalu jalankan `python auth_youtube.py`.
6. Browser akan membuka login Google. Pilih akun channel dan tekan **Izinkan** untuk akses upload YouTube.
7. Script menampilkan tiga nilai rahasia. Masukkan masing-masing ke **GitHub → Short-auto → Settings → Secrets and variables → Actions** dengan nama yang tercantum di bawah.

Script menyimpan token lokal di `youtube_token.json`. Jangan kirim file JSON, Client Secret, atau Refresh Token ke chat. Hapus file `client_secret.json` dan `youtube_token.json` dari folder bersama setelah Secrets tersimpan.

### 2. GitHub Actions Secrets
Buka **Settings → Secrets and variables → Actions → New repository secret**, lalu tambahkan:

| Secret | Isi |
|---|---|
| `YOUTUBE_CLIENT_ID` | OAuth Client ID dari Google Cloud |
| `YOUTUBE_CLIENT_SECRET` | OAuth Client Secret |
| `YOUTUBE_REFRESH_TOKEN` | Refresh token OAuth dengan scope upload YouTube |
| `AGNES_API_KEY` | API key generator Agnes (atau gunakan provider alternatif) |
| `REPLICATE_API_TOKEN` | Opsional, token Replicate |
| `BIGMODEL_API_KEY` | Opsional, provider berbayar; jangan aktifkan jika tidak ingin biaya |
| `BIGMODEL_MAX_COST_USD` | Batas biaya BigModel; harus > 0 agar provider ini aktif |

Kunci hanya disimpan di GitHub Secrets, jangan commit ke repo dan jangan kirim lewat chat.

## Generator video dan biaya
- Agnes AI dicoba jika `AGNES_API_KEY` tersedia.
- Replicate MiniMax Video-01 adalah fallback jika token tersedia; free trial terbatas dan dapat memerlukan billing.
- BigModel hanya dipakai jika API key tersedia dan `BIGMODEL_MAX_COST_USD` diatur di atas 0.
- Jika semua provider video gagal, generator motion-graphic lokal gratis menjadi fallback.
- Model, kuota gratis, antrean, dan harga provider dapat berubah. Workflow tidak menjamin video sinematik gratis tanpa batas.

## YouTube upload
- Upload diatur ke **PUBLIC** langsung setelah video selesai dirender.
- Setiap upload memakai YouTube Data API; kuota API harian Google berlaku. Upload video menggunakan kuota yang besar, sehingga jumlah upload per hari dibatasi kuota project.
- YouTube dapat memerlukan verifikasi/kelayakan channel untuk fitur tertentu.
- Pastikan hak cipta musik, visual, dan materi video aman sebelum mengaktifkan publikasi otomatis.
- Jangan set channel atau konten sebagai dibuat untuk anak-anak kecuali memang sesuai; uploader saat ini mengirim `selfDeclaredMadeForKids=false`.

## Catatan penting OAuth
Jika OAuth consent screen berada dalam mode **Testing** dengan akun eksternal, refresh token untuk scope YouTube dapat kedaluwarsa setelah 7 hari. Untuk otomasi jangka panjang, konfigurasi status consent screen dan kebijakan verifikasi Google dengan benar. Jangan anggap login OAuth sekali pasti berlaku selamanya.

## Troubleshooting
- Workflow berhenti sebelum render jika tiga secret YouTube belum lengkap, agar tidak menghabiskan kredit generator tanpa bisa upload.
- Jika muncul `invalid_grant`, refresh token kedaluwarsa/dicabut atau OAuth client tidak cocok; buat refresh token baru.
- Jika muncul `quotaExceeded`, tunggu kuota YouTube API direset atau ajukan kenaikan kuota.
- Video yang telah tercatat di `youtube_uploaded.json` tidak diunggah ulang.
