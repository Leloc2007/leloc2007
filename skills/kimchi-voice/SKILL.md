---
name: kimchi-voice
description: Đọc thuyết minh tiếng Việt bằng giọng nhân bản của chị Kim Chi (Senorita Healthy Station), chạy hoàn toàn local, ra MP3 từng câu. Dùng khi cần tạo giọng đọc cho video Senorita (TikTok, Reels, Shorts, Facebook) thay cho Vbee Clone Pro, hoặc khi được yêu cầu "đọc bằng giọng Kim Chi", "tạo voice Kim Chi", "lồng tiếng Senorita".
---

# kimchi-voice — giọng Kim Chi chạy local

Biến từng câu tiếng Việt thành file MP3 giọng chị Kim Chi (nữ, trung niên, miền Nam, ấm, thân thiện).
Không cần tài khoản, không tốn phí theo ký tự, không gửi văn bản hay mẫu giọng ra ngoài.

Hai engine, chọn bằng `engine` trong config hoặc `--engine`:

| | `f5` (mặc định) | `vieneu` |
|---|---|---|
| Giọng | giống chị Chi nhất, đúng chất miền Nam (anh Lộc duyệt mẫu C/F/G ngày 11/12/2026) | nghe ngả giọng Bắc |
| Cách làm | chép giọng từ 1 đoạn thu thật 5-12 giây (`f5_ref.wav` + `f5_ref.txt`) | hồ sơ giọng `profile.npz` |
| Tốc độ CPU 4 nhân | ~28 s/câu (5 câu ≈ 2,5 phút) | ~4 s/câu |
| RAM | ~4 GB | ~2 GB |
| Giấy phép | **CC-BY-NC-SA-4.0: KHÔNG dùng thương mại** | Apache-2.0, thương mại được |

> **Giấy phép engine f5:** trọng số `hynt/F5-TTS-Vietnamese-ViVoice` (và F5-TTS gốc) cấm dùng thương mại.
> Video bán hàng của Senorita là dùng thương mại. Chỉ dùng f5 cho video thật khi anh Lộc đã quyết định chấp nhận
> rủi ro này hoặc đã xin phép tác giả. Chi tiết trong REPORT.md.

- Đầu ra: MP3 mono 44,1 kHz 128 kbps, cắt lặng đầu/cuối, chuẩn âm lượng -16 LUFS. Không nhạc, không lời giới thiệu.
- Tuỳ chọn `--verify asr`: nghe lại bằng Whisper, đọc sai chữ thì tự tạo lại.

## Khi nào dùng
- Làm thuyết minh video Senorita: khoảng 5 câu ngắn, mỗi câu 3-5 giây.
- Cần giọng Kim Chi mà không mở Vbee.

Không dùng để mạo danh chị Kim Chi ngoài nội dung Senorita đã được anh Lộc và chị Kim Chi đồng ý.

## Cách gọi

```bash
# 1 câu (engine f5 mặc định)
python scripts/kimchi_tts.py --voice "$KIMCHI_VOICE_DIR" \
  --text "Senorita nè! Cắt đôi là thấy lòng trứng vàng ươm nha." --out cau1.mp3

# cả kịch bản: mỗi dòng 1 câu -> 01.mp3, 02.mp3, ...
python scripts/kimchi_tts.py --config config.toml --text-file kichban.txt --out-dir voice_mp3/ --report report.json

# nghe lại bằng Whisper, câu nào đọc sai chữ thì tạo lại
python scripts/kimchi_tts.py --config config.toml --text-file kichban.txt --out-dir voice_mp3/ --verify asr

# cần nhanh / dùng thương mại: engine vieneu
python scripts/kimchi_tts.py --config config.toml --engine vieneu --text-file kichban.txt --out-dir voice_mp3/
```

Tham số chính:

| Tham số | Ý nghĩa |
|---|---|
| `--text` / `--text-file` | 1 câu, hoặc file .txt mỗi dòng 1 câu |
| `--out` / `--out-dir` | file MP3 ra, hoặc thư mục ra (01.mp3, 02.mp3...) |
| `--voice` | thư mục hồ sơ giọng (`f5_ref.wav`+`f5_ref.txt` cho f5, `profile.npz` cho vieneu). Có thể đặt trong config hoặc biến môi trường `KIMCHI_VOICE_DIR` |
| `--engine f5\|vieneu` | f5: giống giọng nhất, chậm; vieneu: nhanh |
| `--nfe N` | f5: 16 (mặc định) hoặc 32 (kỹ hơn, chậm gấp đôi) |
| `--config` | file cấu hình, xem `config.example.toml` |
| `--candidates N` | số bản tạo mỗi câu để chọn (vieneu mặc định 3; f5 mặc định 1) |
| `--verify off\|speaker\|asr` | cách chọn bản tốt nhất. `asr` cần `faster-whisper`, chậm hơn nhưng bắt được lỗi đọc sai chữ |
| `--report file.json` | ghi thời gian từng câu, điểm giống giọng, chữ nghe được |

Mã thoát: `0` thành công; `2` có câu nghe lại không khớp chữ (chỉ khi `--verify asr`), nên tạo lại câu đó hoặc nghe kiểm tra.

## Mẹo viết kịch bản
- Viết số bình thường: `70.000 đồng`, `11 giờ`, `thứ 2`, `45k`, `15%` đều được đọc đúng (kiểu miền Nam: "bảy chục ngàn đồng").
- Câu ngắn 8-16 chữ đọc tự nhiên nhất. Câu dài nên tách thành 2 dòng.
- Từ đọc sai cố định thì thêm vào `[replacements]` trong config, ví dụ `"Healthy" = "hen-thi"`.
- Tiếng Anh xen kẽ (Senorita, Healthy Station) đọc được nhưng nên nghe kiểm tra.

## Tạo lại hồ sơ giọng (khi có bản thu mới)
Engine f5, mẫu C (đổi sang mẫu F/G: xem đầu file `scripts/build_f5_ref.py`):
```bash
python scripts/build_f5_ref.py --audio "Giọng Kim Chi dự phòng 36 câu.mp3" --seg 62.22-67.95 \
  --text "Một khay cơm của Senorita có đủ đạm, rau và tinh bột tốt, ăn no mà vẫn nhẹ bụng." --out ~/kimchi_voice
```
Ngữ điệu câu sinh ra bắt chước đoạn mẫu: muốn giọng vui hơn hay chậm hơn thì chọn đoạn mẫu như thế. Lời ghi phải khớp từng chữ.

Engine vieneu:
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
