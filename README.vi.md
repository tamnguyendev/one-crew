# OneCrew

[English](README.md)

<!-- muc: what -->
## OneCrew là gì?

OneCrew là công cụ chạy trên máy bạn, dành cho người giao việc cho trợ lý AI như Claude Code.
Hai bên chốt phạm vi trước, kết quả được kiểm, rồi bạn quyết định có nhận hay không.
Đây là bản beta `2.5.0.dev42`, đã thử trên Windows.

<!-- muc: demo -->
## Xem sản phẩm hoạt động

![Ảnh động: mở một hợp đồng từ danh sách việc: việc cần bạn, các bên, mốc và lần kiểm, rồi các phiên Claude đã làm việc này](docs/images/open-job-deep-view.gif)

<!-- muc: install -->
## Cài đặt

Cần Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ và Claude Code CLI đã đăng nhập.

Tải `upgrade-onecrew.ps1` và `hello-onecrew.template.json` từ
[bản phát hành dev42](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev42).
Chạy trong terminal PowerShell của chính bạn, không chạy trong phiên AI. Chạy thử trước, rồi mới áp dụng:

```powershell
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1 -Apply
```

[Hướng dẫn bắt đầu](docs/GETTING-STARTED.en.md) (tiếng Anh) nói rõ máy bạn đổi gì và cách hoàn tác.

<!-- muc: task -->
## Ví dụ một việc

Việc nhỏ: nhờ Claude tạo một tệp lời chào. Trước hết chạy mục 1 và 2 của hướng dẫn để có `$OneCrew`,
`$Project` (một repo Git dùng thử) và `$State`. Các lệnh do bạn gõ trong terminal của mình.

1. Kết nối dự án: `& $OneCrew --project $Project --state-root $State init`
2. Trong phiên Claude Code mới mở tại dự án đó, đưa các giá trị rồi dán lời yêu cầu ở mục 3 của hướng dẫn.
   Claude soạn plan `hello-onecrew` và giải thích phạm vi cùng phép kiểm.
3. Duyệt, rồi bật enforce:
   `& $OneCrew --project $Project --state-root $State owner approve hello-onecrew --reference 'Đã xem phạm vi và phép kiểm'`
   `& $OneCrew --project $Project --state-root $State owner enforce hello-onecrew`
4. Bảo Claude làm. Claude viết tệp và chạy `verdict run --plan hello-onecrew --milestone M1`.
5. Đọc tệp, lấy mã băm bằng `verdict artifact --plan hello-onecrew`, rồi nghiệm thu bằng
   `owner accept hello-onecrew --artifact-sha <mã băm> --reference 'Đã xem tệp'`
   (mở đầu cả hai lệnh bằng `& $OneCrew --project $Project --state-root $State`).

<!-- Release rule: each release REPLACES the "What's new" section below; never add a second one. Older releases live in docs/CHANGELOG.en.md. -->
<!-- muc: new -->
## Mới ở dev42

- **Giao vai cho Codex hoặc Kiro:** `onecrew engine-role run` giao một vai của plan đã duyệt cho Codex hoặc Kiro; bản vá được kiểm rồi giữ lại, không tự áp.
- **Lead và vai:** plan có việc sửa mà chưa khai vai thì bị cảnh báo; công tắc (mặc định tắt) đổi cảnh báo thành từ chối.
- **README ngắn hơn:** phần chữ dài chuyển sang trang tổng quan, ảnh chụp lại từ dữ liệu mẫu.
- **Giới hạn:** báo cáo của Codex hay Kiro là lời khuyên, không phải phán quyết. Luật giao vai chỉ ngăn quên: dòng ghi không được xác thực.

Chi tiết ở [changelog](docs/CHANGELOG.en.md) (tiếng Anh).

<!-- muc: more -->
## Đọc thêm

- [Tổng quan](docs/OVERVIEW.vi.md): các cách chạy, tính năng, nhóm lệnh, đã kiểm gì và chưa kiểm gì.
- [Changelog](docs/CHANGELOG.en.md): mọi bản phát hành.
- [Giới hạn hiện tại](docs/OVERVIEW.vi.md#gioi-han): đọc trước khi dựa vào công cụ.
- [English README](README.md)
