#!/usr/bin/env python3
"""urbook reel storyboard + pre-post check (29 Nov 2026, Shan: 'a storyboard check before posting').

  python3 tools/video/storyboard.py <reel.mp4> <props.json | reel.srt> [--out <dir>]

Makes <name>-storyboard.jpg (one frame from the middle of every beat, numbered, with the on-screen
text, the caption area drawn in yellow and any face found drawn in red) and <name>-storyboard.json,
and prints PASS / WARN / FAIL lines. Exit code 1 when anything FAILs – fix it and render again
before the reel is queued in Metricool. The social agent attaches the storyboard image to the
owner message, so Shan can see the whole reel in one picture.

Checks (layout numbers are the StoryReel template's: 1080x1920, safe zone top 230, bottom 480,
right 230, left 60; hook text 84 px at the top third, captions 52 px above the bottom safe line):
  FAIL  text over a face            the caption/hook area overlaps a face in that beat's frame
  FAIL  too much text               more than 3 caption lines (or 3 hook lines) on screen
  FAIL  length                      reel under 15 s or over 45 s
  FAIL  loudness                    not within -15..-13 LUFS (we normalise to -14)
  FAIL  no hook in frame 1          the first beat has no on-screen text
  WARN  slow beat                   a beat longer than 4 s (style guide: a new shot every 2-3 s)
  WARN  long hook                   on-screen hook over 6 words (ig-reel rule; data: hooks that
                                    work can run to 9 when the first 3 words carry it)
  WARN  2+ caption lines            fine, but 1 line reads faster
"""
import json, os, re, subprocess, sys
import numpy as np

W, H = 1080, 1920
SAFE = dict(top=230, bottom=480, right=230, left=60)
TEXT_W = W - SAFE['left'] - SAFE['right']           # 790 px usable width


def lines_for(text, px):
    """rough line count for Montserrat 900 at px size: ~0.56 em per character (measured on the 26 Nov Scotland reel)"""
    t = re.sub(r'\*', '', text or '').strip()
    if not t: return 0
    per = max(1, int(TEXT_W / (px * 0.56)))
    n, cur = 1, 0
    for w in t.split():
        add = len(w) + (1 if cur else 0)
        if cur + add > per: n, cur = n + 1, len(w)
        else: cur += add
    return n


def boxes(beat):
    out = []
    if beat.get('hook'):
        n = lines_for(beat['hook'], 84); top = SAFE['top'] + 160
        out.append(('hook', (SAFE['left'], top, W - SAFE['right'], top + int(n * 84 * 1.12)), n))
    cap = beat.get('caption') or (beat.get('say') if not beat.get('hook') else '')
    if cap:
        n = lines_for(cap, 52); bottom = H - (SAFE['bottom'] + 40)
        out.append(('caption', (SAFE['left'], bottom - int(n * 52 * 1.12), W - SAFE['right'], bottom), n))
    return out


def beats_from(path):
    if path.endswith('.srt'):
        f = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + int(x[6:8]) + int(x[9:]) / 1000
        out = []
        for a, b, txt in re.findall(r'(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})\n(.+?)(?:\n\n|\Z)', open(path).read(), re.S):
            out.append({'start': f(a), 'end': f(b) + 0.05, ('hook' if not out else 'caption'): txt.strip()})
        return out
    spec = json.load(open(path)); t, out = 0.0, []
    for s in spec['scenes']:
        d = float(s.get('seconds') or 0)
        out.append({'start': t, 'end': t + d, 'hook': s.get('hook', ''), 'caption': s.get('caption', ''), 'say': s.get('say', '')})
        t += d
    return out


def frame_at(mp4, t):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', f'{t:.2f}', '-i', mp4, '-frames:v', '1',
                          '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy() if len(raw) == W * H * 3 else None


def probe(mp4):
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4],
                             capture_output=True, text=True).stdout.strip() or 0)
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', e)
    return d, (float(m[-1]) if m else None)


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    import cv2
    mp4, src = sys.argv[1], sys.argv[2]
    outdir = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.dirname(os.path.abspath(mp4))
    name = re.sub(r'\.mp4$', '', os.path.basename(mp4))
    faces = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml'))
    beats = beats_from(src); dur, lufs = probe(mp4); res = []

    def add(level, check, beat, note):
        res.append({'level': level, 'check': check, 'beat': beat, 'note': note})

    if not (15 <= dur <= 45): add('FAIL', 'length', None, f'{dur:.1f}s – keep 15–45 s')
    if lufs is None or not (-15 <= lufs <= -13): add('FAIL', 'loudness', None, f'{lufs} LUFS – normalise to -14')
    if not beats or not (beats[0].get('hook') or beats[0].get('caption')): add('FAIL', 'no hook in frame 1', 1, 'first beat has no on-screen text')
    tiles = []
    for i, b in enumerate(beats, 1):
        mid = (b['start'] + b['end']) / 2; fr = frame_at(mp4, mid)
        if b['end'] - b['start'] > 4.0: add('WARN', 'slow beat', i, f"{b['end'] - b['start']:.1f}s on one shot")
        if b.get('hook') and len(re.sub(r'\*', '', b['hook']).split()) > 6:
            add('WARN', 'long hook', i, f"{len(b['hook'].split())} words on screen")
        bx = boxes(b); fc = []
        if fr is not None:
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            fc = [(x, y, x + w, y + h) for (x, y, w, h) in faces.detectMultiScale(g, 1.1, 6, minSize=(120, 120))]
        for kind, box, n in bx:
            if n > 3: add('FAIL', 'too much text', i, f'{kind} runs to {n} lines')
            elif kind == 'caption' and n >= 2: add('WARN', '2+ caption lines', i, f'{n} lines')
            for f in fc:
                if overlap(box, f): add('FAIL', 'text over a face', i, f'{kind} area covers a face')
        if fr is not None:
            for _, box, _ in bx: cv2.rectangle(fr, box[:2], box[2:], (0, 212, 255), 6)
            for f in fc: cv2.rectangle(fr, f[:2], f[2:], (0, 0, 255), 8)
            for y in (SAFE['top'], H - SAFE['bottom']): cv2.line(fr, (0, y), (W, y), (255, 255, 255), 2)
            t = cv2.resize(fr, (270, 480))
            label = np.full((96, 270, 3), 255, np.uint8)
            txt = re.sub(r'[^\x20-\x7e]', '', re.sub(r'\*', '', b.get('hook') or b.get('caption') or b.get('say') or ''))
            cv2.putText(label, f"#{i}  {b['start']:.1f}-{b['end']:.1f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, .55, (14, 42, 71), 2)
            for k in range(3):
                cv2.putText(label, txt[k * 30:(k + 1) * 30], (6, 46 + k * 20), cv2.FONT_HERSHEY_SIMPLEX, .45, (40, 40, 40), 1)
            tiles.append(np.vstack([t, label]))
    sheet = None
    if tiles:
        cols = 4; blank = np.full_like(tiles[0], 245)
        rows = [np.hstack((tiles + [blank] * (-len(tiles) % cols))[r:r + cols]) for r in range(0, len(tiles) + (-len(tiles) % cols), cols)]
        sheet = os.path.join(outdir, f'{name}-storyboard.jpg'); cv2.imwrite(sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    fails = [r for r in res if r['level'] == 'FAIL']
    report = {'reel': os.path.basename(mp4), 'seconds': round(dur, 1), 'lufs': lufs, 'beats': len(beats),
              'result': 'FAIL' if fails else ('WARN' if res else 'PASS'), 'findings': res, 'storyboard': sheet and os.path.basename(sheet)}
    json.dump(report, open(os.path.join(outdir, f'{name}-storyboard.json'), 'w'), indent=1)
    for r in res: print(f"{r['level']:<5} {r['check']}" + (f" (beat {r['beat']})" if r['beat'] else '') + f" – {r['note']}")
    print(f"{report['result']}  {report['beats']} beats · {report['seconds']}s · {lufs} LUFS · {sheet}")
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
