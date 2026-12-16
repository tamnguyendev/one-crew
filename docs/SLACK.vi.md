# Chuông Slack: báo điện thoại khi có việc chờ bạn

## 1. Chuông làm gì

Khi một việc chuyển sang chờ bạn, điện thoại nhận MỘT tin riêng từ ứng dụng OneCrew và kênh có MỘT tin mới gắn tên bạn. Có năm loại:

- duyệt bản n
- trả lời câu hỏi
- thử rồi ghi kết quả mốc
- nghiệm thu
- việc dừng cần bạn xem

Mỗi tin đúng một câu, ví dụ:

`Tới lượt bạn: duyệt bản 2 · Trang theo dõi theo mẫu E3 · chờ từ 14:05`

Tin không có nút, không có đường dẫn, không có liên kết. Tin cũng không có chữ tự do nào, trừ tên việc, và tên việc phải qua danh sách cho phép trước. Slack không gửi gì về OneCrew.

## 2. Tạo workspace thử và ứng dụng

1. Vào https://api.slack.com/apps, chọn Create New App, From scratch. Đặt tên OneCrew và chọn workspace thử (tạo workspace mới nếu chưa có).
2. Mở OAuth & Permissions, mục Bot Token Scopes, thêm ĐÚNG hai quyền: `chat:write` và `im:write`.
3. Chọn Install to Workspace và cho phép.
4. Mời ứng dụng vào kênh: gõ `/invite @OneCrew` trong kênh.
5. Lấy mã kênh (C...): mở chi tiết kênh, mã nằm cuối trang.
6. Lấy mã người dùng của bạn (U...): mở hồ sơ của bạn, chọn Copy member ID.

## 3. Dán token

Chỉ chạy `onecrew slack token` trong terminal của bạn. Lệnh nhập ẩn và lưu vào Windows Credential Manager. KHÔNG dán token vào chat, vào tệp hay vào lệnh. Token của bot nằm ở OAuth & Permissions, mục Bot User OAuth Token.

## 4. Lệnh theo thứ tự

1. `onecrew slack token`
2. `onecrew slack setup --channel C... --user U...`: gửi một tin thử riêng và một tin thử trong kênh.
3. `onecrew slack preview`: in đúng chữ sẽ gửi, không dùng mạng.
4. `onecrew slack on`: tạo tác vụ hẹn giờ Windows chạy mỗi phút, chạy ẩn bằng pythonw.
5. `onecrew slack status`: cho biết đã cấu hình chưa, trạng thái tác vụ (missing, present, stale), lần chạy cuối, số tin đã gửi, số không rõ, số lỗi và số việc đang chờ.
6. `onecrew slack off`: tắt tác vụ, giữ token. AI cũng chạy được.
7. `onecrew slack forget`: thu hồi token với Slack, xoá token, tác vụ và bảng đã gửi.

Lệnh token, setup, on và forget là lệnh của chủ: phiên AI bị từ chối. preview, status và off mở cho mọi người.

## 5. Nguyên tắc

- Mỗi lượt gửi nhiều nhất một lần. Hiếm khi có thể mất một chuông; status báo số đó ở mục không rõ.
- Lần bật đầu chỉ gửi MỘT tin riêng (không đăng trong kênh): Đang có n việc cần bạn. Các việc cũ không gửi từng cái.
- Chậm khoảng một phút, và mỗi lần chạy gửi tối đa 10 lượt mới; phần còn lại đi ở các lần chạy sau.
- Nếu Slack từ chối tin trong kênh vì giới hạn tốc độ sau khi tin riêng đã đi, lần chạy sau chỉ gửi lại tin trong kênh.
- Gói miễn phí của Slack giữ tin 90 ngày.
- Sau khi nâng runtime, chạy lại `onecrew slack on` (status báo stale khi tác vụ lệch).

## 6. Giới hạn

- Chương trình bất kỳ chạy dưới tài khoản Windows của bạn, kể cả phiên AI cố ý lách, vẫn đọc được token trong Credential Manager.
- AI đọc được cấu hình và bảng đã gửi (không có token).
- Lệnh của tác vụ hẹn giờ chứa đường dẫn tuyệt đối của thư mục sổ (đó là thứ `onecrew slack run` đọc). Ai liệt kê được tác vụ trên máy này đều thấy đường dẫn đó. Lệnh không chứa token.
- Tên việc lên Slack qua bộ lọc nhưng vẫn là chữ từ tên hợp đồng.

## 7. Nơi lưu

Cấu hình ở `%LOCALAPPDATA%/OneCrew/slack/<băm sổ>`, bảng đã gửi cùng thư mục. Không ghi gì vào sổ.
