#!/usr/bin/env python3
"""Build one uploadable .zip per skill into dist/.

Usage:  python tools/build_zips.py

Each zip contains a single top-level folder named after the skill
(e.g. audio-to-video/SKILL.md), which is the layout claude.ai expects.
"""
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
DIST = ROOT / "dist"
SKIP_DIRS = {"__pycache__", ".pytest_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo"}


def main():
    DIST.mkdir(exist_ok=True)
    for skill in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        if not (skill / "SKILL.md").is_file():
            print(f"skip {skill.name}: no SKILL.md")
            continue
        out = DIST / f"{skill.name}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(skill.rglob("*")):
                if f.is_dir() or f.suffix in SKIP_SUFFIXES or SKIP_DIRS & set(f.parts):
                    continue
                z.write(f, f.relative_to(SKILLS).as_posix())
        print(f"built {out.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
