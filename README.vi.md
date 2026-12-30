# OneCrew

**Claude Code báo "xong". OneCrew bắt nó đưa bằng chứng.**

[English](README.md)

<!-- muc: what -->
## OneCrew là gì?

OneCrew là công cụ chạy trên máy bạn, bắt Claude Code chốt một plan với bạn trước khi làm.
Plan ghi ngắn gọn: được sửa tệp nào và kết quả được kiểm ra sao.
Khi plan đang enforce trong một phiên Claude Code có hook OneCrew, các lần sửa ngoài plan bị chặn.
Bạn chỉ nghiệm thu kết quả khi các lần kiểm đã đạt.
Đây là bản beta `2.5.0.dev51`, chỉ chạy trên Windows.

<!-- muc: demo -->
## Xem nó chặn một lần sửa sai

![Claude Code xin sửa một tệp không có trong plan, và OneCrew từ chối bằng thông báo nêu rõ quy tắc](docs/images/benefit-blocked.png)

Chữ trong ảnh là kết quả thật từ dự án mẫu bịa ra.
Chạy trên plan dựng tay trong bộ nhớ, không qua đủ chuỗi duyệt.

<a id="install"></a>
<!-- muc: install -->
## Cài đặt

Cần Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ và Claude Code (dòng lệnh) đã đăng nhập.

Tải `upgrade-onecrew.ps1` và `hello-onecrew.template.json` từ
[bản phát hành dev51](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev51).
Chạy trong terminal PowerShell của chính bạn, không chạy trong phiên AI:

```powershell
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1 -Apply
```

Lệnh đầu chỉ cho xem sẽ làm gì. Lệnh sau cài OneCrew và thêm hook vào cài đặt Claude Code của bạn; cài đặt cũ được sao lưu trước. [Cách hoàn tác](docs/GETTING-STARTED.en.md#1-download-and-install) (tiếng Anh).

<a id="try"></a>
<!-- muc: try -->
## Thử một việc nhỏ

Tạo một dự án Git dùng thử. Claude viết một tệp lời chào, OneCrew kiểm tệp đó, và bạn nghiệm thu.

1. Chạy `onecrew init` cho dự án, rồi mở một phiên Claude Code mới ở đó.
2. Bảo Claude soạn kế hoạch lời chào. Đọc kế hoạch: một tệp, một lần kiểm.
3. Trong terminal của bạn, duyệt và bật chế độ chặn. Claude viết tệp và chạy lần kiểm.
4. Xem kết quả, rồi nghiệm thu hoặc không.

Lệnh đầy đủ nằm trong [hướng dẫn bắt đầu](docs/GETTING-STARTED.en.md) (tiếng Anh).

<a id="current-limitations"></a>
<a id="release-and-integration-status"></a>
<a id="limits"></a>
<!-- muc: limits -->
## Giới hạn

`2.5.0.dev51` là bản thử nghiệm (beta), còn có thể thay đổi. Nên biết trước khi dựa vào nó:

- Chỉ dùng với Claude Code và chỉ trên Windows.
- Không phải lớp bảo mật: hook chỉ chặn thao tác nó hiểu, trong phiên đã nối với nó; phiên cố tình lách vẫn thoát được.
- Một lần kiểm chỉ tốt bằng lần kiểm bạn đã chốt.
- Một số bài kiểm của chính OneCrew vẫn đỏ trên Windows, có ca chưa rõ nguyên nhân.
- Một số bản sửa kế hoạch có thể được ghi mà không hỏi bạn: hai AI có thể cùng đồng ý một phép kiểm yếu hơn hay một câu soát lỏng hơn, và bạn chỉ thấy sau.
- Luật cho phép mà `onecrew init` thêm vào không phải hộp cách ly: lệnh chạy bài kiểm đã được cho phép không bị xét nó làm gì, và chạy bằng quyền tài khoản của bạn.
- AI soát là một dịch vụ khác: kế hoạch và phần mã thay đổi được gửi tới đó.
- Ghi phiên lưu lời bạn gõ và lời các AI trao đổi trên máy bạn; phần che có thể sót thông tin bí mật.
- Khi đã bật ghi phiên, nghiệm thu riêng một việc đã có số token của chính nó mặc định tự chạy một lượt xem chi phí có tốn tiền, tối đa 0,5 USD.
- Sổ của dự án không có chữ ký, nên không chứng minh được là chưa ai sửa.
- Tin Slack mang theo chữ từ việc của bạn. Bộ lọc che bớt chữ nhạy cảm nhưng có thể sót, nên đừng nối dự án có dữ liệu bệnh nhân hay dữ liệu cá nhân.
- Lời trả lời từ Slack: đã thử việc đọc trên Slack thật, chưa thử giao tới một phiên Claude đang làm việc.

**[Mọi giới hạn của bản này →](docs/features.vi.md#gioi-han)**

<!-- Release rule: each release updates the version and "What's new" in both READMEs, and the full feature and limit lines in docs/features*.md; full notes go to docs/CHANGELOG.en.md. -->
<!-- muc: more -->
## Đọc thêm

- [Tổng quan](docs/OVERVIEW.vi.md): vì sao dùng OneCrew, tính năng, lệnh, đã kiểm gì và chưa kiểm gì.
- [Báo lỗi](https://github.com/tamnguyendev/one-crew/issues) và [Mọi bản phát hành](https://github.com/tamnguyendev/one-crew/releases)
