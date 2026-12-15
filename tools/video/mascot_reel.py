#!/usr/bin/env python3
"""urbook talking mascot reel – Poppy (holidays) and Alfie (parking/transfers).

Makes a 1080x1920 30 fps Reel/TikTok: REAL photos behind (slow zoom, one per line),
the speaking elephant big and talking (mouth follows the voice, blinks, bobs),
the other one smaller, captions in the safe zone, music bed and an end card.

Usage:
  python3 tools/video/mascot_reel.py script.json out.mp4

script.json:
{
  "lines": [ {"who": "poppy", "say": "Planning next year's holiday?", "bg": "backgrounds/airport/pexels-2833379.jpg"}, ... ],
  "end":   {"title": "urbooktravel.com", "sub": "UK, Europe, Nepal, Sri Lanka & India", "code": "URFIRST10 · £10 off your first booking"},
  "music": "audio/airport-calm.m4a"          (optional, from audio/)
}
- who: "poppy" (female, holidays) or "alfie" (male, parking + transfers). Old names nila/giri still work. Only the mascots in the lines appear.
- say: what is spoken AND shown as captions. Short lines (≤ 14 words). Honest facts only.
- bg: a real photo from this repo (backgrounds/, holiday/photos/, parking/photos/ …). Optional per line.
- "voice": optional per line, path to a recorded or vidIQ voiceover (wav/mp3/m4a) to use instead of the
  built-in voice – the lip-sync follows whatever audio is given.

Voices: Kokoro-82M (Apache-2.0) British voices – Poppy = bf_emma, Alfie = bm_george (same engine as setup.sh step 6;
model files from GitHub releases into models/kokoro/, never committed).
Run from the repo root after `bash tools/video/setup.sh`. Also needs: pip install cairosvg pillow (setup installs them).
"""
import json, os, subprocess, sys, tarfile, tempfile, urllib.request, wave, math
import numpy as np, cv2, cairosvg
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
NAVY, ORANGE, AMBER = '#0E2A47', '#F5821F', '#FFB020'
ROOT = os.getcwd()
CACHE = os.path.expanduser('~/.cache/urbook-mascot')
VOICES = {  # Kokoro British voices
    'poppy': ('bf_emma', 1.0),    # warm British female
    'alfie': ('bm_george', 1.0),  # friendly British male
}
FONT_URL = None  # fonts come from npm @expo-google-fonts/manrope (OFL), see ensure_font()

# ---------------------------------------------------------------- mascot drawing (Option B, sticker style)
def elephant(who, mouth=0.0, blink=False):
    body, inner, shade, stroke, sw = '#B7C1CD', '#F2C3B8', '#A3AEBB', NAVY, 5
    st = f'stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"'
    s = []
    s.append(f'<ellipse cx="70" cy="128" rx="62" ry="74" fill="{body}" {st}/>')
    s.append(f'<ellipse cx="230" cy="128" rx="62" ry="74" fill="{body}" {st}/>')
    s.append(f'<ellipse cx="78" cy="132" rx="40" ry="50" fill="{inner}"/>')
    s.append(f'<ellipse cx="222" cy="132" rx="40" ry="50" fill="{inner}"/>')
    s.append(f'<rect x="104" y="270" width="38" height="54" rx="16" fill="{shade}" {st}/>')
    s.append(f'<rect x="158" y="270" width="38" height="54" rx="16" fill="{shade}" {st}/>')
    s.append(f'<ellipse cx="150" cy="252" rx="72" ry="58" fill="{body}" {st}/>')
    for x in (112, 123, 134, 166, 177, 188):
        s.append(f'<ellipse cx="{x}" cy="320" rx="4.5" ry="3" fill="#F4F1EC"/>')
    if who == 'alfie':
        s.append(f'<path d="M86 236 Q150 205 214 236 L214 262 Q150 292 86 262 Z" fill="{NAVY}"/>')
        s.append(f'<path d="M180 222 Q205 230 214 240 L214 262 Q200 270 184 276 Z" fill="{AMBER}"/>')
        s.append(f'<text x="128" y="258" font-family="Manrope, sans-serif" font-weight="800" font-size="14" fill="#fff">ur<tspan fill="{AMBER}">book</tspan></text>')
    s.append(f'<ellipse cx="150" cy="128" rx="76" ry="70" fill="{body}" {st}/>')
    # mouth (to the right of the trunk base) – drawn before the trunk so the trunk overlaps it
    if mouth < 0.08:
        s.append(f'<path d="M156 172 q14 12 30 -2" stroke="{NAVY}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    else:
        ry = 4 + 13 * mouth
        s.append(f'<ellipse cx="172" cy="{176 + ry * 0.35:.1f}" rx="{13 + 3 * mouth:.1f}" ry="{ry:.1f}" fill="#3A1D2B" stroke="{NAVY}" stroke-width="3.5"/>')
        s.append(f'<ellipse cx="174" cy="{176 + ry * 0.9:.1f}" rx="{8 + 2 * mouth:.1f}" ry="{max(2, ry * 0.38):.1f}" fill="#E9727E"/>')
    s.append(f'<path d="M140 150 Q128 222 168 234 Q196 240 200 212" fill="none" stroke="{stroke}" stroke-width="{28 + 2 * sw}" stroke-linecap="round"/>')
    s.append(f'<path d="M140 150 Q128 222 168 234 Q196 240 200 212" fill="none" stroke="{body}" stroke-width="28" stroke-linecap="round"/>')
    s.append(f'<path d="M136 196 q8 3 16 0 M140 212 q8 3 16 0" stroke="{shade}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".7"/>')
    s.append('<ellipse cx="104" cy="150" rx="14" ry="9" fill="#F7A6A0" opacity=".55"/>')
    s.append('<ellipse cx="196" cy="150" rx="14" ry="9" fill="#F7A6A0" opacity=".55"/>')
    for x in (122, 178):
        if blink:
            s.append(f'<path d="M{x-10} 121 q10 7 20 0" stroke="#1C2733" stroke-width="4" fill="none" stroke-linecap="round"/>')
        else:
            s.append(f'<ellipse cx="{x}" cy="120" rx="10" ry="12" fill="#1C2733"/><circle cx="{x+3}" cy="115" r="3.5" fill="#fff"/>')
    s.append('<path d="M112 98 q10 -8 20 -2 M168 96 q10 -6 20 2" stroke="#1C2733" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    if who == 'poppy':
        s.append('<path d="M111 111 l-6 -4 M189 111 l6 -4" stroke="#1C2733" stroke-width="3" stroke-linecap="round"/>')
        s.append(f'<path d="M92 186 Q150 214 208 186 L210 202 Q150 232 90 202 Z" fill="{ORANGE}"/>')
        s.append(f'<path d="M176 206 L196 250 L180 252 L166 212 Z" fill="{ORANGE}"/><path d="M178 214 L192 248" stroke="{AMBER}" stroke-width="3"/>')
        s.append(f'<g transform="translate(46 78)"><circle r="7" cx="0" cy="-9" fill="{AMBER}"/><circle r="7" cx="9" cy="0" fill="{AMBER}"/><circle r="7" cx="0" cy="9" fill="{AMBER}"/><circle r="7" cx="-9" cy="0" fill="{AMBER}"/><circle r="5" fill="{ORANGE}"/></g>')
        s.append(f'<rect x="226" y="236" width="56" height="72" rx="10" fill="{NAVY}"/><path d="M242 236 v-14 h24 v14" fill="none" stroke="{NAVY}" stroke-width="6"/><rect x="226" y="262" width="56" height="9" fill="{ORANGE}"/><circle cx="236" cy="312" r="5" fill="#1C2733"/><circle cx="272" cy="312" r="5" fill="#1C2733"/>')
    else:
        s.append(f'<path d="M84 96 Q90 40 150 36 Q210 40 216 96 Z" fill="{NAVY}"/>')
        s.append(f'<path d="M78 94 Q150 76 222 94 Q224 106 216 108 Q150 92 84 108 Q76 106 78 94 Z" fill="{ORANGE}"/>')
        s.append(f'<text x="122" y="74" font-family="Manrope, sans-serif" font-weight="800" font-size="16" fill="#fff">ur<tspan fill="{AMBER}">book</tspan></text>')
        s.append(f'<g transform="translate(200 206) rotate(25)"><rect x="-3" y="0" width="6" height="22" rx="2" fill="#C9CED6"/><rect x="-11" y="-20" width="22" height="22" rx="7" fill="#1C2733"/><circle cx="0" cy="-9" r="3" fill="{AMBER}"/></g>')
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 340">' + ''.join(s) + '</svg>'

MOUTHS = [0, .3, .55, .8, 1.0]
MH = 560  # mascot height when speaking

def sprites(who):
    out = {}
    for mi, m in enumerate(MOUTHS):
        for b in (False, True):
            png = cairosvg.svg2png(bytestring=elephant(who, m, b).encode(), output_height=MH, output_width=round(MH * 300 / 340))
            out[(mi, b)] = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)  # BGRA
    return out

# ---------------------------------------------------------------- assets
KOKORO_FILES = ('kokoro-v1.0.onnx', 'voices-v1.0.bin')
_kokoro = None
def kokoro():
    """Kokoro-82M (Apache-2.0), the toolkit's voice engine (setup.sh step 6)."""
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        for d in (os.path.join(ROOT, 'models', 'kokoro'), os.path.expanduser('~/models/kokoro'), '/home/claude/models/kokoro'):
            if all(os.path.exists(os.path.join(d, f)) for f in KOKORO_FILES): break
        else:
            d = os.path.join(ROOT, 'models', 'kokoro'); os.makedirs(d, exist_ok=True)
            for f in KOKORO_FILES:
                urllib.request.urlretrieve(f'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/{f}', os.path.join(d, f))
        _kokoro = Kokoro(os.path.join(d, KOKORO_FILES[0]), os.path.join(d, KOKORO_FILES[1]))
    return _kokoro

def ensure_font(weight='800ExtraBold'):
    p = os.path.join(CACHE, f'Manrope_{weight}.ttf')
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        subprocess.run(['npm', 'pack', '@expo-google-fonts/manrope', '-q', '--pack-destination', CACHE], check=True, capture_output=True)
        tgz = [f for f in os.listdir(CACHE) if f.startswith('expo-google-fonts-manrope') and f.endswith('.tgz')][0]
        with tarfile.open(os.path.join(CACHE, tgz)) as t:
            for m in t.getmembers():
                if m.name.endswith('.ttf'):
                    m.name = os.path.basename(m.name); t.extract(m, CACHE, filter='data')
    return p

def tts(who, text, out_wav):
    import soundfile as sf
    voice, speed = VOICES[who]
    audio, sr = kokoro().create(text, voice=voice, speed=speed, lang='en-gb')
    sf.write(out_wav, audio, sr)

def to_wav16(src, dst):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-ac', '1', '-ar', '22050', dst], check=True)

def read_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return a, w.getframerate()

def cover(img, w, h):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    img = cv2.resize(img, (math.ceil(iw * s), math.ceil(ih * s)), interpolation=cv2.INTER_AREA)
    y, x = (img.shape[0] - h) // 2, (img.shape[1] - w) // 2
    return img[y:y + h, x:x + w]

def blend(dst, src, x, y):
    """alpha-blend BGRA src onto BGR dst at x,y (clipped)."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x0 >= x1 or y0 >= y1: return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[:, :, 3:4].astype(np.uint16)
    d = dst[y0:y1, x0:x1]
    d[:] = ((s[:, :, :3].astype(np.uint16) * a + d.astype(np.uint16) * (255 - a)) // 255).astype(np.uint8)

# ---------------------------------------------------------------- text cards (PIL, cached)
_font_cache = {}
def font(size, weight='800ExtraBold'):
    k = (size, weight)
    if k not in _font_cache: _font_cache[k] = ImageFont.truetype(ensure_font(weight), size)
    return _font_cache[k]

def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if f.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def rgba(hexc, a=255):
    h = hexc.lstrip('#'); return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

def caption_card(name, text):
    f = font(62); fn = font(30)
    lines = wrap(text, f, 760)
    lh = 76
    bw = max(int(f.getlength(l)) for l in lines) + 80
    bh = lh * len(lines) + 56
    img = Image.new('RGBA', (bw, bh + 58), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pill_w = int(fn.getlength(name.upper())) + 44
    d.rounded_rectangle([0, 0, pill_w, 50], 25, fill=rgba(ORANGE if name == 'Poppy' else AMBER))
    d.text((22, 7), name.upper(), font=fn, fill=rgba(NAVY))
    d.rounded_rectangle([0, 58, bw, 58 + bh], 30, fill=rgba(NAVY, 232))
    for i, l in enumerate(lines):
        d.text((40, 58 + 26 + i * lh), l, font=f, fill=(255, 255, 255, 255))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)

def end_card(end):
    img = Image.new('RGBA', (W, H), rgba(NAVY, 242))
    d = ImageDraw.Draw(img)
    logo_p = os.path.join(ROOT, 'tools', 'urbook-logo.png')
    y = 470
    if os.path.exists(logo_p):
        lg = Image.open(logo_p).convert('RGBA'); s = 620 / lg.width
        lg = lg.resize((620, int(lg.height * s))); img.alpha_composite(lg, ((W - 620) // 2, 330)); y = 330 + lg.height + 70
    for txt, sz, col, wt in ((end.get('title', ''), 80, '#FFFFFF', '800ExtraBold'), (end.get('sub', ''), 44, '#E8EEF5', '600SemiBold')):
        if not txt: continue
        f = font(sz, wt)
        for l in wrap(txt, f, 880):
            d.text(((W - f.getlength(l)) / 2, y), l, font=f, fill=rgba(col)); y += int(sz * 1.3)
        y += 30
    if end.get('code'):
        f = font(44); tw = f.getlength(end['code'])
        x0 = (W - tw) / 2 - 40
        d.rounded_rectangle([x0, y + 10, x0 + tw + 80, y + 100], 28, fill=rgba(ORANGE))
        d.text((x0 + 40, y + 28), end['code'], font=f, fill=rgba(NAVY))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)

# ---------------------------------------------------------------- main
def main(spec_p, out_p):
    spec = json.load(open(spec_p))
    lines = spec['lines']
    for l in lines: l['who'] = {'nila': 'poppy', 'giri': 'alfie'}.get(l['who'], l['who'])
    who_set = [w for w in ('poppy', 'alfie') if any(l['who'] == w for l in lines)]
    tmp = tempfile.mkdtemp(prefix='mreel-')
    GAP, LEAD, ENDS = 0.25, 0.5, 2.8
    # 1) voice per line
    segs, t = [], LEAD
    for i, l in enumerate(lines):
        wav = os.path.join(tmp, f'l{i}.wav')
        if l.get('voice'):
            to_wav16(os.path.join(ROOT, l['voice']), wav)
        else:
            raw = os.path.join(tmp, f'r{i}.wav'); tts(l['who'], l['say'], raw); to_wav16(raw, wav)
        a, sr = read_wav(wav)
        dur = len(a) / sr
        segs.append(dict(i=i, who=l['who'], t0=t, t1=t + dur, a=a, sr=sr, wav=wav))
        t += dur + GAP
    talk_end = t
    total = talk_end + ENDS
    nfr = int(math.ceil(total * FPS))
    # 2) voice track
    vo = os.path.join(tmp, 'vo.wav')
    inputs, filt = [], []
    for k, s in enumerate(segs):
        inputs += ['-i', s['wav']]; filt.append(f'[{k}]adelay={int(s["t0"]*1000)}:all=1,volume=1.4[d{k}]')
    filt.append(''.join(f'[d{k}]' for k in range(len(segs))) + f'amix=inputs={len(segs)}:normalize=0,apad=whole_dur={total:.2f}[v]')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', ';'.join(filt), '-map', '[v]', '-ar', '44100', vo], check=True)
    # mouth level per frame per speaker
    level = {w: np.zeros(nfr) for w in who_set}
    for s in segs:
        a, sr = s['a'], s['sr']
        f0 = int(s['t0'] * FPS)
        for k in range(int((s['t1'] - s['t0']) * FPS) + 1):
            chunk = a[int(k * sr / FPS): int((k + 1) * sr / FPS)]
            if len(chunk) and f0 + k < nfr:
                level[s['who']][f0 + k] = math.sqrt(float(np.mean(chunk ** 2)))
    for w in who_set:
        lv = level[w]; pk = np.percentile(lv[lv > 0], 90) if (lv > 0).any() else 1
        lv = np.clip(lv / (pk + 1e-6), 0, 1)
        sm = np.copy(lv)
        for k in range(1, nfr): sm[k] = max(lv[k], sm[k - 1] * 0.55)  # quick attack, soft release
        level[w] = sm
    # 3) art
    spr = {w: sprites(w) for w in who_set}
    bgs = {}
    def bg_for(i):
        p = lines[i].get('bg') or next((l.get('bg') for l in lines if l.get('bg')), None)
        if p not in bgs:
            if p:
                img = cv2.imread(os.path.join(ROOT, p))
                if img is None: raise SystemExit(f'cannot read background {p}')
                big = cover(img, int(W * 1.12), int(H * 1.12))
            else:
                big = np.full((int(H * 1.12), int(W * 1.12), 3), (71, 42, 14), np.uint8)
            bgs[p] = big
        return bgs[p]
    caps = [caption_card(l['who'].capitalize(), l['say']) for l in lines]
    endc = end_card(spec.get('end', {}))
    shade = np.zeros((H, W, 4), np.uint8)  # bottom + top gradient for legibility
    for y in range(H):
        a = max(0, (y - 1150) / 770) * 170 if y > 1150 else max(0, (520 - y) / 520) * 110
        shade[y, :, 3] = int(a)
    shade[:, :, :3] = (40, 20, 8)
    # positions: speaking mascot full size, the other 62 %
    anchor = {'poppy': 280, 'alfie': 720} if len(who_set) == 2 else {who_set[0]: 420}
    FEET = 1450

    def seg_at(t):
        for s in segs:
            if s['t0'] - GAP / 2 <= t < s['t1'] + GAP / 2: return s
        return segs[-1] if t >= segs[-1]['t1'] else segs[0]

    cur_scale = {w: 1.0 for w in who_set}
    if os.environ.get('MREEL_STILLS'): enc = None
    else: enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', vo] + (['-stream_loop', '-1', '-i', os.path.join(ROOT, spec['music'])] if spec.get('music') else []) +
                           ['-filter_complex', ('[2:a]volume=0.12,afade=t=out:st=%.2f:d=1.2[m];[1:a][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.85[a]' % (total - 1.3)) if spec.get('music') else '[1:a]alimiter=limit=0.85[a]',
                            '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '160k', '-t', f'{total:.2f}', '-movflags', '+faststart', out_p + '.part.mp4'], stdin=subprocess.PIPE)
    stills = [float(x) for x in os.environ.get('MREEL_STILLS', '').split(',') if x]
    frames = [int(x * FPS) for x in stills] if stills else range(nfr)
    for f in frames:
        t = f / FPS
        s = seg_at(min(t, talk_end - 0.01))
        # background: one photo per line, slow zoom, 0.4 s crossfade at line changes
        def bgframe(i, tt):
            big = bg_for(i); z = 1.0 + 0.06 * min(1, tt / 6)
            bh, bw = big.shape[:2]
            cw, ch = int(bw / z), int(bh / z)
            x0, y0 = (bw - cw) // 2, (bh - ch) // 2
            return cv2.resize(big[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)
        i = s['i']
        frame = bgframe(i, t - s['t0'] + 1)
        if i > 0 and t - segs[i]['t0'] + GAP / 2 < 0.4 and (lines[i].get('bg') != lines[i - 1].get('bg')):
            k = max(0.0, (t - segs[i]['t0'] + GAP / 2) / 0.4)
            frame = cv2.addWeighted(bgframe(i - 1, t - segs[i - 1]['t0'] + 1), 1 - k, frame, k, 0)
        blend(frame, shade, 0, 0)
        # mascots (listener first, speaker on top)
        order = sorted(who_set, key=lambda w: w == s['who'])
        for w in order:
            # deterministic size: speaker grows to 100 %, listener shrinks to 70 % over 0.25 s
            prev = segs[s['i'] - 1]['who'] if s['i'] > 0 else s['who']
            k = min(1.0, max(0.0, (t - s['t0'] + GAP / 2) / 0.25))
            if len(who_set) == 1: sc = 1.0
            elif w == s['who']: sc = 1.0 if prev == w else 0.7 + 0.3 * k
            else: sc = 1.0 - 0.3 * k if prev == w else 0.7
            lv = level[w][f] if w == s['who'] else 0
            mi = int(round(lv * (len(MOUTHS) - 1)))
            bl = ((f + (0 if w == 'poppy' else 47)) % 110) < 4
            img = spr[w][(mi, bl)]
            if abs(sc - 1) > 0.01:
                img = cv2.resize(img, (int(img.shape[1] * sc), int(img.shape[0] * sc)), interpolation=cv2.INTER_AREA)
            bob = int(10 * math.sin(t * 7.5) * (lv > 0.05)) if w == s['who'] else int(4 * math.sin(t * 2 + 1))
            blend(frame, img, anchor[w] - img.shape[1] // 2, FEET - img.shape[0] + bob)
        # caption (top safe zone, y 250+, keeps right 200 px clear)
        if t < talk_end:
            c = caps[i]; pop = min(1.0, (t - s['t0'] + GAP / 2) / 0.18)
            if pop < 1: c = cv2.resize(c, (max(1, int(c.shape[1] * (0.9 + 0.1 * pop))), max(1, int(c.shape[0] * (0.9 + 0.1 * pop)))))
            blend(frame, c, 60, 250)
        # end card fades in
        if t >= talk_end:
            k = min(1.0, (t - talk_end) / 0.35)
            e = endc.copy(); e[:, :, 3] = (e[:, :, 3].astype(np.float32) * k).astype(np.uint8)
            blend(frame, e, 0, 0)
        if stills:
            cv2.imwrite(f'{out_p}.{t:.1f}.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85]); continue
        enc.stdin.write(frame.tobytes())
    if enc is None: print('stills written'); return
    enc.stdin.close()
    if enc.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(out_p + '.part.mp4', out_p)
    print(f'{out_p}  {total:.1f}s  lines={len(lines)}')

if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
