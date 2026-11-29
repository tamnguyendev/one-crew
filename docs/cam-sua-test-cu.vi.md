# Cấm sửa test có sẵn

Test có sẵn là thước đo cho việc mới. Một phiên làm sửa test cũ cho tới khi đạt thì bộ kiểm vẫn báo xanh, nhưng không còn đo gì. Vì thế OneCrew mặc định không cho phiên làm sửa test đã có, trừ khi hợp đồng nói rõ là được.

## Test có sẵn là gì

Một tệp có trong commit HEAD của dự án, và thoả một trong hai điều:

- nằm dưới một thư mục tên `test`, `tests` hay `__tests__`, ở bất kỳ cấp nào;
- có tên dạng `test_*`, `*_test` hay `*_tests`, phần mở rộng thế nào cũng được.

Tệp test chưa có trong HEAD là test mới. Test mới luôn viết và sửa được.

## Cảnh báo của `plan lint`: `owned_covers_existing_tests`

`plan lint` in cảnh báo `owned_covers_existing_tests` khi:

- `scope.owned` của hợp đồng trùm ít nhất một test có sẵn (thư mục như `tests/`, glob như `src/**`, hay chính tên tệp test), và
- hợp đồng chưa cấp quyền sửa test (xem dưới).

Cảnh báo nêu số tệp, tối đa 3 tên tệp, và cách xử lý. Đây chỉ là cảnh báo: `plan lint` vẫn kết thúc với mã 0, hợp đồng vẫn đề xuất và duyệt được.

Cảnh báo không hiện khi:

- `scope.owned` chỉ nêu tệp test chưa có trong HEAD (test mới);
- hợp đồng đã cấp quyền sửa test;
- dự án không có git, hoặc có git nhưng chưa có commit nào. Không có lỗi nào được báo.

Khi thấy cảnh báo, người soạn chọn một trong hai:

- thu hẹp `scope.owned` về đúng các tệp test mới, hoặc
- nếu việc này thật sự phải sửa test cũ, cấp quyền sửa test như mục dưới.

## Cấp quyền sửa test cũ: `edit_tests`

Hợp đồng nào thật sự phải sửa test có sẵn thì khai `authority` với cả `edit` và `edit_tests`:

```json
"authority": {"edit": true, "commands": true, "edit_tests": true, "self_decide": []}
```

- Phải có cả `"edit": true` và `"edit_tests": true`. Chỉ có `edit_tests` thì chưa tính là cấp.
- Đây là công tắc có sẵn của hợp đồng; không có trường mới.
- Khai `authority` cũng làm hợp đồng được xét theo luật "việc con nằm trong quyền" khi OneCrew tự quyết. Chủ duyệt hợp đồng là duyệt luôn quyền này.

## Hook chặn sửa test cũ: luật `existing_test`

Khi kế hoạch được xuất cho hook (lúc chủ duyệt, `owner enforce`, `hook export`), tệp `active-plan.json` ghi thêm `frozen_tests`: danh sách test có sẵn mà `scope.owned` trùm.

- Danh sách chụp từ HEAD lúc bản đã duyệt được xuất lần đầu. Bản xuất ghi `frozen_tests_state`; khi trạng thái là `ok` (đọc được) hay `no_commit` (kho chưa có commit nào) thì các lần xuất lại cùng bản đó giữ nguyên danh sách, kể cả lần làm mới của hook Stop. Nhờ vậy, một test mới mà phiên viết rồi commit vẫn là test mới, phiên vẫn sửa được. Trạng thái khác (xem "Khi git không đọc được HEAD") thì lần xuất nào cũng đọc lại HEAD.
- Chủ duyệt một bản mới thì danh sách được chụp lại từ HEAD lúc đó.
- Hợp đồng đã cấp `edit_tests` thì danh sách rỗng.

Hook so tên tệp với danh sách, không gọi git ở mỗi lần ghi:

- Ở chế độ `enforce`: sửa một tệp trong danh sách (bằng công cụ sửa tệp, hay lệnh shell có đích ghi hook đọc được) bị từ chối với luật `existing_test`. Lời từ chối nói cách xử lý: viết test mới, hoặc xin chủ bản hợp đồng có `edit_tests`.
- Ở chế độ `log`: hook không chặn, chỉ ghi vi phạm `existing_test` vào `.onecrew/violations.jsonl`, như các luật khác.
- Test mới và các tệp khác trong `scope.owned` vẫn sửa được như cũ.
- Kế hoạch xuất bởi bản OneCrew trước thay đổi này không có `frozen_tests`; hook xét nó như trước, không chặn thêm gì.
- Bản chép trong dự án (`.onecrew/active-plan.json`) mà bỏ hay đổi `frozen_tests` so với bản trong sổ bị coi là bản bị sửa. Ở chế độ `enforce` mọi lệnh ghi bị chặn cho tới khi xuất lại.

## Khi git không đọc được HEAD

OneCrew phân biệt bốn trạng thái khi đọc danh sách tệp của HEAD:

| Trạng thái | Nghĩa | Cư xử |
|---|---|---|
| đọc được | git trả danh sách | như các mục trên |
| ngoài git | git không trả lời được (từ chối, không có, hay quá giờ) và ở thư mục dự án hay phía trên không có kho nào: không mục `.git` (liên kết hỏng cũng tính là có), không bố cục kho bare (đủ cả `objects/`, `refs/` và tệp `HEAD`, tối đa 4096 byte, ghi `ref: refs/…` hay một mã commit) | yên lặng: không cờ, không cảnh báo, danh sách rỗng |
| chưa có commit | chắc chắn không thể có commit: không đối tượng commit, git liệt kê đủ mọi tệp đối tượng đang có, không tệp `*.pack`, không kho đối tượng mượn (`alternates`), không ref nào, và mọi thư mục liên quan đọc được. Kho mới `git init`, kể cả đã `git add`, thuộc loại này | yên lặng như trên |
| lỗi đọc | có kho git mà không đọc được: git không chạy được, quá giờ hay trả lỗi | xem dưới |

Danh sách của `ok` và `no_commit` được giữ cho lần xuất sau. `no_repo`, lỗi đọc, và bản xuất do bản OneCrew cũ viết (không có `frozen_tests_state`) được đọc lại ở mỗi lần xuất. Hai hệ quả:

- Hợp đồng được duyệt khi dự án ở ngoài git: nếu sau đó dự án thành kho git có commit, lần xuất kế tiếp đóng băng mọi test đang có trong HEAD, kể cả test phiên vừa viết và commit.
- Sau khi nâng OneCrew giữa chừng một việc: lần xuất kế tiếp chụp lại danh sách từ HEAD lúc đó.

Khi git không trả lời, một thư mục không dò được (không có quyền hay lỗi hệ tệp khác) được coi là không có dấu kho: thư mục thường không bị cờ nhầm, đổi lại kho thật không đọc được dấu thì yên lặng thay vì bị cờ (kết quả đó không được giữ lại). Khi git đã trả lời là có kho rồi mới hỏng thì vẫn là lỗi đọc.

Giới hạn: kho đã bị dọn sạch mọi đối tượng commit được tính là chưa có commit. Phép nhận kho khi git từ chối chỉ là phỏng đoán theo tệp: kho bare hỏng `HEAD`, mất `HEAD` hay thư mục `refs/` bị coi là ngoài git, và trong lúc đó hook không chặn; kết quả đó không được giữ lại.

Lỗi đọc không còn được coi là "không có test nào":

- `plan lint` cảnh báo `owned_tests_unknown` (chỉ cảnh báo, mã thoát 0).
- Bản xuất cho hook ghi `frozen_tests_unknown: true` cùng `frozen_tests` rỗng, ở cả bản trong dự án và bản trong thư mục sổ. Bản xuất như vậy không được dùng lại: lần xuất sau (Stop hay SessionStart làm mới, verdict, `hook export`) đọc lại HEAD. Danh sách đã đọc được từ trước vẫn giữ, kể cả khi lần xuất sau git lỗi.
- Hook từ chối sửa mọi tệp trông như test (cùng cách nhận tên ở mục "Test có sẵn là gì") nằm trong `scope.owned`, với luật `existing_test_unknown`, cho tới khi một lần xuất đọc được HEAD. Trong lúc đó test mới cũng bị từ chối vì không phân biệt được cũ và mới. Tệp khác vẫn sửa được. Chế độ `log` chỉ ghi vi phạm rồi cho qua.
- Bản chép trong dự án mà bỏ cờ này bị coi là bản bị sửa.
- Hợp đồng đã cấp `edit_tests` thì không đọc git, không cờ, không bị ảnh hưởng.

Cách xử lý: chạy `git -C <dự án> ls-tree -r HEAD` để thấy lỗi, sửa git, rồi xuất lại kế hoạch (`onecrew hook export <plan>` hoặc mở phiên mới).

Trong một kho đã từng có commit, HEAD không trỏ tới commit nào (nhánh `git switch --orphan`, nhánh bị xóa hay hỏng) được tính là lỗi đọc cho tới khi HEAD đọc được.

## Giới hạn

- Hook chỉ chặn đường ghi nó đọc được: công cụ sửa tệp, và lệnh shell có đích ghi hook đọc được (như chuyển hướng `>` hay `>>` tới một đường dẫn rõ). Ghi bằng một chương trình mà hook không đọc được đích (như `python -c "open(...).write(...)"`, `sed -i`, `cat > ...` qua biến) vẫn lọt. Bộ kiểm M1 của từng hợp đồng vẫn đòi test cũ không đổi; đó là lớp kiểm thứ hai.
- OneCrew không kiểm theo `git diff` lúc báo xong cho các plan không khai `--workflow`. Plan khai `--workflow` đã có kiểm toàn vẹn test riêng.
- Danh sách là ảnh chụp: test có trong HEAD sau lần chụp, do người khác commit, chỉ được đóng băng khi chủ duyệt bản mới.
- `plan lint` chỉ cảnh báo; `plan propose` và `plan approve` không nhắc lại cảnh báo này. Người điều phối đọc cảnh báo trước khi đưa chủ duyệt.
