<h1 align="center">OneCrew: duyệt kế hoạch và kiểm chứng "xong" cho Claude Code</h1>

<p align="center">
  <img src="https://img.shields.io/badge/status-beta-orange?style=flat" alt="beta">
  <img src="https://img.shields.io/badge/version-2.5.0.dev51-blue?style=flat" alt="2.5.0.dev51">
  <img src="https://img.shields.io/badge/platform-ch%E1%BB%89%20Windows-4493F8?style=flat" alt="chỉ Windows">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat" alt="Python 3.10+">
</p>

<p align="center"><sub><a href="README.md">English</a> · <b>Tiếng Việt</b></sub></p>

<!-- muc: what -->
<h3 align="center">Claude Code báo "xong". OneCrew bắt nó cho bạn thấy.</h3>

<p align="center">
Bạn và Claude Code chốt một kế hoạch ngắn: được sửa tệp nào, kiểm kết quả ra sao.<br>
OneCrew chạy các lần kiểm, còn nhận hay không là bạn quyết.
</p>

<p align="center">
  <a href="#install"><b>Cài đặt</b></a> &nbsp;·&nbsp; <a href="#try"><b>Thử một việc nhỏ</b></a> &nbsp;·&nbsp; <a href="#limits"><b>Xem giới hạn</b></a>
</p>

<!-- muc: demo -->
<p align="center">
  <img src="docs/images/readme-hero.vi.png" alt="Trang OneCrew trên máy: danh sách việc cần bạn và một việc đang chờ bạn duyệt, máy kiểm chưa chạy" width="100%">
</p>
<p align="center"><sub>Trang theo dõi chạy trên máy, với một dự án mẫu bịa ra.</sub></p>

## Vì sao dùng OneCrew

- **Bạn quyết, không phải AI.** Claude không tự duyệt kế hoạch hay nghiệm thu việc của nó. Một số bản sửa kế hoạch về sau có thể được ghi mà không hỏi bạn ([khi nào](docs/features.vi.md#ban-duoc-gi)).
- **"Xong" có lần kiểm đi kèm.** Bạn nghiệm thu đúng bản đã kiểm đạt. Sửa thêm thì phải kiểm lại, trừ [hai ngoại lệ](docs/features.vi.md#ban-duoc-gi).
- **AI hãng khác có thể soát việc Claude làm.** Chọn trong kế hoạch một mô hình Codex, hoặc mô hình không phải Claude qua Kiro; máy cần cài CLI đó.
- **Xem lại được.** Ai duyệt, kiểm gì, kết quả ra sao đều lưu trên máy bạn.

**Hợp** với việc bạn muốn kiểm trước khi dựa vào. **Không cần** cho câu hỏi lẻ hay sửa vặt.

## Bản mới có gì

- `2.5.0.dev51`: trước khi bạn duyệt, AI điều phối trả lời từng góp ý về kế hoạch; chỗ còn bất đồng thì bạn chọn.
- Khi bật luồng theo việc (tắt sẵn), Slack giữ mỗi việc một luồng, tin ít và rõ hơn.
- Có thể bật trả lời ngay trong luồng (tắt sẵn): lời bạn gõ được giữ thành lời nhắn cho AI điều phối của đúng việc đó (chưa thử giao tới một phiên đang làm); trả lời không bao giờ là duyệt.
- Bản trước đó: token và USD ước tính của từng việc trên trang chạy ở máy bạn (chỉ phiên chính; cần bật ghi phiên), và thẻ tra cứu để giữ điều đã tìm hiểu.

[Ghi chú phát hành](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev51) · [Nhật ký thay đổi](docs/CHANGELOG.en.md)

<!-- muc: gets -->
## Bạn được gì

Tám điều đáng kể nhất ở `2.5.0.dev51`:

### Bạn duyệt kế hoạch, AI không tự duyệt

Bạn và Claude ghi rõ tệp nào được sửa và kết quả được kiểm ra sao. Việc duyệt là của bạn; AI không duyệt thay được. Tùy kế hoạch, một số bản sửa về sau có thể được ghi mà không hỏi bạn.

[Đi từng bước →](docs/GETTING-STARTED.en.md#4-approve-work-and-check) (tiếng Anh)

<a href="docs/images/readme-plan.vi.svg"><img src="docs/images/readme-plan.vi.svg" alt="Sơ đồ một kế hoạch: tệp Claude được sửa, cách kiểm kết quả và bước bạn duyệt" width="480"></a>
<br><sub>Hình minh họa</sub>

### Chặn sửa ngoài kế hoạch

Khi hook đã nối và kế hoạch đã bật chế độ chặn, sửa tệp không có trong kế hoạch bị từ chối và ghi lại. Đây không phải lớp cách ly bảo mật.

[Chặn được tới đâu →](docs/OVERVIEW.vi.md#gioi-han)

<a href="docs/images/readme-blocked.vi.svg"><img src="docs/images/readme-blocked.vi.svg" alt="Claude xin sửa một tệp không có trong kế hoạch, OneCrew từ chối và nêu rõ quy tắc" width="480"></a>
<br><sub>Vẽ lại từ chữ thông báo của OneCrew (bằng tiếng Anh), dự án mẫu</sub>

### "Xong" nghĩa là đã kiểm

Bạn chỉ nghiệm thu được khi mọi lần kiểm đạt trên đúng bản đó. Sửa thêm thì kiểm lại, trừ tệp Git bỏ qua hoặc đường dẫn kế hoạch đã đánh dấu là không ảnh hưởng tới kết quả.

[Chi tiết và giới hạn →](docs/features.vi.md#ban-duoc-gi)

<a href="docs/images/readme-checked.vi.png"><img src="docs/images/readme-checked.vi.png" alt="Các bước của một việc: duyệt, làm, máy kiểm, soát độc lập, bạn thử. Máy kiểm đã đạt" width="480"></a>
<br><sub>Một việc đã kiểm đạt (lần kiểm đã chạy, dự án mẫu)</sub>

### Slack nhắn khi có việc chờ bạn

Nối Slack bằng app của chính bạn, OneCrew nhắn khi có việc cần bạn duyệt, trả lời, thử hay nghiệm thu. Có thể bật thêm mỗi việc một luồng, và lời bạn trả lời được giữ thành lời nhắn cho AI (chưa thử giao tới một phiên đang làm). Tất cả tắt sẵn, máy phải đang bật, và không duyệt được gì từ Slack.

[Cách nối Slack →](docs/SLACK.vi.md)

<a href="docs/images/readme-slack.vi.png"><img src="docs/images/readme-slack.vi.png" alt="Tin Slack mẫu: mã việc, việc đang chờ bạn (duyệt, trả lời, nghiệm thu) và khoảng bao nhiêu phút" width="480"></a>
<br><sub>Tin mẫu: đúng mẫu dòng tin của bản 2.5.0.dev51, mã việc bịa, khung tin vẽ lại. Tin Slack chỉ có tiếng Việt</sub>

### Một trang cho câu hỏi "việc nào cần tôi?"

Trang chỉ đọc trên máy bạn xếp việc thành ba nhóm: cần bạn, AI đang làm, mới xong. Nó chỉ biết những gì OneCrew đã ghi, không phải mọi cuộc chat.

[Về trang theo dõi →](docs/OVERVIEW.vi.md#trang-theo-dõi)

<a href="docs/images/readme-needs-you.vi.png"><img src="docs/images/readme-needs-you.vi.png" alt="Danh sách việc: ba việc đang chờ bạn, không việc nào AI đang làm" width="300"></a>
<br><sub>Dự án mẫu, dữ liệu bịa</sub>

### Xem Claude và các trợ lý AI đã làm gì

Bật ghi phiên để xem các lần đọc tệp, chạy lệnh và gọi trợ lý trên một dòng thời gian. Lời bạn gõ và lời các AI trao đổi cũng được lưu trên máy bạn; phần che có thể sót thông tin bí mật. Bản ghi không được xác thực.

[Ghi phiên →](docs/OVERVIEW.vi.md#quan-sat-phien)

<a href="docs/images/readme-sessions.vi.png"><img src="docs/images/readme-sessions.vi.png" alt="Dòng thời gian gồm phiên chính, ba trợ lý AI và một lệnh chạy nền" width="480"></a>
<br><sub>Dự án mẫu, dữ liệu phiên bịa</sub>

### Chia việc theo vai

Kế hoạch có thể nêu ai làm việc gì, kể cả trợ lý chạy bằng Codex hay Kiro. Khi đã lập vai điều phối (`onecrew engine-role apply` rồi `onecrew init --lead-agent`), AI điều phối không có công cụ sửa tệp và được dặn giao việc viết mã, chạy bài kiểm cho trợ lý AI.

[Vai và giới hạn →](docs/features.vi.md#ban-duoc-gi)

<a href="docs/images/readme-roles.vi.svg"><img src="docs/images/readme-roles.vi.svg" alt="Sơ đồ: bạn duyệt, trợ lý điều phối chia việc, một trợ lý viết mã, một mô hình khác soát" width="480"></a>
<br><sub>Hình minh họa</sub>

### Có thể nhờ AI khác soát

Một AI khác có thể chỉ chỗ thiếu trong kế hoạch trước khi bạn duyệt, và, khi kế hoạch có bước soát, soát phần đã làm. Bạn chọn được mô hình của nó trong kế hoạch; mô hình Codex hay Kiro thì máy cần cài CLI đó. Nếu nó và AI điều phối bất đồng về kế hoạch, bạn chọn. Nó có thể sót và tốn hạn mức của bạn. Kế hoạch và phần mã thay đổi được gửi tới dịch vụ của AI đó.

[Người soát →](docs/features.vi.md#them-nua)

<a href="docs/images/readme-review.vi.svg"><img src="docs/images/readme-review.vi.svg" alt="Sơ đồ: một AI khác đọc kế hoạch trước khi bạn duyệt và soát phần đã làm" width="480"></a>
<br><sub>Hình minh họa</sub>

### Còn nữa

- Khi hook đã nối, bạn duyệt được ngay trong khung chat: gõ lời duyệt thành một tin riêng, rồi bấm Allow.
- Khi hook đã nối và đang bật chế độ chặn, các lệnh git thường gặp làm mất việc chưa commit ngoài tệp của kế hoạch bị chặn, và tệp bài kiểm có sẵn được giữ trừ khi kế hoạch cho phép sửa.
- Xem token và USD ước tính của từng việc (chỉ phiên chính; cần bật ghi phiên). Khi đó, nghiệm thu riêng một việc có thể tự chạy một lượt xem chi phí có tốn tiền, tối đa 0,5 USD.
- Một trang xem được nhiều dự án sau khi bạn thêm sổ của chúng bằng `--so`, tiếng Việt hoặc tiếng Anh.

**[Mọi tính năng và giới hạn →](docs/features.vi.md)**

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
