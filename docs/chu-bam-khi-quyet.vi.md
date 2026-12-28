# Chủ chỉ bấm khi có quyết định thật

Từ 2.5.0.dev37. Từ 2.5.0.dev49, `plan propose` và `plan amend` tự thêm `record-minor` và `visible` cho hợp đồng không khai `owner_gate`, khi có mốc owner-manual, đúng một câu hỏi và không có khối `auto`; muốn luôn hỏi thì ghi rõ luôn hỏi (`approve-all`). Ngoài trường hợp đó, không khai thì như trước: mọi bản sửa chờ duyệt, mọi việc xong chờ nghiệm thu.

```json
"owner_gate": {"amendments": "record-minor", "acceptance": "visible"}
```

Đủ cả hai khóa. `amendments`: `record-minor`, `record-same-goal` hay `approve-all`. `acceptance`: `visible` (bạn tự nhìn thấy) hay `internal` (việc nội bộ). Đổi `owner_gate` là đổi quyền, phải duyệt. Chỉ ghi sổ khi bản bạn duyệt cuối và bản mới đều khai `record-minor` hay `record-same-goal`.

## Bản sửa được ghi sổ

Từ dev48. `plan amend` so với bản **bạn** duyệt cuối, nên các bản nhỏ cộng dồn.

Hỏi bạn khi bản sửa đụng: chữ mục tiêu hay câu bạn nói; đổi chữ hay bỏ kết quả, việc phải làm; bỏ lựa chọn, phương án hay câu soát; đổi hay bỏ câu "không làm"; điều bạn thấy hay làm khi thử; thêm quyền hay tiền; thêm tệp hook, khóa, cài đặt và loại tương tự vào phạm vi; dịch vụ AI mới; số bản phát hành; bỏ hay thu hẹp thấy được phép kiểm; không còn thấy người viết và người soát khác hãng; thêm, bỏ hay sửa vai ngoài mô hình và công cụ; chuyển việc soát sang ghế chưa duyệt cho soát hay mô hình không thấy là ngang bậc (theo chữ chỉ bậc trong tên); trần quá mức: giờ và trần cả kế hoạch tối đa gấp đôi mức đã duyệt, mỗi mốc thêm tối đa 2 lượt sửa.

Ghi ngay: bớt tiền hay giờ, hạ trần dừng, thêm tối đa 2 lượt sửa cho mốc soát, số nằm trong khoảng hợp đồng khai ở `adjust`, trở về đúng hợp đồng đã duyệt, đổi sang mô hình soát đã duyệt sau khi máy ghi người soát hết hạn mức.

Còn lại chờ trao đổi: `onecrew plan exchange <plan>` hỏi một cố vấn khác hãng với lead và người viết; lead trả lời điểm còn mở bằng `--answers <tệp>`. Đồng ý trong 3 lượt cố vấn thì ghi; không thì bạn quyết. Sau 5 bản ghi kiểu này máy hỏi bạn.

Chỉ đổi vai, gửi kèm `--role-review`, thì theo luật soát vai sẵn có: một mô hình hãng khác phải đồng ý, tối đa 2 bản ghi như vậy mỗi kế hoạch.

`record-same-goal` còn từ chối chạy phép kiểm có tệp ngoài dự án đã đổi so với bản được duyệt hay được ghi.

Bản ghi sổ là sự kiện `plan.amend_recorded`, không phải lời duyệt. `onecrew plan present <plan>` cho xem đã đổi gì. Bạn quay về bằng `onecrew owner revert-record <plan> --reference "<lý do>"`; mã đã viết không tự hoàn lại. Không ghi sổ cho việc đã dừng, nghiệm thu hay đóng, việc cũ, việc chạy engine, hợp đồng sai luật.

## Nghiệm thu và xem gộp

`visible` cần mốc owner-manual và `presentation.acceptance_steps` đúng một câu hỏi. `internal` không có mốc owner-manual, phải có mốc reviewer. `plan lint` từ chối khai sai, và cảnh báo khi sổ có luật chủ mà thiếu `owner_gate`.

```
onecrew --project <repo> --state-root <sổ> plan batch
onecrew --project <repo> --state-root <sổ> owner batch-confirm --reference "<lời của bạn>" --page-sha <sha> --human
```

`plan batch` chỉ đọc: bản ghi sổ chưa xem, việc nội bộ đã đạt, dòng cuối `page-sha`. Lệnh xác nhận (hay `plan batch-confirm --by owner`) bạn gõ trong terminal của mình; phiên AI bị từ chối. Trang đã đổi thì không ghi gì. Việc nội bộ được nghiệm thu với đúng kiểm tra của `plan accept`; việc bị từ chối ở lại trên bảng.
