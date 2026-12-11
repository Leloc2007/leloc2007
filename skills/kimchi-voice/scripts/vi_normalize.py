"""Chuẩn hoá văn bản tiếng Việt trước khi đưa vào TTS (đọc kiểu miền Nam).

70.000 đồng -> bảy chục ngàn đồng ; 1.280.000 đồng -> một triệu hai trăm tám chục ngàn đồng
11 giờ / 11h -> mười một giờ ; 30 ngày -> ba mươi ngày ; thứ 2 -> thứ hai ; 70k -> bảy chục ngàn
Không phụ thuộc thư viện ngoài.
"""
import re
import unicodedata

DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _two(n, full, southern):
    """Đọc số 0..99. full=True khi đứng sau hàng trăm (cần 'lẻ')."""
    if n < 10:
        return ("lẻ " if full else "") + DIGITS[n] if (full and n > 0) else DIGITS[n]
    tens, unit = divmod(n, 10)
    if tens == 1:
        head = "mười"
    else:
        head = DIGITS[tens] + (" chục" if southern and unit == 0 and not full else " mươi")
    if unit == 0:
        return head
    if unit == 1 and tens > 1:
        return head + " mốt"
    if unit == 5:
        return head + " lăm"
    if unit == 4 and tens > 1:
        return head + " bốn"
    return head + " " + DIGITS[unit]


def _three(n, full, southern):
    """Đọc số 0..999; full=True nếu có nhóm lớn hơn phía trước."""
    h, r = divmod(n, 100)
    if h == 0 and not full:
        return _two(r, False, southern)
    out = DIGITS[h] + " trăm"
    if r == 0:
        return out
    if r < 10:
        return out + " lẻ " + DIGITS[r]
    return out + " " + _two(r, False, southern)


def number_to_words(n, southern=True):
    if n == 0:
        return "không"
    units = ["", " ngàn" if southern else " nghìn", " triệu", " tỷ"]
    groups = []
    while n > 0:
        groups.append(n % 1000)
        n //= 1000
    words = []
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        if g == 0:
            continue
        full = i < len(groups) - 1
        words.append(_three(g, full, southern and i > 0) + units[i])
    return " ".join(words).replace("  ", " ").strip()


def _num(s):
    return int(s.replace(".", "").replace(",", ""))


def normalize(text, southern=True):
    t = unicodedata.normalize("NFC", text)
    nw = lambda m, g=0: number_to_words(_num(m.group(g if g else 1)), southern)
    # 70k / 70K -> bảy chục ngàn
    t = re.sub(r"\b(\d+)\s?[kK]\b", lambda m: number_to_words(int(m.group(1)) * 1000, southern), t)
    # tiền: 70.000đ, 70.000 đ, 70.000 VND
    t = re.sub(r"(\d[\d.,]*)\s?(đ|₫|vnđ|vnd|VNĐ|VND)\b", lambda m: number_to_words(_num(m.group(1)), southern) + " đồng", t)
    # giờ: 11h, 11h30, 11:30
    t = re.sub(r"\b(\d{1,2})[h:](\d{2})\b", lambda m: f"{number_to_words(int(m.group(1)), southern)} giờ {number_to_words(int(m.group(2)), southern)}", t)
    t = re.sub(r"\b(\d{1,2})h\b", lambda m: f"{number_to_words(int(m.group(1)), southern)} giờ", t)
    # phần trăm
    t = re.sub(r"(\d+)\s?%", lambda m: number_to_words(int(m.group(1)), southern) + " phần trăm", t)
    # thứ 2..7 -> thứ hai.., thứ 4 -> thứ tư
    t = re.sub(r"\b(thứ|Thứ)\s+([2-7])\b", lambda m: m.group(1) + " " + {"2": "hai", "3": "ba", "4": "tư", "5": "năm", "6": "sáu", "7": "bảy"}[m.group(2)], t)
    # số có dấu chấm ngăn nghìn: 1.280.000
    t = re.sub(r"\b\d{1,3}(?:\.\d{3})+\b", lambda m: number_to_words(_num(m.group(0)), southern), t)
    # số thường
    t = re.sub(r"\b\d+\b", lambda m: number_to_words(int(m.group(0)), southern), t)
    t = t.replace("&", " và ").replace("+", " cộng ")
    return re.sub(r"\s+", " ", t).strip()


if __name__ == "__main__":
    import sys
    tests = sys.argv[1:] or [
        "Giá một suất cơm là 70.000 đồng, gói tuần 5 suất 335.000 đồng, gói tháng 20 suất 1.280.000 đồng.",
        "Bếp giao cơm từ 11 giờ tới 12 giờ trưa, thứ 2 tới thứ 6 hằng tuần.",
        "30 ngày không trùng món, chỉ 45k, giảm 15%, 11h30 nha, 105 món, 2.021 khách, 1.000.005",
    ]
    for s in tests:
        print(normalize(s))
