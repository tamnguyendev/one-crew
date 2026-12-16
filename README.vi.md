# OneCrew

**Claude Code báo "xong". OneCrew bắt nó đưa bằng chứng.**

[English](README.md)

<!-- muc: what -->
## OneCrew là gì?

OneCrew là công cụ chạy trên máy bạn, bắt Claude Code chốt một plan với bạn trước khi làm.
Plan ghi ngắn gọn: được sửa tệp nào và kết quả được kiểm ra sao.
Khi plan đang enforce trong một phiên Claude Code có hook OneCrew, các lần sửa ngoài plan bị chặn.
Bạn chỉ nghiệm thu kết quả khi các lần kiểm đã đạt.
Đây là bản beta `2.5.0.dev43`, chỉ chạy trên Windows.

<!-- muc: demo -->
## Xem nó chặn một lần sửa sai

![Claude Code xin sửa một tệp không có trong plan, và OneCrew từ chối bằng thông báo nêu rõ quy tắc](docs/images/benefit-blocked.png)

Chữ trong ảnh là kết quả thật từ dự án mẫu bịa ra.
Chạy trên plan dựng tay trong bộ nhớ, không qua đủ chuỗi duyệt.

<!-- muc: gets -->
## Bạn được gì

- **Sửa nằm trong plan.** Trong phiên Claude Code có hook của OneCrew và plan đang enforce, lần sửa ngoài các tệp đã chốt bị chặn và ghi lại. Giới hạn: chỉ với phiên như vậy, và lệnh shell chỉ được đọc như chữ, nên đây không phải sandbox bảo mật.
- **"Xong" nghĩa là đã kiểm.** Bạn chỉ nghiệm thu được khi mọi lần kiểm đạt trên đúng bản đó của việc. Sửa thêm thì phải kiểm lại. Với test Python trong plan kiểu workflow, xóa hay làm yếu một test cũng bị tính là trượt. Giới hạn: chỉ test Python, chỉ loại plan đó, chỉ thay đổi nhìn thấy được.
- **Bạn duyệt, AI không duyệt.** Claude không tự duyệt hay nghiệm thu thay bạn. Duyệt trong chat chỉ có hiệu lực với chữ do chính bạn gõ và hộp Allow của ứng dụng. Nghiệm thu chỉ làm trong terminal của bạn. Giới hạn: chỉ các bước của chính OneCrew; nó chặn sơ suất, không chặn người cố lách.
- **Đổi phạm vi thì thấy được.** Một vài thay đổi nhỏ, như sửa câu hỏi khi duyệt hay thêm ghi chú rủi ro, chỉ được ghi lại. Thay đổi khác cần bạn duyệt lại, và các bản plan trước đều được giữ. Giới hạn: nó theo dõi plan, không theo dõi chat của bạn.
- **Một trang cho câu hỏi "việc nào cần tôi?".** Một trang chỉ đọc trên máy bạn liệt kê việc đang chờ bạn, việc đã kiểm và việc đã đổi. Giới hạn: chỉ có những gì OneCrew đã ghi, không phải mọi cuộc chat; thiếu số nghĩa là chưa biết, không phải bằng không.
- **Làm tiếp từ chỗ dừng.** Khi bạn yêu cầu bằng `continue`, một phiên mới nhận lại yêu cầu, các quyết định, câu hỏi còn mở và bằng chứng còn thiếu. Giới hạn: nó không tự nối lại một cuộc chat cũ.
- **Chia việc theo vai.** Plan có thể nêu các vai. Lead Claude Code có thể giao từng vai cho sub-agent; công tắc chặn được nghiệm thu khi bản ghi có sửa mà chưa giao vai nào. Giới hạn: cần bật ghi phiên; bản ghi giả được, không chứng minh ai làm; công tắc mặc định tắt.

![Ảnh động: trang trên máy hiện hai việc cần bạn, một câu hỏi chờ bạn, các phiên Claude và sub-agent](docs/images/tracking-page.gif)

<!-- muc: how -->
## Một việc đi qua thế nào

1. Bạn và Claude chốt một plan: được sửa tệp nào và kết quả được kiểm ra sao.
2. Bạn duyệt plan. Claude không thể duyệt thay bạn.
3. Claude làm việc. Có hook OneCrew và plan đang enforce thì lần sửa ngoài plan bị chặn.
4. OneCrew chạy các lần kiểm. Nếu một lần trượt, Claude có thể sửa rồi kiểm lại.
5. Bạn xem kết quả rồi nghiệm thu hoặc không.

<!-- muc: when -->
## Khi nào nên dùng

- Dùng khi bạn muốn xem lại việc Claude Code làm trước khi dựa vào nó.
- Dùng khi bạn muốn các lần kiểm đạt rồi mới nghiệm thu.
- Bỏ qua với câu hỏi lẻ.
- Bỏ qua nếu bạn không dùng Claude Code.

<!-- muc: install -->
## Cài đặt

Cần Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ và Claude Code CLI đã đăng nhập.

Tải `upgrade-onecrew.ps1` và `hello-onecrew.template.json` từ
[bản phát hành dev43](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev43).
Chạy trong terminal PowerShell của chính bạn, không chạy trong phiên AI. Lệnh đầu là chạy thử và không đổi gì. Lệnh sau mới áp dụng:

```powershell
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1
powershell -ExecutionPolicy Bypass -File .\upgrade-onecrew.ps1 -Apply
```

[Hướng dẫn bắt đầu](docs/GETTING-STARTED.en.md) (tiếng Anh) nói rõ máy bạn đổi gì và cách hoàn tác.

<!-- muc: try -->
## Thử một việc nhỏ

Tạo một dự án Git dùng thử. Claude viết một tệp lời chào, OneCrew kiểm tệp đó, và bạn nghiệm thu.
Từng bước nằm trong [hướng dẫn bắt đầu](docs/GETTING-STARTED.en.md).

<!-- muc: also -->
## Kèm theo

- **Ghi chú dự án cạnh mã.** Lệnh `init` tạo thư mục `docs/wiki` với vài trang khung ghi chú dự án. Giới hạn: không ghi đè tệp có sẵn; các trang chưa chứa kiến thức.
- **Nhiều việc cùng lúc.** Plan có thể chia việc và chạy song song các phiên không người trông, mỗi phiên một worktree. Dự án chỉ cập nhật khi mọi phần và lần kiểm chung đều đạt, dự án sạch và không đổi. Giới hạn: cần thiết lập trước, mỗi phiên tự quyết việc sửa.

<!-- muc: limits -->
## Giới hạn

- Beta: `2.5.0.dev43` vẫn có thể đổi.
- Chỉ dùng với Claude Code và chỉ trên Windows.
- Không phải ranh giới bảo mật: hook chỉ phủ thao tác nó hiểu trong phiên Claude Code đã kết nối; phiên cố tình lách vẫn thoát được.
- Một lần kiểm chỉ tốt bằng lần kiểm bạn đã chốt.
- Phiên lead trong Docker còn thử nghiệm: một lượt chạy dở vẫn có thể ghi vào dự án, hook OneCrew không chạy trong container; Docker không phải sandbox bảo mật.
- Đọc [danh sách giới hạn đầy đủ](docs/OVERVIEW.vi.md#gioi-han).

<!-- Release rule: each release updates the version in the first section, the Install link and the "Latest release" line; its notes go to docs/CHANGELOG.en.md, not here. -->
<!-- muc: more -->
## Đọc thêm

- Bản mới nhất: **2.5.0.dev43**, xem [changelog](docs/CHANGELOG.en.md) để biết có gì mới.
- [Tổng quan](docs/OVERVIEW.vi.md): vì sao dùng OneCrew, tính năng, lệnh, đã kiểm gì và chưa kiểm gì.
- [Báo lỗi](https://github.com/tamnguyendev/one-crew/issues) và [Mọi bản phát hành](https://github.com/tamnguyendev/one-crew/releases)
- [README English](README.md)
