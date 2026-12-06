# Đánh giá UI /onecrew, lần 2: bổ sung hai bàn giao còn thiếu

## Bối cảnh
Lần chạy trước đã xong. Vai mo-lai-truy-vet trả về đánh giá thực chất. Hai vai luong-giao-viec và doi-chieu-ho-so chỉ nộp lại bản kế hoạch, không có phát hiện. Lần này dùng lại báo cáo và các bàn giao đã lưu. Giữ nguyên phần mở lại và truy vết, không chạy lại vai đó. Chỉ chạy lại hai vai còn thiếu. Phạm vi là đề xuất sửa UI. Không sửa mã và không đề xuất thay đổi backend.

## Phần giữ lại từ lần trước (mo-lai-truy-vet và báo cáo đã duyệt)
Nếu OneCrew cung cấp bàn giao gốc đã lưu của mo-lai-truy-vet thì dùng bản đó. Nếu không, dùng tóm tắt sau:
- **Chi tiết agent, khối "Phần được dùng trong kết quả":** không có lối đi ngược từ kết luận "tổng 37" về agent đóng góp. Nhánh `work` không có màn "Xem đóng góp theo kết luận" như nhánh `research`. Khi `contributions` rỗng, mã chỉ khớp dòng `startsWith(name+':')` theo tên tệp (`kho-a.txt:`). Dòng báo cáo thực tế bắt đầu bằng "Kho A:", nên rơi về câu "Chưa lưu liên kết…". [SUY RA TỪ MÃ]. Phiên thử chưa mở màn chi tiết agent.
- **Màn `accepted` khi mở lại:** `t` chỉ ghi "Xem chi tiết", trong khi ở màn 05 cùng phím đó ghi "Xem ai được giao gì và trả lời gì". Báo cáo đầy đủ phải qua `t` rồi `d`. Dòng giới hạn Bắc/Nam bị ẩn. [ĐÃ THẤY màn 08] cộng [SUY RA TỪ MÃ].
- **Màn `complete`:** dòng "Chờ bạn duyệt kết quả" nằm dưới toàn văn báo cáo. [ĐÃ THẤY màn 05].
- **Đã làm đúng:** kết quả trước, chi tiết sau; màn duyệt kế hoạch đủ thông tin; tiến độ gửi, nhận, duyệt tách theo từng agent; nhãn bản tạm và kết quả cuối tách riêng; không khẳng định "đã dùng" khi chưa có liên kết.
- **Mâu thuẫn đã biết:**
  - ho-so-220.md ghi phán quyết BLOCK cho bảng 220 trang, nhưng lại ghi "Giữ phương án B".
  - Không xác nhận được register.tsx trong hồ sơ là cùng bản với giao-dien.tsx.
  - Màn 04 hiện "**K", là markdown bị cắt.

## Kiểm từng bàn giao trước khi tổng hợp
Với mỗi bàn giao của luong-giao-viec và doi-chieu-ho-so, kiểm bốn điều:
1. Đây là phát hiện thực, không phải kế hoạch hay lời hứa sẽ làm.
2. Mỗi phát hiện có màn hình hoặc thành phần, chỗ vướng, căn cứ tìm lại được (tên tệp và mục hoặc tên thành phần) và nhãn ĐÃ THẤY hoặc SUY RA TỪ MÃ.
3. Nhãn ĐÃ THẤY chỉ dùng khi phien-hai-kho.md ghi nhận trực tiếp.
4. Đối chiếu trích dẫn với tệp gốc. Trích dẫn nào không khớp thì loại phát hiện đó và ghi lý do.

Nếu một bàn giao vẫn không đạt thì ghi rõ trong báo cáo là vai đó không đạt và nêu vì sao. Không lặng lẽ thay bằng tự kiểm. Nếu trưởng nhóm tự kiểm bổ sung thì gắn nhãn "trưởng nhóm tự kiểm".

## Phân biệt bắt buộc khi tổng hợp phần truy vết "tổng 37"
Tách thành hai vấn đề riêng, không gộp:
- **(a) Thiếu đường xem trực tiếp trong UI:** từ kết luận "tổng 37" không có thao tác nào dẫn tới các agent và dòng đóng góp. Đây là vấn đề điều hướng, tồn tại kể cả khi có dữ liệu.
- **(b) Thiếu dữ liệu đóng góp:** `contributions` rỗng hoặc không khớp, nên khối "Phần được dùng" không có gì để hiện. Đây là vấn đề dữ liệu. Chưa có bằng chứng phiên chạy, vì chưa mở chi tiết agent và không có session_bridge.py.

Mỗi vấn đề có căn cứ và nhãn riêng. Đề xuất cho (b) chỉ dừng ở phía UI: cách hiển thị khi thiếu dữ liệu, hoặc bước kiểm trong lab. Không đề xuất sửa backend.

## Báo cáo của trưởng nhóm (tiếng Việt)
1. Câu đầu nêu kết luận giữ nguyên hay cần sửa.
2. Tối đa 3 điểm sửa UI, xếp theo mức ảnh hưởng: chặn luồng > gây hiểu sai > tốn thao tác. Mỗi điểm gồm màn hình, thao tác vướng, tác động, căn cứ, nhãn, và thay đổi UI nhỏ nhất. Ghi điểm đó đến từ vai nào hoặc từ báo cáo trước.
3. Mục truy vết "tổng 37", tách (a) và (b).
4. Kết quả kiểm từng bàn giao: đạt hay không đạt, và phát hiện nào bị loại.
5. Mâu thuẫn và chỗ thiếu bằng chứng.
6. Phần đã làm đúng, giữ nguyên, không đề xuất lại.

## Tiêu chí hoàn tất
- Hai bàn giao mới đã được kiểm theo bốn điều trên.
- Có mục truy vết tách (a) và (b).
- Không quá 3 điểm sửa, không điểm nào trùng phần đã làm đúng.
- Không có đề xuất sửa mã hay sửa backend.