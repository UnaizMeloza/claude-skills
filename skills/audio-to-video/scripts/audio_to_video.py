#!/usr/bin/env python3
"""Ubah file audio menjadi video MP4 dengan visual gelombang suara."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def get_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # noqa: F401
    except ImportError:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "imageio-ffmpeg"],
            check=True,
        )
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def find_font():
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for f in candidates:
        if os.path.exists(f):
            return f
    return None


def esc_text(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def esc_path(p):
    return p.replace("\\", "/").replace(":", "\\:")


def color(c):
    return "0x" + c[1:] if c.startswith("#") else c


def hex_rgb(c):
    c = c.lstrip("#")
    if len(c) == 6:
        try:
            return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            pass
    return (0, 229, 255)


def visual_chain(style, w, h, col, raw_color):
    """Filter dari [1:a] sampai label [vis]."""
    size = f"{w}x{h}"
    if style == "bars":
        f = f"[1:a]showfreqs=s={size}:mode=bar:ascale=sqrt:fscale=log:colors={col}"
    elif style == "spectrum":
        f = f"[1:a]showcqt=s={size}:axis=0:text=0:sono_h=0:bar_g=2:r=25"
    elif style == "circle":
        r, g, b = hex_rgb(raw_color)
        # mono -> pseudo-stereo (sinyal vs sinyal tertunda) supaya membentuk lingkaran
        f = ("[1:a]aformat=channel_layouts=mono,asplit[m1][m2];[m2]adelay=delays=50S[m3];"
             f"[m1][m3]join=inputs=2:channel_layout=stereo,avectorscope=s={size}:mode=lissajous_xy:"
             f"zoom=2:draw=line:rate=25:rc={r}:gc={g}:bc={b}:rf=40:gf=40:bf=40")
    else:
        f = f"[1:a]showwaves=s={size}:mode=cline:rate=25:draw=full:colors={col}"
    return f + ",format=rgba,colorkey=black:0.1:0.1[vis]"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("audio")
    p.add_argument("output")
    p.add_argument("--image", help="gambar latar (opsional)")
    p.add_argument("--size", default="1280x720")
    p.add_argument("--style", default="wave", choices=["wave", "bars", "spectrum", "circle"])
    p.add_argument("--color", default="#00E5FF", help="warna gelombang")
    p.add_argument("--bg", default="#0d0d0d", help="warna latar jika tanpa gambar")
    p.add_argument("--title", help="teks judul di atas video")
    p.add_argument("--wait", action="store_true",
                   help="tunggu sampai selesai (hanya untuk audio pendek < 1 menit)")
    a = p.parse_args()

    if not os.path.isfile(a.audio):
        sys.exit(f"File audio tidak ditemukan: {a.audio}")
    w, h = (int(x) for x in a.size.lower().split("x"))
    out_dir = os.path.dirname(os.path.abspath(a.output))
    os.makedirs(out_dir, exist_ok=True)

    ff = get_ffmpeg()
    col = color(a.color)
    vis_h = h // 3 if a.image else h // 2
    if a.style == "circle":
        vis_h = min(w, h) // 2
    vis_w = vis_h if a.style == "circle" else w

    inputs = []
    if a.image:
        inputs += ["-loop", "1", "-i", a.image]
        bg = f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,format=yuv420p[bg]"
    else:
        inputs += ["-f", "lavfi", "-i", f"color=c={color(a.bg)}:s={w}x{h}:r=30"]
        bg = "[0:v]format=yuv420p[bg]"
    inputs += ["-i", a.audio]

    vis = visual_chain(a.style, vis_w, vis_h, col, a.color)
    y = "H-h-60" if a.image else "(H-h)/2"
    chain = [bg, vis, f"[bg][vis]overlay=(W-w)/2:{y}:shortest=1[v0]"]
    last = "v0"

    if a.title:
        font = find_font()
        fontopt = f"fontfile='{esc_path(font)}':" if font else ""
        fs = max(28, min(w, h) // 14)
        chain.append(
            f"[v0]drawtext={fontopt}text='{esc_text(a.title)}':fontcolor=white:fontsize={fs}:"
            f"x=(w-text_w)/2:y=h*0.08:box=1:boxcolor=black@0.45:boxborderw={fs // 3}[v1]"
        )
        last = "v1"

    job = job_paths(a.output)
    for f in (job["progress"], job["log"]):
        if os.path.exists(f):
            os.remove(f)

    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
           "-progress", job["progress"], *inputs,
           "-filter_complex", ";".join(chain),
           "-map", f"[{last}]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-r", "25", "-threads", "0",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-shortest", "-movflags", "+faststart", a.output]

    duration = audio_duration(ff, a.audio)

    if a.wait:
        r = subprocess.run(cmd)
        if r.returncode != 0:
            sys.exit("ffmpeg gagal (lihat pesan di atas).")
        print(f"SELESAI: {a.output} ({os.path.getsize(a.output) / 1e6:.1f} MB)")
        return

    # Mode background: ffmpeg dilepas, perintah ini langsung selesai.
    log = open(job["log"], "w")
    proc = subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                            start_new_session=True)
    with open(job["meta"], "w") as f:
        json.dump({"pid": proc.pid, "duration": duration, "output": a.output}, f)
    print(f"DIMULAI di background (pid {proc.pid}, durasi audio {fmt(duration)}).")
    print(f"Cek progres: python {sys.argv[0]} --status \"{a.output}\"")


def job_paths(output):
    base = os.path.abspath(output)
    return {"progress": base + ".progress", "log": base + ".log", "meta": base + ".job.json"}


def audio_duration(ff, audio):
    r = subprocess.run([ff, "-hide_banner", "-i", audio], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.?\d*)", r.stderr)
    if not m:
        return None
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def fmt(sec):
    if sec is None:
        return "?"
    sec = int(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def pid_alive(pid):
    if os.name == "nt":  # di Windows os.kill(pid, 0) justru mematikan proses
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        k32.GetExitCodeProcess(h, ctypes.byref(code))
        k32.CloseHandle(h)
        return code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:  # zombie = sudah selesai
        with open(f"/proc/{pid}/stat") as f:
            return f.read().split()[2] != "Z"
    except OSError:
        return True


def status(output):
    job = job_paths(output)
    if not os.path.exists(job["meta"]):
        sys.exit(f"Tidak ada job untuk {output}")
    meta = json.load(open(job["meta"]))
    done_s, ended = 0.0, False
    if os.path.exists(job["progress"]):
        for line in open(job["progress"]):
            k, _, v = line.strip().partition("=")
            if k == "out_time_us" and v.isdigit():
                done_s = int(v) / 1e6
            elif k == "progress" and v == "end":
                ended = True
    alive = pid_alive(meta["pid"])
    if ended and not alive:
        size = os.path.getsize(output) / 1e6 if os.path.exists(output) else 0
        print(f"SELESAI: {output} ({size:.1f} MB)")
    elif not alive:
        err = open(job["log"]).read()[-2000:] if os.path.exists(job["log"]) else ""
        print("GAGAL. Log ffmpeg:\n" + err)
        sys.exit(1)
    else:
        dur = meta.get("duration")
        pct = f"{min(99, done_s / dur * 100):.0f}%" if dur else "?"
        print(f"BERJALAN: {pct} ({fmt(done_s)} / {fmt(dur)})")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--status":
        status(sys.argv[2])
    else:
        main()
