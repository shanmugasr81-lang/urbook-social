#!/usr/bin/env python3
"""urbook subtle sound effects (29 Nov 2026, Shan: 'light sound effects – a soft click when text pops
up and a whoosh on transitions, kept quiet under the music').

  python3 tools/video/sfx.py make                                   # (re)build audio/sfx/*.wav
  python3 tools/video/sfx.py mix <in.mp4> <props.json | reel.srt> <out.mp4>   # add the effects to a reel

The sounds are synthesised here (numpy) – urbook-owned, no licence needed. Levels are deliberately
low: pop at -26 dBFS peak, whoosh at -22 dBFS peak, so the voice always stays on top.
Where they go (from the scene list): a soft pop when each scene's text appears (scene start, from
the 2nd scene on – the hook stays clean), a whoosh into the end card. Nothing else.
make_reel.py calls mix() automatically unless the spec says "sfx": false; keepSound reels (Shan's
own voice) get no effects unless the spec says "sfx": true.
"""
import json, os, subprocess, sys, wave
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SFX = os.path.join(ROOT, 'audio', 'sfx')
SR = 48000


def _write(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


def _db(x, peak_db):
    return x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)


def make():
    os.makedirs(SFX, exist_ok=True)
    rng = np.random.default_rng(29112026)
    # pop: 70 ms, a short sine 'tock' (900 -> 600 Hz) with a fast decay + a tiny noise transient
    t = np.arange(int(SR * 0.07)) / SR
    f = 900 - 300 * t / t[-1]
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55)
    click = rng.standard_normal(t.size) * np.exp(-t * 400) * 0.25
    _write(os.path.join(SFX, 'pop.wav'), _db(tone + click, -26))
    # whoosh: 450 ms band-passed noise whose centre sweeps 400 -> 2500 Hz, rise then fall
    n = int(SR * 0.45); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    spec = np.fft.rfft(noise); freqs = np.fft.rfftfreq(n, 1 / SR)
    out = np.zeros(n)
    for k in range(9):                      # sweep in 9 short slices, each its own band
        a, b = k * n // 9, (k + 1) * n // 9
        c = 400 + (2500 - 400) * k / 8
        band = np.exp(-((freqs - c) / (c * 0.6)) ** 2)
        seg = np.fft.irfft(spec * band, n)
        out[a:b] = seg[a:b]
    env = np.sin(np.pi * t / t[-1]) ** 2
    _write(os.path.join(SFX, 'whoosh.wav'), _db(out * env, -22))
    return [os.path.join(SFX, f) for f in ('pop.wav', 'whoosh.wav')]


def cue_times(scenes):
    """(pop times, whoosh time) in seconds from a StoryReel scene list."""
    t, pops = 0.0, []
    for i, s in enumerate(scenes):
        has_text = bool(s.get('caption') or s.get('hook') or s.get('say'))
        if i > 0 and has_text:
            pops.append(round(t + 0.05, 3))
        t += float(s.get('seconds') or 0)
    return pops, round(max(t - 0.25, 0), 3)


def srt_cues(path):
    import re
    starts, ends = [], []
    for a, b in re.findall(r'(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})', open(path).read()):
        f = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + int(x[6:8]) + int(x[9:]) / 1000
        starts.append(f(a)); ends.append(f(b))
    return [round(x + 0.05, 3) for x in starts[1:]], round(max(ends[-1] + 0.05 - 0.25, 0), 3) if ends else 0


def mix(src, spec, dst):
    if not (os.path.exists(os.path.join(SFX, 'pop.wav')) and os.path.exists(os.path.join(SFX, 'whoosh.wav'))):
        make()
    if isinstance(spec, str) and spec.endswith('.srt'):   # an already-made reel: cue from its subtitles
        pops, whoosh = srt_cues(spec)
    else:
        pops, whoosh = cue_times(spec['scenes'] if isinstance(spec, dict) else spec)
    inputs, parts, labels = ['-i', src], [], ['[0:a]']
    for i, at in enumerate(pops):
        inputs += ['-i', os.path.join(SFX, 'pop.wav')]
        parts.append(f'[{i + 1}:a]adelay={int(at * 1000)}:all=1[p{i}]'); labels.append(f'[p{i}]')
    j = len(pops) + 1
    inputs += ['-i', os.path.join(SFX, 'whoosh.wav')]
    parts.append(f'[{j}:a]adelay={int(whoosh * 1000)}:all=1[w]'); labels.append('[w]')
    # normalize=0 keeps the reel's own voice/music level untouched; the effects sit on top, quietly
    parts.append(''.join(labels) + f'amix=inputs={len(labels)}:duration=first:normalize=0[a]')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', ';'.join(parts),
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', dst], check=True)
    return {'pops': pops, 'whoosh': whoosh}


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'make':
        print('\n'.join(make()))
    elif len(sys.argv) == 5 and sys.argv[1] == 'mix':
        a = sys.argv[3]
        print(json.dumps(mix(sys.argv[2], a if a.endswith('.srt') else json.load(open(a)), sys.argv[4])))
    else:
        sys.exit(__doc__)
