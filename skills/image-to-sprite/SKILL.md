---
name: image-to-sprite
description: Ubah gambar karakter, monster, item, atau objek yang diupload user menjadi animasi 3D/2.5D (putar 3D dengan ketebalan, idle, jalan, lompat, serang, kena hit, mati) lengkap dengan sprite sheet PNG, atlas JSON, strip per animasi, dan GIF preview siap dipakai di game (Godot, Unity, Phaser, PixiJS). Gunakan saat user mengupload gambar dan minta sprite, sprite sheet, animasi karakter, aset game, atau animasi 3D dari gambar.
---

# Gambar ke Animasi 3D + Sprite Sheet

## Penting untuk disampaikan ke user
Hasilnya animasi **2.5D**: gambar diberi ketebalan lalu diputar 3D dengan perspektif,
ditambah animasi gerak (squash & stretch, tilt, lompat). Ini BUKAN model 3D (.fbx/.glb)
dan tidak menggerakkan anggota tubuh satu per satu (kaki/tangan). Sampaikan ini singkat
di jawaban pertama.

## Langkah
1. Temukan gambar yang diupload (biasanya di `/mnt/user-data/uploads/`).
   Hasil terbaik: PNG latar transparan, atau latar polos satu warna. Satu karakter saja.
2. Lihat gambarnya lalu tentukan opsi (tanpa bertanya jika bisa ditebak):
   - Pixel art (piksel kotak-kotak terlihat) → `--pixel`, dan `--cell 64` jika gambar kecil.
   - Karakter menghadap kiri → `--facing left`.
   - Item/koin/objek (bukan makhluk) → `--anims idle,spin` saja.
   - User minta ukuran frame tertentu → `--cell N` (32, 64, 128, 256).
   - Mau bayangan di bawah → `--shadow`.
3. Jalankan (selesai dalam beberapa detik):

   ```bash
   python scripts/make_sprites.py INPUT_GAMBAR /mnt/user-data/outputs \
       [--name hero] [--cell 128] [--anims idle,walk,jump,attack,hit,spin,death] \
       [--facing right] [--pixel] [--shadow] [--depth 0.08] [--frames walk=12,spin=24]
   ```

4. Periksa `preview/sheet_preview.png` (lihat gambarnya). Jika latar tidak terhapus
   bersih, ulangi dengan `--tol 30`/`--tol 100`; jika gambar sudah bersih tapi rusak,
   pakai `--keep-bg`.
5. Berikan ke user:
   - link `NAMA_sprites.zip` (berisi semua file),
   - tampilkan `preview/spin.gif` dan `preview/walk.gif` (atau yang relevan),
   - ringkas isi README (ukuran frame, urutan baris animasi, cara import di engine mereka).

## Isi output (`/mnt/user-data/outputs/NAMA/`)
- `NAMA_sheet.png` – sprite sheet (1 baris = 1 animasi)
- `NAMA_sheet.json` – atlas TexturePacker JSON-Hash + daftar animasi + fps
- `strips/*.png` – strip horizontal per animasi
- `frames/*.png` – frame terpisah
- `preview/*.gif`, `preview/sheet_preview.png`
- `README.txt` – cara pakai di Godot, Unity, Phaser, PixiJS

## Animasi tersedia
`idle` 8f, `walk` 8f, `jump` 10f, `attack` 8f, `hit` 6f, `spin` 16f (putar 3D), `death` 8f.
