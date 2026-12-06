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

## Task 3 — Xuất CSV

- Thêm lệnh `export --out FILE`. Tham số `--out` là bắt buộc.
- Không truyền `--category` thì xuất tất cả khoản chi. Nếu truyền,
  lọc theo cùng quy tắc với `list --category` ở Task 2.
- Tạo file `expense_book/export.py` với hàm `export_csv(expenses, path)`.
  Hàm ghi CSV bằng thư viện `csv` của Python, mở file với
  `encoding="utf-8"` và `newline=""`.
- Dòng đầu là `date,amount,category,note`. Mỗi khoản chi là một bản ghi,
  sắp từ ngày cũ đến ngày mới. Số tiền là số nguyên, ví dụ `35000`.
- Khoản chi cũ thiếu `category` được xuất với danh mục `other`.
- Nếu không có khoản nào khớp, file CSV vẫn có dòng tiêu đề.
- Khi thành công, in đúng `Exported N expenses to FILE` và trả mã 0.
  N là số khoản thực sự đã xuất sau khi lọc.

## Task 4 — Định dạng tiền VND

- Tạo `expense_book/money.py` với hàm `format_vnd(amount) -> str`.
  Dùng dấu chấm để tách hàng nghìn và một khoảng trắng trước `VND`.
  Ví dụ: 0 → `0 VND`, 999 → `999 VND`, 1000 → `1.000 VND`,
  1234567 → `1.234.567 VND`.
- `list` và `list --category` in mỗi khoản theo mẫu:
  `{date}  {formatted amount}  [{category}]  {note}`.
  Giữa các phần có đúng hai khoảng trắng.
- `total` in mỗi tháng theo mẫu: `{YYYY-MM}: {formatted amount}`.
- JSON vẫn lưu số tiền dạng số nguyên. Cột `amount` trong CSV vẫn là
  số nguyên thô, ví dụ `1234567`. Phạm vi đổi cách hiển thị là `list` và `total`.

Quyết định của chủ project: riêng Task 4, cho phép executor cập nhật
các chuỗi đầu ra mong đợi trong `test_list_all` và `test_list_other`
của `tests/test_filter.py`. Giữ phép so sánh toàn bộ danh sách dòng,
các bản ghi mong đợi và thứ tự của chúng. Các test cũ khác giữ nguyên.

## Task 5 — Từ chối số tiền bằng 0 hoặc âm

- Đưa thao tác thêm khoản chi vào
  `logic.add_expense(expenses, date, amount, note="", category="other")`.
  Khi thành công, hàm thêm khoản chi vào danh sách và trả về bản ghi vừa thêm.
  Giữ cách chuẩn hóa danh mục của Task 1.
- Nếu `amount <= 0`, hàm ném `logic.DataError` với thông báo chính xác
  `Amount must be greater than 0.` và giữ nguyên danh sách đầu vào.
- Lệnh `add` dùng hàm trên. Khi số tiền không hợp lệ, in đúng
  `Error: Amount must be greater than 0.` ra stderr, để stdout rỗng
  và trả mã thoát 2.
- Khi bị từ chối, không ghi `expenses.json`. Nếu file chưa tồn tại thì
  không tạo file; nếu đã tồn tại thì giữ nguyên nội dung.
- `add --amount 1` vẫn thành công, trả mã 0 và lưu đúng một khoản.

## Đồng bộ CLI với starter gốc

- `cli.main(argv=None)` hỗ trợ cả hai cách gọi. Khi truyền danh sách,
  CLI đọc tham số từ danh sách đó. Khi bỏ qua argv, CLI đọc từ terminal.
- `--data FILE` là tùy chọn chung, đặt trước add, list, total hoặc export.
  Mặc định là expenses.json. Cả bốn lệnh dùng tệp dữ liệu đã chọn.
  Với export, --out vẫn chỉ định tệp CSV đầu ra.
- `add --date YYYY-MM-DD` dùng ngày được truyền. Nếu bỏ qua --date,
  dùng ngày hôm nay. Ngày không hợp lệ như yesterday phải báo
  "Error: Date must be YYYY-MM-DD." qua stderr, trả mã 2 và không ghi dữ liệu.
- `main` trả về số nguyên 0 khi lệnh thành công. Giữ hành vi của Task 1–5
  và giữ nguyên 31 test hiện có.

## Kiểm ngày khi thêm khoản chi bằng Python

- `logic.add_expense` chỉ thêm khoản chi khi ngày đúng dạng `YYYY-MM-DD`
  và là ngày có thật trên lịch.
- Với `15/01/2025` (sai định dạng) hoặc `2025-02-29` (ngày không tồn tại),
  hàm ném `logic.DataError` với thông báo `Date must be YYYY-MM-DD.`
  và giữ nguyên toàn bộ danh sách đầu vào.
- Với `2024-02-29` và số tiền dương, hàm thêm đúng một khoản
  và trả về bản ghi vừa thêm.
- CLI dùng chung quy tắc kiểm ngày. Khi bỏ `--date`, CLI dùng ngày hôm nay.
  Khi cả ngày và số tiền đều sai, CLI báo lỗi ngày trước.
- Giữ nguyên 43 test hiện có. Bổ sung test gọi trực tiếp `logic.add_expense`
  trên danh sách đã có sẵn một khoản chi.