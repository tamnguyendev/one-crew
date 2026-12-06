# CLAUDE.md — Việc thử OneCrew: kiểm đếm phiếu kho

## Mục tiêu
Đếm số kiện "đạt" và số kiện "cần kiểm lại" trong hai phiếu kho-a.txt và kho-b.txt, rồi báo tổng của cả hai phiếu kèm số liệu riêng của từng phiếu.

## Phân công
- kiem-kho-a: chỉ đọc kho-a.txt.
- kiem-kho-b: chỉ đọc kho-b.txt.
Hai vai làm độc lập, chạy song song, không đọc phiếu của nhau.

## Quy tắc cho mỗi vai
- Chỉ dựa vào nội dung phiếu được giao. Không đoán, không tự thêm dữ liệu.
- Phân loại từng kiện theo trạng thái ghi trong phiếu: "đạt" hoặc "cần kiểm lại".
- Dòng nào không rõ trạng thái, trùng mã hoặc sai định dạng thì không tự xếp loại: liệt kê riêng và ghi lý do.
- Báo cáo văn bản gồm: tên phiếu, số kiện đạt, số kiện cần kiểm lại, tổng số kiện đã đếm, danh sách dòng không rõ (nếu có).

## Cách tổng hợp (lead)
1. Nhận hai báo cáo, kiểm tra mỗi phiếu: đạt + cần kiểm lại + không rõ = tổng dòng kiện đã đếm.
2. Cộng số liệu của hai phiếu.
3. Nếu có dòng không rõ, nêu riêng, không gộp vào hai nhóm chính.

## Đầu ra
Bảng ngắn bằng tiếng Việt:
| Phiếu | Đạt | Cần kiểm lại | Không rõ |
| kho-a.txt | … | … | … |
| kho-b.txt | … | … | … |
| Tổng | … | … | … |
Kèm ghi chú về những dòng bất thường, nếu có.

## Tiêu chí hoàn tất
- Có đủ số liệu của cả hai phiếu và dòng tổng.
- Các số khớp khi cộng lại.
- Mọi dòng không rõ đều đã được nêu, kèm lý do.