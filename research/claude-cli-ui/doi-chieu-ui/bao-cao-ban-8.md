**Kết luận: giữ nguyên phần lớn luồng giao việc, cần sửa 3 điểm nhỏ ở UI.** Hai bàn giao mới (luong-giao-viec, doi-chieu-ho-so) đều đạt kiểm tra, sau khi tôi loại hoặc hạ nhãn vài chi tiết (mục 4). Phát hiện mới không đảo kết luận của lần trước. Toàn bộ chỉ là đề xuất UI, không có đề xuất sửa mã hay backend.

## 1. Ba điểm sửa UI (theo mức ảnh hưởng)

**Điểm 1. Gây hiểu sai · Màn 01 "Chờ bạn duyệt kế hoạch"** (từ vai luong-giao-viec)
- **Thao tác vướng:** bấm `k` để chọn API key tính phí. Dòng mô tả đổi, nhưng nút duyệt giữ nguyên nhãn dù lệnh bên dưới đã chuyển sang tính phí.
- **Tác động:** người giao việc có thể duyệt chạy tốn tiền mà không để ý. Rủi ro được giảm phần nào vì dòng "Thanh toán qua API key Anthropic theo mức sử dụng." nằm ngay trên nút.
- **Căn cứ:** giao-dien.tsx, nhánh `awaitingPlan` (biến `paid`, nút phím `a`). Nhãn: SUY RA TỪ MÃ.
- **Thay đổi nhỏ nhất:** khi đã chọn API key, đổi nhãn nút thành "Duyệt và chạy bằng API key (tính phí)".

**Điểm 2. Tốn thao tác · Màn 05 và 08, đường từ kết luận tới agent** (từ báo cáo trước, được doi-chieu-ho-so xác nhận)
- **Thao tác vướng:** từ "tổng 37" phải bấm `t`, chọn agent, rồi đọc. Không có lối đi theo từng kết luận. Sau khi duyệt, màn 08 chỉ có "t: Xem chi tiết", trong khi màn 05 cùng phím đó ghi "Xem ai được giao gì và trả lời gì".
- **Tác động:** người giao việc khó kiểm một kết luận. Chi tiết xem mục 3.
- **Căn cứ:** màn 05 chỉ có một nút chung, màn 08 chỉ có "t: Xem chi tiết" [ĐÃ THẤY 05, 08]. Nhánh giao việc không có màn "Xem đóng góp theo kết luận" như nhánh `research` [SUY RA TỪ MÃ].
- **Thay đổi nhỏ nhất:** dưới báo cáo thêm một nút cho mỗi agent (tên kèm trạng thái nhận), mở thẳng chi tiết agent đó. Ở màn 08 đổi nhãn `t` thành cùng chữ với màn 05.

**Điểm 3. Tốn thao tác · Màn 05 "Kết quả cuối" chờ duyệt** (từ báo cáo trước và luong-giao-viec)
- **Thao tác vướng:** đây là màn người dùng cần quyết định nhất, nhưng dòng trạng thái và ba nút nằm dưới toàn văn báo cáo. Ở các màn khác, trạng thái nằm đầu màn.
- **Tác động:** báo cáo 05 khoảng 23 dòng nên còn vừa pane 32 hàng. Báo cáo dài hơn sẽ đẩy dòng "Chờ bạn duyệt kết quả" và các nút ra khỏi tầm nhìn.
- **Căn cứ:** vị trí dòng trạng thái [ĐÃ THẤY 05]. Việc báo cáo dài sẽ bị đẩy xuống là [SUY RA TỪ MÃ].
- **Thay đổi nhỏ nhất:** đổi tiêu đề thành "Kết quả cuối · Chờ bạn duyệt kết quả", hoặc đưa dòng trạng thái lên trước báo cáo.

## 2. Truy vết "tổng 37": hai vấn đề riêng

**(a) Thiếu đường xem trực tiếp trong UI.**
- Màn kết quả không có nút theo từng kết luận. Chỉ có đường agent → kết luận (trong màn chi tiết agent).
- Đây là vấn đề điều hướng, tồn tại kể cả khi dữ liệu đầy đủ.
- Nhãn: ĐÃ THẤY cho việc màn 05 và 08 không có điều khiển theo kết luận. SUY RA TỪ MÃ cho việc nhánh giao việc không có màn đóng góp theo kết luận.
- Đề xuất: điểm 2.

**(b) Thiếu dữ liệu đóng góp.**
- Khối "Phần được dùng trong kết quả" dùng `contributions`. Nếu rỗng thì dùng các dòng báo cáo bắt đầu bằng tên tệp (`kho-a.txt:`).
- Báo cáo 05 bắt đầu bằng "Kho A:", nên nhiều khả năng không khớp và rơi về câu "Chưa lưu liên kết từ lời trả này đến một kết luận." Nhãn: SUY RA TỪ MÃ.
- Chưa có bằng chứng phiên chạy: chưa mở được màn chi tiết agent (màn 07) và không xem được `contributions`, vì `session_bridge.py` không có trong đầu vào.
- Phía UI chỉ đề xuất hai việc:
  1. Giữ nguyên câu trung thực hiện có, không thay bằng suy đoán.
  2. Bước kiểm trong lab: sau một lần chạy hai kho, mở chi tiết agent kho A và kho B, chụp màn 07 để biết rơi vào nhánh nào trong ba nhánh hiển thị.
- Nếu rơi vào câu "Chưa lưu liên kết…", đó là vấn đề dữ liệu cần ghi nhận riêng. UI không nên che nó.

## 3. Kết quả kiểm từng bàn giao

Tôi đối chiếu từng trích dẫn với ba tệp gốc. Các điểm do tôi tự kiểm được gắn nhãn "trưởng nhóm tự kiểm".

**luong-giao-viec: ĐẠT.**
- Là phát hiện thực, có màn hoặc thành phần, căn cứ và nhãn.
- Các trích từ màn 01, 03, 05, 06, 08 và các số liệu (13+24=37, 4+6=10, ngân sách 3 lượt) đều khớp tệp gốc.
- Không loại phát hiện nào. Hai gợi ý bị tôi không đưa vào 3 điểm:
  - Đổi cách lấy bản tạm từ bản đầu sang bản cuối. Màn 06 chỉ ghi một bản tạm, nên chưa có bằng chứng lỗi này xảy ra. Đổi như vậy cũng không giải thích được `**K`.
  - Hiển thị lời trả cũ sau khi chạy lại. Mã có lệch thật, nhưng khó xảy ra vì chạy lại chỉ diễn ra ở bước đăng nhập, trước khi có lời trả.

**doi-chieu-ho-so: ĐẠT, có chỉnh** (trưởng nhóm tự kiểm).
- **Loại:** trích "ở nhánh `accepted`, phím `t` ghi 'Xem ai được giao gì và trả lời gì'" (dòng phuong-an-B). Màn 08 và mã đều ghi "Xem chi tiết". Dòng phuong-an-B chỉ giữ cho màn 05.
- **Hạ nhãn:** chuỗi "Đang làm trong sandbox · n/m agent" từ ĐÃ THẤY xuống SUY RA TỪ MÃ, vì không màn nào ghi lại chuỗi này.
- **Sửa chi tiết:** `receiptLabel` có 5 chuỗi (thêm "Chưa xác nhận đã gửi"), không phải 4. Kết luận ket-luan-4a không đổi.
- Các phát hiện còn lại (5a, 5b, 4a, 4b, thieu-bang-chung, lab-mac-1, lab-mac-2) khớp tệp gốc.

## 4. Mâu thuẫn và chỗ thiếu bằng chứng

- **Màn 01 khác mã.**
  - Trong phiên thử, nút duyệt hiện dạng `[ … ]`, còn mã khai báo nút `plain` (hiện dạng "a: …").
  - Màn 03, 05 và 06 khớp với mã về kiểu nút. Chỉ màn 01 lệch (trưởng nhóm tự kiểm).
  - Vì vậy bản chụp màn 01 có thể khác giao-dien.tsx hiện tại, và các suy luận từ mã cần xác nhận trên bản đang chạy.
- **Hồ sơ 220 trang.**
  - Phán quyết BLOCK nằm cạnh "Giữ phương án B". Hồ sơ không nêu lý do, nên không biết BLOCK nhắm vào độ phủ, lời văn hay chính đề xuất. Tôi coi B là đề xuất chưa được reviewer thông qua.
  - Không xác nhận được `register.tsx` trong hồ sơ cùng bản với giao-dien.tsx: hồ sơ không có mã SHA-256 nào cho hai tệp này.
  - Các mục "DỮ LIỆU MINH HỌA" không phải bằng chứng.
- **Màn 04 hiện `**K`.** Chưa giải thích được. Màn 06 chỉ có một bản tạm, nên nguyên nhân không phải do lấy nhầm bản đầu.
- **"Kế hoạch bản 2" dù người dùng chỉ gõ một lần.** Chưa giải thích được. Màn 06 không có dòng "Đã yêu cầu chạy lại", nhưng chưa loại trừ khả năng đã có bản trước. Cần `session_bridge.py`.
- **Màn 01 dài khoảng 33 dòng, pane khai 32 hàng.** Chưa biết pane có cuộn không. Nếu không, nút "Yêu cầu chỉnh kế hoạch" có thể bị cắt.
- **Thiếu màn:** 02, 07 và các màn `failed`, `login`. Màn 08 là dòng chép từ ảnh.
- **Hai chỗ chưa đủ bằng chứng để vào 3 điểm sửa** (cả hai SUY RA TỪ MÃ):
  - Màn Đã dừng chưa liệt kê agent nào đã trả, agent nào chưa. Chưa có màn `failed` trong phiên thử.
  - Nút "Chấp nhận kết quả" luôn hiện, không kiểm thiếu lời trả. Phiên thử cả hai agent đều đã trả. Ví dụ "mới có phiếu A" trong hồ sơ là dữ liệu minh họa.

  Nên thử hai trường hợp này trong lab trước khi đề xuất sửa.

## 5. Phần đã làm đúng, giữ nguyên

- Kết quả trước, chi tiết sau (phương án B), trên màn 05.
- Màn duyệt kế hoạch đủ thông tin: việc giao, sản phẩm nhận được, vai và nguồn, ngân sách, advisor [ĐÃ THẤY 01].
- Nhãn "Chờ bạn duyệt kế hoạch" và "Chờ bạn duyệt kết quả".
- Tiến độ gửi, nhận, duyệt tách theo từng agent; không suy "đã nhận" từ "đã gửi" [ĐÃ THẤY 03, 06].
- Nhãn "bản tạm" tách khỏi "Kết quả cuối" [ĐÃ THẤY 04, 05].
- Câu trung thực "Chưa lưu liên kết từ lời trả này đến một kết luận." Giữ nguyên, chỉ thêm đường vào.
- Màn 08 cho thấy ngay việc đã xong, kết quả, và lối "Giao việc mới".
- Trạng thái `login` kèm lựa chọn API key.
- JSON của trưởng nhóm đã nằm sau "Xem nguyên văn kỹ thuật".
