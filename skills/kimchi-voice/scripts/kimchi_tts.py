#!/usr/bin/env python3
"""kimchi_tts.py — đọc văn bản tiếng Việt bằng giọng nhân bản của chị Kim Chi, chạy local.

Hai engine (chọn bằng `engine` trong config hoặc --engine):
  f5      F5-TTS tiếng Việt (hynt), chép giọng từ một đoạn thu mẫu. Giọng giống chị Chi nhất (anh Lộc
          duyệt mẫu C/F/G). CHẬM trên CPU (~30 s/câu), cần ~4 GB RAM. Giấy phép KHÔNG thương mại.
  vieneu  VieNeu-TTS v3 Turbo (Apache-2.0, dùng thương mại được), nhanh (~4 s/câu CPU, ~2 GB RAM),
          nhưng nghe ngả giọng Bắc.
Hồ sơ giọng: build_f5_ref.py (f5) hoặc build_voice.py (vieneu), từ bản thu của chị Kim Chi.

Ví dụ:
  python kimchi_tts.py --voice /path/kimchi_voice --text "Senorita nè!" --out cau1.mp3
  python kimchi_tts.py --voice /path/kimchi_voice --text-file kichban.txt --out-dir mp3/
  python kimchi_tts.py --config config.toml --text-file kichban.txt --out-dir mp3/ --candidates 3 --verify asr

Mỗi dòng không rỗng trong --text-file là một câu, ra một file 01.mp3, 02.mp3, ...
Không gửi dữ liệu nào ra ngoài: mô hình được tải một lần từ HuggingFace rồi chạy offline.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vi_normalize import normalize  # noqa: E402

DEFAULTS = {
    "engine": "f5",             # f5 | vieneu
    "f5_nfe": 16,               # f5: số bước giải mã; 32 = kỹ hơn, chậm gấp đôi
    "f5_speed": 1.0,            # f5: tốc độ đọc
    "f5_cfg": 2.0,
    "f5_ckpt": "",              # f5: đường dẫn checkpoint có sẵn (bỏ trống = tự tải từ HuggingFace)
    "f5_vocab": "",
    "device": "auto",           # f5: auto | cpu | cuda
    "voice_dir": "",            # thư mục hồ sơ giọng (profile.npz + profile.json)
    "candidates": 3,            # số bản tạo cho mỗi câu, chọn bản tốt nhất
    "max_candidates": 6,        # verify=asr: nếu chưa bản nào khớp chữ thì tạo thêm tới số này
    "max_cer": 0.03,            # verify=asr: ngưỡng coi là đọc đúng chữ
    "verify": "speaker",        # off | speaker | asr  (asr cần faster-whisper)
    "speaker_check": True,      # False = máy ít RAM (<3 GB): không chấm giống giọng, verify=asr chỉ chọn theo chữ
    "asr_model": "large-v3-turbo",
    "temperature": 0.8,
    "top_k": 25,
    "denoise_output": True,     # khử nhiễu đầu ra (mẫu thu có tiếng ồn nền)
    "loudness_lufs": -16.0,     # chuẩn âm lượng cho video mạng xã hội
    "mp3_bitrate": "128k",
    "sample_rate": 44100,
    "pad_ms": 80,               # khoảng lặng giữ lại ở đầu/cuối câu
    "southern_numbers": True,   # 70.000 -> bảy chục ngàn
    "replacements": {},         # {"từ gốc": "cách đọc"} sửa phát âm riêng
    "watermark": False,         # True: gắn Perth watermark (cần: pip install resemble-perth torch)
    "precision": "fp32",        # fp32 | int8 (CPU có VNNI, nhanh hơn ~2x)
    "threads": 0,               # 0 = để mặc định
}


def load_config(path):
    cfg = dict(DEFAULTS)
    if path:
        p = Path(path).expanduser()
        if p.suffix == ".json":
            cfg.update(json.loads(p.read_text(encoding="utf-8")))
        else:
            try:
                import tomllib
            except ImportError:  # Python < 3.11
                import tomli as tomllib
            cfg.update(tomllib.loads(p.read_text(encoding="utf-8")))
        if cfg.get("voice_dir") and not Path(cfg["voice_dir"]).expanduser().is_absolute():
            cfg["voice_dir"] = str((p.parent / cfg["voice_dir"]).resolve())
    env_voice = os.environ.get("KIMCHI_VOICE_DIR")
    if env_voice and not cfg.get("voice_dir"):
        cfg["voice_dir"] = env_voice
    return cfg


def prepare_text(text, cfg):
    t = text.strip()
    for src, dst in (cfg.get("replacements") or {}).items():
        t = re.sub(rf"(?<!\w){re.escape(src)}(?!\w)", dst, t, flags=re.IGNORECASE)
    return normalize(t, southern=cfg.get("southern_numbers", True))


def cosine(a, b):
    a = np.asarray(a, dtype=np.float32).ravel()
    b = np.asarray(b, dtype=np.float32).ravel()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


class KimChiVoice:
    def __init__(self, cfg):
        self.cfg = cfg
        self.engine = cfg.get("engine", "f5")
        self._asr = None
        if self.engine == "f5":
            from f5_engine import F5Engine
            t = time.time()
            self.f5 = F5Engine(cfg, cfg["voice_dir"])
            self.load_s = time.time() - t
            self.tts = None
            return
        vd = Path(cfg["voice_dir"]).expanduser()
        if not (vd / "profile.npz").exists():
            sys.exit(f"Không thấy hồ sơ giọng: {vd}/profile.npz (tạo bằng build_voice.py, hoặc đặt voice_dir / KIMCHI_VOICE_DIR)")
        prof = np.load(vd / "profile.npz")
        self.voice = {"speaker_emb": prof["speaker_emb"].astype(np.float32),
                      "codes": prof["codes"].astype(np.int64)}
        self.meta = json.loads((vd / "profile.json").read_text(encoding="utf-8")) if (vd / "profile.json").exists() else {}
        if cfg.get("threads"):
            os.environ.setdefault("OMP_NUM_THREADS", str(cfg["threads"]))
        from vieneu import Vieneu
        t = time.time()
        kw = {}
        if cfg.get("precision", "fp32") != "fp32":
            kw["precision"] = cfg["precision"]
        self.tts = Vieneu(**kw)
        self.load_s = time.time() - t
        self._asr = None
        if not cfg.get("watermark"):
            self.tts.watermarker = None

    # ---------- chấm điểm ứng viên ----------
    def _speaker_score(self, wav_path):
        import logging
        lg = logging.getLogger("Vieneu")
        old = lg.level
        lg.setLevel(logging.ERROR)  # câu ngắn < 3 s: bỏ cảnh báo "reference audio is only ..."
        try:
            emb, _ = self.tts.encode_reference(str(wav_path), denoise=False)
        finally:
            lg.setLevel(old)
        return cosine(emb, self.voice["speaker_emb"])

    def _asr_model(self):
        if self._asr is None:
            from faster_whisper import WhisperModel
            self._asr = WhisperModel(self.cfg.get("asr_model", "large-v3-turbo"), device="auto", compute_type="int8")
        return self._asr

    def _asr_cer(self, wav_path, target):
        from verify_text import cer, read_audio_16k
        segs, _ = self._asr_model().transcribe(read_audio_16k(wav_path), language="vi", beam_size=5,
                                               condition_on_previous_text=False, vad_filter=False)
        hyp = " ".join(s.text.strip() for s in segs)
        return cer(target, hyp), hyp

    # ---------- tạo 1 câu ----------
    def _one(self, text, tmpdir, idx):
        import soundfile as sf
        if self.engine == "f5":
            w, sr = self.f5.infer(text)
            out = Path(tmpdir) / f"c{idx}.wav"
            sf.write(out, w, sr)
            return out
        w = self.tts.infer(text, voice=self.voice, temperature=self.cfg["temperature"],
                           top_k=self.cfg["top_k"], apply_watermark=bool(self.cfg.get("watermark")))
        raw = Path(tmpdir) / f"c{idx}_raw.wav"
        sf.write(raw, w, 48000)
        if self.cfg.get("denoise_output", True):
            clean, sr = self.tts.denoise(str(raw))
            out = Path(tmpdir) / f"c{idx}.wav"
            sf.write(out, clean, sr)
            return out
        return raw

    def synth(self, text, out_mp3):
        cfg = self.cfg
        spoken = prepare_text(text, cfg)
        n = max(1, int(cfg.get("candidates", 1)))
        verify = cfg.get("verify", "speaker") if n > 1 or cfg.get("verify") == "asr" else "off"
        t0 = time.time()
        with tempfile.TemporaryDirectory() as td:
            cands = []
            limit = max(n, int(cfg.get("max_candidates", n))) if verify == "asr" else n
            for i in range(limit):
                if i >= n and (verify != "asr" or min(c["cer"] for c in cands) <= cfg.get("max_cer", 0.03)):
                    break
                p = self._one(spoken, td, i)
                info = {"file": p}
                if verify == "speaker" or (verify == "asr" and cfg.get("speaker_check", True)):
                    info["spk"] = self._speaker_score(p)
                else:
                    info["spk"] = 0.0
                if verify == "asr":
                    info["cer"], info["heard"] = self._asr_cer(p, spoken)
                cands.append(info)
                # dừng sớm nếu đã đủ tốt
                if verify == "asr" and info["cer"] == 0 and info["spk"] >= cfg.get("early_stop_spk", 0.80):
                    break
            if verify == "asr":
                best = min(cands, key=lambda c: (round(c["cer"], 2), -c["spk"]))
            elif verify == "speaker":
                best = max(cands, key=lambda c: c["spk"])
            else:
                best = cands[0]
            finish_mp3(best["file"], out_mp3, cfg)
        rep = {"text": text, "spoken": spoken, "out": str(out_mp3), "seconds": round(time.time() - t0, 2),
               "candidates": len(cands)}
        if best.get("spk"):
            rep["speaker_score"] = round(best["spk"], 3)
        if "cer" in best:
            rep["cer"] = round(best["cer"], 3)
            rep["heard"] = best["heard"]
            rep["ok"] = best["cer"] <= cfg.get("max_cer", 0.03)
        return rep


def finish_mp3(wav, out_mp3, cfg):
    """Cắt lặng đầu/cuối, chuẩn âm lượng, xuất MP3 mono."""
    out_mp3 = Path(out_mp3)
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    pad = cfg.get("pad_ms", 80) / 1000
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence={p},"
            "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence={p},areverse").format(p=pad)
    af = f"{trim},loudnorm=I={cfg.get('loudness_lufs', -16)}:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(wav), "-af", af, "-ac", "1",
                    "-ar", str(cfg.get("sample_rate", 44100)), "-codec:a", "libmp3lame",
                    "-b:a", cfg.get("mp3_bitrate", "128k"), str(out_mp3)], check=True)


def main():
    ap = argparse.ArgumentParser(description="Giọng Kim Chi local: văn bản tiếng Việt -> MP3")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--text", help="một câu cần đọc")
    g.add_argument("--text-file", help="file .txt, mỗi dòng một câu")
    ap.add_argument("--out", help="file MP3 ra (dùng với --text)")
    ap.add_argument("--out-dir", help="thư mục ra (dùng với --text-file), tên 01.mp3, 02.mp3...")
    ap.add_argument("--voice", help="thư mục hồ sơ giọng (ghi đè config/KIMCHI_VOICE_DIR)")
    ap.add_argument("--config", help="file cấu hình .toml hoặc .json")
    ap.add_argument("--candidates", type=int, help="số bản tạo mỗi câu để chọn bản tốt nhất")
    ap.add_argument("--verify", choices=["off", "speaker", "asr"], help="cách chấm để chọn bản tốt nhất")
    ap.add_argument("--engine", choices=["f5", "vieneu"], help="f5 (giống giọng nhất, chậm) | vieneu (nhanh)")
    ap.add_argument("--nfe", type=int, help="f5: số bước giải mã (16 mặc định, 32 kỹ hơn)")
    ap.add_argument("--report", help="ghi báo cáo JSON (thời gian, điểm) ra file này")
    a = ap.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("Thiếu ffmpeg (apt install ffmpeg / brew install ffmpeg / winget install ffmpeg)")
    cfg = load_config(a.config)
    if a.voice:
        cfg["voice_dir"] = a.voice
    if a.candidates:
        cfg["candidates"] = a.candidates
    if a.verify:
        cfg["verify"] = a.verify
    if a.engine:
        cfg["engine"] = a.engine
    if a.nfe:
        cfg["f5_nfe"] = a.nfe
    if cfg.get("engine", "f5") == "f5":
        cfg["speaker_check"] = False  # f5 chép thẳng đoạn mẫu, không có bộ chấm giống giọng riêng
        if not a.candidates and cfg.get("verify") != "asr":
            cfg["candidates"] = 1
    if cfg.get("verify") == "asr":
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            print("[kimchi] Chưa cài faster-whisper (pip install -r requirements-verify.txt) -> dùng verify=speaker", file=sys.stderr)
            cfg["verify"] = "speaker"
    if cfg.get("verify") == "speaker" and not cfg.get("speaker_check", True):
        cfg["candidates"], cfg["verify"] = 1, "off"  # không chấm được thì tạo nhiều bản cũng vô ích
    if not cfg.get("voice_dir"):
        sys.exit("Chưa chỉ định hồ sơ giọng: --voice, voice_dir trong config, hoặc biến môi trường KIMCHI_VOICE_DIR")

    if a.text:
        jobs = [(a.text, a.out or "kimchi.mp3")]
    else:
        lines = [l.strip() for l in Path(a.text_file).read_text(encoding="utf-8").splitlines() if l.strip()]
        od = Path(a.out_dir or "kimchi_mp3")
        jobs = [(l, od / f"{i:02d}.mp3") for i, l in enumerate(lines, 1)]

    v = KimChiVoice(cfg)
    print(f"[kimchi] nạp mô hình {v.load_s:.1f}s", file=sys.stderr)
    reports = []
    for text, out in jobs:
        r = v.synth(text, out)
        reports.append(r)
        extra = "".join(f" {k}={r[k]}" for k in ("speaker_score", "cer") if k in r)
        print(f"[kimchi] {r['seconds']:.1f}s  {out}{extra}  | {text}", file=sys.stderr)
    if a.report:
        Path(a.report).write_text(json.dumps({"load_seconds": round(v.load_s, 2), "items": reports},
                                             ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [r for r in reports if r.get("ok") is False]
    if bad:
        print(f"[kimchi] CẢNH BÁO: {len(bad)} câu nghe-lại chưa khớp chữ, nên tạo lại hoặc nghe kiểm tra.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
