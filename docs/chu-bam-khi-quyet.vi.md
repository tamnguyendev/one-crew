# Chủ chỉ bấm khi có quyết định thật

Từ 2.5.0.dev37. Không khai `owner_gate` thì như trước: mọi bản sửa chờ duyệt, mọi việc xong chờ nghiệm thu.

```json
"owner_gate": {"amendments": "record-minor", "acceptance": "visible"}
```

Đủ cả hai khóa. `amendments`: `record-minor` hay `approve-all`. `acceptance`: `visible` (bạn tự nhìn thấy) hay `internal` (việc nội bộ). Đổi `owner_gate` là đổi quyền, phải duyệt. Chỉ ghi sổ khi bản bạn duyệt cuối và bản mới đều khai `record-minor`.

## Bản sửa được ghi sổ

`plan amend` so với bản **bạn** duyệt cuối, nên các bản nhỏ cộng dồn. Chỉ ba loại:

- câu soát: viết lại câu đã có, vẫn có "fail if";
- lượt soát: thêm 1–2 lượt sửa cho mốc soát, thêm câu, thêm một mốc soát cuối (cùng nhà cung cấp và model đã duyệt);
- sự việc: thêm rủi ro ở cuối, đổi tên mốc soát.

Còn lại chờ duyệt, máy nêu loại: **phạm vi**, **quyền** (kể cả `owner_gate`), **chi phí** (ngân sách, thời gian, model soát, quá 2 lượt sửa, mọi thay đổi `stop.max_repairs_total`), **phương án** (quyết định, lệnh kiểm, thứ tự mốc, trường máy không biết).

Không ghi sổ: việc đã dừng, nghiệm thu hay đóng; việc cũ (`plan:`) hay chạy engine; bản phạm luật hợp đồng; thêm mốc soát khi chưa duyệt mốc soát nào; còn bản trước đang chờ duyệt.

Bản ghi sổ là sự kiện `plan.amend_recorded`: chạy theo lời duyệt cũ, **máy không ghi lời duyệt hay nghiệm thu**, lượt kiểm hỏng vẫn cộng dồn. `plan show`: `approved_revision` là bản bạn duyệt, bản đang chạy ở `recorded_revision`, `approved_by_owner` là `false`. Bạn vẫn duyệt được bản đó như thường.

## Nghiệm thu và xem gộp

`visible` cần mốc owner-manual và `presentation.acceptance_steps` đúng một câu hỏi. `internal` không có mốc owner-manual, phải có mốc reviewer. `plan lint` từ chối khai sai, và cảnh báo khi sổ có luật chủ mà thiếu `owner_gate`.

```
onecrew --project <repo> --state-root <sổ> plan batch
onecrew --project <repo> --state-root <sổ> owner batch-confirm --reference "<lời của bạn>" --page-sha <sha> --human
```

`plan batch` chỉ đọc: bản ghi sổ chưa xem, việc nội bộ đã đạt, dòng cuối `page-sha`. Lệnh xác nhận (hay `plan batch-confirm --by owner`) bạn gõ trong terminal của mình; phiên AI bị từ chối. Trang đã đổi thì không ghi gì. Việc nội bộ được nghiệm thu với đúng kiểm tra của `plan accept`; việc bị từ chối ở lại trên bảng.
