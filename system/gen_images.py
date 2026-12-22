#!/usr/bin/env python3
"""Generate a job's images with the Gemini API.

Reads jobs/<slug>/prompts.json: a JSON list of complete prompt strings, one per script line, in order.
Writes jobs/<slug>/1.png, 2.png, ... (skips numbers that already exist, so a rerun only fills gaps).
API key: env GEMINI_API_KEY, else the file ~/.aad/gemini_key. Never print or commit the key.

Usage: python3 gen_images.py --job jobs/<slug> [--aspect 9:16|16:9] [--model gemini-2.5-flash-image]
"""
import argparse, base64, json, os, sys, time, urllib.request, urllib.error

URL = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"


def key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        p = os.path.expanduser("~/.aad/gemini_key")
        k = open(p).read().strip() if os.path.exists(p) else None
    if not k:
        sys.exit("no API key: read it from the private Drive doc 'AAD secret - do not share' into ~/.aad/gemini_key")
    return k


def one(prompt, aspect, model, k):
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}}}).encode()
    req = urllib.request.Request(URL.format(m=model), data=body,
                                 headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.load(r)
    for p in d.get("candidates", [{}])[0].get("content", {}).get("parts", []):
        if "inlineData" in p:
            return base64.b64decode(p["inlineData"]["data"])
    raise RuntimeError("no image in response: " + json.dumps(d)[:300])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--model", default="gemini-2.5-flash-image")
    a = ap.parse_args()
    prompts = json.load(open(os.path.join(a.job, "prompts.json")))
    k = key()
    made = 0
    for i, pr in enumerate(prompts, 1):
        out = os.path.join(a.job, f"{i}.png")
        if os.path.exists(out):
            continue
        for attempt in range(3):
            try:
                img = one(pr, a.aspect, a.model, k)
                open(out, "wb").write(img); made += 1  # write only after a successful call (no empty files)
                print(f"{i}/{len(prompts)} ok"); break
            except urllib.error.HTTPError as e:
                msg = e.read().decode()[:200]
                if e.code in (401, 402, 403):
                    sys.exit(f"API refused ({e.code}): {msg}")  # key or billing problem: stop, don't retry
                print(f"{i}: HTTP {e.code}, retrying"); time.sleep(10 * (attempt + 1))
            except Exception as e:
                print(f"{i}: {e}, retrying"); time.sleep(10 * (attempt + 1))
        else:
            sys.exit(f"image {i} failed 3 times")
    print(f"done: {made} new images")


if __name__ == "__main__":
    main()
