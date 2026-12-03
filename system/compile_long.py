#!/usr/bin/env python3
"""Stitch several finished Shorts into one horizontal (16:9) long-form YouTube video.

Each Short is intro + story + outro. The long video keeps Gogo's intro once at the start, every story back to back
(each with a small title card), and Gogo's outro once at the end. The vertical picture sits in the middle over a
blurred, darkened copy of itself so the frame is filled.

Usage: python3 compile_long.py --out videos/AAD_Week_2026-12-06.mp4 --title "Africa After Dark: Week 1" \
           videos/AAD_Fundudzi.mp4 videos/AAD_WhyDeath.mp4 ...
Story titles come from jobs/<slug>/title.txt when it exists (slug = file name after AAD_, lower case).
"""
import argparse, os, subprocess, tempfile, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
W, H = 1920, 1080


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duration(p):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", p])
    return float(json.loads(out)["format"]["duration"])


def story_title(path):
    slug = os.path.basename(path)[4:-4].lower()
    t = os.path.join(ROOT, "jobs", slug, "title.txt")
    return open(t).read().strip() if os.path.exists(t) else os.path.basename(path)[4:-4]


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def widescreen(src, dst, start=0.0, end=None, title=None):
    """Re-frame a vertical clip (optionally trimmed) to 16:9 with a blurred fill and optional title card."""
    end = end if end is not None else duration(src)
    d = end - start
    vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5,"
          f"eq=brightness=-0.25[bg];[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p,"
          f"fade=t=in:d=0.4,fade=t=out:st={d - 0.4:.2f}:d=0.4")
    if title:
        vf += (f",drawtext=fontfile={FONT}:text='{esc(title.upper())}':fontsize=64:fontcolor=white:"
               f"borderw=4:bordercolor=black:x=60:y=60:enable='lt(t,4)'")
    vf += "[v]"
    af = (f"[0:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.3,"
          f"afade=t=out:st={d - 0.4:.2f}:d=0.4[a]")
    run(["ffmpeg", "-y", "-ss", f"{start:.3f}", "-t", f"{d:.3f}", "-i", src, "-filter_complex", vf + ";" + af,
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "22",
         "-c:a", "aac", "-b:a", "192k", dst])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    intro = os.path.join(HERE, "gogo", "Gogo_intro.mp4")
    outro = os.path.join(HERE, "gogo", "Gogo_outro.mp4")
    di, do = duration(intro), duration(outro)
    tmp = tempfile.mkdtemp()
    parts = []
    p = os.path.join(tmp, "000_intro.mp4"); widescreen(intro, p, title=a.title or None); parts.append(p)
    for i, v in enumerate(a.videos, 1):
        p = os.path.join(tmp, f"{i:03d}.mp4")
        widescreen(v, p, start=di, end=duration(v) - do, title=story_title(v))
        parts.append(p)
    p = os.path.join(tmp, "999_outro.mp4"); widescreen(outro, p); parts.append(p)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{x}'\n" for x in parts)
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", "23",
         "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-movflags", "+faststart", a.out])
    print(f"done: {a.out} ({duration(a.out) / 60:.1f} min, {len(a.videos)} stories)")
    t = duration(parts[0])
    print("chapters:\n0:00 Gogo by the fire")
    for v, part in zip(a.videos, parts[1:-1]):
        print(f"{int(t // 60)}:{int(t % 60):02d} {story_title(v)}")
        t += duration(part)


if __name__ == "__main__":
    main()
