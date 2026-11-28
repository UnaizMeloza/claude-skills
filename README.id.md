# Claude Skills: Audio → Video & Gambar → Sprite Game

🇬🇧 [Read in English](README.md)

Dua [Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) siap pakai
untuk Claude. Cukup upload file di chat, Claude yang mengerjakan sisanya. Tidak perlu install apa pun
di komputer.

| Skill | Yang kamu upload | Yang kamu dapat |
|---|---|---|
| [`audio-to-video`](skills/audio-to-video) | mp3 / wav / m4a / ogg / flac | Video MP4 dengan visual audio bergerak, opsional gambar latar dan judul |
| [`image-to-sprite`](skills/image-to-sprite) | gambar karakter / item | Animasi 2.5D + sprite sheet, atlas JSON, strip, dan GIF preview untuk game engine |

---

## Cara pasang

### claude.ai (web / desktop / HP)
1. Download zip dari folder [`dist/`](dist): `audio-to-video.zip`, `image-to-sprite.zip`.
2. **Settings → Capabilities**: aktifkan **Code execution and file creation**.
3. Di bagian **Skills**, klik **Upload skill** lalu pilih zip-nya.
4. Buka chat baru, upload file, lalu minta (misalnya *"jadikan video TikTok"*, *"buatkan sprite sheet"*).

### Claude Code
Salin folder skill ke direktori skills:

```bash
# untuk semua project
cp -r skills/audio-to-video skills/image-to-sprite ~/.claude/skills/
# atau untuk satu project saja
cp -r skills/image-to-sprite .claude/skills/
```

Kebutuhan untuk pemakaian lokal: Python 3.9+, `pip install pillow numpy` (`scipy` opsional).
`audio-to-video` otomatis meng-install `imageio-ffmpeg` bila `ffmpeg` tidak ada.

---

## audio-to-video

Mengubah file audio apa pun menjadi MP4 dengan visual yang bergerak mengikuti suara.

| wave | circle | vertikal + gambar latar |
|---|---|---|
| ![wave](docs/images/audio-wave.png) | ![circle](docs/images/audio-circle.png) | ![vertikal](docs/images/audio-vertical-image.png) |

- **Gaya:** `wave`, `bars` (equalizer), `spectrum` (batang frekuensi berwarna), `circle` (pola osiloskop, jalan juga untuk audio mono)
- **Ukuran:** landscape 1280×720 (YouTube), vertikal 1080×1920 (TikTok/Reels/Shorts), kotak 1080×1080
- **Tambahan:** gambar latar, teks judul, warna bebas
- **Aman untuk audio panjang:** render berjalan di background dan Claude mengecek progres dengan perintah
  singkat, sehingga sesi chat tidak putus/"offline".

## image-to-sprite

Mengubah satu gambar menjadi kumpulan animasi siap game.

| spin (3D) | walk | attack | jump |
|---|---|---|---|
| ![spin](docs/images/sprite-spin.gif) | ![walk](docs/images/sprite-walk.gif) | ![attack](docs/images/sprite-attack.gif) | ![jump](docs/images/sprite-jump.gif) |

![sprite sheet](docs/images/sprite-sheet-preview.png)

- **Animasi:** `idle`, `walk`, `jump`, `attack`, `hit`, `spin` (putar 3D dengan ketebalan dan perspektif), `death`
- **Output:** sprite sheet PNG (1 baris = 1 animasi), atlas JSON format TexturePacker beserta daftar animasi + fps
  (Phaser, PixiJS, Cocos…), strip per animasi (Godot, Unity), frame terpisah, GIF preview, README cara import
- **Opsi:** ukuran frame (`--cell 32/64/128/256`), mode pixel art (`--pixel`), hadap kiri/kanan, bayangan,
  ketebalan, jumlah frame per animasi, hapus latar otomatis untuk latar polos

**Batasan:** hasilnya **2.5D**. Gambar datar diberi ketebalan lalu diputar dengan perspektif, ditambah gerak
squash/stretch/miring. Ini **bukan** model 3D (.glb/.fbx) dan tidak menggerakkan anggota tubuh satu per satu.
Input terbaik: PNG transparan atau latar polos satu warna, satu karakter per gambar.

---

## Kontribusi

Kontribusi sangat diterima: jenis animasi baru, gaya visual, format export engine, terjemahan, atau skill
baru. Lihat [CONTRIBUTING.md](CONTRIBUTING.md).

## Lisensi

[MIT](LICENSE)
