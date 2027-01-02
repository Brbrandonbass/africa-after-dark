# Africa After Dark: daily runbook

This is the instruction sheet for Claude's scheduled runs. Brandon owns the channel.
Since 3 Dec 2026 Brandon has given standing approval: a video that passes every quality check is added straight to each
channel in Buffer, scheduled for **19:00 SAST** (all three channels at the same time, every night). Anything that fails a check is saved as a **draft** instead.
Never use shareNow.

## The daily cycle (SAST)
1. **Evening (Claude):** write the next story from `system/queue.md`, make Gogo's voice and save the image prompts in the job.
2. **Afternoon (Claude):** generate the images with the Gemini API, build the video, push it to GitHub, add it to the
   YouTube, TikTok and Instagram queues in Buffer (drafts if a check fails) and tell Brandon.
(Since 17 Dec 2026 images come from the Gemini API, not the Gemini app; Brandon no longer saves images to Drive.)

## Gemini API (images): OFF (credit used up on 2026-12-22)
Brandon's rule: use the remaining prepaid credit until it is finished, then stop. NEVER add funds, never enable auto-reload,
never link another billing account. When gen_images.py stops with 402 ("prepayment credits are depleted") OR with 429 naming a "free_tier" quota with
"limit: 0" (what actually happened on 22 Dec 2026), the credit is finished: change this heading to "OFF (credit used up on <date>)", fall back to the free-Gemini flow below for good, and tell
Brandon once that the API credit is used up and he's back to saving images from Gemini.
The evening run ALWAYS also writes the "Next story prompts" Google Doc and creates Drive `Images/<Story Name>` (see
EVENING step 4), so the free-Gemini fallback is ready on any day.
- Key: in Brandon's PRIVATE Google Doc "AAD secret - do not share" (Drive file id 1-MqPA2K1uTx3LQBctN19oAQS3ah7EKv1oJi3S9RTigM).
  Read it with the Drive connector and write it to ~/.aad/gemini_key with `umask 077` (Google Docs may escape `_` as `\_`:
  remove the backslash). NEVER print it, put it in a message, commit it, or write it anywhere in the repo.
- `generativelanguage.googleapis.com` is an allowed domain. Generate with
  `python3 system/gen_images.py --job jobs/<slug>` (9:16) or `--aspect 16:9` for long videos. Model gemini-2.5-flash-image
  (~$0.04/image, prepaid AI Studio credit). If it stops with 402 (credit used up): do not retry; follow the OFF rule above and
  use Brandon's Drive images (if they aren't there yet, keep the story `written` for the next run). 401/403: tell Brandon the key
  stopped working. Never suggest topping up.
- Don't regenerate images that already exist; at most one redo per bad image (grid, text in image, wrong subject).

## Fixed facts
- Repo: `Brbrandonbass/africa-after-dark` (public). If it isn't in the session, attach it with add_repo (push access) and clone it.
  Commit and push straight to `main`.
- Editor: `python3 system/build_short.py --job jobs/<slug>`. It adds Gogo's intro and outro clips (`system/gogo/Gogo_intro.mp4`,
  `Gogo_outro.mp4`) automatically. Needs ffmpeg and `pip install pocketsphinx pillow numpy --break-system-packages` if missing.
- Gogo's voice: ElevenLabs `creative_generate_speech`, voice_id `ufFNZzH3jj0b0YJmKws9`, model `eleven_v4`, generations_count 1
  (one take only, never retry a generation). Get the audio URL with `creative_get_generations` and download it with curl
  (elevenlabsusercontent.com is allowed). Normal warm grandmother voice: **no whisper tags**, no [whispers], nothing seductive.
- Google Drive: folder "Africa After Dark" = `1vi3PaHxZ1I8RefsmtKZcblwYD6FMgC3Z`; its "Images" folder =
  `10SUOXvjav5gY-wj4ehUM5VefBQ7ovxUu` (shared anyone-with-link, so children inherit it).
  Prompt doc: a Google Doc titled exactly **Next story prompts** inside "Africa After Dark". There must only ever be one.
- Buffer: use the Buffer tools, organization from get_account, YouTube and TikTok channels from list_channels. Video must be a
  public direct URL: `https://raw.githubusercontent.com/Brbrandonbass/africa-after-dark/main/videos/<file>.mp4`.

## Pending catch-up (updated 2 Jan 2027 afternoon)
- TikTok + Instagram scheduled 19:00: Van Hunks 29 Dec, Aisha Kandisha 30 Dec, Bat 31 Dec, Chipekwe 1 Jan 2027.
- YouTube NOT scheduled for vanhunks, aisha, bat, chipekwe: on 29 Dec Buffer said "Automatic publishing to YouTube is not
  available on the Free plan right now" (only Notify-Me reminders); refused again on 30 Dec, 31 Dec, 1 Jan and 2 Jan. Waiting on Brandon. AFTERNOON RUN: try YouTube once
  (customScheduled, automatic) for the oldest of these; if Buffer still refuses, skip YouTube and say so in the message.
  Do not use notification scheduling for YouTube unless Brandon asks. Delete this section once resolved.
- Instagram firstComment is a paid Buffer feature: leave it out on the free plan.
- LONG VIDEO Njuzu (vote 1 Jan, winner reported 2 Jan): `jobs/njuzu_long` has script (31 lines), voice.mp3 (6:56) and
  prompts.json (16:9). WAITING FOR IMAGES: Brandon saves 31 images to Drive `Images/Njuzu Full Legend`
  (folder 1tV9fhr4PrLEEBrv0NrHhPM5HIusCnNPN; prompts in the Google Doc "Njuzu full legend prompts"). ANY RUN that finds all
  31 there: download them as 01.png..31.png (look at each), build with `--wide`, then follow LONG VIDEO. YouTube: Brandon chose a
  Buffer REMINDER for this one (schedulingType notification, Sunday 3 Jan 17:00 SAST), not automatic. Remove this item once scheduled.

## Paid images: NEVER without asking
- Never spend Higgsfield credits (or any paid image/video credits) in a scheduled run. Only when Brandon says so in chat.
  If there are no images, stop and tell him the story is waiting for images.

## Posting calendar (Buffer limits)
- YouTube allows only ONE post per day through Buffer. Sundays on YouTube are reserved for the long video (17:00).
- Buffer free plan: max 10 scheduled posts at once across all channels.
- Every channel gets at most one story a day at 19:00 SAST (customScheduled), plus the Friday vote on TikTok and Instagram.
- When queueing a story, for EACH channel pick the next day (from today) whose 19:00 slot has no story yet for that channel
  (YouTube: also skip Sundays and any day already holding a YouTube post). Use list_posts (status scheduled) to check.
  If two stories are built the same day, they go on consecutive days, never the same day.
- The Friday vote video goes to TikTok and Instagram only (YouTube keeps its daily story that day).

## Story rules
- THE FORMAT (since 18 Dec 2026): every story is "one strange rule or twist". Line 1 states it as plainly and strangely as
  possible ("The lake you must greet upside down." / "The snake had his face... and it was always hungry." / "No spear could
  wound him... until his bride betrayed him."). title.txt = that hook in max ~6 words. IMAGE 1 must SHOW the hook (the
  strange thing itself), so the first frame makes sense with the sound off. The rest of the story explains it; the last line
  pays it off. Vary settings, people, palettes and openings so it never looks mass-produced from a template.
- Audience is everyone, not children (monetisation). Folklore, myths and legends generally, not only scary ones.
- Gogo tells it: 60 to 90 seconds spoken (150 to 190 words MAX, count them), 10 to 12 lines, one line per image. First line is the HOOK: the most gripping
  line of the story (the danger, the twist or the question), e.g. "No spear could wound him... until his bride betrayed him."
  Never open with "This is the story of" or a slow scene-setting line. Last line lands the ending or the lesson. Warm, vivid, a little eerie when the story is.
  Gogo's own intro ("Come. Sit...") and outro are separate clips: never write them into the script.
- Accurate to the people and region of the story: name the people, the place, the land, clothing and homes correctly.
- Never two of the same kind in a row (see queue.md).

## EVENING RUN: write the next story
1. Pull the repo. DOUBLE DOWN check first: Buffer list_posts (status sent, includeMetrics) for the last 14 days. Per
   platform, the median views is "normal" (TikTok: never below 450, Brandon's usual 300-600 range). A story is a HIT if it did >= 3x normal on YouTube or Instagram, or on TikTok
   if it's not listed as boosted in `system/boosts.md`. If there was a hit in the last 7 days and the hits log
   (`system/hits.md`) doesn't already have it, add it with its kind and its hook, and for the next 5 stories pick blank queue
   rows of the SAME kind (and the same type of twist) first, moving them up the queue. Still never repeat the exact same
   creature/topic. Mention the hit in tonight's message.
   Then in `system/queue.md` take the first row with a blank status (swap with the next if it repeats the previous kind).
2. Write `jobs/<slug>/script.txt` (one line per scene, nothing else), `jobs/<slug>/title.txt` (the hook in max ~6 words; it is
   shown on screen in the first 2 seconds)
   and `jobs/<slug>/captions.md` with:
   - YouTube: title = the hook line, not a description (under 70 characters, ends with a hashtag like #shorts only if under 60s), description (2 to 3 sentences + region
     + "New story every night with Gogo."), 5 to 8 hashtags.
   - TikTok: one caption with 4 to 6 hashtags.
   - Every caption ends with the vote invite (see "Captions: always invite the vote" below).
   - Instagram: the TikTok hook line + one sentence naming the people/place + "New story every night.", then EXACTLY 5 hashtags (Instagram allows max 5)
     including #africaafterdark.
3. Make Gogo's voice from the script lines joined with spaces; save as `jobs/<slug>/voice.mp3`. Check its length with ffprobe
   (aim 60 to 90s; up to 100s is fine).
4. Save the image prompts as `jobs/<slug>/prompts.json`: a JSON list of N strings (N = number of script lines), each a
   COMPLETE prompt on its own: region-accurate people, clothing, homes and landscape, tasteful (no gore, no nudity),
   one single image (never a grid or collage), ending with the style line: "Vertical 9:16. Dark cinematic folklore style,
   teal moonlight with warm amber highlights, heavy mist, deep shadows, film grain, photorealistic, no text, no watermark."
   ALWAYS also: create Drive folder `Images/<Story Name>` (parent `10SUOXvjav5gY-wj4ehUM5VefBQ7ovxUu`),
   trash the old "Next story prompts" Google Doc in "Africa After Dark" (`1vi3PaHxZ1I8RefsmtKZcblwYD6FMgC3Z`) and create
   a new one with the same title: story name, date, "Save images to: Africa After Dark/Images/<Story Name>/", the line
   "Generate the following N images as N SEPARATE, individual images ... Do NOT combine them into a grid", then
   "Image 1: ..." to "Image N: ..." with the same prompts.
5. Set the story's status to `written`, commit ("Write <story>") and push.
6. Send Brandon a short message: tonight's story, the title and the voice length.

## AFTERNOON RUN: build and queue
1. Pull the repo. Find every story with status `written`, oldest first.
2. For each: if Brandon already saved all N images in Drive `Images/<Story Name>`, use those. Otherwise, while the API is
   ON: get the key (see "Gemini API"), then `python3 system/gen_images.py --job jobs/<slug>`. If the job has no
   prompts.json (older stories), first check Drive `Images/<Story Name>` for images Brandon saved (use those, ordered by
   looking at them), otherwise rebuild prompts.json from the "Next story prompts" Google Doc. LOOK at every image: one
   picture (not a grid), no text, right subject and people. Redo a bad one once (delete it and rerun the script).
3. Build: `python3 system/build_short.py --job jobs/<slug>`. Watch a few frames (ffmpeg to jpg, then look) to check captions
   and the intro/outro.
4. The build makes two files: `short.mp4` (with Gogo's intro, for TikTok and the weekly long video) and `short_hook.mp4`
   (no intro, story starts on frame one, for YouTube Shorts and Instagram Reels). Copy them to `videos/AAD_<Slug>.mp4`
   and `videos/AAD_<Slug>_hook.mp4`. Do not commit the job's images or `_build` folder
   (videos/ and the job's text and voice files only). Set status `built`, commit, push. Confirm the raw URL returns 200.
5. Quality gate. The video passes only if ALL are true: every image was present, full size and not a grid; the build log says
   "captions timed by forced alignment"; total length is 30s to 3:00; you looked at frames from the intro, middle and outro
   and captions are readable and on the right scene; the raw GitHub URL returns 200.
   Buffer: for each of YouTube, TikTok and Instagram create the post with the captions from captions.md. Video URL:
   TikTok uses AAD_<Slug>.mp4; YouTube and Instagram use AAD_<Slug>_hook.mp4. Check both raw URLs return 200.
   YouTube metadata: type short, title from captions.md, categoryId "24", madeForKids false, privacy public.
   Instagram channel is africaafterdark2026 (service instagram): post type reel, shouldShareToFeed true. If captions.md has no
   Instagram section, write one in the same style. If the gate PASSED: mode customScheduled, dueAt 19:00 SAST (+02:00) today, the SAME time on all three channels (no saveToDraft).
   Never use addToQueue: the channels' own Buffer queue slots differ and are not 19:00. If it is already past ~18:45 SAST,
   or that 19:00 slot already has an Africa After Dark post, use 19:00 the next free day instead. If ANY check
   FAILED: saveToDraft true, and say which check failed. All three channels get the SAME mode: never queue some and draft
   others. Afterwards list_posts and confirm all three show status scheduled (or all draft).
6. Send Brandon one message: which video is ready, its length, the GitHub link to watch it, whether it was scheduled for 19:00 (and which day) (and that he can delete it in Buffer before it
   goes out) or held as drafts and why, and the YouTube, TikTok and Instagram captions. If a story was skipped because the images aren't in Drive yet, say
   so in one line.
7. If nothing was `written`, end quietly. But if a story is `written` and could NOT be built (no images, an API error),
   ALWAYS send Brandon a message AND a push notification saying which story is stuck and why: never end quietly when
   tonight's slot will be empty.

## SUNDAY RUN: weekly compilation (PAUSED since 16 Dec 2026: replaced by the voted long video)
1. Pull the repo. Collect every story in `system/queue.md` with status `built` or `done` whose slug is not yet listed in
   `system/compilations.md`, in queue order. Need at least 3; if fewer, end quietly with one line.
2. `python3 system/compile_long.py --out videos/AAD_Week_<YYYY-MM-DD>.mp4 --title "Africa After Dark: <short theme>"
   videos/AAD_<Slug>.mp4 ...` (one file per story). It makes a 16:9 video: Gogo's intro once, the stories, her outro once.
   Look at frames from the start, middle and end.
3. Keep the file under ~95 MB (GitHub limit 100 MB): if bigger, split into two compilations. Commit, push, check the raw
   URL returns 200. Add the line to compilations.md.
4. Buffer YouTube only: type regularVideo, categoryId "24", madeForKids false, privacy public, mode customScheduled at
   Sunday 17:00 SAST. Title like "African Myths & Legends by the Fire 🔥 | <story names, short> | Africa After Dark".
   Description: one line per story with its start time (chapters, first one 0:00) + "New story every night with Gogo."
   + 3 hashtags. Same quality gate as the daily run; if it fails, save as a draft.
5. Message Brandon: video length, stories in it, link, and when it posts.

## Channel links
YouTube: https://www.youtube.com/@AfricaAfterDarkTales (put it at the end of every YouTube description, and in
Instagram/TikTok captions as "Full stories: YouTube @AfricaAfterDarkTales").

## Captions: always invite the vote
Every daily story's captions end with "Want the full-length version? Vote every Friday 🔥" (YouTube description,
TikTok caption, Instagram caption). On Instagram also set metadata.instagram.firstComment to
"Which story should Gogo tell in full? 🔥 Watch for Friday's vote."

## FRIDAY RUN: viewer vote (every Friday)
1. Pull the repo.
2. Pick the 3 options: Buffer list_posts (status sent, includeMetrics) for posts sent in the last 7 days. Group by story
   (same video). Score each story = Instagram Views + YouTube Video Views + TikTok (Reactions + Comments + Shares) x 10.
   Ignore stories that have already WON a vote. Options = the top 3 this week; if last week's runner-up scored higher
   than this week's 3rd, it takes option 3. Each must have a video in videos/.
   (Scoring leans on Instagram/YouTube/engagement because TikTok view counts are distorted by paid boosts.)
3. `python3 system/build_vote.py --out videos/AAD_Vote_<YYYY-MM-DD>.mp4 <slug1> <slug2> <slug3>` (also writes
   `videos/AAD_Vote_<YYYY-MM-DD>_story.jpg`). Look at a frame from each card and the end card. Commit, push, check URLs.
4. Buffer, TikTok and Instagram only, customScheduled Friday 19:00 (the vote; YouTube keeps its daily story):
   - Caption: "Which story should Gogo tell in FULL? 🔥 Comment 1, 2 or 3! 1. <title> 2. <title> 3. <title>" +
     #africaafterdark #africanfolklore #africanmyths (YouTube title: "Which story should Gogo tell in full? 🔥 Vote!").
   - Instagram Story: the _story.jpg image, metadata.instagram type story, schedulingType notification (Brandon posts it
     himself from Buffer's reminder so he can add the poll sticker 1/2/3 in the empty lower half).
5. Append to votes.md: date | slug1, slug2, slug3 | (winner pending) |. Commit, push.
6. Message Brandon: the three options and why they were picked (scores), that the vote posts at 19:00, that the Story
   reminder needs the poll sticker, and: "On Sunday, tell me the winner and I'll make the full-length version."

## LONG VIDEO (on request, after Brandon reports a vote winner)
Write a 6 to 8 minute version (1,000 to 1,250 words; fits the ElevenLabs Starter budget) of the winning story for a general audience, richer detail and
more scenes than the Short, in Gogo's voice, hook-first. About 30 scenes, one image each, 16:9 horizontal prompts
(same style line but "Horizontal 16:9"). Voice in chunks of up to ~4,000 characters with the same voice settings,
joined with ffmpeg. Build with `python3 system/build_short.py --job jobs/<slug>_long --wide` (makes `long.mp4`, 1920x1080, no
_hook version; Gogo's vertical intro/outro sit centred on a blurred background). Copy to `videos/AAD_<Slug>_Long.mp4`. Publish on YouTube only, type regularVideo, madeForKids false, on Sunday 17:00 SAST (the day after Brandon reports the winner), title "<Story>: The Full Legend 🔥 | African Folklore | Africa After Dark", with chapters.
Update votes.md with the file name.
