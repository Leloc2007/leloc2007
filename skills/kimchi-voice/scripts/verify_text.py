#!/usr/bin/env python3
"""verify_text.py — nghe lại file MP3/WAV bằng Whisper (chạy local) và so với văn bản gốc.

  python verify_text.py --audio 01.mp3 --text "Senorita nè! Cắt đôi là thấy lòng trứng vàng ươm nha."
  python verify_text.py --audio-dir mp3/ --text-file kichban.txt      # so từng dòng với 01.mp3, 02.mp3...
Cần: pip install faster-whisper. CER = tỉ lệ ký tự sai (0 = đúng hoàn toàn).
"""
import argparse, re, subprocess, sys, unicodedata
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vi_normalize import normalize


def read_audio_16k(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _norm(t):
    t = normalize(unicodedata.normalize("NFC", t))
    t = t.lower().replace("nghìn", "ngàn")
    t = re.sub(r"\bbảy mươi\b", "bảy chục", t)  # 2 cách đọc đều đúng
    t = re.sub(r"[^\w\s]", " ", t)
    return " ".join(t.split())


def _ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def cer(ref, hyp):
    r, h = _norm(ref), _norm(hyp)
    return _ed(r, h) / max(1, len(r))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio"); ap.add_argument("--text")
    ap.add_argument("--audio-dir"); ap.add_argument("--text-file")
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--max-cer", type=float, default=0.05)
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device="auto", compute_type="int8")
    if a.audio:
        pairs = [(a.audio, a.text)]
    else:
        lines = [l.strip() for l in Path(a.text_file).read_text(encoding="utf-8").splitlines() if l.strip()]
        pairs = [(Path(a.audio_dir) / f"{i:02d}.mp3", l) for i, l in enumerate(lines, 1)]
    bad = 0
    for p, t in pairs:
        segs, _ = m.transcribe(read_audio_16k(p), language="vi", beam_size=5, condition_on_previous_text=False)
        hyp = " ".join(s.text.strip() for s in segs)
        c = cer(t, hyp); bad += c > a.max_cer
        print(f"{'OK ' if c <= a.max_cer else 'SAI'} cer={c:.3f} {p}\n    gốc : {t}\n    nghe: {hyp}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
