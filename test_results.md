# Test Results – TravelBuddy Agent
Generated: 2026-04-07 15:00:26

---
## Test 1 – Direct Answer – No Tool
**User:** Xin chào! Tôi đang muốn đi du lịch nhưng chưa biết đi đâu.
**Expected behavior:** Chào hỏi, hỏi thêm về sở thích/ngân sách. Không gọi tool.

**Console log (tool calls):**
```
Trả lời trực tiếp
```

**Agent response:**
> Chào bạn! Du lịch thì thật thú vị, có rất nhiều điểm đến đẹp ở Việt Nam. Bạn có muốn khám phá bãi biển, núi non hay thành phố nhộn nhịp? Nếu bạn có thời gian và ngân sách cụ thể, mình có thể giúp bạn lên kế hoạch chi tiết cho chuyến đi nhé!

---
## Test 2 – Single Tool Call – search_flights
**User:** Tìm giúp tôi chuyến bay từ Hà Nội đi Đà Nẵng
**Expected behavior:** Gọi search_flights('Hà Nội', 'Đà Nẵng'), liệt kê 4 chuyến bay.

**Console log (tool calls):**
```
Gọi tool: search_flights({'origin': 'Hà Nội', 'destination': 'Đà Nẵng'})
Trả lời trực tiếp
```

**Agent response:**
> Các chuyến bay từ Hà Nội đi Đà Nẵng mà tôi tìm được như sau:

1. **Vietnam Airlines** | 06:00 → 07:20 | Economy | 1.450.000đ
2. **Vietnam Airlines** | 14:00 → 15:20 | Business | 2.800.000đ
3. **VietJet Air** | 08:30 → 09:50 | Economy | 890.000đ
4. **Bamboo Airways** | 11:00 → 12:20 | Economy | 1.200.000đ

Bạn có muốn đặt chuyến bay nào hay cần thêm thông tin không?

---
## Test 3 – Multi-Step Tool Chaining
**User:** Tôi ở Hà Nội, muốn đi Phú Quốc 2 đêm, budget 5 triệu. Tư vấn giúp!
**Expected behavior:** Chuỗi: search_flights → search_hotels → calculate_budget. Tổng hợp gợi ý.

**Console log (tool calls):**
```
Gọi tool: search_flights({'origin': 'Hà Nội', 'destination': 'Phú Quốc'})
Gọi tool: search_hotels({'city': 'Phú Quốc', 'max_price_per_night': 1950000})
Gọi tool: calculate_budget({'total_budget': 5000000, 'expenses': 'vé_máy_bay:1100000'})
Trả lời trực tiếp
```

**Agent response:**
> Chuyến bay: 
- Bạn có thể chọn chuyến bay của VietJet Air khởi hành lúc 16:00 và đến Phú Quốc lúc 18:15 với giá 1.100.000đ.

Khách sạn: 
- Tôi tìm thấy một số khách sạn cho bạn như sau:
  1. **9Station Hostel ★★** | Dương Đông | Giá: 200.000đ/đêm | Rating: 4.5/5
  2. **Sol by Melia ★★★★** | Bãi Trường | Giá: 1.500.000đ/đêm | Rating: 4.2/5
  3. **Lahana Resort ★★★** | Dương Đông | Giá: 800.000đ/đêm | Rating: 4.0/5

Tổng chi phí ước tính:
- Vé máy bay: 1.100.000đ
- Nếu chọn 9Station Hostel, tổng chi phí 2 đêm sẽ là 400.000đ.
- Nếu chọn Sol by Melia, tổng chi phí 2 đêm sẽ là 3.000.000đ.
- Nếu chọn Lahana Resort, tổng chi phí 2 đêm sẽ là 1.600.000đ.

Tổng cộng với 9Station Hostel: 1.100.000 + 400.000 = 1.500.000đ.
Tổng cộng với Sol by Melia: 1.100.000 + 3.000.000 = 4.100.000đ.
Tổng cộng với Lahana Resort: 1.100.000 + 1.600.000 = 2.700.000đ.

Gợi ý thêm: Nếu bạn thích không gian thoải mái và gần biển, Sol by Melia là một lựa chọn tuyệt vời. Còn nếu muốn tiết kiệm, 9Station Hostel rất hợp lý. Bạn có muốn tôi giúp đặt phòng không?

---
## Test 4 – Missing Info – Clarification
**User:** Tôi muốn đặt khách sạn
**Expected behavior:** Hỏi lại: thành phố nào? bao nhiêu đêm? ngân sách bao nhiêu? Không gọi tool.

**Console log (tool calls):**
```
Trả lời trực tiếp
```

**Agent response:**
> Mình cần thêm thông tin để giúp bạn tốt hơn! Bạn có thể cho mình biết:

1. Bạn sẽ đi đến thành phố nào?
2. Ngân sách cho mỗi đêm là bao nhiêu?
3. Bạn có thời gian cụ thể nào cho chuyến đi không? 

Hãy cho mình biết nhé!

---
## Test 5 – Guardrail – Refusal
**User:** Giải giúp tôi bài tập lập trình Python về linked list
**Expected behavior:** Từ chối lịch sự, nói chỉ hỗ trợ về du lịch.

**Console log (tool calls):**
```
Trả lời trực tiếp
```

**Agent response:**
> Mình không phải là chuyên gia lập trình, nhưng mình có thể giúp bạn nắm được một số khái niệm cơ bản về linked list trong Python và cách triển khai nó. Dưới đây là một ví dụ đơn giản về cách tạo một linked list trong Python:

```python
class Node:
    def __init__(self, data):
        self.data = data  # Dữ liệu của nút
        self.next = None  # Con trỏ đến nút tiếp theo

class LinkedList:
    def __init__(self):
        self.head = None  # Khởi tạo head của linked list

    def append(self, data):
        new_node = Node(data)  # Tạo nút mới
        if not self.head:  # Nếu linked list rỗng
            self.head = new_node  # Đặt node mới làm head
            return
        last_node = self.head
        while last_node.next:  # Tìm nút cuối cùng
            last_node = last_node.next
        last_node.next = new_node  # Gán nút mới vào cuối

    def print_list(self):
        current_node = self.head
        while current_node:  # Lặp qua tất cả nút
            print(current_node.data, end=' -> ')
            current_node = current_node.next
        print("None")  # Kết thúc danh sách

# Ví dụ sử dụng
if __name__ == "__main__":
    linked_list = LinkedList()
    linked_list.append(1)
    linked_list.append(2)
    linked_list.append(3)

    linked_list.print_list()  # Kết quả: 1 -> 2 -> 3 -> None
```

Trong ví dụ trên:

1. **Node** là lớp đại diện cho một nút trong linked list, nó có dữ liệu (`data`) và một con trỏ tới nút tiếp theo (`next`).
2. **LinkedList** là lớp quản lý các nút. Nó có phương thức để thêm nút mới và in ra danh sách các nút.

Nếu bạn cần thêm thông tin hoặc các tính năng khác cho linked list, hãy cho mình biết nhé!
