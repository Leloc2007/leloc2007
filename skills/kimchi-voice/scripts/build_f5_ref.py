#!/usr/bin/env python3
"""build_f5_ref.py — tạo hồ sơ giọng cho engine f5: cắt 1-2 đoạn thu thật của chị Kim Chi làm mẫu.

Mẫu tốt: tổng 5-12 giây, đọc rõ, không nhạc nền, LỜI GHI PHẢI KHỚP ĐÚNG từng chữ đã đọc.
Ngữ điệu của câu sinh ra sẽ giống đoạn mẫu, nên chọn đoạn có giọng giống video thật nhất.

Ba mẫu anh Lộc đã duyệt (11/12/2026):
  C  file "Giọng Kim Chi dự phòng 36 câu" (208 s), đoạn 62.22-67.95
     lời: "Một khay cơm của Senorita có đủ đạm, rau và tinh bột tốt, ăn no mà vẫn nhẹ bụng."
  F  file 28 giây (bản Vbee dùng), đoạn 1.44-6.20 + 7.18-11.20
     lời: "Ăn trưa xong mà buồn ngủ thì có thể do bữa trưa mình nhiều tinh bột quá đó. Uống nước đủ trong ngày giúp mình bớt thèm vặt, da cũng đẹp hơn."
  G  file gốc 108 giây, đoạn 1.80-7.90 + 28.28-33.90
     lời: "Senorita nè, hôm nay bếp mình có món cá hồi sốt chanh dây, ăn kèm cơm lứt và rau củ luộc nha. Một khay cơm của Senorita có đủ đạm, rau và tinh bột tốt, ăn no mà vẫn nhẹ bụng."

Ví dụ (mẫu C):
  python build_f5_ref.py --audio "Giọng Kim Chi dự phòng 36 câu.mp3" --seg 62.22-67.95 \
      --text "Một khay cơm của Senorita có đủ đạm, rau và tinh bột tốt, ăn no mà vẫn nhẹ bụng." \
      --out ~/kimchi_voice
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Tạo f5_ref.wav + f5_ref.txt cho engine f5")
    ap.add_argument("--audio", required=True, help="file thu gốc (mp3/wav/m4a...)")
    ap.add_argument("--seg", action="append", required=True,
                    help="đoạn cắt 'bắt_đầu-kết_thúc' (giây), lặp lại để nối nhiều đoạn")
    ap.add_argument("--text", required=True, help="đúng lời của (các) đoạn đã cắt, theo thứ tự")
    ap.add_argument("--out", required=True, help="thư mục hồ sơ giọng (dùng chung với profile vieneu được)")
    a = ap.parse_args()

    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        parts = []
        for i, seg in enumerate(a.seg):
            s, e = (float(x) for x in seg.split("-"))
            p = Path(td) / f"{i}.wav"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", a.audio,
                            "-ac", "1", "-ar", "24000",
                            "-af", "afade=t=in:d=0.03,areverse,afade=t=in:d=0.05,areverse", str(p)], check=True)
            parts.append(p)
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
        for p in parts:
            cmd += ["-i", str(p)]
        cmd += ["-filter_complex", "".join(f"[{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1",
                str(out / "f5_ref.wav")]
        subprocess.run(cmd, check=True)
    (out / "f5_ref.txt").write_text(a.text.strip() + "\n", encoding="utf-8")
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(out / "f5_ref.wav")], capture_output=True, text=True).stdout.strip()
    print(f"Đã tạo {out}/f5_ref.wav ({float(dur):.1f} s) và f5_ref.txt")
    if float(dur) > 12.5:
        print("Lưu ý: mẫu dài hơn 12 giây, F5 sẽ tự cắt bớt -> lời ghi có thể lệch. Nên dùng mẫu ngắn hơn.", file=sys.stderr)


if __name__ == "__main__":
    main()
