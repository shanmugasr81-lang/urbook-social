#!/usr/bin/env python3
"""urbook family reel – Alfie (dad, parking + transfers), Poppy (mum, holidays) and Bea (baby).

The three stand together (brand/mascots/urbook-family.png) over REAL photos; only the speaker's
mouth moves with the voice (gentle, not cartoon-bouncy). Same captions, end card, music and
voices engine as mascot_reel.py. 1080x1920, 30 fps.

Usage (repo root, after bash tools/video/setup.sh):
  python3 tools/video/family_reel.py script.json out.mp4

script.json:
{
  "lines": [ {"who": "poppy", "say": "Planning next year's holiday?", "bg": "backgrounds/airport/pexels-16562841.jpg"}, ... ],
  "end":   {"title": "urbooktravel.com", "sub": "...", "code": "URFIRST10 · £10 off first booking"},
  "music": "audio/airport-calm.m4a"
}
who: "alfie" | "poppy" | "bea".
Optional per line "clip": a walking/moving video of the family (e.g. brand/mascots/clips/walk-airport.mp4). That line then shows
the clip full-screen (the speaker's voice plays over it as narration, captions as usual) instead of the still family on a photo. Optional per line "voice": a recorded/vidIQ audio file instead of the built-in voice.
Voices (Kokoro, Apache-2.0): Alfie bm_george, Poppy bf_emma, Bea bf_lily raised in pitch.
Preview frames only: MREEL_STILLS=1,5,9 python3 tools/video/family_reel.py script.json /tmp/x.mp4
"""
import importlib.util, json, math, os, subprocess, sys, tempfile
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('mascot_reel', os.path.join(HERE, 'mascot_reel.py'))
M = importlib.util.module_from_spec(_s); _s.loader.exec_module(M)
W, H, FPS, ROOT = M.W, M.H, M.FPS, M.ROOT

VOICES = {'alfie': ('bm_george', 1.0, 1.0), 'poppy': ('bf_emma', 1.0, 1.0), 'bea': ('bf_lily', 1.05, 1.16)}  # voice, speed, pitch
NAMES = {'alfie': 'Alfie', 'poppy': 'Poppy', 'bea': 'Bea'}
PILL = {'alfie': M.AMBER, 'poppy': M.ORANGE, 'bea': '#F7A6C4'}
GROUP_W, FEET = 940, 1500

def tts(who, text, out_wav, tmp):
    import soundfile as sf
    voice, speed, pitch = VOICES[who]
    a, sr = M.kokoro().create(text, voice=voice, speed=speed, lang='en-gb')
    raw = os.path.join(tmp, os.path.basename(out_wav) + '.raw.wav'); sf.write(raw, a, sr)
    af = f'asetrate={int(sr * pitch)},aresample={sr},atempo={1 / pitch:.4f}' if pitch != 1 else 'anull'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-af', af, '-ac', '1', '-ar', '22050', out_wav], check=True)

def caption_card(who, text):
    c = M.caption_card(NAMES[who], text)
    if who in PILL:  # recolour the name pill
        f = M.font(30); pw = int(f.getlength(NAMES[who].upper())) + 44
        from PIL import Image, ImageDraw
        img = Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGRA2RGBA)); d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, pw, 50], 25, fill=M.rgba(PILL[who])); d.text((22, 7), NAMES[who].upper(), font=f, fill=M.rgba(M.NAVY))
        c = cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)
    return c

def jaw(img, cx, cy, d, S):
    """open the mouth at (cx,cy) by d px: stretch the mouth, push the chin down, fade out around it."""
    if d < 0.3: return img
    rx, top, lip, low = 30 * S, 7 * S, 11 * S, 42 * S
    x0, x1, y0, y1 = int(cx - rx), int(cx + rx), int(cy - top), int(cy + low)
    roi = img[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    wx = 0.5 + 0.5 * np.cos(np.clip((xx - cx) / rx, -1, 1) * math.pi)
    dy = yy - cy
    wy = np.where(dy < lip, np.clip((dy + top) / (top + lip), 0, 1), np.clip(1 - (dy - lip) / (low - lip), 0, 1))
    mapy = (yy - d * wx * wy - y0).astype(np.float32); mapx = (xx - x0).astype(np.float32)
    out = img.copy()
    out[y0:y1, x0:x1] = cv2.remap(roi, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out

def main(spec_p, out_p):
    spec = json.load(open(spec_p)); lines = spec['lines']
    fam = json.load(open(os.path.join(ROOT, 'brand/mascots/urbook-family.json')))
    grp = cv2.imread(os.path.join(ROOT, fam['image']), cv2.IMREAD_UNCHANGED)
    S = GROUP_W / grp.shape[1]
    grp = cv2.resize(grp, (GROUP_W, int(grp.shape[0] * S)), interpolation=cv2.INTER_CUBIC)
    gx, gy = (W - GROUP_W) // 2 - 20, FEET - grp.shape[0]
    mouths = {k: (v[0] * S, v[1] * S) for k, v in fam['mouths'].items()}
    tmp = tempfile.mkdtemp(prefix='freel-')
    GAP, LEAD, ENDS = 0.3, 0.5, 2.8
    segs, t = [], LEAD
    for i, l in enumerate(lines):
        wav = os.path.join(tmp, f'l{i}.wav')
        if l.get('voice'): M.to_wav16(os.path.join(ROOT, l['voice']), wav)
        else: tts(l['who'], l['say'], wav, tmp)
        a, sr = M.read_wav(wav); dur = len(a) / sr
        segs.append(dict(i=i, who=l['who'], t0=t, t1=t + dur, a=a, sr=sr, wav=wav)); t += dur + GAP
    talk_end = t; total = talk_end + ENDS; nfr = int(math.ceil(total * FPS))
    vo = os.path.join(tmp, 'vo.wav'); ins, flt = [], []
    for k, s in enumerate(segs):
        ins += ['-i', s['wav']]; flt.append(f'[{k}]adelay={int(s["t0"]*1000)}:all=1,volume=1.4[d{k}]')
    flt.append(''.join(f'[d{k}]' for k in range(len(segs))) + f'amix=inputs={len(segs)}:normalize=0,apad=whole_dur={total:.2f}[v]')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', ';'.join(flt), '-map', '[v]', '-ar', '44100', vo], check=True)
    # mouth opening per frame (smoothed, soft)
    lvl = np.zeros(nfr); spk = [None] * nfr
    for s in segs:
        a, sr = s['a'], s['sr']; f0 = int(s['t0'] * FPS)
        for k in range(int((s['t1'] - s['t0']) * FPS) + 1):
            ch = a[int(k * sr / FPS): int((k + 1) * sr / FPS)]
            if len(ch) and f0 + k < nfr: lvl[f0 + k] = math.sqrt(float(np.mean(ch ** 2))); spk[f0 + k] = s['who']
    pk = np.percentile(lvl[lvl > 0], 90) if (lvl > 0).any() else 1
    lvl = np.clip(lvl / (pk + 1e-6), 0, 1)
    for k in range(1, nfr): lvl[k] = max(lvl[k] * 0.8 + lvl[k - 1] * 0.2, lvl[k - 1] * 0.6)
    bgs = {}
    def bg_for(i):
        p = lines[i].get('bg') or next((l.get('bg') for l in lines if l.get('bg')), None)
        if p not in bgs:
            img = cv2.imread(os.path.join(ROOT, p)) if p else None
            if p and img is None: raise SystemExit(f'cannot read background {p}')
            bgs[p] = M.cover(img, int(W * 1.12), int(H * 1.12)) if p else np.full((int(H * 1.12), int(W * 1.12), 3), (71, 42, 14), np.uint8)
        return bgs[p]
    def bgframe(i, tt):
        big = bg_for(i); z = 1.0 + 0.06 * min(1, tt / 6); bh, bw = big.shape[:2]
        cw, ch = int(bw / z), int(bh / z); x0, y0 = (bw - cw) // 2, (bh - ch) // 2
        return cv2.resize(big[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LINEAR)
    clips = {}
    def clip_frame(path, tt):
        if path not in clips:
            cap = cv2.VideoCapture(os.path.join(ROOT, path)); fr = []
            while True:
                ok, im = cap.read()
                if not ok: break
                fr.append(M.cover(im, W, H))
            if not fr: raise SystemExit(f'cannot read clip {path}')
            clips[path] = (fr, cap.get(cv2.CAP_PROP_FPS) or 24)
        fr, cfps = clips[path]
        return fr[min(len(fr) - 1, int(max(0.0, tt) * cfps))].copy()
    caps = [caption_card(l['who'], l['say']) for l in lines]
    endc = M.end_card(spec.get('end', {}))
    shade = np.zeros((H, W, 4), np.uint8); shade[:, :, :3] = (40, 20, 8)
    for y in range(H): shade[y, :, 3] = int(max(0, (y - 1150) / 770) * 170 if y > 1150 else max(0, (520 - y) / 520) * 110)
    # soft floor shadow under the family
    floor = np.zeros((90, GROUP_W, 4), np.uint8); cv2.ellipse(floor, (GROUP_W // 2, 45), (GROUP_W // 2 - 40, 30), 0, 0, 360, (10, 10, 10, 110), -1)
    floor = cv2.GaussianBlur(floor, (0, 0), 14)
    def seg_at(t):
        for s in segs:
            if s['t0'] - GAP / 2 <= t < s['t1'] + GAP / 2: return s
        return segs[-1] if t >= segs[-1]['t1'] else segs[0]
    stills = [float(x) for x in os.environ.get('MREEL_STILLS', '').split(',') if x]
    enc = None
    if not stills:
        mus = spec.get('music')
        enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', vo]
            + (['-stream_loop', '-1', '-i', os.path.join(ROOT, mus)] if mus else [])
            + ['-filter_complex', (f'[2:a]volume=0.12,afade=t=out:st={total-1.3:.2f}:d=1.2[m];[1:a][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.85[a]') if mus else '[1:a]alimiter=limit=0.85[a]',
               '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '160k', '-t', f'{total:.2f}', '-movflags', '+faststart', out_p + '.part.mp4'], stdin=subprocess.PIPE)
    for f in ([int(x * FPS) for x in stills] or range(nfr)):
        t = f / FPS; s = seg_at(min(t, talk_end - 0.01)); i = s['i']
        clip = lines[i].get('clip')
        frame = clip_frame(clip, t - s['t0'] + GAP / 2) if clip else bgframe(i, t - s['t0'] + 1)
        if not clip and i > 0 and t - segs[i]['t0'] + GAP / 2 < 0.4 and lines[i].get('bg') != lines[i - 1].get('bg'):
            k = max(0.0, (t - segs[i]['t0'] + GAP / 2) / 0.4)
            frame = cv2.addWeighted(bgframe(i - 1, t - segs[i - 1]['t0'] + 1), 1 - k, frame, k, 0)
        M.blend(frame, shade, 0, 0)
        g = grp
        if not clip:
          if spk[f] in mouths and lvl[f] > 0.05:
            cx, cy = mouths[spk[f]]; g = jaw(grp, cx, cy, 6.5 * S * lvl[f], S)
          breathe = int(round(2 * math.sin(t * 1.7)))
          M.blend(frame, floor, gx, FEET - 50)
          M.blend(frame, g, gx, gy + breathe)
        if t < talk_end:
            c = caps[i]; pop = min(1.0, (t - s['t0'] + GAP / 2) / 0.18)
            if pop < 1: c = cv2.resize(c, (max(1, int(c.shape[1] * (0.9 + 0.1 * pop))), max(1, int(c.shape[0] * (0.9 + 0.1 * pop)))))
            M.blend(frame, c, 60, 250)
        else:
            k = min(1.0, (t - talk_end) / 0.35); e = endc.copy(); e[:, :, 3] = (e[:, :, 3].astype(np.float32) * k).astype(np.uint8)
            M.blend(frame, e, 0, 0)
        if stills: cv2.imwrite(f'{out_p}.{t:.1f}.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 88]); continue
        enc.stdin.write(frame.tobytes())
    if enc is None: print('stills written'); return
    enc.stdin.close()
    if enc.wait() != 0: raise SystemExit('ffmpeg failed')
    os.replace(out_p + '.part.mp4', out_p); print(f'{out_p}  {total:.1f}s  lines={len(lines)}')

if __name__ == '__main__':
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
