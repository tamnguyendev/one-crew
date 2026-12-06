# OneCrew · Lab Docker trên Mac

Lab dùng một task chỉ đọc trong `lesson-1.1` để kiểm tra cách Claude Code gọi agent của repo và cách mở lại lời giao, lời trả sau khi xóa container. Task OneCrew của lần thử trên máy này là `TASK-55af1934b117486d8839d1b8eb393d59`.

## Xem kết quả đã chạy

- [Lời giao, lời trả của hai agent và kết luận của main](runs/TASK-55af1934b117486d8839d1b8eb393d59/20261203T135828Z-native-51ffd60f/history.md)
- [Báo cáo của lượt Claude Code, model, commit và kết quả lệnh](runs/TASK-55af1934b117486d8839d1b8eb393d59/20261203T135828Z-native-51ffd60f/report.json)
- [Kết quả chạy Python độc lập trong Docker với mạng tắt](runs/TASK-55af1934b117486d8839d1b8eb393d59/20261203T135944Z-smoke-d2eb8a3a/report.json)
- [Kết quả phát lại một reviewer gửi hai báo cáo](runs/fixture/20261203T135903Z-16d03673/report.json)

Trong Terminal, chọn role muốn xem bằng một trong hai lệnh dưới đây.

```bash
python3 -B lab.py show --role executor
python3 -B lab.py show --role reviewer
```

Muốn đi từ **ID của task OneCrew**, dùng lệnh bên dưới. Lệnh đọc ghi chú của task trong ledger, mở tệp báo cáo trên Mac và kiểm SHA-256. Lệnh này vẫn chạy sau khi container đã xóa, không cần gọi model hay bật Docker.

```bash
python3 -B lab.py show --task TASK-55af1934b117486d8839d1b8eb393d59 --role reviewer
```

`python3 -B lab.py list` liệt kê các lượt thật và lượt kiểm tra Python. Để xem một lượt cụ thể, truyền đường dẫn `report.json` từ danh sách vào `lab.py show`. Mặc định `show` chọn lượt Claude Code gần nhất. Bộ đọc task của OneCrew trả năm ghi chú gần nhất. Các báo cáo cũ hơn vẫn mở được bằng đường dẫn trên máy này.

## Chạy lại

Cần Docker engine trên máy, Git và Python 3 trên host. Theo mặc định `lesson-1.1` nằm cạnh thư mục lab, còn checkout `one-crew` nằm dưới `onetech/`. Có thể đặt `LESSON_REPO` và `ONECREW_REPO` nếu checkout nằm ở chỗ khác.

```bash
python3 -B lab.py prepare
python3 -B lab.py smoke
python3 -B lab.py run
python3 -B lab.py show --role reviewer
```

- `prepare` lấy commit `91dba681fb90e3cde4460030c6222bae93f64fe3` cùng lịch sử tổ tiên từ repo trên máy và build image với Claude Code `2.1.331`. Khi chưa có task, lệnh nộp [hợp đồng chỉ đọc](contract.json) cho OneCrew với khóa cố định.
- `smoke` chạy ví dụ định dạng VND, 4 test liên quan và bộ 49 test bằng Python trong container tắt mạng. Đây là kết quả của chương trình kiểm tra trong lab.
- `run` tạo một container mới, kiểm tra quyền mount, rồi chạy Claude Code ở chế độ headless. Main gọi `executor` và đợi lời trả trước khi gọi `reviewer`. Main tự chạy lại toàn bộ test. Nếu thấy `AUTH_REQUIRED`, mở [login.command](login.command) và đăng nhập Claude trong Terminal vừa mở, sau đó chạy lại `run`. Mỗi lần chạy `run` dùng tài khoản Claude đã đăng nhập để gọi model.
- Mỗi container chạy với UID 1000. Root filesystem và snapshot nguồn được mount chỉ đọc. Phép thử ghi vào snapshot phải trả `EROFS` trước khi bắt đầu. Lượt gọi model dùng mạng Docker bridge. Thư mục xác thực dành riêng cho lab nằm trong volume `onecrew-readonly-lab-claude-home`. Nhật ký phiên dưới `.claude/projects` nằm trên tmpfs. Bản xuất trên host lưu lời giao, lời trả, định danh nguồn, lệnh và kết quả kiểm có liên quan.
- Hai agent dùng nguyên định nghĩa của repo tại commit đã chốt. Báo cáo ghi lại model khai báo và model quan sát được trong phiên. Mỗi lời giao gắn với một lần gọi Agent. Mỗi lời trả lấy từ sự kiện có nội dung. Biên nhận chuyển tiếp được lưu riêng.

## Kết quả và phạm vi

Ở lượt có đủ lịch sử Git, executor (Sonnet) thấy `'1.000 VND'` và 4/4 test đạt. Reviewer (Haiku) đối chiếu được diff Task 4 tại `e00c30a`, chạy 49/49 test đạt và trả `PASS`. Main (Opus) tự chạy lại 49/49. Sau khi xóa container, hai lệnh lọc theo role ở trên đều mở lại được nguyên văn lời giao và lời trả. [Lượt đầu dùng bản sao Git nông](runs/TASK-55af1934b117486d8839d1b8eb393d59/20261203T135501Z-native-2439d861/history.md) giữ lại lời nhận xét của reviewer khi nó chỉ nhìn thấy một commit.

Trong lần thử này, OneCrew ghi nhận hợp đồng trong ledger riêng. Lệnh `job submit --mode work --start` trên macOS dừng khi worker controller nạp module Windows `msvcrt`. Task giữ trạng thái `queued`. Chương trình [sandbox.py](sandbox.py) của lab chạy Docker trực tiếp. Mỗi báo cáo được gắn vào task bằng một ghi chú `external evidence` sau khi xác nhận container đã xóa. Phần nối một revision plan đã duyệt với executor Docker của sản phẩm vẫn cần triển khai và kiểm chứng.

## Phát lại trường hợp một reviewer gửi hai báo cáo

```bash
python3 -B replay.py
```

Lệnh này cần Node và TypeScript (hoặc ts-morph) đã cài trên host. [Đầu vào tổng hợp](fixtures/reviewer-two-reports.json) có một lần giao việc, hai nội dung trả lời khác nhau và một biên nhận. Script chạy lại các hook thật trên bản sao [mã giao diện prototype](fixtures/prototype-register.tsx) rồi đọc lại bản chiếu lịch sử từ đĩa. Mã thoát 1 ghi nhận giao diện hiện còn mất lời trả thứ nhất. Mã thoát 0 đòi hỏi cả giao diện và bộ đọc của lab đều đạt. Dùng `--plugin /path/to/register.tsx` để so cùng bộ dữ liệu với một phiên bản giao diện khác. Hai lời trả của cùng một agent trong ca này là dữ liệu mô phỏng. Lượt Docker thật dùng hai agent, mỗi agent trả một báo cáo.
