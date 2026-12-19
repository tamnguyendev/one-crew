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
4. `onecrew slack on`: tạo tác vụ hẹn giờ Windows chạy mỗi phút, chạy ẩn bằng pythonw. Mỗi sổ một tác vụ, tên 'OneCrew Slack bell <16 hex của sổ>' (cùng băm với thư mục cấu hình); nếu còn tác vụ cũ tên cố định 'OneCrew Slack bell' mà lệnh của nó chạy đúng sổ này, lệnh xoá tác vụ cũ đó.
5. `onecrew slack status`: cho biết đã cấu hình chưa, trạng thái tác vụ của sổ này (missing, present, stale), lần chạy cuối, số tin đã gửi, số không rõ, số lỗi, mã từ chối cuối và số việc đang chờ.
6. `onecrew slack off`: tắt tác vụ của sổ này, giữ token. AI cũng chạy được.
7. `onecrew slack forget`: thu hồi token với Slack, xoá token, tác vụ của sổ này và bảng đã gửi.

Lệnh token, setup, on và forget là lệnh của chủ: phiên AI bị từ chối. preview, status và off mở cho mọi người.

`slack on` và `slack setup` cũng từ chối khi biến LOCALAPPDATA khác thư mục LocalAppData thật của tài khoản (tác vụ hẹn giờ sẽ không thấy cấu hình): hãy chạy chúng trong một terminal bình thường.

## 5. Nguyên tắc

- Mỗi lượt gửi nhiều nhất một lần. Hiếm khi có thể mất một chuông; status báo số đó ở mục không rõ.
- Lần bật đầu chỉ gửi MỘT tin riêng (không đăng trong kênh): Đang có n việc cần bạn. Các việc cũ không gửi từng cái.
- Chậm khoảng một phút, và mỗi lần chạy gửi tối đa 10 lượt mới; phần còn lại đi ở các lần chạy sau.
- Nếu Slack từ chối tin trong kênh vì giới hạn tốc độ sau khi tin riêng đã đi, lần chạy sau chỉ gửi lại tin trong kênh.
- Tin bị Slack từ chối (token, quyền, kênh, mã không rõ) không bị đánh dấu xong: lần chạy dừng lại và nhu cầu đó được gửi lại ở một lần chạy sau, khi bạn đã sửa nguyên nhân; `slack status` cho thấy mã từ chối cuối. Tin không rõ kết quả sau khi đứt mạng vẫn không bao giờ bị gửi lại.
- Gói miễn phí của Slack giữ tin 90 ngày.
- Sau mỗi lần nâng runtime, chạy lại `onecrew slack on`: tên tác vụ và lệnh đã đổi, status báo stale cho tới lúc đó.

## 6. Giới hạn

- Chương trình bất kỳ chạy dưới tài khoản Windows của bạn, kể cả phiên AI cố ý lách, vẫn đọc được token trong Credential Manager.
- AI đọc được cấu hình và bảng đã gửi (không có token).
- Lệnh của tác vụ hẹn giờ chứa đường dẫn tuyệt đối của thư mục sổ (đó là thứ `onecrew slack run` đọc). Ai liệt kê được tác vụ trên máy này đều thấy đường dẫn đó. Lệnh không chứa token.
- Tên việc lên Slack qua bộ lọc nhưng vẫn là chữ từ tên hợp đồng.

## 7. Nơi lưu

Cấu hình ở `%LOCALAPPDATA%/OneCrew/slack/<băm sổ>`, bảng đã gửi cùng thư mục. Không ghi gì vào sổ.

## 8. Luồng theo vai (bản 44)

Tắt sẵn. Khi bật, mỗi việc có một luồng trong kênh: tin đầu luồng là trạng thái (sửa tại chỗ), các dòng sau là diễn biến của việc, mỗi dòng mang tên một vai. Chuông ở mục trên không đổi.

- **Quyền cần thêm:** `chat:write.customize` ở Bot Token Scopes, rồi bấm Reinstall to Workspace. Thiếu quyền thì `onecrew slack setup --threads on` từ chối và nhắc tên quyền này. Token có thể đổi sau khi cài lại: nếu Slack báo token sai, chạy lại `onecrew slack token`. Không bao giờ dán token vào chat.
- **Bật và tắt:** `onecrew slack setup --threads on` (hay `off`), lệnh của chủ, dùng kênh đã lưu. Bật gửi một luồng thử và chỉ bật khi cả tin đầu lẫn dòng thử tới nơi. Lần bật đầu không gửi bù những gì đã có; chúng ghi là đã thấy (seeded).
- **Chỉ đọc:** Slack không gửi gì về cho OneCrew; không gõ lệnh trong luồng.
- **Xem trước, không gửi:** `onecrew slack preview --threads` in các dòng sẽ có và trạng thái từng dòng (không mạng, không token, không ghi gì). `onecrew slack status` đếm dòng luồng đã gửi, seeded, hỏng và không rõ.

| Vai (tên người gửi) | Hình | Hãng và model lấy từ đâu |
|---|---|---|
| PM (AI) | :compass: | không có |
| Developer, Code Reviewer, Tester (thêm số nếu cùng nhóm có hai vai) | :hammer_and_wrench: :mag: :test_tube: | `assignment.roles` của hợp đồng đã duyệt mới nhất |
| Independent Reviewer | :mag_right: | mốc soát độc lập trong hợp đồng |
| Verifier · OneCrew (máy kiểm, không chữ AI) | :gear: | không có |
| Coordinator (AI) | :clipboard: | không có |

Chữ của AI qua bộ lọc (không đường dẫn, mã, khoá, liên kết, tên hãng hay model); câu không qua thì thay bằng câu mẫu. Không có model trong hợp đồng thì tên không ghi model.
