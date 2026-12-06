# Nghiên cứu OneCrew trong lab Mac

Tải nhánh về, mở thư mục [demos](demos/) rồi mở tệp HTML bằng trình duyệt. Các demo đọc được tại máy. Phiên kiểm tra đã mở từng tệp và bấm một điều khiển trên cả Chrome và WebKit.

| Demo | Nội dung |
| --- | --- |
| [Giao diện đề xuất](demos/onecrew-ui-de-xuat.html) | Xem kết quả và lịch sử công việc |
| [Terminal](demos/onecrew-terminal.html) | Giao việc và duyệt trong terminal |
| [OneCrew trong phiên Claude](demos/onecrew-trong-phien.html) | Theo dõi diễn tiến trong một phiên |
| [Trao đổi main và subagent](demos/trao-doi-main-subagent.html) | Xem lời giao và lời trả |
| [Danh sách subagent](demos/onecrew-subagent-p3.html) | Mở chi tiết theo vai và lần chạy |
| [Bài thử trao đổi thực tế](demos/lesson-trao-doi-thuc-te.html) | Theo dõi các bước trong bài thực hành |
| [Các tình huống sử dụng](demos/onecrew-case-studies.html) | Chuyển giữa các tình huống |
| [Duyệt kế hoạch tổng hợp](demos/duyet-plan-tong-hop-he-thong.html) | Thử thao tác duyệt |
| [Tổng hợp hệ thống](demos/onecrew-tong-hop-he-thong.html) | Kiểm tra phần tổng hợp và đóng góp |
| [Sandbox chương 12](demos/sandbox-chuong-12.html) | Xem các bước chạy trong sandbox |
| [Đối chiếu 146 task](demos/kiem-tra-146-task.html) | Tra cứu các task trong bộ đối chiếu |

## Hồ sơ và bằng chứng

- [Bộ 220 trang](../claude-cli-ui/) chứa danh mục nguồn, 68 bàn giao và bảng đối chiếu sau đọc bù.
- [Thư mục nghiên cứu](multi-agent/) lưu các bài lesson, bản tham khảo, kịch bản Docker, đề xuất, kết quả thử, so sánh và đánh giá. [Phiên Claude CLI](multi-agent/onecrew-docker-lab/onecrew-plan/claude-session-workflow/) có ảnh màn hình cùng bằng chứng theo bước.
- [Bằng chứng trong lab](lab-evidence/) có kết quả các phiên thử, lời giao và lời trả được lưu, các lần thử của runner và các bản ghi nội dung được hồ sơ nghiên cứu tham chiếu. [Biên nhận các lần chạy dùng đầu vào ngoài](workflow-receipts/) giữ trạng thái và số liệu thực thi.
- [Hai bản mã dùng để thử](checkouts/) lưu các tệp riêng của runner và bản dùng để đánh giá. Với tệp giống hệt bản có sẵn trên nhánh, bảng kiểm kê trỏ tới nội dung sẵn có. [Các tệp hỗ trợ](runtime-support/) gồm đầu vào mẫu và công cụ dùng trong lab. Các script chạy lại thí nghiệm có thể cần môi trường Mac, đường dẫn, tài khoản hoặc Docker của lab.
- [Bảng kiểm kê](inventory.json) ánh xạ đường dẫn trong lab hoặc tên bản xuất sang đường dẫn trên nhánh và SHA-256. Kiểm tra một mục bằng cách chạy `shasum -a 256` trên tệp đích. Những đường dẫn tuyệt đối trong hồ sơ gốc ghi vị trí tại thời điểm thí nghiệm.

## Phạm vi lưu trữ

Hai nguồn kiểm kê là cây thư mục `study/multi-agent` trên Mac và thư mục demo của phiên nghiên cứu. Bản công bố giữ riêng mã nguồn và tài liệu của dự án được dùng làm đầu vào, bản diff và lịch sử thô chứa nội dung dự án đó. SQLite vận hành, bản sao lưu, khóa tiến trình, cache và metadata Git nằm ngoài bản công bố.

## Đối chiếu 399 bản ghi của lab

[Bảng đối chiếu 154 bản ghi bổ sung](lab-evidence/ledger-audit/records.json) ghi SHA-256 của bản gốc, các task liên quan, căn cứ quy thuộc và đường dẫn trên nhánh. Cộng với 245 bản ghi đã kiểm kê trước đó, cả 399 bản ghi trong kho snapshot của lab đều đã xác định được thuộc công việc nào.

| Kết quả của lần đối chiếu bổ sung | Số bản ghi |
| --- | ---: |
| Bổ sung nguyên văn | 97 |
| Nội dung đã có trên nhánh ở đường dẫn khác | 1 |
| Công bố biên nhận OneCrew, giữ lịch sử thô chứa dữ liệu dự án khác tại lab | 56 |

Ba bản ghi thiếu liên kết trực tiếp được đối chiếu bằng nội dung. Hai bản bắt đầu bằng đúng tệp kế hoạch hoặc tệp phân công của nghiên cứu UI 220 trang. Bản còn lại khớp tên tệp kiểm thử Docker và hai mã phiên bản Git trong các biên nhận khác của runner. Các task liệt kê trong bảng biểu thị quan hệ với bản ghi. Một bản ghi có thể xuất hiện trong nhiều lượt làm việc.

[Nhật ký sự kiện theo task](lab-evidence/ledger-audit/task-events.json) lưu loại sự kiện, thời điểm và các mã snapshot tham chiếu. [Diễn tiến thử nghiệm Claude CLI](lab-evidence/ledger-audit/cli-events.json) trỏ tới bàn giao đã lưu khi một sự kiện là lời giao hoặc lời trả. [Nhật ký lỗi của lab](lab-evidence/ledger-audit/entry-errors.jsonl) chứa 13 bản ghi chẩn đoán.
