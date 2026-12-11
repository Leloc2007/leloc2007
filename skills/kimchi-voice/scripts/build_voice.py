#!/usr/bin/env python3
"""build_voice.py — tạo hồ sơ giọng (voice profile) từ các đoạn thu âm của chị Kim Chi.

Hồ sơ = đặc trưng giọng (speaker embedding) TRUNG BÌNH của nhiều câu thu thật
        + mã tham chiếu (reference codes) của một câu "neo" để giữ nhịp, ngữ điệu.
Trung bình nhiều câu giúp giọng ổn định và giống hơn hẳn so với dùng 1 đoạn 5-8 giây.

Cách 1 — đã có sẵn các file câu lẻ (wav/mp3, mỗi file 3-8 giây, 1 câu):
  python build_voice.py --clips-dir clips/ --anchor clips/09.wav --out kimchi_voice/

Cách 2 — chỉ có 1 bản thu dài + file mốc thời gian TSV (id<TAB>start<TAB>end[<TAB>text]):
  python build_voice.py --long-audio "Giọng Kim Chi dự phòng 36 câu.mp3" --segments segments.tsv \
                        --anchor-id 09 --out kimchi_voice/

Thư mục ra chứa profile.npz, profile.json (và clips/ nếu cắt từ bản dài).
Đây là dữ liệu cá nhân của chị Kim Chi: KHÔNG commit vào git công khai, KHÔNG upload ra ngoài.
"""
import argparse, glob, json, subprocess, sys, time
from pathlib import Path
import numpy as np


def cut_segments(long_audio, tsv, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = []
    for line in Path(tsv).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        cid, s, e = parts[0], float(parts[1]), float(parts[2])
        dst = out_dir / f"{cid}.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", str(long_audio),
                        "-ac", "1", "-ar", "24000", "-af", "afade=t=in:d=0.03,areverse,afade=t=in:d=0.05,areverse",
                        str(dst)], check=True)
        clips.append(dst)
    return clips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips-dir")
    ap.add_argument("--long-audio")
    ap.add_argument("--segments")
    ap.add_argument("--anchor", help="file câu neo (lấy mã tham chiếu)")
    ap.add_argument("--anchor-id", help="id câu neo trong segments.tsv")
    ap.add_argument("--denoise-ref", action="store_true",
                    help="khử nhiễu mẫu trước khi trích đặc trưng (mặc định tắt: giữ âm sắc gốc, đầu ra vẫn được khử nhiễu sau)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    if a.long_audio:
        if not a.segments:
            sys.exit("--long-audio cần --segments")
        clips = cut_segments(a.long_audio, a.segments, out / "clips")
        anchor = out / "clips" / f"{a.anchor_id}.wav" if a.anchor_id else clips[0]
    elif a.clips_dir:
        clips = sorted(Path(p) for p in glob.glob(str(Path(a.clips_dir) / "*")) if p.lower().endswith((".wav", ".mp3", ".flac", ".m4a")))
        anchor = Path(a.anchor) if a.anchor else clips[0]
    else:
        sys.exit("Cần --clips-dir hoặc --long-audio + --segments")
    if not clips:
        sys.exit("Không có đoạn thu nào")

    from vieneu import Vieneu
    tts = Vieneu()
    t = time.time()
    embs = []
    for c in clips:
        e, _ = tts.encode_reference(str(c), denoise=a.denoise_ref)
        embs.append(np.asarray(e, dtype=np.float32).ravel())
    E = np.stack(embs)
    avg = E.mean(0)
    _, codes = tts.encode_reference(str(anchor), denoise=a.denoise_ref)
    sims = [float(x @ avg / (np.linalg.norm(x) * np.linalg.norm(avg))) for x in E]
    np.savez(out / "profile.npz", speaker_emb=avg.astype(np.float32), codes=np.asarray(codes, dtype=np.int64))
    meta = {"engine": "vieneu-v3-turbo", "n_clips": len(clips), "anchor": anchor.name,
            "denoise_ref": a.denoise_ref, "clip_consistency": dict(zip([c.name for c in clips], [round(s, 3) for s in sims])),
            "created": time.strftime("%Y-%m-%d %H:%M:%S"), "build_seconds": round(time.time() - t, 1)}
    (out / "profile.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    low = [c.name for c, s in zip(clips, sims) if s < 0.6]
    print(f"Đã tạo hồ sơ giọng: {out} ({len(clips)} đoạn, neo {anchor.name})")
    if low:
        print("Lưu ý, các đoạn lệch giọng nhiều (nên nghe lại/loại bỏ):", low)


if __name__ == "__main__":
    main()
