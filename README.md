# Short-auto

Generator batch YouTube Shorts berbahasa Indonesia yang berjalan di GitHub Actions. **Tidak mengunggah ke YouTube**: hasilnya disediakan sebagai ZIP untuk diunduh dan diunggah sendiri.

## Cara kerja
1. Jalankan workflow **Actions → Shorts Auto → Run workflow**.
2. Pilih jumlah video dalam satu batch (1–5; default 5).
3. Generator membuat video MP4 vertikal 9:16, voice-over Indonesia, subtitle, thumbnail, dan metadata untuk setiap video.
4. Unduh ZIP dari bagian **Artifacts** pada halaman hasil workflow, ekstrak di HP, lalu unggah video satu per satu ke YouTube.
5. Artifact disimpan GitHub selama 3 hari; unduh sebelum kedaluwarsa dan pindahkan MP4 ke kartu memori jika ingin menyimpannya.

## API / Secrets
Simpan kunci hanya di **Settings → Secrets and variables → Actions**.
- `AGNES_API_KEY` — kunci Agnes AI (free model availability/rate limits can change).
- `REPLICATE_API_TOKEN` — token Replicate; `minimax/video-01` is listed in Replicate's Try for Free collection, but free runs are limited and eventually require billing. This is an optional fallback.
- Opsional berbayar: `BIGMODEL_API_KEY` dan `BIGMODEL_MAX_COST_USD` untuk fallback BigModel.io dengan batas estimasi biaya. Ini bukan generator gratis; biarkan batas 0/kosong untuk menonaktifkan.
- Variabel opsional: `AGNES_VIDEO_MODEL`, `BIGMODEL_VIDEO_MODELS`, `BIGMODEL_VIDEO_MODEL`.
- Tidak diperlukan lagi `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, atau `YT_REFRESH_TOKEN`.

## Durasi dan batas
Agnes meminta klip 12 detik; Replicate MiniMax Video-01 menghasilkan klip sekitar 6 detik. Batch berarti beberapa file video terpisah, **bukan satu video panjang**. Durasi dan jumlah yang benar-benar selesai bergantung pada kuota, waktu antrean, dan keberhasilan API. Replicate hanya memberi sejumlah kecil free trial runs; bukan kuota gratis harian permanen. Fallback motion-graphic gratis dapat dipakai bila generator video gagal, tetapi tampilannya lebih sederhana daripada video AI sinematik.

## Jadwal
Workflow tetap dijadwalkan sekali sehari pukul 07.00 WIB dan juga bisa dijalankan manual. Setiap run menyimpan ZIP sebagai artifact selama 3 hari. Workflow tidak berjalan hanya karena file repo diubah.
