#!/usr/bin/env python3
"""Reference reel digest (29 Nov 2026, Shan: "make sure the learning agent learns from my reference
videos in Google Drive and posting uses it").

Runs in GitHub Actions (.github/workflows/reference-digest.yml) because no agent can open the videos:
the Drive connector stops at 10 MB and Shan's screen recordings are 20-160 MB. For every video in the
Drive folder "Reels / Reference – learn only (other creators)" that is not in reels/inbox/index.json:
  1. download it (the folder is link-shared, so no key or token is needed),
  2. write reels/inbox/<fileId>/: sheet.jpg (one frame every ~1.5 s, numbered with time),
     hook.jpg (frame at 0.5 s), transcript.txt (spoken words, Whisper base.en),
     onscreen.txt (on-screen text per frame, Tesseract OCR), meta.json (length, shot cuts,
     average shot length, words per second, file name),
  3. delete the video. The VIDEO IS NEVER COMMITTED – other creators' reels are learn-only.
The learn-social agent turns each digest into a formula in holiday|parking/reels/<platform>/notes.md
(reels/REFERENCE-PROCESS.md), adds the read to the 'Reels read log' sheet (the Apps Script then
archives the video in Drive) and sets "noted" in index.json. The social agent uses the notes.

  python3 tools/reference_digest.py <drive-folder-url> [--max 25]
"""
import datetime, glob, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
INBOX = os.path.join(ROOT, 'reels', 'inbox')
INDEX = os.path.join(INBOX, 'index.json')
WHISPER = os.path.join(ROOT, 'models', 'whisper', 'base.en')


def sh(*a, **k):
    return subprocess.run(list(a), capture_output=True, text=True, **k)


def duration(p):
    return float(sh('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p).stdout.strip() or 0)


def cuts(p):
    e = sh('ffmpeg', '-hide_banner', '-i', p, '-vf', "select='gt(scene,0.3)',showinfo", '-an', '-f', 'null', '-').stderr
    return [round(float(x), 2) for x in re.findall(r'pts_time:([\d.]+)', e)]


def frames(p, out, step):
    os.makedirs(out, exist_ok=True)
    sh('ffmpeg', '-loglevel', 'error', '-i', p, '-vf', f'fps=1/{step},scale=360:-2', '-q:v', '4', os.path.join(out, 'f%03d.jpg'))
    return sorted(glob.glob(os.path.join(out, 'f*.jpg')))


def sheet(files, step, dst):
    import cv2, numpy as np
    tiles = []
    for i, f in enumerate(files):
        im = cv2.imread(f)
        if im is None: continue
        im = cv2.resize(im, (240, int(im.shape[0] * 240 / im.shape[1])))
        cv2.rectangle(im, (0, 0), (92, 26), (0, 0, 0), -1)
        cv2.putText(im, f'{i * step:.1f}s', (4, 19), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 2)
        tiles.append(im)
    if not tiles: return
    h = max(t.shape[0] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in tiles]
    cols = 6; tiles += [np.full_like(tiles[0], 255)] * (-len(tiles) % cols)
    cv2.imwrite(dst, np.vstack([np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 70])


def ocr(files, step):
    out, last = [], ''
    for i, f in enumerate(files):
        t = re.sub(r'\s+', ' ', sh('tesseract', f, '-', '--psm', '11').stdout).strip()
        t = ' '.join(w for w in t.split() if len(w) > 1 or w.isalnum())
        if t and t != last: out.append(f'{i * step:5.1f}s  {t}')
        last = t
    return '\n'.join(out)


def transcript(p):
    if not os.path.exists(os.path.join(WHISPER, 'model.bin')): return '(no Whisper model)'
    from faster_whisper import WhisperModel
    m = WhisperModel(WHISPER, device='cpu', compute_type='int8')
    segs, _ = m.transcribe(p, vad_filter=True)
    return '\n'.join(f'{s.start:5.1f}s  {s.text.strip()}' for s in segs) or '(no speech – music / text only)'


def main():
    url = sys.argv[1]; mx = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 25
    import gdown
    os.makedirs(INBOX, exist_ok=True)
    idx = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
    tmp = '/tmp/refs'; shutil.rmtree(tmp, ignore_errors=True)
    listing = gdown.download_folder(url, output=tmp, skip_download=True, quiet=True) or []
    todo = [f for f in listing if f.id not in idx and re.search(r'\.(mp4|mov|m4v)$', f.path, re.I)][:mx]
    print(f'{len(listing)} files in folder, {len(todo)} new')
    for f in todo:
        vid = os.path.join(tmp, f.id + os.path.splitext(f.path)[1])
        gdown.download(id=f.id, output=vid, quiet=True)
        if not os.path.exists(vid): print('download failed', f.path); continue
        d = duration(vid); step = 1.5 if d <= 90 else round(d / 60, 1)
        out = os.path.join(INBOX, f.id); os.makedirs(out, exist_ok=True)
        fr = frames(vid, '/tmp/fr-' + f.id, step); sheet(fr, step, os.path.join(out, 'sheet.jpg'))
        sh('ffmpeg', '-loglevel', 'error', '-y', '-ss', '0.5', '-i', vid, '-frames:v', '1', '-vf', 'scale=540:-2', os.path.join(out, 'hook.jpg'))
        tr = transcript(vid); open(os.path.join(out, 'transcript.txt'), 'w').write(tr)
        open(os.path.join(out, 'onscreen.txt'), 'w').write(ocr(fr, step))
        c = cuts(vid); words = len(re.findall(r"[A-Za-z']+", tr)) if not tr.startswith('(') else 0
        meta = {'fileId': f.id, 'fileName': os.path.basename(f.path), 'seconds': round(d, 1), 'shotCuts': len(c),
                'avgShotSeconds': round(d / (len(c) + 1), 1), 'cutTimes': c[:60], 'spokenWords': words,
                'wordsPerSecond': round(words / d, 2) if d else 0, 'frameStep': step,
                'digestedAt': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
                'note': 'Other creator\'s reel – learn the formula only; never reuse video, audio or words.'}
        json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
        idx[f.id] = {'fileName': meta['fileName'], 'digestedAt': meta['digestedAt'], 'seconds': meta['seconds'], 'noted': False}
        os.remove(vid); shutil.rmtree('/tmp/fr-' + f.id, ignore_errors=True)
        print('digested', meta['fileName'], meta['seconds'], 's', meta['shotCuts'], 'cuts')
    json.dump(idx, open(INDEX, 'w'), indent=1, sort_keys=True)


if __name__ == '__main__':
    main()
