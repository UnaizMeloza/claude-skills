#!/usr/bin/env python3
"""Ubah satu gambar karakter/objek menjadi animasi 2.5D + sprite sheet siap game.

Butuh: Pillow, numpy (scipy opsional untuk hapus latar yang lebih rapi).
"""
import argparse
import json
import math
import os
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

PIXEL = False  # di-set oleh --pixel

FPS = {"idle": 8, "walk": 10, "jump": 12, "attack": 14, "hit": 12, "spin": 12, "death": 10}
FRAMES = {"idle": 8, "walk": 8, "jump": 10, "attack": 8, "hit": 6, "spin": 16, "death": 8}
ORDER = ["idle", "walk", "jump", "attack", "hit", "spin", "death"]


def rs():
    return Image.NEAREST if PIXEL else Image.BICUBIC


# ---------------------------------------------------------------- input
def remove_background(im, tol):
    a = np.array(im)
    rgb = a[..., :3].astype(np.int16)
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    if border.std(axis=0).mean() > 40:
        print("PERINGATAN: latar gambar tidak seragam, hasil hapus latar mungkin kurang rapi. "
              "Sarankan user memakai PNG transparan.")
    bg = np.median(border, axis=0)
    cand = np.abs(rgb - bg).sum(axis=2) <= tol
    try:
        from scipy import ndimage
        lab, _ = ndimage.label(cand)
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        bgmask = np.isin(lab, edge[edge != 0])
    except ImportError:
        bgmask = cand
    a[..., 3] = np.where(bgmask, 0, a[..., 3])
    out = Image.fromarray(a, "RGBA")
    if not PIXEL:
        al = out.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
        out.putalpha(al)
    return out


def load_sprite(path, tol, keep_bg):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    if max(im.size) > 1024:
        im.thumbnail((1024, 1024), Image.NEAREST if PIXEL else Image.LANCZOS)
    has_alpha = (np.array(im)[..., 3] < 250).mean() > 0.01
    if not has_alpha and not keep_bg:
        im = remove_background(im, tol)
    bbox = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    if not bbox:
        sys.exit("Gambar kosong setelah hapus latar. Coba --tol lebih kecil atau --keep-bg.")
    return im.crop(bbox)


def fit(spr, cell, fill):
    w, h = spr.size
    s = min(cell * fill / w, cell * fill / h)
    if PIXEL and s >= 1:
        s = math.floor(s)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    return spr.resize((nw, nh), Image.NEAREST if PIXEL else Image.LANCZOS)


# ---------------------------------------------------------------- helpers
def shade(s, f):
    a = s.getchannel("A")
    rgb = np.array(s.convert("RGB"), dtype=np.float32) * f
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(a)
    return out


def flash_white(s, k):
    a = s.getchannel("A")
    out = Image.blend(s, Image.new("RGBA", s.size, (255, 255, 255, 255)), k)
    out.putalpha(a)
    return out


def draw_shadow(canvas, cx, ground, width, strength=0.35):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    hh = max(2, width * 0.12)
    ImageDraw.Draw(layer).ellipse(
        [cx - width / 2, ground - hh, cx + width / 2, ground + hh],
        fill=(0, 0, 0, int(255 * strength)))
    canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2)))


def place(canvas, spr, cx, ground, sx=1.0, sy=1.0, angle=0.0, dx=0.0, dy=0.0,
          alpha=1.0, flash=0.0, pivot="bottom"):
    w, h = spr.size
    nw, nh = max(1, round(w * sx)), max(1, round(h * sy))
    s = spr.resize((nw, nh), rs())
    if flash > 0:
        s = flash_white(s, flash)
    if alpha < 1:
        s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    if pivot == "center":
        s = s.rotate(angle, resample=rs(), expand=True)
        x, y = cx + dx - s.width / 2, ground - dy - s.height
    elif angle:
        pad = Image.new("RGBA", (nw, nh * 2), (0, 0, 0, 0))
        pad.paste(s, (0, 0))  # titik pivot (bawah-tengah) = pusat pad
        s = pad.rotate(angle, resample=rs(), expand=True)
        x, y = cx + dx - s.width / 2, ground - dy - s.height / 2
    else:
        x, y = cx + dx - nw / 2, ground - dy - nh
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.paste(s, (round(x), round(y)))
    canvas.alpha_composite(layer)


def lerp_keys(keys, t):
    """keys: list (t, dict). Interpolasi smoothstep antar keyframe."""
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            out = {}
            for k in set(a) | set(b):
                base = 1.0 if k in ("sx", "sy", "alpha") else 0.0
                va, vb = a.get(k, base), b.get(k, base)
                out[k] = va + (vb - va) * u
            return out
    return dict(keys[-1][1])


# ---------------------------------------------------------------- 3D spin
def persp_coeffs(dst, src):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float))


def render_spin(spr, cell, ground, n, depth, dirn, shadow):
    w, h = spr.size
    cx, cy = cell / 2, ground - h / 2
    D = 3.0 * max(w, h)
    d = max(2.0, w * depth)
    edge = shade(spr, 0.5)
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    zs = np.linspace(-d / 2, d / 2, max(2, int(round(d)) + 1))
    frames = []
    for i in range(n):
        th = 2 * math.pi * i / n * dirn
        c, s = math.cos(th), math.sin(th)
        cc = c if abs(c) > 0.04 else math.copysign(0.04, c if c else 1)
        canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        if shadow:
            draw_shadow(canvas, cx, ground, w * (0.45 + 0.55 * abs(c)) + d * abs(s))
        layers = sorted(zs, key=lambda z: z * cc)  # jauh -> dekat
        for k, z in enumerate(layers):
            if k == len(layers) - 1:
                light = 0.65 + 0.35 * abs(c)
                tex = shade(spr, light if c >= 0 else light * 0.8)
            else:
                tex = edge
            dst = []
            for x, y in corners:
                X = x * cc + z * s
                Z = -x * s + z * cc
                f = D / (D - Z)
                dst.append((cx + X * f, cy + y * f))
            try:
                co = persp_coeffs(dst, src)
            except np.linalg.LinAlgError:
                continue
            canvas.alpha_composite(tex.transform((cell, cell), Image.PERSPECTIVE, tuple(co), rs()))
        frames.append(canvas)
    return frames


# ---------------------------------------------------------------- animasi
def params(anim, i, n, cell, dirn):
    t = i / n
    ph = 2 * math.pi * t
    if anim == "idle":
        return dict(sy=1 + 0.05 * math.sin(ph), sx=1 - 0.035 * math.sin(ph))
    if anim == "walk":
        return dict(dy=abs(math.sin(ph)) * cell * 0.05, angle=-dirn * 5 * math.sin(ph),
                    sx=1 + 0.03 * math.cos(2 * ph), sy=1 - 0.03 * math.cos(2 * ph))
    if anim == "jump":
        t = i / (n - 1)
        H = cell * 0.18
        if t < 0.15:
            k = math.sin(t / 0.15 * math.pi)
            return dict(sy=1 - 0.18 * k, sx=1 + 0.12 * k)
        if t <= 0.85:
            u = (t - 0.15) / 0.7
            sy = 1 + 0.1 * math.cos(math.pi * u)
            return dict(dy=4 * u * (1 - u) * H, sy=sy, sx=1 / sy)
        k = math.sin((t - 0.85) / 0.15 * math.pi)
        return dict(sy=1 - 0.15 * k, sx=1 + 0.1 * k)
    if anim == "attack":
        keys = [(0.0, {}),
                (0.35, dict(dx=-dirn * cell * 0.06, angle=dirn * 8, sx=0.95, sy=1.04)),
                (0.55, dict(dx=dirn * cell * 0.12, angle=-dirn * 12, sx=1.12, sy=0.93)),
                (1.0, {})]
        return lerp_keys(keys, t)
    if anim == "hit":
        k = 1 - t
        return dict(dx=-dirn * cell * 0.04 * k * (1 if i % 2 == 0 else 0.3),
                    angle=dirn * 10 * k, flash=0.85 if i in (0, 2) else 0.0)
    if anim == "death":
        t = i / (n - 1)
        p = lerp_keys([(0.0, {}), (0.25, dict(angle=dirn * 15, dy=cell * 0.05)),
                       (0.7, dict(angle=dirn * 90)), (1.0, dict(angle=dirn * 90))], t)
        p.update(pivot="center", flash=0.7 if i == 0 else 0.0)
        if t > 0.7:
            k = math.sin((t - 0.7) / 0.3 * math.pi)
            p.update(sy=1 - 0.08 * k, sx=1 + 0.05 * k)
        return p
    raise ValueError(anim)


def render_anim(anim, spr, cell, ground, n, dirn, shadow, depth):
    if anim == "spin":
        return render_spin(spr, cell, ground, n, depth, dirn, shadow)
    frames = []
    for i in range(n):
        canvas = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
        p = params(anim, i, n, cell, dirn)
        if shadow:
            draw_shadow(canvas, cell / 2 + p.get("dx", 0), ground,
                        spr.width * max(0.4, 1 - p.get("dy", 0) / cell * 2))
        place(canvas, spr, cell / 2, ground, **p)
        frames.append(canvas)
    return frames


# ---------------------------------------------------------------- output
def checker(size, sq=8):
    im = Image.new("RGBA", size, (205, 205, 212, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, size[1], sq):
        for x in range(0, size[0], sq):
            if (x // sq + y // sq) % 2:
                d.rectangle([x, y, x + sq - 1, y + sq - 1], fill=(228, 228, 234, 255))
    return im


def save_gif(frames, path, fps, scale):
    out = []
    for f in frames:
        bg = Image.new("RGBA", f.size, (215, 215, 222, 255))
        bg.alpha_composite(f)
        if scale > 1:
            bg = bg.resize((f.width * scale, f.height * scale), Image.NEAREST)
        out.append(bg.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=255))
    out[0].save(path, save_all=True, append_images=out[1:], duration=int(1000 / fps), loop=0)


README = """SPRITE SHEET: {name}
========================================
File utama   : {name}_sheet.png  ({sw}x{sh} px)
Ukuran frame : {cell} x {cell} px
Grid         : {cols} kolom x {rows} baris (1 baris = 1 animasi, sel kosong = transparan)
Arah hadap   : {facing}

Baris animasi:
{table}

Folder:
  strips/   1 PNG per animasi (strip horizontal)  -> paling mudah untuk Godot/Unity
  frames/   setiap frame terpisah
  preview/  GIF pratinjau
  {name}_sheet.json  atlas format TexturePacker JSON-Hash (Phaser, PixiJS, Cocos, dll)

--- GODOT 4 ---
AnimatedSprite2D -> SpriteFrames -> "Add frames from sprite sheet" -> pilih strips/<anim>.png,
Horizontal = jumlah frame, Vertical = 1. Atur FPS sesuai tabel. Untuk pixel art:
Project Settings > Rendering > Textures > Default Texture Filter = Nearest.

--- UNITY ---
Import {name}_sheet.png -> Texture Type: Sprite (2D and UI), Sprite Mode: Multiple,
(pixel art: Filter Mode Point, Compression None) -> Sprite Editor -> Slice ->
Grid By Cell Size {cell}x{cell}. Pilih frame satu baris lalu drag ke Scene untuk membuat animasi.

--- PHASER 3 ---
this.load.atlas('{name}', '{name}_sheet.png', '{name}_sheet.json');
this.anims.create({{ key: 'walk', frameRate: {walk_fps},
  frames: this.anims.generateFrameNames('{name}', {{ prefix: 'walk_', start: 0, end: {walk_end} }}), repeat: -1 }});

--- PIXIJS ---
Assets.load('{name}_sheet.json') -> sheet.animations['walk'] dipakai di new AnimatedSprite(...)
"""


def main():
    global PIXEL
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image")
    p.add_argument("out_dir")
    p.add_argument("--name", help="nama aset (default: nama file)")
    p.add_argument("--cell", type=int, default=128, help="ukuran 1 frame (px)")
    p.add_argument("--anims", default=",".join(ORDER), help="daftar animasi dipisah koma")
    p.add_argument("--facing", choices=["right", "left"], default="right")
    p.add_argument("--pixel", action="store_true", help="mode pixel art (tanpa smoothing)")
    p.add_argument("--keep-bg", action="store_true", help="jangan hapus latar")
    p.add_argument("--tol", type=int, default=60, help="toleransi hapus latar (0-765)")
    p.add_argument("--depth", type=float, default=0.08, help="ketebalan 3D relatif lebar")
    p.add_argument("--shadow", action="store_true", help="tambah bayangan di bawah")
    p.add_argument("--frames", help="override jumlah frame, contoh: walk=12,spin=24")
    a = p.parse_args()
    PIXEL = a.pixel

    anims = [x.strip() for x in a.anims.split(",") if x.strip()]
    bad = [x for x in anims if x not in ORDER]
    if bad:
        sys.exit(f"Animasi tidak dikenal: {bad}. Pilihan: {ORDER}")
    nframes = dict(FRAMES)
    if a.frames:
        for kv in a.frames.split(","):
            k, v = kv.split("=")
            nframes[k.strip()] = max(2, int(v))

    name = a.name or os.path.splitext(os.path.basename(a.image))[0]
    name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in name) or "sprite"
    cell = a.cell
    dirn = 1 if a.facing == "right" else -1
    ground = round(cell * 0.92)

    out = os.path.join(a.out_dir, name)
    if os.path.exists(out):
        shutil.rmtree(out)
    for sub in ("strips", "frames", "preview"):
        os.makedirs(os.path.join(out, sub))

    spr = fit(load_sprite(a.image, a.tol, a.keep_bg), cell, 0.62)
    print(f"Sprite {spr.width}x{spr.height} dalam frame {cell}x{cell}")

    results = {}
    for anim in anims:
        results[anim] = render_anim(anim, spr, cell, ground, nframes[anim], dirn, a.shadow, a.depth)
        print(f"  {anim}: {len(results[anim])} frame")

    cols = max(len(f) for f in results.values())
    rows = len(anims)
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (0, 0, 0, 0))
    atlas = {"frames": {}, "animations": {},
             "meta": {"app": "image-to-sprite skill", "version": "1.0",
                      "image": f"{name}_sheet.png", "format": "RGBA8888",
                      "size": {"w": sheet.width, "h": sheet.height}, "scale": "1",
                      "frameSize": cell, "fps": {}}}
    gif_scale = 2 if cell <= 128 else 1
    table = []
    for r, anim in enumerate(anims):
        frames = results[anim]
        strip = Image.new("RGBA", (len(frames) * cell, cell), (0, 0, 0, 0))
        keys = []
        for c, f in enumerate(frames):
            sheet.paste(f, (c * cell, r * cell))
            strip.paste(f, (c * cell, 0))
            f.save(os.path.join(out, "frames", f"{anim}_{c:02d}.png"))
            key = f"{anim}_{c}"
            keys.append(key)
            atlas["frames"][key] = {
                "frame": {"x": c * cell, "y": r * cell, "w": cell, "h": cell},
                "rotated": False, "trimmed": False,
                "spriteSourceSize": {"x": 0, "y": 0, "w": cell, "h": cell},
                "sourceSize": {"w": cell, "h": cell}, "pivot": {"x": 0.5, "y": ground / cell}}
        atlas["animations"][anim] = keys
        atlas["meta"]["fps"][anim] = FPS[anim]
        strip.save(os.path.join(out, "strips", f"{anim}.png"))
        save_gif(frames, os.path.join(out, "preview", f"{anim}.gif"), FPS[anim], gif_scale)
        loop = "tidak" if anim in ("death", "hit", "attack", "jump") else "ya"
        table.append(f"  baris {r}: {anim:<7} {len(frames):>2} frame  {FPS[anim]:>2} fps  loop={loop}")

    sheet.save(os.path.join(out, f"{name}_sheet.png"))
    with open(os.path.join(out, f"{name}_sheet.json"), "w") as fh:
        json.dump(atlas, fh, indent=1)
    prev = checker(sheet.size)
    prev.alpha_composite(sheet)
    prev.convert("RGB").save(os.path.join(out, "preview", "sheet_preview.png"))

    walk_end = len(results.get("walk", results[anims[0]])) - 1
    with open(os.path.join(out, "README.txt"), "w", encoding="utf-8") as fh:
        fh.write(README.format(name=name, sw=sheet.width, sh=sheet.height, cell=cell, cols=cols,
                               rows=rows, facing=a.facing, table="\n".join(table),
                               walk_fps=FPS["walk"], walk_end=walk_end))

    zpath = out + "_sprites.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(out):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.join(name, os.path.relpath(full, out)).replace("\\", "/"))
    print(f"SELESAI\n  folder : {out}\n  zip    : {zpath}")


if __name__ == "__main__":
    main()
