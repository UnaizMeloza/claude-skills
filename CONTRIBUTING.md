# Contributing / Kontribusi

Thanks for helping! / Terima kasih sudah membantu!

## Ideas welcome / Ide yang diterima
- New animations for `image-to-sprite` (e.g. `run`, `crouch`, `fly`, `cast`)
- New visual styles for `audio-to-video` (e.g. lyrics/subtitles, progress bar, cover-art pulse)
- Export presets for more engines (Defold, GameMaker, Construct, RPG Maker)
- Translations of `SKILL.md` and READMEs
- Entirely new skills under `skills/<new-skill>/`

## Workflow
1. Fork the repo and create a branch: `git checkout -b feat/run-animation`.
2. Make your change inside `skills/<skill-name>/`.
3. Test locally:
   ```bash
   pip install pillow numpy scipy imageio-ffmpeg
   python skills/image-to-sprite/scripts/make_sprites.py some.png out/
   python skills/audio-to-video/scripts/audio_to_video.py some.mp3 out/test.mp4 --wait
   ```
   Look at the generated previews and video before opening a PR.
4. Rebuild the upload zips: `python tools/build_zips.py`.
5. If the output looks different, update the screenshots in `docs/images/`.
6. Open a pull request describing what changed and how you tested it.

## Rules for skills
- Every skill has a `SKILL.md` with `name` and `description` frontmatter. The description decides
  when Claude uses the skill, so include the words people actually type.
- Scripts must run in Claude's sandbox: Python 3 + Pillow/numpy, no GPU, no API keys, no network
  calls except optional `pip install`.
- **Never run one long blocking command.** Anything that may take more than ~30 seconds must run in the
  background with a short `--status` check (see `audio-to-video`), otherwise the chat session times out.
- Keep outputs honest: describe limitations clearly in `SKILL.md` and the README.
- Code must work on Linux (claude.ai) and Windows/macOS (Claude Code).
