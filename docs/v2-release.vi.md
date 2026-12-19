# Khối phát hành (`release`)

Khối `release` là phần không bắt buộc của hợp đồng v2. Không có khối này, và tiêu đề không bắt đầu bằng `REL` rồi một chữ số, thì lint và người soát kế hoạch giữ nguyên từng byte như hôm nay.

`onecrew/v2/release.py` chuẩn hoá khối. `contract.validate` giữ nó dưới khoá `release`.

## Các trường

- `version`: phiên bản phát hành.
- `previous_tag` (tuỳ chọn): thẻ của bản trước.
- `works`: nhiều nhất 20 việc. Mỗi việc có:
  - `plan`: tên kế hoạch. `plan-ns:<tên>` được đọc là `<tên>`.
  - `project` (tuỳ chọn): cùng một tên ở hai worktree thì phải ghi dự án.
  - `commit` và `tree`: mã hex 40 hoặc 64 ký tự.
  - `need`: `accepted` hoặc `passed`.
  - `milestones`: khi `need` là `passed`, các mốc phải qua.
  - `trials` (tuỳ chọn): các mã thử.
  - `no_trial_because` (tuỳ chọn): vì sao không thử.
- `trial_milestone` (tuỳ chọn): id một mốc của hợp đồng này.
- `known_limits` (tuỳ chọn): danh sách `{"trial", "text"}`. Lát sau mới đọc.

Ví dụ:

    {
      "version": "2.5.0",
      "works": [
        {
          "plan": "nen-tang",
          "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
          "tree": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
          "need": "accepted",
          "trials": ["T1"]
        }
      ],
      "trial_milestone": "M-goi"
    }

## Lệnh `onecrew release check`

`onecrew release check <plan> [--ref <commit>] [--json]` chỉ đọc.

Nó lấy khối `release` của bản sửa mới nhất mà chủ đã duyệt. Bản sửa chưa duyệt bị bỏ qua.

Với từng việc: hoặc việc đã `accepted` trên đúng cây ghim, hoặc các mốc đã liệt kê đã `passed` trên đúng cây ghim tại bản sửa đã duyệt mới nhất của việc đó. Commit phải mang đúng cây ghim và là tổ tiên của `--ref`.

Lệnh tìm mọi dự án của cùng một sổ. Một tên nằm ở hai dự án là `ambiguous` cho tới khi việc ghi `project`.

Lệnh không ghi sổ, không ghi tệp. Mã thoát 0 chỉ khi mọi việc đều đạt. Lời thường in một dòng mỗi việc cho chủ. `--json` in một dòng JSON cuối cho bộ kiểm.

## Ba lời nhắc của lint

Chỉ là cảnh báo. Mã thoát của `plan lint` không đổi; không có mã mới trong reasons.

- `release_trial_missing`: có khối `release` nhưng thiếu `trial_milestone`, hoặc mốc đó không phải bộ kiểm `command`.
- `release_work_no_trial`: một lời nhắc cho mỗi việc không có `trials` cũng không có `no_trial_because`, nêu tên kế hoạch.
- `release_block_missing`: không có khối `release` mà tiêu đề khớp `REL` rồi một chữ số ở đầu (ví dụ `REL44: ...`, `REL43B ...`). Hợp đồng thường không bị nhắc, kể cả khi nó sở hữu `pyproject.toml` hoặc `docs/CHANGELOG.md`.

## Người soát (`plan advise`)

`plan advise` thấy khối phát hành và các lời nhắc trong tài liệu gửi cho người soát: phiên bản, từng việc (plan, need, milestones, trials, no_trial_because khi có), `trial_milestone` và loại bộ kiểm của mốc đó, `known_limits`, và `lint_reminders`. Q1, Q2, Q3 không đổi. Hợp đồng không có khối `release` và tiêu đề không bắt đầu bằng `REL` cộng một chữ số thì lời nhắc gửi đi y như cũ.

## Không có cổng mới

`release check` thất bại không từ chối duyệt và không từ chối nghiệm thu. Muốn một mốc phát hành tự kiểm thì bộ kiểm của mốc đó phải gọi lệnh, với kho thật qua `--project`, vì bước kiểm mốc chạy trong bản sao không có `.git`.

`release trial` và `known_limits` do một lát sau đọc.
