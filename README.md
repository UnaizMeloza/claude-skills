# Claude Skills: Audio → Video & Image → Game Sprites

🇮🇩 [Baca dalam Bahasa Indonesia](README.id.md)

Two ready-to-use [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
for Claude. Upload a file in the chat and Claude does the rest. Nothing to install on your computer.

| Skill | You upload | You get |
|---|---|---|
| [`audio-to-video`](skills/audio-to-video) | mp3 / wav / m4a / ogg / flac | MP4 video with an animated audio visualizer, optional background image and title |
| [`image-to-sprite`](skills/image-to-sprite) | a character / item image | 2.5D animations + sprite sheet, JSON atlas, strips and GIF previews for game engines |

> The skill instructions are written in Indonesian, but Claude understands and answers in any language.

---

## Install

### claude.ai (web / desktop / mobile)
1. Download the zip(s) from [`dist/`](dist): `audio-to-video.zip`, `image-to-sprite.zip`.
2. **Settings → Capabilities**: turn on **Code execution and file creation**.
3. In **Skills**, click **Upload skill** and choose the zip.
4. Start a new chat, upload your file, and ask (e.g. *"turn this into a TikTok video"*, *"make a sprite sheet"*).

### Claude Code
Copy the skill folder into your skills directory:

```bash
# all projects
cp -r skills/audio-to-video skills/image-to-sprite ~/.claude/skills/
# or just one project
cp -r skills/image-to-sprite .claude/skills/
```

Requirements for local use: Python 3.9+, `pip install pillow numpy` (and optionally `scipy`).
`audio-to-video` installs `imageio-ffmpeg` automatically if `ffmpeg` is not on your PATH.

---

## audio-to-video

Turns any audio file into an MP4 with an audio-reactive visual.

| wave | circle | vertical + background image |
|---|---|---|
| ![wave](docs/images/audio-wave.png) | ![circle](docs/images/audio-circle.png) | ![vertical](docs/images/audio-vertical-image.png) |

- **Styles:** `wave`, `bars` (equalizer), `spectrum` (colored frequency bars), `circle` (oscilloscope pattern; works with mono audio too)
- **Sizes:** landscape 1280×720 (YouTube), vertical 1080×1920 (TikTok/Reels/Shorts), square 1080×1080
- **Extras:** background image, title text, custom colors
- **Long audio friendly:** rendering runs in the background and Claude polls progress with short commands,
  so the chat session never times out (a single long blocking command made sessions go "offline").

```bash
python scripts/audio_to_video.py song.mp3 out.mp4 --style circle --size 1080x1920 --title "My Song"
python scripts/audio_to_video.py --status out.mp4   # BERJALAN 45% … / SELESAI / GAGAL
```

## image-to-sprite

Turns one image into a set of game-ready animations.

| spin (3D) | walk | attack | jump |
|---|---|---|---|
| ![spin](docs/images/sprite-spin.gif) | ![walk](docs/images/sprite-walk.gif) | ![attack](docs/images/sprite-attack.gif) | ![jump](docs/images/sprite-jump.gif) |

![sprite sheet](docs/images/sprite-sheet-preview.png)

- **Animations:** `idle`, `walk`, `jump`, `attack`, `hit`, `spin` (3D turn with thickness and perspective), `death`
- **Output:** sprite sheet PNG (1 row per animation), TexturePacker JSON-Hash atlas with `animations` + fps
  (Phaser, PixiJS, Cocos…), one strip per animation (Godot, Unity), single frames, GIF previews, README with import steps
- **Options:** frame size (`--cell 32/64/128/256`), pixel-art mode (`--pixel`), facing left/right, drop shadow,
  thickness, per-animation frame counts, automatic background removal for plain-color backgrounds

```bash
python scripts/make_sprites.py hero.png out/ --cell 64 --pixel --anims idle,walk,jump,spin
```

**Honest limitation:** this is **2.5D**. The flat image gets thickness and is rotated in perspective,
plus squash/stretch/tilt motion. It does **not** produce a real 3D model (.glb/.fbx) and does not animate
individual limbs. Best input: a transparent PNG or a plain single-color background, one character per image.

---

## Repository layout

```
skills/<skill-name>/SKILL.md        instructions Claude reads
skills/<skill-name>/scripts/        the code Claude runs
dist/<skill-name>.zip               upload-ready zips (built by tools/build_zips.py)
docs/images/                        screenshots used in this README
```

## Contributing

Contributions are welcome: new animation types, visual styles, engine export formats, translations,
or entirely new skills. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
