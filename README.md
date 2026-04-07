# TravelBuddy - Trợ lý Du lịch Thông minh

TravelBuddy là trợ lý du lịch sử dụng LangGraph, giúp:
- Tìm chuyến bay
- Tìm khách sạn
- Tính toán ngân sách chuyến đi

Dữ liệu mẫu hiện tại tập trung vào các điểm đến tại Việt Nam.

## Cấu trúc dự án

```text
lab4_agent/
├── data/
│   ├── flight_db.json        # Dữ liệu chuyến bay
│   ├── hotel_db.json         # Dữ liệu khách sạn
│   └── chat_sessions.db      # SQLite lưu phiên chat và hội thoại (tự động tạo)
├── prompt/
│   └── system_prompt.txt     # System prompt cho agent
├── src/agent/
│   ├── agent.py              # Định nghĩa graph LangGraph
│   ├── tools.py              # search_flights, search_hotels, calculate_budget
│   ├── app.py                # Giao diện Streamlit
│   └── db.py                 # Lớp lưu trữ SQLite cho session/turn
├── tests/
│   └── test_cases.json       # 5 câu test định nghĩa sẵn
├── run_tests.py              # Chạy test tự động -> test_results.md
├── .env                      # API key (không commit)
└── requirements.txt
```

## Cài đặt

1. Tạo và kích hoạt môi trường ảo

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

2. Cài thư viện

```bash
pip install -r requirements.txt
```

3. Cấu hình API key

Tạo file `.env` ở thư mục gốc:

```env
OPENAI_API_KEY=sk-...
```

## Cách chạy

### 1) Chạy chat trên CLI

```bash
python src\agent\agent.py
```

### 2) Chạy giao diện Streamlit

```bash
streamlit run src\agent\app.py
```

Mở trình duyệt tại `http://localhost:8501`.

Trong giao diện có các tab chính:
- `💬 Chat`: hỏi đáp và dùng template nhanh
- `📜 Session History`: truy vấn lịch sử các phiên chat

Lưu ý: phiên chat và hội thoại được lưu vào SQLite (`data/chat_sessions.db`), vì vậy refresh trang không làm mất dữ liệu phiên đang hoạt động.

### 3) Chạy test tự động -> `test_results.md`

```bash
python run_tests.py
```

Script sẽ chạy 5 test case và ghi kết quả ra file `test_results.md`.

## Danh sách tools

| Tool | Mô tả |
|---|---|
| `search_flights(origin, destination)` | Liệt kê các chuyến bay phù hợp giữa hai thành phố |
| `search_hotels(city, max_price_per_night)` | Liệt kê khách sạn theo thành phố, lọc theo mức giá tối đa và sắp xếp theo rating |
| `calculate_budget(total_budget, expenses)` | Tổng hợp chi phí, tính ngân sách còn lại |
