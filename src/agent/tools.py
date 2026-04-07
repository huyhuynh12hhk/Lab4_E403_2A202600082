import json
import os
from langchain_core.tools import tool

# Resolve paths relative to project root (works regardless of working directory)
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

with open(os.path.join(_ROOT, "data", "flight_db.json"), encoding="utf-8") as _f:
    FLIGHTS_DB: dict = json.load(_f)

with open(os.path.join(_ROOT, "data", "hotel_db.json"), encoding="utf-8") as _f:
    HOTELS_DB: dict = json.load(_f)


def _fmt_price(amount: int) -> str:
    """Format integer VND with dot separators, e.g. 1450000 → '1.450.000đ'."""
    return f"{amount:,}đ".replace(",", ".")


@tool
def search_flights(origin: str, destination: str) -> str:
    """
    Tìm kiểm các chuyến bay giữa hai thành phố.
    Tham số:
    - origin: thành phố khởi hành (VD: 'Hà Nội', 'Hồ Chí Minh')
    - destination: thành phố đến (VD: 'Đà Nẵng', 'Phú Quốc')
    Trả về danh sách chuyến bay với hãng, giờ bay, giá vé.
    Nếu không tìm thấy tuyến bay, trả về thông báo không có chuyến.
    """
    forward_key = f"{origin} - {destination}"
    reverse_key = f"{destination} - {origin}"

    flights = FLIGHTS_DB.get(forward_key) or FLIGHTS_DB.get(reverse_key)

    if not flights:
        return f"Không tìm thấy chuyến bay từ {origin} đến {destination}."

    lines = [f"Các chuyến bay từ {origin} đến {destination}:\n"]
    for i, f in enumerate(flights, 1):
        lines.append(
            f"{i}. {f['airline']} | {f['departure']} → {f['arrival']} "
            f"| {f['class'].capitalize()} | {_fmt_price(f['price'])}"
        )
    return "\n".join(lines)


@tool
def search_hotels(city: str, max_price_per_night: int = 99_999_999) -> str:
    """
    Tìm kiếm khách sạn tại một thành phố, có thể lọc theo giá tối đa mỗi đêm.

    Tham số:
    - city: tên thành phố (VD: 'Đà Nẵng', 'Phú Quốc', 'Hồ Chí Minh')
    - max_price_per_night: giá tối đa mỗi đêm (VNĐ), mặc định không giới hạn
    
    Trả về danh sách khách sạn phù hợp với tên, số sao, giá, khu vực, rating.
    """
    # Exact match first; fall back to case-insensitive so new cities always resolve
    hotels = HOTELS_DB.get(city) or next(
        (v for k, v in HOTELS_DB.items() if k.lower() == city.lower()), None
    )
    if not hotels:
        available = ", ".join(HOTELS_DB.keys())
        return f"Không có dữ liệu khách sạn tại {city}. Các thành phố hiện có: {available}."

    filtered = [h for h in hotels if h["price_per_night"] <= max_price_per_night]

    if not filtered:
        return (
            f"Không tìm thấy khách sạn tại {city} với giá dưới "
            f"{_fmt_price(max_price_per_night)}/đêm. Hãy thử tăng ngân sách."
        )

    # Sort by rating descending
    filtered.sort(key=lambda h: h["rating"], reverse=True)

    lines = [f"Khách sạn tại {city} (giá ≤ {_fmt_price(max_price_per_night)}/đêm):\n"]
    for i, h in enumerate(filtered, 1):
        stars = "★" * h["stars"]
        lines.append(
            f"{i}. {h['name']} {stars} | {h['area']} "
            f"| {_fmt_price(h['price_per_night'])}/đêm | Rating: {h['rating']}/5"
        )
    return "\n".join(lines)


@tool
def calculate_budget(total_budget: int, expenses: str) -> str:
    """
    Tính toán ngân sách còn lại sau khi trừ các khoản chi phí.

    Tham số:
    - total_budget: tổng ngân sách ban đầu (VNĐ)
    - expenses: chuỗi mô tả các khoản chi, mỗi khoản cách nhau bởi dấu phẩy,
                định dạng 'tên_khoản:số_tiền' (VD: 'vé_máy_bay:890000,khách_sạn:650000')

    Trả về bảng chi tiết các khoản chi và số tiền còn lại.
    Nếu vượt ngân sách, cảnh báo rõ ràng số tiền thiếu.
    """
    parsed: dict[str, int] = {}
    for item in expenses.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            return (
                f"Lỗi định dạng: '{item}' không đúng cú pháp 'tên:số_tiền'. "
                "Vui lòng dùng định dạng 'vé_máy_bay:890000,khách_sạn:650000'."
            )
        name, _, raw_amount = item.partition(":")
        try:
            parsed[name.strip()] = int(raw_amount.strip())
        except ValueError:
            return f"Lỗi: '{raw_amount.strip()}' không phải số nguyên hợp lệ cho khoản '{name}'."

    total_spent = sum(parsed.values())
    remaining = total_budget - total_spent

    lines = ["Bảng chi phí:"]
    for name, amount in parsed.items():
        label = name.replace("_", " ").capitalize()
        lines.append(f"  - {label}: {_fmt_price(amount)}")

    lines.append(f"Tổng chi: {_fmt_price(total_spent)}")
    lines.append(f"Ngân sách: {_fmt_price(total_budget)}")

    if remaining >= 0:
        lines.append(f"Còn lại: {_fmt_price(remaining)}")
    else:
        lines.append(f"Còn lại: -{_fmt_price(abs(remaining))}")
        lines.append(f"Vượt ngân sách {_fmt_price(abs(remaining))}! Cần điều chỉnh.")

    return "\n".join(lines)
