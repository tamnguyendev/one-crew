# Sổ chi tiêu

## Phiên bản ban đầu

- `add` ghi một khoản chi gồm ngày, số tiền và ghi chú vào `expenses.json`.
- `list` hiển thị các khoản chi từ ngày cũ đến ngày mới.
- `total` cộng số tiền theo từng tháng.

## Task 1 — Thêm danh mục

- Lệnh `add` nhận thêm tùy chọn `--category`.
- Khi lưu, bỏ khoảng trắng ở hai đầu danh mục và chuyển về chữ thường.
- Nếu người dùng bỏ qua `--category`, dùng danh mục `other`.
- Khoản chi cũ thiếu trường `category` cũng được hiểu là `other`.

Ví dụ: `--category " Food "` phải lưu thành `"food"`.

## Task 2 — Lọc theo danh mục

- Lệnh `list` nhận tùy chọn `--category`.
- Hàm `logic.list_expenses(expenses, category=None)` trả về tất cả khoản chi
  nếu không truyền danh mục.
- Khi có danh mục, chỉ trả về các khoản khớp sau khi bỏ khoảng trắng
  hai đầu và chuyển về chữ thường. Ví dụ: `" FOOD "` khớp với `"food"`.
- Khi lọc `"other"`, kết quả gồm cả khoản chi cũ thiếu trường `category`.
- Kết quả vẫn xếp từ ngày cũ đến ngày mới. Nếu không có khoản nào khớp,
  `list` không in dòng nào và kết thúc thành công.