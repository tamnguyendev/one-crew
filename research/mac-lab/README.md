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

Hai nguồn kiểm kê là cây thư mục `study/multi-agent` trên Mac và thư mục demo của phiên nghiên cứu. Bản công bố giữ riêng mã nguồn và tài liệu của dự án được dùng làm đầu vào, bản diff và lịch sử thô chứa nội dung dự án đó. SQLite vận hành, bản sao lưu, khóa tiến trình, cache, metadata Git và các blob nội bộ chưa nối được với hồ sơ nghiên cứu cũng nằm ngoài bản công bố.
