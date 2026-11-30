# Chủ chỉ bấm khi có quyết định thật

Từ 2.5.0.dev37. Hợp đồng không khai gì mới thì mọi thứ chạy như trước: mọi bản sửa chờ bạn duyệt, mọi việc xong chờ bạn nghiệm thu.

## Khai trong hợp đồng: `owner_gate`

```json
"owner_gate": {"amendments": "record-minor", "acceptance": "visible"}
```

- `amendments`: `record-minor` là bản sửa nhỏ được ghi sổ; `approve-all` là mọi bản sửa chờ bạn duyệt.
- `acceptance`: `visible` là việc bạn tự nhìn thấy được; `internal` là việc nội bộ, máy kiểm và reviewer soát.

Cả hai khóa đều bắt buộc khi có `owner_gate`. Thêm, bỏ hay đổi `owner_gate` là đổi quyền: phải duyệt. Luật ghi sổ chỉ áp khi bản bạn duyệt cuối **và** bản mới đều khai `record-minor`.

## Bản sửa nào được ghi sổ

`plan amend` so bản mới với bản **bạn** duyệt cuối (không phải bản ghi sổ gần nhất, nên nhiều bản nhỏ cộng lại vẫn bị tính chung). Chỉ ba loại được ghi sổ:

| Loại | Gồm |
|---|---|
| chỉ câu soát | viết lại câu hỏi soát đã có, câu mới vẫn có điều kiện "fail if" |
| lượt soát | mốc soát thêm 1 hay 2 lượt sửa so với bản bạn duyệt; thêm câu soát; thêm một mốc soát sau cùng (cùng nhà cung cấp và model bạn đã duyệt) |
| sự việc | thêm rủi ro ở cuối; đổi tên mốc soát |

Mọi khác biệt khác chờ bạn duyệt, và máy nêu loại: **phạm vi** (đầu ra, việc, phần không làm, cách hiểu yêu cầu), **quyền** (tệp được sửa rộng ra, quyền, `owner_gate`, chính sách soát), **chi phí** (ngân sách, thời gian, model soát, quá 2 lượt sửa), **phương án** (lựa chọn, thêm hay đổi quyết định, lệnh kiểm, thứ tự mốc, và mọi trường máy không biết).

Không bao giờ ghi sổ: việc đã dừng, đã nghiệm thu hay đã đóng; việc cũ (`plan:`); việc chạy bằng engine; bản sửa phạm luật hợp đồng hiện hành.

Bản ghi sổ là một sự kiện `plan.amend_recorded`. Việc chạy tiếp theo lời duyệt cũ của bạn; **máy không bao giờ ghi lời duyệt hay nghiệm thu**. Số lượt kiểm hỏng của các bản trong chuỗi được cộng dồn, nên ghi sổ không trả lại lượt sửa. Bạn vẫn duyệt được một bản ghi sổ như bản thường; khi đó có lời duyệt thật.

Trần tổng lượt sửa (`stop.max_repairs_total`) không nằm trong loại lượt soát: đổi trần này luôn chờ bạn duyệt (loại **chi phí**), kể cả khi đi kèm thêm lượt soát.

Cũng không ghi sổ khi hợp đồng bạn duyệt chưa có mốc soát mà bản sửa thêm mốc soát, và khi còn một bản trước đó đang chờ bạn duyệt: bản sau chờ theo.

Bản ghi sổ không mang tên hay lời duyệt của bạn. Trong `plan show`, `approved_revision` chỉ là bản bạn duyệt; bản đang chạy do ghi sổ nằm ở `recorded_revision` (kèm `based_on_owner_revision`), và `approved_by_owner` là `false`; `status: approved` chỉ nói bản đó được chạy. Trang trình và trang tóm tắt ghi "máy ghi sổ, chạy theo lời duyệt bản N".

## Nghiệm thu

- `visible`: phải có một mốc của chủ (owner-manual) và `presentation.acceptance_steps` đúng một câu hỏi, kết thúc bằng "?".
- `internal`: không có mốc owner-manual, phải có mốc reviewer. Khi mọi mốc đạt, trang tóm tắt ghi "xem gộp lúc phát hành".

`plan lint` từ chối khai sai (`owner_gate_internal_owner_manual`, `owner_gate_internal_no_review`, `owner_gate_visible_no_owner_step`, `owner_gate_visible_question`) và chỉ cảnh báo `owner_gate_missing` khi sổ có tệp luật chủ mà hợp đồng chưa khai.

## Bảng gộp lúc phát hành

```
onecrew --project <repo> --state-root <sổ> plan batch
```

Chỉ đọc. Mỗi bản ghi sổ chưa xem một dòng (có câu cũ → câu mới), mỗi việc nội bộ đã đạt một dòng; dòng cuối là `page-sha`. Đọc xong, bạn gõ trong terminal của chính bạn:

```
onecrew --project <repo> --state-root <sổ> owner batch-confirm --reference "<lời của bạn>" --page-sha <sha> --human
```

(`plan batch-confirm --by owner` là cùng lệnh.) Trang đã đổi thì lệnh bị từ chối và không ghi gì. Bản ghi sổ được đánh dấu đã xem (`plan.batch_seen`); việc nội bộ được nghiệm thu với đúng kiểm tra của `plan accept`; việc nào bị từ chối thì ở lại trên bảng. Hai lệnh xác nhận bị từ chối trong phiên AI.
