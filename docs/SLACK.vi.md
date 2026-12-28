# Chuông Slack: báo điện thoại khi có việc chờ bạn

## 1. Chuông làm gì

Khi một việc chuyển sang chờ bạn, điện thoại nhận MỘT tin riêng từ ứng dụng OneCrew và kênh có MỘT tin mới gắn tên bạn. Có năm loại:

- duyệt bản n
- trả lời câu hỏi
- thử rồi ghi kết quả mốc
- nghiệm thu
- việc dừng cần bạn xem

Mỗi tin đúng một câu ngắn "mã việc · việc cần làm · bao lâu", ví dụ:

`ABC1 · tới lượt bạn duyệt · ~5 phút`

Mã việc là phần mã đứng đầu tên việc, không có thì lấy tên kế hoạch, không có nữa thì ghi "Việc".

Tin do OneCrew soạn, không có nút. Khi chưa bật luồng, chữ duy nhất lấy từ công việc của bạn trong tin chuông là mã việc đó. Nó đi qua bộ lọc nhận theo hình dạng chữ, không hiểu nghĩa, nên có thể để sót (xem giới hạn ở mục 6). Slack không gửi gì về OneCrew trừ khi bật mục 9. Khi bật luồng (mục 8), lời nhắc đổi sang nằm trong luồng của việc, mang tên việc bằng lời chứ không phải mã việc, và khi nghiệm thu hoặc thử thì kèm các bước. Những chữ này cũng đi qua bộ lọc theo hình dạng chữ; mục 8 nói luồng còn chép gì.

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
- Bật luồng thì bốn loại chữ tự do (đã lọc) cũng lên Slack: tên việc, tên phần việc được giao, dòng "Kết quả:" của vai và các bước thử. Bộ lọc nhận theo hình dạng chữ, không hiểu nghĩa câu: **không bảo đảm nhận ra câu nói về bệnh nhân, tên người hay mật khẩu viết như chữ thường**.
- Dự án có dữ liệu bệnh nhân hay người thật thì đừng nối Slack, và đừng gõ mật khẩu lên Slack: bộ lọc nhận theo hình dạng chữ, không bảo đảm nhận ra những thứ đó.
- Bật luồng thì tin tổng gặp lỗi mạng được gửi lại một lần, nên có thể thấy hai tin tổng.

## 7. Nơi lưu

Cấu hình ở `%LOCALAPPDATA%/OneCrew/slack/<băm sổ>`, bảng đã gửi cùng thư mục. Không ghi gì vào sổ.

## 8. Luồng theo việc

Tắt sẵn. Khi bật, mỗi việc có một luồng và kênh chính chỉ còn MỘT tin tổng ghim.

- **Quyền cần thêm ở Bot Token Scopes:** `chat:write.customize`, `pins:write` (thiếu thì tin tổng không ghim được); rồi bấm Reinstall to Workspace. Token sai sau khi cài lại thì chạy lại `onecrew slack token`. Không bao giờ dán token vào chat.
- **Bật và tắt:** `onecrew slack setup --threads on` (hay `off`), lệnh của chủ. `--threads-channel C...` cho luồng sang kênh khác; tắt rồi bật lại vẫn giữ kênh đó.
- **Lời nhắc nằm trong luồng của việc:** một trả lời có nhắc tên bạn, nói cần làm gì, bao lâu, và các bước thử khi nghiệm thu. Việc chưa có luồng thì luồng được tạo trước. Ra bản mới thì lời nhắc cũ được sửa thành "Đã thay bằng bản N"; làm xong thì "Đã xong". Không gửi tin riêng; chỉ khi luồng không đăng được mới gửi tin riêng để không mất chuông.
- **Chưa kiểm:** điện thoại có kêu khi được nhắc tên trong luồng hay không tùy cài đặt thông báo của Slack trên điện thoại.
- **Tin tổng:** CHỜ BẠN (kèm đường dẫn mở luồng), KẸT, AI ĐANG LÀM, số việc xong hôm nay; tối đa 8 dòng; sửa tại chỗ.
- **Trong luồng:** Lead giao phần việc nào, Dev, Tester báo gì (chỉ chép câu ở dòng "Kết quả:", không có thì ghi "Đã trả lời; xem trên trang theo dõi"), ai gửi ai một tin (không chép nội dung), kết quả máy kiểm và soát độc lập. Bộ lọc nhận theo hình dạng chữ và **không phải là bảo đảm**: nó cố bỏ cả câu trông như có khóa, token, thư điện tử, địa chỉ máy, dãy từ 5 chữ số (số điện thoại, mã hồ sơ) hay chuỗi giống mật khẩu, và cố che đường dẫn, mã, tên model; vẫn có thể sót.
- **Một chiều trừ khi bật mục 9:** mặc định Slack không gửi gì về cho OneCrew; duyệt luôn làm trong phiên Claude.
- **Luồng mới** không đăng bù các dòng đã có trước đó.
- **Xem trước, không gửi:** `onecrew slack preview --threads` in các dòng sẽ có và trạng thái từng dòng (không mạng, không token, không ghi gì). `onecrew slack status` đếm dòng luồng đã gửi, seeded, hỏng và không rõ.

## 9. Đọc lời bạn gõ trong luồng

Tắt sẵn. Khi bật, máy đọc các trả lời trong luồng do OneCrew tạo và chuyển cho lead của đúng việc đó.

- **Quyền cần thêm:** ở api.slack.com/apps, chọn ứng dụng, OAuth & Permissions, Bot Token Scopes: thêm `groups:history` (kênh luồng là kênh riêng) hay `channels:history` (kênh công khai), rồi Reinstall to Workspace. Nếu Slack cấp token mới thì chạy lại `onecrew slack token`.
- **Bật và tắt:** `onecrew slack setup --replies on` (hay `off`), lệnh của chủ; phải bật luồng trước. Thiếu quyền thì lệnh báo và chưa bật. Tin gõ trước lúc bật không được đọc; bật lại khi đang bật không đổi gì. Tắt chỉ ngừng đọc Slack: lời nhắn đã ghi vẫn chuyển.
- **Tin được nhận:** chỉ của đúng mã người dùng đã cấu hình. Bỏ qua bot, người khác, tin gõ ngoài luồng. Tin sửa trước khi máy đọc thì lấy chữ đã sửa; sửa sau đó không nhận lại. Tệp đính kèm không đọc.
- **Khóa và token:** tin có chuỗi giống khóa, token hay thư điện tử thì chữ không được lưu, không chuyển; luồng nói rõ. Mật khẩu thường thì máy không nhận ra: đừng gõ lên Slack.
- **Lời nhắn, không phải quyết định:** lead nhận chữ kèm nhãn "dữ liệu từ Slack". Không bao giờ thành duyệt, nghiệm thu, verdict, chọn phương án hay lệnh chạy.
- **Khi nào lead đọc:** phiên Claude bạn đang làm, mở đúng thư mục của việc, nhận ở lượt kế tiếp (lúc gửi lời nhắn hoặc mở phiên). Phiên phải tự khai là có người (terminal, app Claude, VS Code); vai phụ, `claude -p`, phiên SDK và phiên không khai nguồn không nhận.
- **Đọc bằng lệnh:** `onecrew --project <repo của việc> --state-root <sổ> slack replies [--plan TÊN]`, không gọi Slack, không cần token. Trong phiên AI, chỉ phiên lead của việc (phiên đã được hook phục vụ ở việc đó) đọc được và đánh dấu đã giao; vai phụ bị chặn (lệnh cố ý viết trá hình thì hook không nhận ra); `claude -p`, phiên SDK và phiên không khai nguồn không đọc được, kể cả đúng phiên lead; việc hẹn giờ của app Claude trông giống phiên có người nên máy không phân biệt được: đúng phiên lead, hoặc mở từ thư mục bạn chỉ định, thì vẫn đọc được; phiên ở thư mục khác không đọc được, trừ thư mục bạn chỉ định. Trong terminal của bạn, lệnh chỉ in ra, không đánh dấu.
- **Thêm một thư mục (mặc định không có):** trong terminal của bạn, `onecrew slack setup --reply-folder <thư mục>` (bỏ: `--reply-folder off`). Phiên Claude tự khai là có người (kể cả việc hẹn giờ của app Claude, máy không phân biệt được) MỞ TỪ đúng thư mục đó lấy được lời nhắn của mọi việc trong sổ bằng `slack replies --state-root <sổ>`; vai phụ vẫn bị chặn. `slack status` in thư mục đang chỉ định. Lời nhắn vẫn là dữ liệu không tin cậy, không bao giờ là lời duyệt.
- **Mất lời nhắn khi giao:** tin được đánh dấu trước khi giao nên tự chuyển nhiều nhất một lần. Phiên bị ngắt đúng lúc đó thì đọc lại bằng `slack replies --again --plan TÊN` (in cả tin đã giao, không đánh dấu).
- **Trong luồng:** trả lời "Chưa ai đọc", sửa thành "Đã chuyển cho lead" khi một trong hai đường đã lấy tin.
- **Nơi lưu:** `<sổ>/notifications/slack-inbox`, ngoài cơ sở dữ liệu sổ; `onecrew slack forget` xóa.
