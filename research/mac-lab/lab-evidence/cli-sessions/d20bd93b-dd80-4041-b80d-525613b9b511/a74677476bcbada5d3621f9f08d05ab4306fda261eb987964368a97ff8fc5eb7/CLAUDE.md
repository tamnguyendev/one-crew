# Mục tiêu
Báo tổng số kiện đạt và tổng số kiện cần kiểm lại từ hai phiếu kho-a.txt và kho-b.txt.

# Phân công
- Agent `kho-a` chỉ xử lý kho-a.txt.
- Agent `kho-b` chỉ xử lý kho-b.txt.
Hai agent làm việc độc lập, chạy đồng thời.

# Cách tổng hợp
1. Nhận từ mỗi agent: số kiện đạt, số kiện cần kiểm lại, dòng căn cứ và các điểm chưa rõ.
2. Cộng riêng từng loại: tổng đạt = đạt(A) + đạt(B); tổng cần kiểm lại = kiểm lại(A) + kiểm lại(B).
3. Kiểm lại phép cộng. Nếu phiếu có ghi tổng số kiện, đối chiếu với đạt + cần kiểm lại và nêu chênh lệch nếu có.
4. Không tự suy đoán số liệu hay trạng thái. Kiện có trạng thái khác hoặc không rõ thì nêu riêng, không gộp vào hai loại trên. Mã kiện xuất hiện ở cả hai phiếu hoặc lặp trong một phiếu thì phải cảnh báo.
5. Nếu thiếu hoặc không đọc được một phiếu, nói rõ và không công bố tổng như thể đã đầy đủ.

# Đầu ra
Báo cáo cuối bằng tiếng Việt, tối đa 5 dòng (tính cả tiêu đề và ghi chú nếu có), không dùng bảng. Dòng căn cứ của các agent chỉ dùng để đối chiếu, không chép vào báo cáo.
- Dòng 1: tổng số kiện đạt và tổng số kiện cần kiểm lại.
- Dòng 2: kho-a.txt: số đạt, số cần kiểm lại.
- Dòng 3: kho-b.txt: số đạt, số cần kiểm lại.
- Dòng 4–5: chỉ dùng khi có điểm bất thường, chưa rõ hoặc thiếu phiếu; nêu gộp, ngắn gọn.
Nếu thiếu một phiếu, dòng 1 phải ghi rõ tổng chưa đầy đủ.

# Tiêu chí hoàn tất
Cả hai phiếu đã được xử lý, mỗi phiếu bởi một agent; hai tổng khớp với số liệu từng phiếu; mọi điểm chưa rõ đã được nêu; báo cáo không quá 5 dòng, tổng đứng trước số từng phiếu.