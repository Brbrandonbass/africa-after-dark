#!/usr/bin/env python3
"""Africa After Dark - Short builder.

Turns a script, one image per scene and a voiceover into a finished 1080x1920 Short:
Ken Burns motion, crossfades, word-by-word captions synced to the voice,
a hook title card and optional ambient music.

Usage:
  python3 build_short.py --job jobs/inkanyamba
The job folder holds:
  script.txt   one line per scene (ElevenLabs [tags] are ignored)
  title.txt    hook title card text
  1.png..N.png images, one per scene line (any image format; sorted by name)
  voice.mp3    the ElevenLabs voiceover
  music.mp3    optional ambient track
  intro.mp4 / outro.mp4  optional storyteller clips; if absent, gogo/Gogo_intro.mp4 and
               gogo/Gogo_outro.mp4 next to this script are used. --no-bookends skips them.
Output: <job>/short.mp4
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, wave

W, H, FPS = 1080, 1920, 30
WIDE = False          # --wide: 1920x1080 long video (set in main)
CAP_SIZE, CAP_FROM_BOTTOM, TITLE_SIZE = 112, 560, 128
FADE = 0.4            # crossfade between scenes (s)
TITLE_DUR = 2.2       # hook title card length (s)
TAIL = 0.8            # hold on last image after voice ends (s)
MUSIC_VOL = 0.14
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")
FONT_NAME = "Anton"

# Ken Burns moves, cycled per scene: (zoom_start, zoom_end, x_from, x_to, y_from, y_to); x/y are 0..1 of the free space
MOVES = [
    (1.00, 1.15, .5, .5, .5, .5),   # slow push in
    (1.15, 1.00, .5, .5, .4, .6),   # pull out, drift down
    (1.12, 1.12, .2, .8, .5, .5),   # pan left to right
    (1.00, 1.15, .5, .5, .7, .3),   # push in, drift up
    (1.12, 1.12, .8, .2, .5, .5),   # pan right to left
    (1.15, 1.02, .5, .5, .5, .5),   # pull out
]


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.exit(f"Command failed: {' '.join(cmd[:6])}...\n{r.stderr[-2000:]}")
    return r.stdout


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                      "-of", "csv=p=0", path]).strip())


# ---------------------------------------------------------------- text
def clean_line(line):
    return re.sub(r"\[[^\]]*\]", " ", line).strip()


def display_words(lines):
    """Words as shown on screen, with the scene index and the tokens used for alignment."""
    out = []
    for si, line in enumerate(lines):
        for w in line.split():
            toks = [t for t in re.split(r"[^a-z']+", w.lower().replace("’", "'")) if t.strip("'")]
            if toks:
                out.append({"text": w, "scene": si, "toks": toks})
    return out


# ---------------------------------------------------------------- alignment
LETTER_PH = {"a": "AH", "b": "B", "c": "K", "d": "D", "e": "EH", "f": "F", "g": "G", "h": "HH", "i": "IH",
             "j": "JH", "k": "K", "l": "L", "m": "M", "n": "N", "o": "AO", "p": "P", "q": "K", "r": "R",
             "s": "S", "t": "T", "u": "UH", "v": "V", "w": "W", "x": "K S", "y": "Y", "z": "Z"}


def guess_phones(word):
    w = word.lower().replace("'", "")
    for a, b in (("ng", "\0"), ("sh", "\1"), ("ch", "\2"), ("th", "\3"), ("ph", "f"), ("ck", "k"), ("ee", "i"), ("oo", "u")):
        w = w.replace(a, b)
    ph = []
    for c in w:
        ph.append({"\0": "NG", "\1": "SH", "\2": "CH", "\3": "TH"}.get(c, LETTER_PH.get(c, "")))
    return " ".join(p for p in ph if p) or "AH"


def align(wav16, words):
    """Forced alignment with PocketSphinx. Returns [(start, end)] per display word, or None."""
    try:
        from pocketsphinx import Decoder
    except ImportError:
        return None
    toks = [t for w in words for t in w["toks"]]
    with wave.open(wav16, "rb") as f:
        data = f.readframes(f.getnframes())
    segs = None
    for beam in (1e-80, 1e-120, 1e-200):
        try:
            d = Decoder(samprate=16000, bestpath=False, loglevel="FATAL", beam=beam, pbeam=beam, wbeam=beam * 1e10)
            for t in set(toks):
                if d.lookup_word(t) is None:
                    d.add_word(t, guess_phones(t), False)
            d.set_align_text(" ".join(toks))
            d.start_utt(); d.process_raw(data, full_utt=True); d.end_utt()
            res = d.seg()
            if res is None:
                continue
            segs = [(s.word, s.start_frame / 100, (s.end_frame + 1) / 100) for s in res
                    if s.word not in ("<s>", "</s>", "<sil>", "[NOISE]") and not s.word.startswith("+")]
            break
        except Exception as e:
            print("alignment error:", e)
    if segs is None:
        print("alignment failed, using fallback")
        return None
    segs = [(re.sub(r"\(\d+\)$", "", w), a, b) for w, a, b in segs]
    if len(segs) != len(toks):
        print(f"alignment mismatch ({len(segs)} vs {len(toks)} words), using fallback")
        return None
    out, i = [], 0
    for w in words:
        n = len(w["toks"])
        out.append((segs[i][1], segs[i + n - 1][2])); i += n
    return out


def fallback_timing(wav16, words, total):
    """Spread words over speech regions found by silence detection, weighted by word length."""
    err = subprocess.run(["ffmpeg", "-i", wav16, "-af", "silencedetect=n=-35dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    speech, cur = [], 0.0
    for s, e in zip(starts, ends + [total]):
        if s - cur > 0.05: speech.append((cur, s))
        cur = e
    if total - cur > 0.05: speech.append((cur, total))
    if not speech: speech = [(0, total)]
    talk = sum(b - a for a, b in speech)
    weights = [len("".join(w["toks"])) + 2 for w in words]
    unit = talk / sum(weights)
    out, si, pos = [], 0, speech[0][0]
    for wt in weights:
        need = wt * unit
        start = pos
        while si < len(speech) and pos + need > speech[si][1] + 1e-6:
            need -= speech[si][1] - pos
            si += 1
            if si < len(speech): pos = speech[si][0]
            if si == len(speech): break
        pos = min(pos + need, total)
        if si < len(speech) and start >= speech[si][1]: start = speech[si][0]
        out.append((start, pos))
    return out


# ---------------------------------------------------------------- captions (ASS)
def ts(t):
    t = max(t, 0); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def chunk_words(words, times, max_words=3):
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur and (len(cur) >= max_words or times[i][0] - times[cur[-1]][1] > 0.35 or w["scene"] != words[cur[-1]]["scene"]):
            chunks.append(cur); cur = []
        cur.append(i)
        if re.search(r"[.,!?;:…]$", w["text"]):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    return chunks


def build_ass(words, times, title, path):
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT_NAME},{CAP_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,8,4,2,60,60,560,1
Style: Title,{FONT_NAME},{TITLE_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&HAA000000,0,0,0,0,100,100,2,0,1,8,6,5,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # title card: two balanced lines, accent colour on the last line, fade out
    tw = title.upper().split()
    cut = max(1, min(len(tw) - 1, round(len(tw) / 2))) if len(tw) > 2 else len(tw)
    l1, l2 = " ".join(tw[:cut]), " ".join(tw[cut:])
    ttxt = l1 + (r"\N{\c&H3AA0FF&}" + l2 if l2 else "")
    ev.append(f"Dialogue: 2,{ts(0)},{ts(TITLE_DUR)},Title,,0,0,0,,{{\\pos({W//2},{int(H*(0.45 if WIDE else 0.36))})\\fad(0,350)\\fscx112\\fscy112\\t(0,{int(TITLE_DUR*1000)},\\fscx100\\fscy100)}}{ttxt}")
    # word-by-word captions: chunk of up to 3 words, the spoken word in yellow and slightly larger
    chunks = chunk_words(words, times)
    for ci, ch in enumerate(chunks):
        end_chunk = times[ch[-1]][1] + 0.15
        if ci + 1 < len(chunks):
            end_chunk = min(end_chunk, times[chunks[ci + 1][0]][0])
        for k, wi in enumerate(ch):
            st = times[wi][0]
            en = times[ch[k + 1]][0] if k + 1 < len(ch) else end_chunk
            parts = []
            for wj in ch:
                t = words[wj]["text"].upper().replace("{", "").replace("}", "")
                if wj == wi:
                    parts.append(r"{\c&H00E5FF&\fscx108\fscy108}" + t + r"{\c&HFFFFFF&\fscx100\fscy100}")
                else:
                    parts.append(t)
            pop = rf"{{\an2\pos({W // 2},{H - CAP_FROM_BOTTOM})}}" + (r"{\fscx92\fscy92\t(0,90,\fscx100\fscy100)}" if k == 0 else "")
            ev.append(f"Dialogue: 1,{ts(st)},{ts(en)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    with open(path, "w") as f:
        f.write(hdr + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- video
def prep_image(src, dst):
    """Crop to the output aspect (9:16, or 16:9 with --wide) cover and upscale so the zoom has room and stays smooth."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    # trim baked-in letterbox bars: pure-black edges, or a dark band ending in a hard straight edge
    import numpy as np
    g = np.asarray(im.convert("L")).astype(float)
    def bars(m):
        n = len(m); lim = n // 4
        def side(seq):
            k = 0
            while k < lim and seq[k] < 4: k += 1           # pure black
            for i in range(max(k, 3), lim):                 # dark band with a sharp edge
                if seq[i:i + 3].mean() - seq[i - 3:i].mean() > 20 and seq[:i].mean() < 22:
                    return i
            return k
        return side(m), n - side(m[::-1])
    t, b = bars(g.mean(axis=1)); l, r = bars(g.mean(axis=0))
    # real letterboxing has bars on BOTH opposite edges; a single dark edge is just a dark photo
    if not (t > 0 and b < g.shape[0]): t, b = 0, g.shape[0]
    if not (l > 0 and r < g.shape[1]): l, r = 0, g.shape[1]
    if (t, b, l, r) != (0, g.shape[0], 0, g.shape[1]):
        im = im.crop((l, t, r, b))
    w, h = im.size; target = W / H
    if w / h > target:
        nw = int(h * target); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / target); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize((W * 2, H * 2), Image.LANCZOS)
    im.save(dst, quality=95)


def render_clip(img, dur, move, out):
    z0, z1, x0, x1, y0, y1 = move
    n = max(2, round(dur * FPS))
    # eased progress 0..1 (smoothstep) so moves start and stop gently
    p = f"(on/{n - 1})"; e = f"({p}*{p}*(3-2*{p}))"
    z = f"({z0}+({z1}-{z0})*{e})"
    x = f"(iw-iw/zoom)*({x0}+({x1}-{x0})*{e})"
    y = f"(ih-ih/zoom)*({y0}+({y1}-{y0})*{e})"
    vf = (f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS},"
          f"eq=contrast=1.05:saturation=0.95,vignette=PI/5,format=yuv420p")
    run(["ffmpeg", "-y", "-loop", "1", "-i", img, "-vf", vf, "-frames:v", str(n),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    ap.add_argument("--out")
    ap.add_argument("--intro"); ap.add_argument("--outro")
    ap.add_argument("--no-bookends", action="store_true")
    ap.add_argument("--wide", action="store_true", help="1920x1080 long video: 16:9 images, no _hook version")
    a = ap.parse_args()
    global W, H, WIDE, CAP_SIZE, CAP_FROM_BOTTOM, TITLE_SIZE
    if a.wide:
        W, H, WIDE = 1920, 1080, True
        CAP_SIZE, CAP_FROM_BOTTOM, TITLE_SIZE = 84, 110, 120
    job = a.job.rstrip("/")
    tmp = os.path.join(job, "_build"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)

    lines = [clean_line(l) for l in open(os.path.join(job, "script.txt"), encoding="utf-8") if clean_line(l)]
    title = open(os.path.join(job, "title.txt"), encoding="utf-8").read().strip() if os.path.exists(os.path.join(job, "title.txt")) else ""
    imgs = sorted([p for p in glob.glob(os.path.join(job, "*")) if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))],
                  key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", os.path.basename(p).lower())])
    numbered = [p for p in imgs if re.match(r"\d", os.path.basename(p))]
    if numbered: imgs = numbered
    voice = next((p for p in sorted(glob.glob(os.path.join(job, "*"))) if re.search(r"(voice|vo|narration).*\.(mp3|wav|m4a)$", os.path.basename(p).lower())), None)
    music = next((p for p in sorted(glob.glob(os.path.join(job, "*"))) if re.search(r"(music|ambient|track).*\.(mp3|wav|m4a)$", os.path.basename(p).lower())), None)
    if not voice: sys.exit("No voice file found (name it voice.mp3)")
    if len(imgs) != len(lines):
        sys.exit(f"{len(imgs)} images but {len(lines)} script lines - need one image per line")

    # voice: 16k wav for alignment
    wav16 = os.path.join(tmp, "voice16.wav")
    run(["ffmpeg", "-y", "-i", voice, "-ac", "1", "-ar", "16000", wav16])
    vdur = duration(voice)
    words = display_words(lines)
    times = align(wav16, words)
    method = "forced alignment"
    if times is None:
        times = fallback_timing(wav16, words, vdur); method = "silence-based estimate"
    print(f"captions timed by {method}")

    # pauses in the voice, used to sanity-check scene cuts
    _err = subprocess.run(["ffmpeg", "-i", wav16, "-af", "silencedetect=n=-35dB:d=0.25", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    sil_ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", _err)]
    # scene cuts at the first word of each line
    total = vdur + TAIL
    starts = [0.0]
    for si in range(1, len(lines)):
        first = next(i for i, w in enumerate(words) if w["scene"] == si)
        t0 = times[first][0]
        # snap to the end of a real pause just after/around the aligned start (guards against aligner drift)
        near = [e for e in sil_ends if t0 - 0.3 <= e <= t0 + 1.0]
        if near:
            e = min(near, key=lambda e: abs(e - t0))
            if e > t0:
                times[first] = (e, max(times[first][1], e + 0.1))
            t0 = min(t0, e) if e < t0 else e
        starts.append(max(t0 - 0.15, starts[-1] + 1.0))
    durs = [(starts[i + 1] if i + 1 < len(starts) else total) - starts[i] for i in range(len(starts))]

    # clips (each but the last gets FADE extra so the crossfade lands on the cut)
    clips = []
    for i, (img, d) in enumerate(zip(imgs, durs)):
        big = os.path.join(tmp, f"img{i}.jpg"); prep_image(img, big)
        c = os.path.join(tmp, f"clip{i}.mp4")
        render_clip(big, d + (FADE if i < len(imgs) - 1 else 0), MOVES[i % len(MOVES)], c)
        clips.append(c)

    # crossfade chain
    inputs, fc, prev, acc = [], [], "0:v", 0.0
    for c in clips: inputs += ["-i", c]
    for i in range(1, len(clips)):
        acc += durs[i - 1]
        lab = f"v{i}"
        fc.append(f"[{prev}][{i}:v]xfade=transition=fade:duration={FADE}:offset={acc - FADE / 2:.3f}[{lab}]")
        prev = lab
    joined = os.path.join(tmp, "joined.mp4")
    if fc:
        run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", f"[{prev}]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", joined])
    else:
        shutil.copy(clips[0], joined)

    # captions + title, audio mix
    ass = os.path.join(tmp, "captions.ass"); build_ass(words, times, title, ass)
    final = a.out or os.path.join(job, "long.mp4" if WIDE else "short.mp4")
    out = os.path.join(tmp, "story.mp4")
    vf = (f"drawbox=x=0:y=0:w=iw:h=ih:color=black@0.35:t=fill:enable='lt(t,{TITLE_DUR - 0.3})',"
          f"subtitles={ass}:fontsdir={FONT_DIR}")
    cmd = ["ffmpeg", "-y", "-i", joined, "-i", voice]
    af = f"[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,apad[vo]"
    if music:
        cmd += ["-stream_loop", "-1", "-i", music]
        af += (f";[2:a]volume={MUSIC_VOL},afade=t=in:d=1.5,afade=t=out:st={total - 1.5:.2f}:d=1.5[mu]"
               f";[vo][mu]amix=inputs=2:duration=first:normalize=0[a]")
    else:
        af += ";[vo]anull[a]"
    cmd += ["-filter_complex", f"[0:v]{vf}[v];" + af, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out]
    run(cmd)
    json.dump({"method": method, "scene_starts": starts, "words": [[w["text"], *t] for w, t in zip(words, times)]},
              open(os.path.join(tmp, "timing.json"), "w"), indent=1)
    def pick(arg, name):
        if a.no_bookends: return None
        for c in [arg, os.path.join(job, f"{name}.mp4"), os.path.join(HERE, "gogo", f"Gogo_{name}.mp4")]:
            if c and os.path.exists(c): return c
        return None
    intro, outro = pick(a.intro, "intro"), pick(a.outro, "outro")
    def join(parts, dest):
        if len(parts) == 1:
            shutil.copy(parts[0], dest); return
        ins, fc = [], []
        for i, pth in enumerate(parts):
            ins += ["-i", pth]
            fade = f"fade=t=in:d=0.25,fade=t=out:st={duration(pth) - 0.25:.2f}:d=0.25"
            if WIDE:
                # vertical Gogo clips: fit inside 16:9 over a blurred, darkened copy of themselves
                fc.append(f"[{i}:v]fps=30,setsar=1,split[bg{i}][fg{i}];"
                          f"[bg{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.15[bb{i}];"
                          f"[fg{i}]scale=-2:{H}[ff{i}];"
                          f"[bb{i}][ff{i}]overlay=(W-w)/2:0,setsar=1,format=yuv420p,{fade}[v{i}]")
            else:
                fc.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,"
                          f"setsar=1,format=yuv420p,{fade}[v{i}]")
            fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11,"
                      f"apad,atrim=0:{duration(pth):.3f}[a{i}]")
        fc.append("".join(f"[v{i}][a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=1[v][a]")
        run(["ffmpeg", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", dest])
    join([x for x in [intro, out, outro] if x], final)
    # Hook version for YouTube Shorts and Instagram Reels: no Gogo intro, the story starts on frame one.
    if not WIDE:
        hook = os.path.splitext(final)[0] + "_hook.mp4"
        join([x for x in [out, outro] if x], hook)
        print(f"hook version: {hook} ({duration(hook):.1f}s)")
    print(f"done: {final} ({duration(final):.1f}s; intro={'yes' if intro else 'no'}, outro={'yes' if outro else 'no'})")


if __name__ == "__main__":
    main()
