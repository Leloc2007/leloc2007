"""f5_engine.py — engine F5-TTS (bản tiếng Việt của hynt) cho kimchi-voice, chạy CPU hoặc GPU.

Cách làm: "chép mẫu" (zero-shot). Đưa một đoạn thu thật của chị Kim Chi (5-12 giây) kèm đúng lời
đoạn đó, mô hình đọc câu mới bằng giọng, ngữ điệu và chất âm của đoạn mẫu.

GIẤY PHÉP: trọng số hynt/F5-TTS-Vietnamese-ViVoice là CC-BY-NC-SA-4.0, tức KHÔNG dùng thương mại.
Đọc mục "Giấy phép" trong REPORT.md trước khi dùng cho video bán hàng.

Hồ sơ giọng cho engine này (tạo bằng build_f5_ref.py) là thư mục chứa:
  f5_ref.wav   đoạn thu mẫu (mono, 24 kHz)
  f5_ref.txt   đúng lời của đoạn thu mẫu
"""
import contextlib
import os
import sys
from pathlib import Path

HF_REPO = "hynt/F5-TTS-Vietnamese-ViVoice"
# Kiến trúc của checkpoint hynt (F5 v0). Thiếu 2 tham số cuối thì f5-tts 1.x đọc ra tiếng rè vô nghĩa.
DIT_CFG = dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4,
               text_mask_padding=False, pe_attn_head=1)


def _fetch(cfg):
    ckpt, vocab = cfg.get("f5_ckpt"), cfg.get("f5_vocab")
    if ckpt and vocab:
        return str(Path(ckpt).expanduser()), str(Path(vocab).expanduser())
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from huggingface_hub import hf_hub_download
    rev = cfg.get("f5_revision") or None
    ckpt = ckpt or hf_hub_download(HF_REPO, "model_last.pt", revision=rev)
    vocab = vocab or hf_hub_download(HF_REPO, "config.json", revision=rev)  # file này thực chất là vocab
    return ckpt, vocab


class F5Engine:
    def __init__(self, cfg, voice_dir):
        vd = Path(voice_dir).expanduser()
        ref_wav, ref_txt = vd / "f5_ref.wav", vd / "f5_ref.txt"
        if not ref_wav.exists() or not ref_txt.exists():
            raise SystemExit(f"Không thấy {ref_wav} và {ref_txt} (tạo bằng build_f5_ref.py)")
        import torch
        from f5_tts.infer.utils_infer import load_model, load_vocoder, preprocess_ref_audio_text
        from f5_tts.model import DiT
        if cfg.get("threads"):
            torch.set_num_threads(int(cfg["threads"]))
        self.torch = torch
        dev = cfg.get("device") or "auto"
        if dev == "auto":
            dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = dev
        ckpt, vocab = _fetch(cfg)
        with contextlib.redirect_stdout(sys.stderr):  # f5-tts in nhiều log ra stdout
            self.vocoder = load_vocoder("vocos", device=dev)
            self.model = load_model(DiT, DIT_CFG, ckpt, mel_spec_type="vocos", vocab_file=vocab, device=dev)
            text = ref_txt.read_text(encoding="utf-8").strip().lower()
            self.ref_audio, self.ref_text = preprocess_ref_audio_text(str(ref_wav), text, show_info=lambda *a, **k: None)
        self.cfg = cfg

    def infer(self, text, seed=None):
        """text đã chuẩn hoá -> (numpy float32, sample_rate)."""
        from f5_tts.infer.utils_infer import infer_process
        if seed is not None:
            self.torch.manual_seed(int(seed))
        with contextlib.redirect_stdout(sys.stderr):
            wav, sr, _ = infer_process(self.ref_audio, self.ref_text, text.lower(), self.model, self.vocoder,
                                       nfe_step=int(self.cfg.get("f5_nfe", 16)),
                                       cfg_strength=float(self.cfg.get("f5_cfg", 2.0)),
                                       speed=float(self.cfg.get("f5_speed", 1.0)),
                                       device=self.device, show_info=lambda *a, **k: None)
        return wav, sr

