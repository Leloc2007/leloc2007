# Báo cáo: giọng Kim Chi chạy local (11/12/2026)

## Cập nhật sau khi anh Lộc nghe: chuyển sang engine F5 (mặc định)
Anh Lộc nghe thấy bản VieNeu bên dưới **ngả giọng Bắc**, xa giọng chị Chi hơn bản Vbee. Anh duyệt 3 mẫu F5-TTS tiếng Việt
(hynt) là C, F và G. Skill giờ có engine `f5` (mặc định) chép giọng từ một đoạn thu thật; VieNeu vẫn giữ lại làm `--engine vieneu`.

| Mẫu chép | Đoạn thu | Giây/câu (CPU 4 nhân) | Giống giọng* | CER 5 câu test | Câu khớp tuyệt đối |
|---|---|---|---|---|---|
| **C (mặc định)** | file 36 câu, 1 câu 5,7 s | **26-29 s** | 0,70 | 3,0% | 2/5 |
| F | file 28 s, 2 câu 8,8 s | 36-39 s | 0,66 | 2,1% | 3/5 |
| G | file gốc 108 s, 2 câu 11,7 s | 45-52 s | 0,66 | 3,4% | 2/5 |

\* Thước đo máy ở mục "Cách đo". Trước đây nó chấm VieNeu cao hơn Vbee, trái với tai anh Lộc, nên chỉ để tham khảo.

- Nạp mô hình 7 s. RAM đỉnh **3,8 GB**. Mẫu càng dài thì đọc càng chậm, vì F5 xử lý cả mẫu lẫn câu mới.
- Lỗi Whisper bắt được gần hết là cặp âm miền Nam dễ lẫn, Whisper cũng nghe nhầm y như vậy trên giọng thật của chị Chi:
  "nhồi" thành "nhòi", "lừng" thành "lần", "Senorita" thành "Xe Norita", "cắt" thành "các".
- Số tiền và giờ (mẫu C), Whisper nghe lại: 70.000, 335.000, 1.280.000, "11 giờ tới 12 giờ", "thứ 2 tới thứ 6" đều đúng số.
  Câu khó "Mực xào sa tế cay cay, chả ức gà lá lốt thơm lừng." khớp tuyệt đối (VieNeu trước đây sai câu này).
- Dung lượng: torch CPU ~0,8 GB + f5-tts và thư viện ~1 GB + mô hình 1,35 GB + vocoder 52 MB ≈ **3,3-3,5 GB**.
- Máy chạy được: cần **≥ 4 GB RAM trống**. Muse (6 GB) chạy được, ước 70-85 s/câu. VPS Javis (~2 GB trống) **không đủ**, giữ vieneu.
  Có GPU thì ~1-2 s/câu.

### Giấy phép engine f5: KHÔNG dùng thương mại
- `hynt/F5-TTS-Vietnamese-ViVoice`: **CC-BY-NC-SA-4.0**. F5-TTS gốc (SWivid) cũng CC-BY-NC vì dữ liệu Emilia. Code f5-tts: MIT.
- Video của Senorita dùng để bán cơm, tức là **dùng thương mại**. Dùng engine f5 cho video thật là trái giấy phép, trừ khi
  xin được phép riêng của tác giả hynt.
- Phương án hợp lệ để thương mại: (a) xin phép tác giả hynt; (b) fine-tune VieNeu (Apache-2.0) bằng giọng chị Chi
  (mục "bước tiếp theo" bên dưới) để có giọng Nam mà vẫn thương mại được; (c) tiếp tục dùng Vbee.

---

## Báo cáo vòng đầu (engine VieNeu)

### Kết luận ngắn
- **Mô hình chọn: VieNeu-TTS v3 Turbo (Apache-2.0)**, nhưng dùng khác cách Muse đã thử ở 3 điểm:
  1. **Hồ sơ giọng trung bình 16 câu** của bản thu 36 câu, thay vì 1 đoạn 5-8 giây.
  2. **Không khử nhiễu mẫu trước khi trích giọng**, mà khử nhiễu đầu ra. Khử nhiễu mẫu làm mất âm sắc.
  3. **Tạo nhiều bản rồi tự chọn bản tốt nhất**: nghe lại bằng Whisper chạy local để bắt lỗi chữ, rồi chọn bản giống giọng nhất. Chưa đạt thì tạo thêm, tối đa 6 bản.
- Đo bằng máy, giọng nhân bản **giống chị Chi hơn bản Vbee đã duyệt**. Lỗi chữ ngang mức Whisper nghe chính giọng thật của chị.
- **Tiêu chí cuối cùng là tai anh Lộc.** Em không nghe được, chỉ đo được bằng máy. Nhờ anh nghe 3 lượt × 5 câu test, so với 5 câu Vbee.

## Máy thử
Máy ảo Claude Code: 4 vCPU x86-64, 15 GB RAM, **không GPU**, Linux, Python 3.13. Không có máy GPU nào trong tài khoản để thử.

## Cách đo
- **Độ giống giọng:** cosine giữa đặc trưng giọng ECAPA (speechbrain) của audio và đặc trưng trung bình 16 câu thu thật. Trước khi đo, khử nhiễu cả hai phía cho công bằng, vì bản thu thật có tiếng ồn nền khoảng -41 dB.
- **Độ đúng chữ:** Whisper large-v3 nghe lại, tính CER (tỉ lệ ký tự sai) so với văn bản. Mô hình này độc lập với Whisper turbo dùng để chọn bản trong skill.
- Chọn tham số trên bộ 5 câu dev riêng, không dùng 5 câu test, để tránh "học tủ". Các câu trong bản thu trùng với câu test đã bị loại khỏi mẫu.

| Nguồn | Giống giọng (0-1) | CER | Câu khớp tuyệt đối |
|---|---|---|---|
| Giọng thật chị Chi, 16 câu (trần trên) | 0,84* | 1,3% | 11/16 |
| **Vbee Clone Pro đã duyệt, 5 câu test** | **0,59** | 0% | 5/5 |
| VieNeu kiểu Muse (1 đoạn mẫu, khử nhiễu mẫu) | 0,50 | 1,4% | — |
| F5-TTS Việt (hynt, 1000h), CPU | 0,72 | 1,5% | 3/5 |
| F5-TTS Việt (Zalopay) | 0,70 | 15,7% | 0/5 |
| **Skill này, 5 câu test, lượt 1** | 0,68 | 1,6% | 2/5 |
| **Skill này, lượt 2** | 0,71 | 1,3% | 2/5 |
| **Skill này, lượt 3** | 0,68 | 0,4% | 4/5 |

\* Giữa các câu thật với nhau (mỗi câu so với trung bình các câu còn lại).

Ghi chú:
- Các lỗi Whisper bắt được phần lớn là cặp âm miền Nam dễ lẫn: chỉ/trị, suất/xuất, cắt/gắt, nhồi/ngồi. Whisper cũng nghe nhầm y như vậy trên giọng thật của chị Chi, ví dụ "Chả ức gà" thành "Chả, ớt, gà", "luộc" thành "lụt".
- F5-TTS bản hynt cũng tốt, nhưng giấy phép **CC-BY-NC-SA (cấm thương mại)** và chậm gấp ~3 lần trên CPU, nên loại. F5 Zalopay (CC-BY-4.0, nhưng tinh chỉnh từ F5 gốc vốn giấy phép phi thương mại) đọc sai chữ nhiều, nên cũng loại.

## Số tiền, giờ, tên món
Văn bản được chuẩn hoá sang chữ trước khi đọc, theo kiểu miền Nam: 70.000 đồng → "bảy chục ngàn đồng", 1.280.000 → "một triệu hai trăm tám chục ngàn", 11 giờ, thứ 2 → thứ hai, 45k, 15%.

| Câu thử | Whisper large-v3 nghe lại |
|---|---|
| Giá một suất cơm là 70.000 đồng nha các chị. | đúng hoàn toàn |
| Gói tuần 5 suất chỉ 335.000 đồng thôi. | đúng (nghe "xuất") |
| Gói tháng 20 suất là 1.280.000 đồng. | số đúng; "Gói" nghe thành "Rồi" |
| Bếp giao cơm từ 11 giờ tới 12 giờ trưa, thứ 2 tới thứ 6. | số và giờ đúng; "giao" nghe thành "xào" |
| Mực xào sa tế cay cay, chả ức gà lá lốt thơm lừng. | **lỗi nhiều nhất**: "Mực" thành "Bột", "chả ức" thành "trà ướt" |

Kết luận: số tiền và giờ đọc ổn định. Câu dài nhiều tên món liền nhau vẫn là điểm yếu, cần anh nghe kiểm tra. Mẹo: tách câu ngắn, mỗi câu 1-2 tên món.

## Thời gian trên máy thử (4 vCPU, không GPU)

| Chế độ | Mỗi câu (3-4 giây audio) | 5 câu/video | RAM đỉnh |
|---|---|---|---|
| Nhanh: `--candidates 1 --verify off` | 3,3-4,7 s | ~21 s | 1,7 GB |
| Mặc định: 3 bản, chọn theo giọng | 9-13 s | ~1 phút | 2,4 GB |
| **Kỹ nhất (khuyên dùng): `--verify asr`** | 17-29 s, câu khó tới 47 s | ~2 phút | 3,8 GB |

Nạp mô hình mất khoảng 3 giây. Máy Muse (khoảng 1,5 CPU) ước chậm hơn 2,5-3 lần, tức chế độ kỹ nhất mất khoảng 5-6 phút cho 1 video. Có GPU thì dưới 2 giây/câu.

## Dung lượng cài đặt
- Lõi: thư viện Python khoảng 0,8 GB, mô hình VieNeu + codec khoảng 0,6 GB, **tổng khoảng 1,5 GB**. Không cần PyTorch.
- Thêm kiểm tra chữ: faster-whisper khoảng 0,2 GB, mô hình large-v3-turbo khoảng 1,6 GB, **tổng khoảng 3,3 GB**.
- Hồ sơ giọng khoảng 10 KB, để riêng ngoài skill.

## Giấy phép
- VieNeu-TTS v3 Turbo: Apache-2.0, dùng thương mại được. Codec MOSS-Audio-Tokenizer-Nano (Apache-2.0) và sea-g2p (Apache-2.0) đi kèm SDK.
- faster-whisper: MIT. Whisper large-v3-turbo: MIT.
- Cần sự đồng ý của chị Kim Chi cho việc nhân bản giọng: chị đã tự thu mẫu cho mục đích này.

## Watermark
VieNeu SDK 3.8.7 chỉ gắn watermark (Resemble Perth, không nghe thấy) khi có cài gói `resemble-perth`, gói này kéo theo PyTorch khoảng 1 GB.

**Quyết định mặc định: TẮT.** Lý do: giữ bản cài nhẹ, không cần PyTorch. Bước khử nhiễu và nén MP3 cũng làm watermark yếu đi.

Thay vào đó, nên bật nhãn "nội dung do AI tạo" trên TikTok, Facebook và YouTube khi đăng. Muốn bật watermark: `pip install resemble-perth torch` rồi đặt `watermark = true` trong config. Lúc đó watermark gắn ngay sau khi tạo, trước bước khử nhiễu.

## Giới hạn còn tồn tại
1. Độ giống đo bằng máy (0,68-0,71) cao hơn Vbee (0,59) nhưng còn xa giọng thật (0,84). **Tai anh Lộc mới là thước đo.**
2. Ngữ điệu bám theo câu neo (câu 38, "Chúc các chị…"). Câu hỏi và câu cảm thán vẫn đọc khá đều.
3. Tên món lạ hoặc nhiều tên món liền nhau đôi khi đọc lệch. Chế độ `--verify asr` báo lỗi (mã thoát 2) khi sau 6 lần vẫn chưa khớp.
4. Từ tiếng Anh (Healthy Station) đọc theo kiểu Việt hoá của mô hình.
5. Mỗi lần chạy cho kết quả hơi khác nhau, vì mô hình lấy mẫu ngẫu nhiên. Đó là lý do cần chọn bản tốt nhất.

## Nếu anh nghe chưa đạt: bước tiếp theo
1. **Fine-tune LoRA VieNeu v3 Turbo** trên giọng chị Chi. SDK có sẵn script, cần GPU. Bản thu 36 câu (3,5 phút) là hơi ít: nên thu thêm khoảng 15-30 phút (100-300 câu) theo kịch bản cũ.
   - Cấu hình GPU tối thiểu: 1 card 12-24 GB (RTX 3060 12GB, 3090 hoặc 4090). Train khoảng 1-3 giờ.
   - Chi phí thuê GPU theo giờ (RunPod, Vast.ai): khoảng 0,3-0,8 USD/giờ, tức **dưới 5 USD một lần train**. Lưu ý: thuê máy là đưa mẫu giọng lên máy của bên thứ ba, nên xoá sạch sau khi train.
   - Phương án giữ dữ liệu trong nhà: mua RTX 3060 12GB cũ, khoảng 5-7 triệu đồng, gắn vào máy bàn.
   - Sau fine-tune, skill vẫn chạy CPU như hiện tại, chỉ thay file mô hình.
2. Thu lại mẫu chất lượng cao hơn: phòng tắt quạt, micro cài áo. Tiếng ồn nền hiện tại khoảng -41 dB là giới hạn chính của độ giống.
3. Đổi câu neo: dựng lại hồ sơ với `--anchor-id` khác, nghe so rồi chọn câu có ngữ điệu "thuyết minh video" nhất.
