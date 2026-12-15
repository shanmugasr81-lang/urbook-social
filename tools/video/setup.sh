#!/usr/bin/env bash
# urbook video toolkit – install + verify (Remotion, HyperFrames, FFmpeg, Whisper, yt-dlp). Safe to re-run.
# Usage: bash tools/video/setup.sh        (≈1–2 min; prints a PASS/FAIL line per tool)
set -u
cd "$(dirname "$0")"
CH="$(python3 -c 'from playwright.sync_api import sync_playwright as s; p=s().start(); print(p.chromium.executable_path); p.stop()' 2>/dev/null || true)"
export URBOOK_CHROME="$CH" PUPPETEER_EXECUTABLE_PATH="$CH" CHROME_PATH="$CH"
pip install --break-system-packages -q faster-whisper "av>=11,<14" yt-dlp kokoro-onnx soundfile cairosvg pillow "opencv-python-headless<5" >/dev/null 2>&1   # av 14+ breaks faster-whisper audio decoding (26 Nov 2026)
(cd remotion && npm install --silent --no-audit --no-fund >/dev/null 2>&1)
ok(){ echo "PASS  $1"; }; bad(){ echo "FAIL  $1 – $2"; }
T=$(mktemp -d)
# 1 FFmpeg
ffmpeg -loglevel error -y -f lavfi -i testsrc2=s=1080x1920:r=30:d=1 -c:v libx264 -pix_fmt yuv420p "$T/ff.mp4" && ok "FFmpeg $(ffmpeg -version | head -1 | cut -d' ' -f3)" || bad FFmpeg "render failed"
# 2 Remotion
(cd remotion && timeout 240 npx remotion render src/index.jsx StoryReel "$T/rm.mp4" --props=sample-props.json --browser-executable="$CH" --frames=0-29 --log=error >/dev/null 2>&1) && [ -s "$T/rm.mp4" ] && ok "Remotion $(node -p "require('./remotion/node_modules/remotion/package.json').version")" || bad Remotion "render failed (Chrome: ${CH:-none})"
# 3 HyperFrames
(cd "$T" && npx -y hyperframes@0.9 init hf --example=blank --non-interactive --skip-transcribe >/dev/null 2>&1 && cd hf && timeout 240 npx -y hyperframes@0.9 render . -o "$T/hf.mp4" -q draft -w 1 >/dev/null 2>&1) && [ -s "$T/hf.mp4" ] && ok "HyperFrames 0.9" || bad HyperFrames "render failed"
# 4 Whisper (faster-whisper). Model must be local: models/whisper/<name>/ (Hugging Face is blocked in the cloud).
python3 -c "import faster_whisper" 2>/dev/null || bad Whisper "faster-whisper not installed"
W=../../models/whisper/base.en; mkdir -p $W   # 26 Nov 2026: from this repo's release (whisper-model.yml fetched it from Hugging Face)
for f in model.bin config.json tokenizer.json vocabulary.txt; do [ -s $W/$f ] || curl -sSL -o $W/$f https://github.com/shanmugasr81-lang/urbook-social/releases/download/model-whisper-base.en/$f; done
M=$(ls -d ../../models/whisper/*/ 2>/dev/null | head -1)
if [ -n "$M" ]; then python3 -c "from faster_whisper import WhisperModel as W; W('$M',device='cpu',compute_type='int8')" >/dev/null 2>&1 && ok "Whisper (model ${M#../../})" || bad Whisper "model at $M did not load"
else echo "WAIT  Whisper – installed, but no model in models/whisper/ yet (see tools/video/README.md)"; fi
# 5 yt-dlp (installed only; own-content rule – see README)
yt-dlp --version >/dev/null 2>&1 && ok "yt-dlp $(yt-dlp --version) (urbook-owned content only)" || bad yt-dlp "not installed"
rm -rf "$T"

# 6 Voice (Kokoro-82M, Apache-2.0, British voices). Model files come from GitHub releases (not committed: 350 MB).
K=../../models/kokoro; mkdir -p $K
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s $K/$f ] || curl -sSL -o $K/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
python3 -c "
import soundfile as sf; from kokoro_onnx import Kokoro
k=Kokoro('$K/kokoro-v1.0.onnx','$K/voices-v1.0.bin'); a,sr=k.create('Hello from urbook.',voice='bm_george',lang='en-gb'); assert len(a)>sr*0.5
" >/dev/null 2>&1 && ok "Voice (Kokoro, bf_/bm_ British voices)" || bad Voice "Kokoro did not speak"

# 7 Storyboard check + sound effects (29 Nov 2026). OpenCV 4.x – 5.x dropped the face models the check uses.
python3 -c "import cv2,os; assert os.path.exists(os.path.join(cv2.data.haarcascades,'haarcascade_frontalface_default.xml'))" >/dev/null 2>&1 && ok "Storyboard check (OpenCV $(python3 -c 'import cv2;print(cv2.__version__)'))" || bad Storyboard "OpenCV 4 face model missing"
python3 sfx.py make >/dev/null 2>&1 && ok "Sound effects (audio/sfx/pop.wav, whoosh.wav)" || bad SFX "could not build"

# 8 Talking mascots Poppy + Alfie (15 Dec 2026) – tools/video/mascot_reel.py, art in brand/mascots/
(cd ../.. && python3 -c "
import sys; sys.argv=['x']; import importlib.util as u
s=u.spec_from_file_location('m','tools/video/mascot_reel.py'); m=u.module_from_spec(s); s.loader.exec_module(m)
m.ensure_font(); assert m.sprites('alfie')
") >/dev/null 2>&1 && ok "Mascot reels (Poppy + Alfie, Kokoro voices)" || bad Mascot "mascot_reel.py could not draw"
