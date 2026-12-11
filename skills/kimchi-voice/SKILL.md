---
name: kimchi-voice
description: Đọc thuyết minh tiếng Việt bằng giọng nhân bản của chị Kim Chi (Senorita Healthy Station), chạy hoàn toàn local, ra MP3 từng câu. Dùng khi cần tạo giọng đọc cho video Senorita (TikTok, Reels, Shorts, Facebook) thay cho Vbee Clone Pro, hoặc khi được yêu cầu "đọc bằng giọng Kim Chi", "tạo voice Kim Chi", "lồng tiếng Senorita".
---

# kimchi-voice — giọng Kim Chi chạy local

Biến từng câu tiếng Việt thành file MP3 giọng chị Kim Chi (nữ, trung niên, miền Nam, ấm, thân thiện).
Không cần tài khoản, không tốn phí theo ký tự, không gửi văn bản hay mẫu giọng ra ngoài.

- Mô hình: **VieNeu-TTS v3 Turbo** (Apache-2.0, dùng thương mại được), chạy CPU qua ONNX Runtime; có GPU CUDA thì tự dùng GPU.
- Giọng: **hồ sơ giọng** (`profile.npz`) dựng từ bản thu 36 câu của chị Kim Chi: trung bình đặc trưng giọng của 16 câu sạch + 1 câu neo.
- Mỗi câu tạo nhiều bản (mặc định 3) rồi tự chọn bản giống giọng nhất; tuỳ chọn nghe lại bằng Whisper để bắt lỗi đọc sai chữ.
- Đầu ra: MP3 mono 44,1 kHz 128 kbps, đã khử nhiễu, cắt lặng đầu/cuối, chuẩn âm lượng -16 LUFS. Không nhạc, không lời giới thiệu.

## Khi nào dùng
- Làm thuyết minh video Senorita: khoảng 5 câu ngắn, mỗi câu 3-5 giây.
- Cần giọng Kim Chi mà không mở Vbee.

Không dùng để mạo danh chị Kim Chi ngoài nội dung Senorita đã được anh Lộc và chị Kim Chi đồng ý.

## Cách gọi

```bash
# 1 câu
python scripts/kimchi_tts.py --voice "$KIMCHI_VOICE_DIR" \
  --text "Senorita nè! Cắt đôi là thấy lòng trứng vàng ươm nha." --out cau1.mp3

# cả kịch bản: mỗi dòng 1 câu -> 01.mp3, 02.mp3, ...
python scripts/kimchi_tts.py --config config.toml --text-file kichban.txt --out-dir voice_mp3/ --report report.json

# chế độ kỹ nhất: 3 bản/câu, nghe lại bằng Whisper, chọn bản đúng chữ + giống giọng nhất
python scripts/kimchi_tts.py --config config.toml --text-file kichban.txt --out-dir voice_mp3/ --verify asr
```

Tham số chính:

| Tham số | Ý nghĩa |
|---|---|
| `--text` / `--text-file` | 1 câu, hoặc file .txt mỗi dòng 1 câu |
| `--out` / `--out-dir` | file MP3 ra, hoặc thư mục ra (01.mp3, 02.mp3...) |
| `--voice` | thư mục hồ sơ giọng (chứa `profile.npz`). Có thể đặt trong config hoặc biến môi trường `KIMCHI_VOICE_DIR` |
| `--config` | file cấu hình, xem `config.example.toml` |
| `--candidates N` | số bản tạo mỗi câu để chọn (mặc định 3; 1 = nhanh nhất) |
| `--verify off\|speaker\|asr` | cách chọn bản tốt nhất. `asr` cần `faster-whisper`, chậm hơn nhưng bắt được lỗi đọc sai chữ |
| `--report file.json` | ghi thời gian từng câu, điểm giống giọng, chữ nghe được |

Mã thoát: `0` thành công; `2` có câu nghe lại không khớp chữ (chỉ khi `--verify asr`), nên tạo lại câu đó hoặc nghe kiểm tra.

## Mẹo viết kịch bản
- Viết số bình thường: `70.000 đồng`, `11 giờ`, `thứ 2`, `45k`, `15%` đều được đọc đúng (kiểu miền Nam: "bảy chục ngàn đồng").
- Câu ngắn 8-16 chữ đọc tự nhiên nhất. Câu dài nên tách thành 2 dòng.
- Từ đọc sai cố định thì thêm vào `[replacements]` trong config, ví dụ `"Healthy" = "hen-thi"`.
- Tiếng Anh xen kẽ (Senorita, Healthy Station) đọc được nhưng nên nghe kiểm tra.

## Tạo lại hồ sơ giọng (khi có bản thu mới)
```bash
python scripts/build_voice.py --long-audio "Giọng Kim Chi dự phòng 36 câu.mp3" \
  --segments assets/segments_36cau.tsv --anchor-id 09 --out ~/kimchi_voice
```
Xem `INSTALL.md` mục "Hồ sơ giọng".

## Kiểm tra đọc đúng chữ
```bash
python scripts/verify_text.py --audio-dir voice_mp3/ --text-file kichban.txt
```

## Dữ liệu riêng tư
Hồ sơ giọng và bản thu là dữ liệu cá nhân của chị Kim Chi: giữ ngoài git công khai, không upload lên dịch vụ ngoài.
Skill này không chứa sẵn mẫu giọng; mỗi máy tự trỏ tới thư mục hồ sơ giọng của mình.

Cài đặt cho Javis (VPS), Muse và Claude Code: xem `INSTALL.md`. Kết quả đo và giới hạn: xem `REPORT.md`.
