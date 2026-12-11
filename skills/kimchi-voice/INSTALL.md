# Cài đặt kimchi-voice

Skill gồm code (thư mục này) và **hồ sơ giọng** (`profile.npz`, `profile.json`) để riêng.
Code dùng chung cho mọi máy; hồ sơ giọng là dữ liệu cá nhân của chị Kim Chi, chỉ chép vào máy được phép, không commit vào git công khai.

## Yêu cầu chung

| | Tối thiểu | Khuyến nghị |
|---|---|---|
| CPU | 1-2 nhân x86-64 hoặc ARM64 | 4 nhân |
| RAM | 3 GB trống (4 GB nếu bật `--verify asr`) | 8 GB |
| GPU | không cần | CUDA ≥ 12.8 thì tự dùng, nhanh hơn nhiều |
| Đĩa | 1,5 GB (lõi) | 3,2 GB (lõi + kiểm tra chữ bằng Whisper) |
| Phần mềm | Python 3.10-3.13, ffmpeg | |
| Mạng | chỉ lần cài đầu (pip + tải mô hình từ huggingface.co) | sau đó chạy offline |

Các bước giống nhau ở mọi môi trường, khác nhau chỗ đặt thư mục:

```bash
# 1. chép thư mục skill vào nơi agent đọc skill (xem từng môi trường bên dưới)
cd <thư-mục-skill>/kimchi-voice

# 2. môi trường Python riêng
python3 -m venv .venv
. .venv/bin/activate                       # Windows: .venv\Scripts\activate
pip install -r requirements.txt            # lõi, ~0,8 GB, không cần PyTorch
pip install -r requirements-verify.txt     # tuỳ chọn: nghe lại kiểm tra chữ

# 3. chép hồ sơ giọng (thư mục kimchi_voice/ có profile.npz) vào máy, ví dụ ~/kimchi_voice
#    rồi tạo config
cp config.example.toml config.toml         # sửa voice_dir = "~/kimchi_voice"

# 4. chạy thử (lần đầu tự tải mô hình ~0,6 GB; bật verify asr tải thêm Whisper ~1,6 GB)
python scripts/kimchi_tts.py --config config.toml \
  --text "Senorita nè! Cắt đôi là thấy lòng trứng vàng ươm nha." --out test.mp3
```

Muốn chạy hoàn toàn offline sau khi đã tải mô hình: đặt `HF_HUB_OFFLINE=1`.
Đổi chỗ lưu mô hình (ví dụ ổ lớn hơn): đặt `HF_HOME=/duong/dan`.

## Hồ sơ giọng

Hồ sơ giọng hiện tại dựng từ "Giọng Kim Chi dự phòng 36 câu.mp3" (16 câu sạch, mốc thời gian trong `assets/segments_36cau.tsv`, câu neo `38`).
Bản đã dựng sẵn nằm trong thư mục Drive "Giọng Kim Chi Senorita" (file `kimchi_voice.zip`). Giải nén ra `~/kimchi_voice`.

Dựng lại từ bản thu gốc (ví dụ khi có bản thu mới, hoặc trên máy khác):
```bash
python scripts/build_voice.py --long-audio "Giọng Kim Chi dự phòng 36 câu.mp3" \
  --segments assets/segments_36cau.tsv --anchor-id 38 --out ~/kimchi_voice
```
Bản thu mới: thu 20-40 câu ở phòng yên tĩnh, lập file TSV `id<TAB>giây bắt đầu<TAB>giây kết thúc` cho các câu sạch, chạy lệnh trên.

---

## Javis (VPS Linux)

```bash
sudo apt-get update && sudo apt-get install -y ffmpeg python3-venv
mkdir -p ~/skills && cd ~/skills
# chép thư mục kimchi-voice vào đây (scp/rsync/git), rồi:
cd kimchi-voice && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r requirements-verify.txt
# hồ sơ giọng: scp kimchi_voice.zip lên VPS, giải nén ~/kimchi_voice, chmod 700 ~/kimchi_voice
cp config.example.toml config.toml
```
- VPS dùng chung nhiều dịch vụ: đặt `threads = 2` trong config để không chiếm hết CPU.
- Gọi từ Javis: chạy lệnh `~/skills/kimchi-voice/.venv/bin/python ~/skills/kimchi-voice/scripts/kimchi_tts.py --config ~/skills/kimchi-voice/config.toml --text-file <file> --out-dir <thư mục>`; đọc `--report` để lấy thời gian và cảnh báo.
- Đặt VPS ở chế độ chỉ đọc cho `~/kimchi_voice` với người dùng khác (`chmod 700`).

## Muse

Muse cài skill tự viết vào `~/workspace/custom-skills/`.
```bash
mkdir -p ~/workspace/custom-skills && cd ~/workspace/custom-skills
# chép thư mục kimchi-voice vào đây
cd kimchi-voice && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt          # máy Muse 6 GB RAM: lõi chạy tốt
pip install -r requirements-verify.txt   # nên cài; nếu thiếu RAM thì dùng verify = "speaker"
cp config.example.toml config.toml       # voice_dir trỏ tới hồ sơ giọng; threads = 1 hoặc 2
```
- Máy Muse khoảng 1,5 CPU: ước tính chậm hơn máy thử 2,5-3 lần (xem REPORT.md). Với 5 câu/video, `--verify asr` mất vài phút; cần nhanh thì `--candidates 2 --verify speaker`.
- Quy trình video: tạo `kichban.txt` (mỗi dòng 1 câu) → chạy skill → được `01.mp3`... → dựng video như cũ, không cần mở Vbee.

## Claude Code

Claude Code đọc skill ở `~/.claude/skills/<tên>/SKILL.md` (dùng cho mọi dự án) hoặc `.claude/skills/<tên>/` trong một dự án.
```bash
mkdir -p ~/.claude/skills && cp -r kimchi-voice ~/.claude/skills/
cd ~/.claude/skills/kimchi-voice && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r requirements-verify.txt
cp config.example.toml config.toml   # sửa voice_dir
```
Sau đó chỉ cần nói "đọc kịch bản này bằng giọng Kim Chi"; Claude Code thấy skill qua phần mô tả trong SKILL.md và gọi script bằng `.venv/bin/python`.
Trên Claude Code cloud (máy ảo), cần cho phép mạng tới `huggingface.co` và CDN tải file của nó (`*.hf.co`) cho lần tải mô hình đầu tiên.

## Codex

Codex đọc skill cùng chuẩn SKILL.md, ở `~/.codex/skills/<tên>/` (hoặc `.codex/skills/` trong dự án).
```bash
mkdir -p ~/.codex/skills && cp -r kimchi-voice ~/.codex/skills/
cd ~/.codex/skills/kimchi-voice && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r requirements-verify.txt
cp config.example.toml config.toml   # sửa voice_dir
```
Nếu bản Codex đang dùng chưa đọc thư mục skills, thêm vào `AGENTS.md` của dự án:
```markdown
## Giọng Kim Chi
Khi cần tạo giọng đọc tiếng Việt giọng Kim Chi cho video Senorita, đọc và làm theo ~/.codex/skills/kimchi-voice/SKILL.md.
Lệnh: ~/.codex/skills/kimchi-voice/.venv/bin/python ~/.codex/skills/kimchi-voice/scripts/kimchi_tts.py --config ~/.codex/skills/kimchi-voice/config.toml --text-file kichban.txt --out-dir voice_mp3/ --verify asr
```
Codex chạy trong sandbox: lần đầu cần cho phép mạng để tải mô hình, hoặc tải trước bằng tay rồi đặt `HF_HUB_OFFLINE=1`.

## Máy có GPU (tuỳ chọn)

```bash
pip install torch==2.8.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
pip install "transformers==4.57.6"
pip install -r requirements.txt -r requirements-verify.txt
```
VieNeu tự chuyển sang GPU; Whisper (`--verify asr`) cũng tự dùng GPU. Một câu còn dưới 1-2 giây.

## Xử lý sự cố
- `Thiếu ffmpeg`: cài ffmpeg như trên.
- `Không thấy hồ sơ giọng`: kiểm tra `voice_dir` hoặc `KIMCHI_VOICE_DIR` trỏ đúng thư mục có `profile.npz`.
- Tải mô hình lỗi 403/timeout: máy cần ra được `huggingface.co` lần đầu.
- Mã thoát 2: có câu nghe lại không khớp chữ sau 6 lần thử. Sửa câu (tách ngắn, viết rõ số) hoặc nghe kiểm tra trước khi dùng.
