---
name: audio-to-video
description: Ubah file audio (mp3, wav, m4a, ogg, flac, aac) menjadi video MP4 dengan visual gelombang suara, opsional dengan gambar latar dan judul. Gunakan setiap kali user mengupload file audio/sound/lagu/rekaman dan minta dijadikan video, visualizer, waveform video, atau konten untuk YouTube, TikTok, Reels, Shorts. Juga gunakan bila user hanya mengupload audio tanpa instruksi lain.
---

# Audio ke Video

Mengubah audio yang diupload user menjadi video MP4 berisi visual gelombang suara.

## Langkah

1. Temukan file audio yang diupload (biasanya di `/mnt/user-data/uploads/`).
   Jika ada file gambar (jpg/png/webp) juga, gunakan sebagai latar (`--image`).
2. Tentukan ukuran dari permintaan user. Jangan bertanya jika bisa ditebak:
   - default / "youtube" / landscape → `1280x720`
   - "tiktok", "reels", "shorts", "story", "vertikal" → `1080x1920`
   - "square", "kotak", "feed instagram" → `1080x1080`
3. Pilih gaya (`--style`), default `wave`:
   - `wave` – garis gelombang klasik
   - `bars` – batang frekuensi (equalizer)
   - `spectrum` – spektrum frekuensi berwarna (bagus untuk musik)
   - `circle` – pola lingkaran ala osiloskop (warna ikut `--color`)
4. Mulai render (path relatif terhadap folder skill ini). Perintah ini menjalankan
   ffmpeg di BACKGROUND dan langsung selesai dalam beberapa detik:

   ```bash
   python scripts/audio_to_video.py INPUT_AUDIO /mnt/user-data/outputs/NAMA.mp4 \
       [--image GAMBAR] [--size 1280x720] [--style wave] [--color "#00E5FF"] \
       [--bg "#0d0d0d"] [--title "Judul"]
   ```

5. Cek progres dengan perintah singkat, ulangi sampai keluar `SELESAI` atau `GAGAL`:

   ```bash
   sleep 20; python scripts/audio_to_video.py --status /mnt/user-data/outputs/NAMA.mp4
   ```

   PENTING: jangan pernah `sleep` lebih dari 30 detik dalam satu perintah dan jangan
   menjalankan render dengan `--wait` untuk audio > 1 menit. Perintah yang berjalan lama
   tanpa output membuat koneksi sesi terputus ("offline").

6. Berikan link file hasil di `/mnt/user-data/outputs/` ke user, sebutkan durasi & ukuran.
   Hapus file bantu `NAMA.mp4.progress`, `NAMA.mp4.log`, `NAMA.mp4.job.json`.

## Catatan

- Script otomatis meng-install `imageio-ffmpeg` bila `ffmpeg` tidak tersedia.
- Render memakai x264 preset `veryfast` 25 fps (±4 detik per 20 detik audio di 720p).
  Ukuran 1080x1920 dengan gambar latar paling berat; untuk audio > 5 menit sarankan 1280x720.
- Audio > 10 menit butuh waktu render lebih lama; informasikan ke user.
- Jika render gagal, baca pesan error ffmpeg, perbaiki argumen, lalu coba lagi
  (misalnya tanpa `--title` jika font tidak ditemukan).
