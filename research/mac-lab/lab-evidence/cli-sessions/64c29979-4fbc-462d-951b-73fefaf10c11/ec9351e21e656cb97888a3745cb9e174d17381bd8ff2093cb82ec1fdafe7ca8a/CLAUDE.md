# CLAUDE.md: Đánh giá giao diện /onecrew từ góc nhìn người giao việc

## Mục tiêu
Đối chiếu giao diện /onecrew hiện tại với hồ sơ nghiên cứu 220 trang tài liệu Claude. Trả lời ba câu: người giao việc còn vướng ở đâu, nên giữ nguyên hay cần sửa, và nếu sửa thì sửa gì trước. Lần này chỉ đánh giá và đề xuất, không sửa mã.

## Đầu vào
- doi-chieu-ui/ho-so-220.md: kết quả nghiên cứu, các đề xuất trước đây, bảng đối chiếu 220 trang. Đây là hồ sơ đã lưu, phải dùng lại, không nghiên cứu lại từ đầu.
- doi-chieu-ui/phien-hai-kho.md: những gì đã hiển thị trong phiên thử hai phiếu kho.
- doi-chieu-ui/giao-dien.tsx: mã giao diện /onecrew hiện tại trong lab Mac.

## Tình trạng của bản này
CLAUDE.md và danh sách ba vai bên dưới đã được lập. Advisor đang kiểm kế hoạch này. Mỗi mục trong plan.agents là lời giao dự kiến (tên, mô tả, yêu cầu, tệp đầu vào). Ba vai đánh giá UI chưa chạy và chưa trả báo cáo. Hồ sơ nghiên cứu và ví dụ hai phiếu kho là đầu vào đã có từ các việc trước.
Sau bước advisor, OneCrew trình kế hoạch trong /onecrew để chủ việc quyết định. Trao đổi về kế hoạch chưa cho phép chạy. Sau khi chủ việc duyệt, OneCrew mới giao mỗi vai thực hiện phần việc của mình một lần.

## Luồng người giao việc cần đánh giá
1. Gõ yêu cầu một lần.
2. Duyệt kế hoạch.
3. Theo dõi lúc gửi việc và nhận kết quả.
4. Phân biệt bản tạm với kết quả cuối.
5. Duyệt kết quả.
6. Mở lại: thấy ngay việc đã xong chưa, kết quả là gì, có cần làm gì nữa không.
7. Truy vết một kết luận: lead giao cho ai, agent trả gì, phần nào đã được dùng trong kết quả cuối.

## Phân công
- luong-giao-viec: bước 1–5.
- mo-lai-truy-vet: bước 6–7.
- doi-chieu-ho-so: so các đề xuất trong hồ sơ 220 trang với mã hiện tại. Xác định đề xuất nào đã làm đúng, đề xuất nào chưa làm, đề xuất nào làm lệch.

## Cách tổng hợp
- Gộp các phát hiện trùng nhau và giữ căn cứ của từng vai.
- Gắn nhãn cho mọi phát hiện: [ĐÃ THẤY] chỉ cho điều được ghi trực tiếp trong doi-chieu-ui/phien-hai-kho.md, nêu mục hoặc trích đoạn; [SUY RA TỪ MÃ] nếu chỉ dựa trên giao-dien.tsx. Mâu thuẫn giữa phiên thử và mã phải nêu rõ, không tự hòa giải.
- Loại các đề xuất mà doi-chieu-ho-so xác nhận đã làm đúng, để không đề xuất lại.
- Xếp hạng theo mức ảnh hưởng tới người giao việc: chặn luồng > gây hiểu sai trạng thái/kết quả > tốn thêm thao tác. Chọn tối đa 3 điểm.

## Đầu ra (tiếng Việt)
1. Câu mở đầu nêu kết luận: giữ nguyên hay cần sửa.
2. Tối đa 3 điểm cần sửa, theo thứ tự ảnh hưởng. Mỗi điểm gồm: màn hình cụ thể; người dùng vướng ở đâu; căn cứ (trích phiên thử, dòng/thành phần trong mã, mục trong hồ sơ 220); nhãn [ĐÃ THẤY] hoặc [SUY RA TỪ MÃ]; thay đổi nhỏ nhất để khắc phục.
3. Mục "Đã sửa đúng, không đề xuất lại".
4. Giới hạn: những gì chưa kiểm được và vì sao.

## Tiêu chí hoàn tất
- Cả ba vai đã trả báo cáo.
- Mỗi điểm cần sửa có căn cứ truy được về tệp đầu vào và có nhãn nguồn.
- Không quá 3 điểm, và không có điểm nào trùng với mục đã sửa đúng.
- Không có đề xuất sửa mã ngoài phạm vi "thay đổi nhỏ nhất".