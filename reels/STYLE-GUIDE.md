# urbook reel style guide (29 Nov 2026)

Written from our own Instagram results (Metricool, 29 reels, 17 Sep – 28 Nov 2026), as Shan asked on 29 Nov
("a written style guide from our own best reels"). The social agent and Claude follow it for every reel, together
with `SOCIAL-PROCESS.md` (process, voices, music) and the `ig-reel` skill (hooks, captions, claims).
Re-check it monthly: replace the numbers below with the newest 30 reels and keep what still wins.

## 1. What the numbers say
"Skip" = Instagram's share of viewers who swiped away in the first 3 seconds (lower is better).

| Reel | Style | Views | Skip | Avg watch |
|---|---|---|---|---|
| 26 Nov Scotland 3 days | StoryReel v2: British voice, real photos moving, yellow-word captions | **132** | **58.5%** | 5.8 s |
| 28 Nov Meet & Greet 4am taxi | StoryReel v2 (same) | 90 | **59.8%** | 4.6 s |
| 17 Sep valet "we choose violence" | relatable humour, real footage | 99 | 65.5% | 5.7 s |
| 3 Nov Nepal helicopters | Shan's own clips | 82 | 69.7% | **6.7 s** |
| 14 Oct Self Park "keys in my pocket" | relatable choice, real footage | 33 | 73.9% | **7.1 s** |
| 12 Oct · 5 Nov · 7 Oct · 17 Oct (4 reels) | motion text on navy / text-led slides, long challenge caption | 30–56 | **93–100%** | 1.8–2.8 s |

Our median skip across all 29 reels is 78%. Since the StoryReel v2 look (25 Nov) the two reels made in it are
our two best ever on skip (58–60%), with or near our highest views.

**So:** the look below is the house style. Text-on-colour slides and label openers ("Meet & Greet explained")
are retired – they lost almost everyone in 3 seconds.

## 2. The house look (StoryReel template – already built into `tools/video/remotion/src/index.jsx`)
| Item | Rule |
|---|---|
| Frame | 1080×1920, 30 fps, 15–30 s (never over 45 s) |
| Shots | real footage or real photos with a slow zoom/pan; a **new shot every 2–3 s**; nothing static for over 4 s |
| Hook (frame 1) | white Montserrat 900, 84 px, black 3 px outline, centred in the top third (top 390 px); **max 2 lines on screen** – the Scotland hook ran to 3 lines and still won, but shorter reads faster |
| Captions | white Montserrat 900, 52 px, black 2 px outline, centred just above the bottom safe line; **one line is best, two is the limit**; one `*word*` per line in yellow `#FFD400` (the place, the price or the payoff) |
| Safe zone | nothing above y=230, below y=1440 or in the right 230 px (Instagram/TikTok buttons) – the template does this |
| Logo | small see-through urbook badge top-right inside the safe zone, the whole reel |
| Offer | orange `#F5821F` chip on the last scene only; 2.5–3 s end card: logo, package, price only if it matches the live site, offer, "Book at urbooktravel.com" |
| Voice | a British Kokoro voice, a different voice + music pair from the last reel (table in `SOCIAL-PROCESS.md`); tick the AI-voice label |
| Music | ours or royalty-free, ducked to 12% under the voice |
| Sound effects | (new 29 Nov) a soft pop when each new caption appears and a whoosh into the end card – `tools/video/sfx.py`, added automatically by `make_reel.py`, about 10 dB under the voice; never on Shan's own-voice reels unless asked |
| Loudness | −14 LUFS |

## 3. Words
- Hook types that held best: **"Nobody tells you…"** (secret), **a time + a pain** ("6am Heathrow flight… 4am taxi?"), **a relatable choice** ("valet person or self-park person?"). Name something British.
- Every beat opens something new (day number, "…and a cable car is included", a contrast). Late reveal of the price. Last line echoes the hook (loop).
- Captions show the words on screen, short; the voice can say a little more.
- Instagram caption: line 1 (first 125 characters) is the hook's idea in plain words – our two best reels both open with the place/problem, not a greeting or the challenge block. Keep the challenge + T&Cs below the value lines.

## 4. Before every reel is queued (new 29 Nov)
`make_reel.py` now ends with the **storyboard check** (`tools/video/storyboard.py`): one picture with a frame from every
beat, the text areas in yellow, any face in red, and PASS / WARN / FAIL lines (text over a face, too much text,
length, loudness, hook in frame 1, slow beats). **A FAIL is fixed and the reel rendered again before it goes to
Metricool.** The storyboard image goes with the owner message so Shan sees the whole reel at a glance.

## 5. What to test next (one change at a time, judged on skip + avg watch)
1. Moving footage in frame 1 (Shan's clips) vs a zooming photo – skip is still ~59%; motion from frame 1 may cut it.
2. 2-line hook vs 3-line hook.
3. With vs without the new sound effects (first 4 reels with, compare to 26/28 Nov).
