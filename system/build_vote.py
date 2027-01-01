#!/usr/bin/env python3
"""Build the Friday vote Short: three of this week's stories, numbered 1-3, with Gogo asking which to tell in full.

Usage: python3 build_vote.py --out videos/AAD_Vote_2026-12-18.mp4 slugA slugB slugC
Takes a frame from each story's video (videos/AAD_<Slug>.mp4, ~45% in) and its hook title (jobs/<slug>/title.txt).
Also writes <out>_story.jpg: a 1080x1920 Instagram Story image with space at the bottom for the poll sticker.
"""
import argparse, glob, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
VOICE = os.path.join(HERE, "gogo", "Gogo_vote.mp3")
OUTRO = os.path.join(HERE, "gogo", "Gogo_outro.mp4")
W, H = 1080, 1920


def duration(p):
    return float(json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", p]))["format"]["duration"])


def video_for(slug):
    c = [f for f in glob.glob(os.path.join(ROOT, "videos", "AAD_*.mp4"))
         if os.path.basename(f)[4:-4].lower() == slug.lower()]
    if not c:  # e.g. slug "aisha" -> AAD_AishaKandisha.mp4
        c = [f for f in glob.glob(os.path.join(ROOT, "videos", "AAD_*.mp4"))
             if os.path.basename(f)[4:-4].lower().startswith(slug.lower())
             and not f.endswith("_hook.mp4") and "_Vote_" not in f and "_Week_" not in f]
    if not c:
        raise SystemExit(f"no video for {slug}")
    return c[0]


def title_for(slug):
    t = os.path.join(ROOT, "jobs", slug, "title.txt")
    return open(t).read().strip() if os.path.exists(t) else slug.title()


def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + [cur]


def card(frame, num, title):
    im = Image.open(frame).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1))
    im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
    # Hide the burned-in caption band from the source video.
    band = (0, 1150, W, 1600)
    im.paste(im.crop(band).filter(ImageFilter.GaussianBlur(60)), band[:2])
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    for y in range(1000, 1750):
        a = min(1.0, (y - 1000) / 200, (1750 - y) / 150)
        md.line([(0, y), (W, y)], fill=int(235 * a))
    im = Image.composite(Image.new("RGB", (W, H)), im, mask)
    shade = Image.new("RGB", (W, H), (0, 0, 0))
    im = Image.blend(im, shade, 0.35)
    d = ImageDraw.Draw(im)
    big, mid = ImageFont.truetype(FONT, 420), ImageFont.truetype(FONT, 96)
    d.text((W // 2, 640), str(num), font=big, fill=(255, 214, 0), anchor="mm", stroke_width=10, stroke_fill="black")
    y = 1000
    for line in wrap(d, title.upper(), mid, W - 140):
        d.text((W // 2, y), line, font=mid, fill="white", anchor="mm", stroke_width=6, stroke_fill="black")
        y += 115
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs=3)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    cards, titles, frames = [], [], []
    for i, slug in enumerate(a.slugs, 1):
        v = video_for(slug)
        fr = os.path.join(tmp, f"f{i}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{duration(v) * 0.45:.2f}", "-i", v, "-frames:v", "1", fr],
                       check=True)
        t = title_for(slug); titles.append(t); frames.append(fr)
        p = os.path.join(tmp, f"c{i}.jpg"); card(fr, i, t).save(p, quality=92); cards.append(p)
    # Final card: "COMMENT 1, 2 OR 3"
    base = Image.open(frames[0]).convert("RGB").resize((W, H))
    end = base.filter(ImageFilter.GaussianBlur(25))
    end = Image.blend(end, Image.new("RGB", (W, H)), 0.4)
    d = ImageDraw.Draw(end)
    f1, f2 = ImageFont.truetype(FONT, 150), ImageFont.truetype(FONT, 80)
    d.text((W // 2, 760), "COMMENT", font=f1, fill="white", anchor="mm", stroke_width=8, stroke_fill="black")
    d.text((W // 2, 940), "1, 2 OR 3", font=f1, fill=(255, 214, 0), anchor="mm", stroke_width=8, stroke_fill="black")
    d.text((W // 2, 1140), "THE WINNER GETS THE FULL STORY", font=f2, fill="white", anchor="mm",
           stroke_width=5, stroke_fill="black")
    ep = os.path.join(tmp, "end.jpg"); end.save(ep, quality=92)
    # Instagram Story image (poll sticker goes in the empty lower third)
    st = Image.open(ep).copy(); d = ImageDraw.Draw(st)
    sm = ImageFont.truetype(FONT, 58)
    y = 260
    for i, t in enumerate(titles, 1):
        d.text((W // 2, y), f"{i}. {t.upper()}", font=sm, fill="white", anchor="mm", stroke_width=4, stroke_fill="black")
        y += 90
    st.save(os.path.splitext(a.out)[0] + "_story.jpg", quality=92)
    # Timing: split Gogo's line across the three cards + end card.
    vd = duration(VOICE)
    seg = [vd * 0.30, vd * 0.15, vd * 0.15, vd * 0.40 + 1.5]
    ins, fc = [], []
    for i, (p, sd) in enumerate(zip(cards + [ep], seg)):
        ins += ["-loop", "1", "-t", f"{sd:.2f}", "-i", p]
        fc.append(f"[{i}:v]scale={W}:{H},fps=30,setsar=1,format=yuv420p,fade=t=in:d=0.2[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(4)) + "concat=n=4:v=1:a=0[v]")
    ins += ["-i", VOICE]
    fc.append(f"[4:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{sum(seg):.2f}[a]")
    main_part = os.path.join(tmp, "vote.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", main_part],
                   check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", main_part, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out], check=True)
    print(f"done: {a.out} ({duration(a.out):.1f}s); story image: {os.path.splitext(a.out)[0]}_story.jpg")
    print("options:", " | ".join(f"{i}. {t}" for i, t in enumerate(titles, 1)))


if __name__ == "__main__":
    main()
