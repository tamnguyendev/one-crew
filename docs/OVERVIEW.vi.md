# OneCrew dev52 · Giao việc, kiểm tra và nghiệm thu

Quay lại [README](../README.vi.md).

**Giao cho AI một phạm vi rõ ràng. Theo dõi việc đang làm. Kiểm kết quả trước khi nhận.**

OneCrew giúp bạn trả lời ba câu hỏi khi giao việc cho AI: **đã cho phép sửa gì, thực tế đã thay đổi gì và bằng chứng nào đủ để nhận kết quả?** Bản `2.5.0.dev52` lưu hợp đồng, quyết định và kết quả kiểm tra vào sổ cục bộ. Dashboard đọc sổ này. Các lệnh dùng model vẫn sử dụng tài khoản nhà cung cấp đã cấu hình.

[English README](OVERVIEW.en.md) · [Bắt đầu trên Windows](GETTING-STARTED.en.md) · [Thay đổi các phiên bản](CHANGELOG.md) · [Bằng chứng kiểm](#bang-chung) · [Giới hạn](#gioi-han)

**Phiên bản:** `2.5.0.dev52` (beta), đã thử trên Windows. Thử bằng một dự án Git dùng riêng và một sổ riêng. Hãy chọn rõ một bản phát hành, đừng cài từ `main`.

<a id="chon-cach-chay"></a>
<!-- muc: choose -->
## Chọn cách chạy

| Cách chạy | Khi nào dùng | Cần biết trước |
|---|---|---|
| Claude Code cùng hook | Bạn đã làm việc trong một phiên và muốn kiểm các thao tác theo plan đã enforce. | Phạm vi phụ thuộc host, hook đã cài và loại thao tác. Phiên bên ngoài không tự vào container. Duyệt plan bằng lệnh `owner` rồi bật enforce trong terminal của chính bạn, theo [hướng dẫn](GETTING-STARTED.en.md). Từ dev41 còn có thể gõ lời duyệt trong chat rồi bấm Allow cho đúng một lệnh `onecrew owner approve` mà ứng dụng hỏi; lệnh này cũng bật enforce. |
| `parts run / show / recover` | Plan đã duyệt chia thành nhiều phần, cần nhiều phiên song song và lịch sử trao đổi. | Các phiên chạy bằng tài khoản cục bộ. Runner gộp các phần hợp lệ, kiểm kết quả chung và chỉ fast-forward project sạch, chưa đổi, khi mọi phần cùng phép kiểm đều đạt. Backend Docker không bao bọc luồng này. |
| `sandbox run <PLAN> --backend docker` | Hợp đồng có khối `assignment`. Bạn muốn duyệt hướng dẫn và danh sách vai rồi giao cho một lead. | Cần backend khả dụng, cấu hình máy chủ và khóa nhập trong PowerShell của chủ việc; khóa có thể lưu một lần trong Windows Credential Manager (`sandbox key show\|new\|forget`). Xem báo cáo bằng `sandbox report <PLAN> --lang vi`, xem cuộc trao đổi đã ghi trên trang plan. |

**Trước khi chạy sandbox:** ở bản này, một lượt lead chưa hoàn tất vẫn có thể để lại thay đổi trong phạm vi ngay trong project của bạn. Trong một lần thử dev39 bằng lead mô phỏng, bản ghi trả về có cả `state: incomplete` và `applied: true`. Đọc `changed`, `removed`, `apply_note` và diff của project, kể cả khi lượt chạy không thành công. Lead nhận bản sao các tệp thường do Git theo dõi, kể cả tệp ngoài phạm vi được sửa. Hãy chọn một máy chủ được phép nhận mã nguồn đó và khóa chạy.

<!-- muc: demo -->
## Xem sản phẩm hoạt động

[Xem GIF](images/open-job-deep-view.gif). Trong sổ minh họa, người xem mở hợp đồng `search-speed` từ danh sách việc: việc cần mình và bước tiếp, các bên, mốc và lần kiểm, rồi mục “Phiên Claude đã làm việc này”. Đây là dữ liệu mẫu; ảnh chụp giao diện tiếng Anh.

![Trang hợp đồng “search-speed”: đang chờ bạn duyệt; các bên, và mục “Mốc và lần kiểm” đang mở, mốc M1 chưa kiểm](images/job-deep-view.png)

![Danh sách việc của trang theo dõi: hai việc cần bạn và ba sub-agent của một phiên lead](images/jobs-tab.png)

**Job của agent (không có trong ảnh).** Phiên Claude Code thường có hook không tạo job của agent. Một số cách chạy khác, như `parts run`, thì có. Ví dụ trên một sổ mẫu, bạn thấy:

- Trang job của việc sửa đăng nhập, với kết quả QA, hai worker và diff của login.py
- Danh sách việc của trang theo dõi: hai việc cần bạn, bốn job của agent và ba sub-agent của một phiên lead

**Từ dev39 có góc nhìn theo vai.** Trong ví dụ dưới đây, danh sách ban đầu có `front-end` và `tester`. Lead ghi lý do thêm `back-end-2`; báo cáo ghi một lượt gọi vai mới và một lượt gọi tester. Hình trích từ báo cáo do dev39 sinh bằng lead mô phỏng. Hình ảnh một mình không chứng minh ai đã giao hay gộp việc nào.

*Lưu ý: hình trích từ báo cáo nói ở đoạn trên đã được gỡ khỏi trang này.*

<!-- muc: why -->
## Vì sao dùng OneCrew?

Khi AI nói “đang làm” hay “xong rồi”, bạn vẫn cần biết:

- Đã thống nhất làm gì, và từ đó đã đổi gì?
- Cái gì đang chạy, đang chờ kiểm, hay đang chờ bạn?
- Kết quả nào đã được kiểm, bằng cách nào, trên phiên bản nào?
- Cái gì đã hỏng, đã sửa, và còn cần kiểm gì?
- Ngữ cảnh và bài học nào việc sau dùng lại được?

OneCrew ghi những điều này thành plan, sự kiện và bằng chứng trong một sổ cục bộ. Dashboard đọc các bản ghi đó để bạn theo dõi việc vượt ra ngoài lời tóm tắt trong chat.

Hợp với việc cần phạm vi rõ, kết quả kiểm được, hoặc bàn giao có thể xem lại. Với một câu hỏi lẻ không có việc để theo dõi thì việc cài đặt có thể thừa. OneCrew chạy cạnh trợ lý của bạn; nó không thay trợ lý và không tự biến mọi cuộc chat hay subagent thành việc được theo dõi.

<!-- muc: features -->
## Làm được gì

Các khả năng dưới đây có trong dev52. Có mặt trong bản không có nghĩa mọi host, nhà cung cấp hay quy trình đã được thử đầu cuối.

| Khả năng | Bạn nhận được |
|---|---|
| **Thống nhất việc trước** | Plan có phiên bản: mục tiêu, kết quả mong đợi, đường dẫn được sửa, mốc và giới hạn. Duyệt giải pháp đề xuất trước khi cho làm. |
| **Giữ việc trong phạm vi** | Hook của Claude Code kiểm các thao tác công cụ được hỗ trợ theo plan đã enforce và ghi lại lần từ chối. Phạm vi có giới hạn; đây không phải sandbox của hệ điều hành. |
| **Theo dõi tiến độ cục bộ** | Dashboard trên trình duyệt: danh sách việc, lọc theo dự án/trạng thái, quyết định cần bạn xử lý và dòng thời gian các hoạt động đã ghi. |
| **Theo dõi thay đổi giải pháp** | Xem giải pháp đã ghi và các revision, kèm nội dung trước/sau nếu sổ có lưu. |
| **Tách kết quả khỏi kiểm chứng** | Xem tệp sinh ra, kết quả từng mốc và bằng chứng. Một tệp được sinh ra hay một phản hồi model thành công chưa phải kết quả đã được nhận. |
| **Theo vòng kiểm và sửa** | Finding, bản sửa và lần kiểm lại được nối với nhau. Nhập một bản rà soát ngoài bằng `onecrew findings import-review` (plan cần khả năng `finding-register`), sửa trong phạm vi, chạy `findings recheck`; `findings list --open-only` cho biết cái gì còn chặn nghiệm thu. |
| **Dùng lại tri thức dự án** | Khởi tạo wiki dự án, tra ngữ cảnh liên quan, ghi hoặc rút tri thức kèm bằng chứng. Đây là bộ nhớ ngoài, không phải huấn luyện model. |
| **Tiếp tục có ngữ cảnh** | Bản ghi tiếp tục và bàn giao mang trạng thái việc cùng tri thức liên quan sang phiên sau. Chỉ mở lại chat thì không tự nối lại. |
| **Báo lỗi** | Thu chẩn đoán cục bộ bằng lệnh `support` và xem lại trước khi chia sẻ. |
| **Nghiệm thu luôn là việc của chủ** | Lệnh của chủ việc tách duyệt và nghiệm thu khỏi việc AI thực hiện và kiểm. Lệnh bị từ chối khi phát hiện đang trong một phiên AI, trừ cách duyệt từ chat có từ dev41: đúng một lệnh `onecrew owner approve` kèm lời bạn đã gõ, và ứng dụng hỏi bạn cho phép. Nghiệm thu vẫn làm trong terminal của chính bạn. |

### Ví dụ một việc

**“Sửa lỗi đăng nhập, giữ nguyên API hiện có, và chứng minh ca đang lỗi giờ đã qua.”**

1. **Chốt phạm vi và cách kiểm.** Hợp đồng nêu tệp được sửa, hành vi cần giữ và phép kiểm cho ca từng lỗi. Chủ việc đọc bản đề xuất và duyệt đúng revision trong terminal riêng, hoặc từ dev41 gõ lời duyệt trong chat rồi bấm Allow.
2. **AI làm trong phạm vi.** Sửa trong grant không cần duyệt lại từng lần sửa; thay đổi đáng kể ngoài grant cần quyết định mới. Với plan có bật, vài thay đổi không đổi mục đích được ghi sau khi AI thứ hai đồng ý ([chi tiết](chu-bam-khi-quyet.vi.md)).
3. **Kiểm.** Lệnh kiểm hoặc reviewer đã cấu hình tạo bằng chứng. Nếu có finding, xem bản sửa rồi chạy lại phép kiểm.
4. **Nghiệm thu.** Đối chiếu diff với phạm vi và receipt với phiên bản hiện tại. Một thông báo đã xong, một lần gọi model thành công hay một bản ghi quan sát đều chưa đủ để nghiệm thu.

Quy trình này cũng hợp với việc tài liệu hoặc phân tích mã nguồn: nêu kết quả mong đợi và chọn phép kiểm phù hợp. Hướng dẫn bắt đầu dùng một việc tài liệu nhỏ để làm quen trước khi áp dụng cho mã thật.

<a id="bat-dau"></a>
<!-- muc: start -->
## Bắt đầu

**Yêu cầu:** Windows 10/11, PowerShell 5.1+, Python 3.10+, Git 2.40+ và đăng nhập Claude Code CLI dùng được. Project phải là repo Git có ít nhất một commit. Hướng dẫn này chưa kiểm Linux và macOS.

1. **Thử bằng repo Git dùng riêng, đã có commit.** Theo [hướng dẫn cài đặt](GETTING-STARTED.en.md) (tiếng Anh) để chọn đúng wheel, kiểm SHA và tạo sổ ngoài repo. Bước cài có thể thay đổi hook cấp người dùng; dùng chế độ thử của script (không có `-Apply`) trước khi áp dụng. Hướng dẫn này cài bản `2.5.0.dev52`.
2. Làm hết hướng dẫn từ bước 1: cuối cùng bạn có một tệp lời chào được kiểm bằng lệnh, một kết quả đã ghi và một việc hiện trong dashboard. Bản thử không khẳng định đã kiểm reviewer dùng model thật hay mọi đường hook.

**Đang dùng OneCrew rồi?** Đừng thay runtime dùng chung khi còn việc đang chạy. Đọc trước phần [nâng cấp dự án có sẵn](GETTING-STARTED.en.md#upgrading-an-existing-project). Cài thành công chưa chứng minh plan và nơi tiêu thụ cũ chuyển runtime an toàn. Dự án khởi tạo trước dev41 phải chạy lại `onecrew init` thì mới có hộp Allow để duyệt từ chat.

<!-- muc: dashboard -->
## Trang theo dõi

Với các biến trong hướng dẫn bắt đầu:

```powershell
& $OneCrew --project $Project --state-root $State track open
```

Trang giúp trả lời **việc gì đang diễn ra, đã đổi gì, đã kiểm gì và ai cần làm tiếp**. Nó hiển thị các việc đã ghi, không phải mọi cuộc hội thoại Claude trên máy. Trang kết nối được nghĩa là đọc được nguồn dữ liệu, không có nghĩa việc đã qua kiểm. Lần kiểm đạt trên mã cũ hiện là cần kiểm lại và không được tính; lần kiểm hết thời gian hiện là chưa kết luận, kèm lý do. Từ dev41, khối phân công trên trang plan còn hiện lượt sandbox đã nói gì (lời giao việc, báo cáo của các vai và lời kết, đã che thông tin bí mật) thành một cuộc trao đổi.

Trang chỉ đọc. Khi có lệnh của chủ việc hợp lệ, bạn có thể chép và chạy trong terminal của mình. Mở bằng chứng không phải là duyệt; đóng trang không dừng worker. Thiếu bằng chứng hoặc thời gian nghĩa là chưa biết, không phải bằng 0 hay thành công.

Trong dashboard, mở việc để xem diff, revision đã kiểm, kết quả từng mốc và câu hỏi còn chờ. Khi bật [quan sát phiên](#quan-sat-phien), trang phiên xếp các bước đã ghi của phiên chính, sub-agent và lệnh nền trên một dòng thời gian:

![Trang phiên Claude: số bước và dòng thời gian với làn cho phiên chính, ba sub-agent và một lệnh nền](images/sessions-subagents.png)

<!-- muc: parts -->
## Các phần ghép với nhau

| Thành phần | Trách nhiệm |
|---|---|
| **Trợ lý của bạn** | Bàn giải pháp, chuẩn bị plan và làm việc đã được cho phép. |
| **Hook dự án** | Kiểm các lệnh gọi công cụ được hỗ trợ trong phiên Claude Code đã kết nối. |
| **Workflow và bộ kiểm** | Chạy các phép kiểm đã cấu hình và ghi kết quả gắn với việc được kiểm. |
| **Sổ cục bộ** | Lưu plan, quyết định, sự kiện và tham chiếu kiểm chứng trong thư mục trạng thái của bạn. |
| **Wiki dự án** | Giữ ngữ cảnh và bài học dùng lại; không cấp quyền và không thay bằng chứng. |
| **Dashboard** | Trình bày tiến độ và bằng chứng đã ghi, không duyệt hay thực thi. |
| **Bạn** | Đặt phạm vi, quyết định điều ngoài grant và nghiệm thu kết quả. |

Sổ và dashboard chạy cục bộ. Việc dùng model vẫn đi qua nhà cung cấp và khóa bạn cấu hình; ngữ cảnh liên quan của việc có thể được gửi tới nhà cung cấp đó. OneCrew không phải model chạy offline hay dịch vụ giám sát trên đám mây.

<!-- muc: release -->
## Phát hành và tích hợp

Wheel đã cài chứa workflow v2, hook, tri thức dự án, các lệnh theo dõi và sandbox. [Chỉ mục tài liệu tiếng Anh](README.en.md) dẫn tới từng hướng dẫn.

- **Host và nhà cung cấp khác:** thao tác được hỗ trợ tùy adapter. Kiểm bằng chứng cho host của bạn trước khi dựa vào phạm vi hook.
- **Thử nghiệm đọc nhiều repository:** [dev28-mrr.4](https://github.com/tamnguyendev/one-crew/releases/tag/v2.5.0.dev28-mrr.4) là bản phát hành riêng, chỉ đọc nguồn qua nhiều repository. Bản đó **không** có các thay đổi về sau (danh sách theo dõi của dev28, hook cấp người dùng của dev30, theo dõi nền và thuê tài nguyên dùng chung của dev31, quan sát phiên và trang theo dõi mới của dev33, cùng mọi thứ thêm từ dev34 trở đi).
- **Cách phân phối khác:** plugin Claude Code được phân phối riêng. Các lệnh v1 như `job`, `work`, `delivery` chạy từ một checkout.
- **Phát hành:** xem [các bản phát hành trên GitHub](https://github.com/tamnguyendev/one-crew/releases).

### Nhóm lệnh theo việc cần làm

Lệnh đã cài định tuyến 29 nhóm (28 trong bộ định tuyến, cộng `decision`) và lệnh `eval plan-metrics`, đều có trong bảng dưới; nguồn là [bộ định tuyến CLI](../onecrew/v2/cli.py). `onecrew --help` ở cấp đầu không liệt kê `sandbox`; dùng `onecrew sandbox --help` (liệt kê `run`, `report`, `keep-template`, `key`). Tên nhóm cho biết nơi bắt đầu tra cứu; mức đã kiểm nằm ở mục [Bằng chứng](#bang-chung).

| Bạn cần làm gì? | Nhóm lệnh | Kết quả hoặc giới hạn chính |
|---|---|---|
| Cài đặt, chẩn đoán và chuẩn bị nâng cấp | `init`, `doctor`, `compat` | Thiết lập hook và sổ, xem tồn đọng quan sát, kiểm tương thích sổ cũ. Kiểm cấu hình đạt chưa chứng minh một plan đã enforce. |
| Lập hợp đồng và ra quyết định | `plan`, `owner`, `decision`, `mau` | Phạm vi, mốc, ngân sách, danh sách model được cấp, revision, quyết định chủ việc và phiên bản mẫu. Phê duyệt và nghiệm thu là hai hành động riêng; phê duyệt còn có thể làm từ chat. |
| Giám sát Claude Code | `hook` | Kiểm các thao tác được hỗ trợ; tùy chọn ghi phiên, subagent, lệnh nền và lời trao đổi đã che. Bản ghi quan sát có thể thiếu. |
| Điều phối công việc | `engine`, `executor`, `parts`, `sandbox` | Chọn bước sẵn sàng, quản lý lần chạy, giao phần việc hoặc giao theo vai. Khả năng tạm dừng, khôi phục và giao skill phụ thuộc đường chạy. `sandbox key` quản lý khóa Claude đã lưu của sandbox. |
| Kiểm kết quả và sửa lỗi | `verdict`, `review`, `findings`, `outcome` | Receipt theo mốc, đăng ký finding, sửa và recheck. Lời khuyên về cách kiểm chưa phải verdict. Kiểm trên mã cũ cần chạy lại. |
| Xử lý câu hỏi và chi phí | `unknown`, `question`, `estimate` | Ghi điều chưa rõ, chuyển quyết định cho chủ việc, xem ước lượng. Trần chi phí có thể chỉ dừng sau khi lượt gọi vượt trần đã bắt đầu. |
| Dùng lại tri thức và bàn giao | `context`, `wiki`, `incident`, `lesson`, `issue`, `continue` | Tra nguồn, ghi hoặc rút tri thức, liên kết sự cố và cách sửa, khoanh vùng nguyên nhân, đọc gói tiếp tục việc. Nội dung wiki không cấp quyền thực thi. |
| Theo dõi và hỗ trợ | `track`, `notifications`, `desktop`, `support`, `eval plan-metrics` | Xem việc, phiên, bằng chứng và nhiều sổ; nhận thông báo, thu chẩn đoán, đọc số liệu plan. Dashboard chỉ đọc. Kiểm nội dung bundle trước khi gửi. |

<!-- Release rule: each release REPLACES the "What's new" section below; never add a second one. Older releases live in docs/CHANGELOG.en.md. -->
<!-- muc: new -->
## Mới ở dev41

- **Khóa sandbox chỉ cần lưu một lần:** `sandbox run` giữ khóa Claude của sandbox trong Windows Credential Manager và chỉ hỏi lại khi cần; quản lý khóa bằng `sandbox key show|new|forget`.
- **Lượt sandbox được đọc đến hết:** các lượt trả lời sau của lead không còn bị mất, và tin nhắn do ứng dụng chèn vào chat không bị ghi thành lời của bạn.
- **Duyệt ngay trong chat:** phiên AI được chạy đúng một lệnh `onecrew owner approve` kèm lời của bạn; ứng dụng hỏi bạn bằng hộp Allow. Chạy lại `onecrew init` để thêm quy tắc hỏi.
- **Duyệt bằng một lần bấm (dev43):** với kế hoạch thường, AI chạy `onecrew owner card` (chỉ đọc sổ) rồi trình thẻ duyệt do OneCrew dựng từ sổ trong hộp duyệt kế hoạch của Claude Code. Bạn đọc thẻ và bấm "Accept and use auto mode" (hay "Accept") thì plan được duyệt và bật enforce; bấm "Reject" thì sổ không ghi gì. Kế hoạch sửa chính bộ máy duyệt không có hộp: bạn gõ lời duyệt của mình như trên. Bật bằng `onecrew init --box on`. Bấm Accept cũng đổi chế độ quyền của phiên; không phải ranh giới bảo mật.
- **Lượt sandbox đã nói gì:** lời giao việc, báo cáo của các vai và lời kết được ghi lại, che thông tin bí mật và hiện trên trang plan.
- **Giới hạn đã biết:** Hook đọc lệnh như văn bản thuần. Duyệt từ chat không phải ranh giới bảo mật: một phiên cố tình lách hook vẫn có thể ghi được một lượt duyệt. Dự án khởi tạo trước bản này phải chạy lại `onecrew init`; chưa chạy thì chưa có hộp Allow. Mọi chương trình chạy dưới tài khoản Windows của bạn, kể cả phiên AI, đều đọc được khóa sandbox đã lưu. Việc che bí mật chỉ bắt được những dạng đã biết; hãy coi cuộc trao đổi được ghi lại là dữ liệu nhạy cảm.
- **Thêm giới hạn đã biết của dev43 (sẽ sửa ở bản sau):** chạy `onecrew init` trong đúng môi trường mà hook chạy; sau khi đổi runtime hãy chạy lại `onecrew init --box on` ở mọi dự án, thêm `--shared` khi hook nằm ở `.claude/settings.json`; chưa chạy thì duyệt từ chat và thẻ duyệt đều bị từ chối. Chuông Slack có thể hiện "Việc số N" thay cho tên việc, không kêu lại khi Slack đã từ chối một lần gửi, và chỉ dùng được cho một thư mục sổ. Danh sách đầy đủ nằm trong [changelog tiếng Anh](CHANGELOG.en.md).

Chi tiết của bản này và các bản trước nằm trong [changelog tiếng Anh](CHANGELOG.en.md).

<!-- muc: carried -->
## Có từ các bản trước

| Có từ | Vẫn dùng được ở dev52 |
|---|---|
| dev40 | Trong git worktree, phiên AI ghi đúng thư mục memory mà Claude Code thật sự dùng; mỗi lần ghi memory để lại một bản ghi của hook; phiên mở dưới hợp đồng được nhắc về memory; script nâng cấp không còn tự hoàn tác vì các deny rules mới hơn. |
| dev39 | Nhập quan sát có giới hạn thời gian, deny rules chặn phiên AI sửa settings và phần mở rộng Claude của bạn, phân công với hướng dẫn và vai được duyệt trước, backend sandbox Docker, và [số liệu clone repository](clone-traffic.md) do một workflow chạy theo lịch thu lại. |
| dev38 | Trao đổi giữa agent đã che, các phần chạy song song có khôi phục lượt chạy, trang việc nối từng phần với lượt chạy và rà soát. |
| dev37 | Theo dõi tiếng Anh và tiếng Việt, danh sách model được duyệt, diff của worker, chi tiết ngân sách và nhãn riêng cho revision do người duyệt và do máy ghi. |
| dev36 | Nâng cấp và hoàn tác trên Windows, bảo vệ test có sẵn khi Git không liệt kê được, tóm tắt worker và kiểm CLI theo phiên bản ghim. |
| dev35 | Prompt có phiên bản và mẫu vai, nhắc bàn giao phiên, quyết định dự án, kiểm test nền và theo dõi nhiều sổ. |
| dev34 trở về trước | Plan thường trực, nhắc giao việc, nhãn vai, cổng theo dõi cục bộ cố định, thuê tài nguyên dùng chung, giao skill, theo dõi nền và hook cấp người dùng. |

Xem [changelog](CHANGELOG.md), [plan thường trực và nhắc việc](RESUMING-WORK.en.md), [theo dõi nhiều sổ](multi-ledger-dashboard.en.md) và [nhãn vai](subtask-role-labels.en.md) để biết cấu hình và lịch sử phát hành.

<a id="quan-sat-phien"></a>
### Quan sát phiên (tùy chọn)

`onecrew hook user install --observe` (lệnh của chủ việc) ghi, với phiên chạy trong project đã đăng ký hoặc trong worktree của một plan đang chạy (mới ở dev37): lời chủ việc gõ (đã lọc), câu hỏi AI đặt ra, tên lệnh nền, đường dẫn tệp ghi ngoài project, và giờ bắt đầu/kết thúc; bản thân nó không thu nội dung tệp hay đầu ra lệnh, nhưng một tin nhắn được ghi lại có thể trích chúng. Mỗi dòng như vậy được gắn nhãn chưa xác minh. Quan sát có từ dev33; mới ở dev34, bản bàn giao giữ một dòng tóm tắt đã che (tối đa 160 ký tự; riêng dòng này không bao giờ là nguyên prompt hay tin nhắn), và một phiên gắn với project của mình vẫn giữ nguyên khi đọc hay chạy lệnh ở project khác. `onecrew hook sessions` liệt kê các gắn kết phiên cục bộ, gồm cả phiên chưa gắn. Đây không phải ranh giới bảo mật. Từ dev41, tin nhắn do ứng dụng chèn vào chat (sự kiện từ phiên phụ, thông báo giữa các phiên, tin của agent) được ghi là trao đổi, không phải lời của bạn.

Từ dev38, quan sát còn ghi lời các agent trao đổi với nhau: việc giao cho sub-agent và lời đáp, tin gửi hoặc nhận từ phiên khác, kết quả của việc chạy nền. Mỗi đoạn được che, cắt còn tối đa 2.000 ký tự, lưu trong sổ cục bộ và hiện ở khung “Trao đổi” của trang phiên. Việc che dựa theo mẫu nên có thể sót, và một tin nhắn có thể trích nội dung tệp hay đầu ra lệnh: hãy xem lại trước khi chia sẻ sổ hoặc ảnh chụp trang này.

### Đóng plan cũ

`onecrew owner close <plan> --reference "…"` (lệnh của chủ việc; `--dry-run` không ghi gì) đóng một plan đã đề xuất, đã duyệt hoặc đã dừng mà không xóa gì, và hook thôi giữ repo theo plan đó. Xem [docs/closing-tasks.en.md](closing-tasks.en.md).

<a id="gioi-han"></a>
<!-- muc: limits -->
## Giới hạn

- **Hook không phải ranh giới bảo mật.** Chúng chỉ phủ các thao tác được hỗ trợ trong phiên đã kết nối. Tiến trình bên ngoài, phiên ngoài project đã cấu hình và dạng lệnh shell mà bộ phân tích không hiểu có thể lọt ra ngoài. Đừng dùng bản beta này để cô lập mã không tin cậy.
- **Cài đặt không phải là enforce.** `doctor` kiểm cấu hình; plan mới đề xuất chưa phải plan đã enforce. Kiểm hành vi hook trong project dùng riêng trước khi dựa vào nó.
- **Duyệt từ chat không phải ranh giới bảo mật.** Hook đọc lệnh như văn bản thuần, nên một phiên cố tình lách hook vẫn có thể ghi được một lượt duyệt.
- **Khóa sandbox và nội dung được ghi lại là dữ liệu nhạy cảm.** Mọi chương trình chạy dưới tài khoản Windows của bạn, kể cả phiên AI, đều đọc được khóa đã lưu. Trong lúc Docker đang chạy, người có quyền root hoặc Docker trên máy chủ đó đọc được khóa: chỉ dùng máy chủ tin cậy và thu hồi khóa sau khi dùng. Hook OneCrew không chạy trong container. Việc che bí mật chỉ bắt được những dạng đã biết.
- **Bản ghi memory còn chỗ hở.** Memory của Claude được ghi ngoài phiên có hợp đồng, bởi script hoặc bởi chính Claude Code thì không để lại bản ghi nào; lời nhắc cũng chỉ là lời nhắc.
- **Nhắc việc không phải là enforce.** Lời nhắc về lời chủ việc dựa vào cách ứng dụng bọc văn bản hiện nay; lời đặt sau phần bọc trong cùng lượt không được nhắc, và đổi định dạng có thể gây nhắc thừa. Lời nhắc không bảo đảm Claude làm theo. Công tắc “tự làm” của điều phối viên chỉ là chữ viết. Nhãn vai và bảng vai không đổi quyền hạn. User hook đã cài chỉ đổi khi chủ việc cài bản mới.
- **Theo dõi dựa trên sự kiện đã ghi.** OneCrew không hiện suy luận ẩn của model và không tự ghi mọi hành động, token hay lệnh gọi công cụ của subagent.
- **Ngân sách phụ thuộc đường chạy.** `max_calls` của hợp đồng áp dụng cho lệnh gọi do OneCrew quản lý; nó không đo mọi lệnh gọi của một phiên Claude Code dưới hook.
- **Kiểm có chi phí.** Chụp trạng thái repo và kiểm môi trường có thể tốn với cây lớn. Bản beta này không bảo đảm rút ngắn thời gian phát triển hay phủ đủ test.
- **Mức kiểm với nhà cung cấp còn hạn chế.** Kiểm máy móc và fixture không chứng minh quy trình với nhà cung cấp thật. Xem bằng chứng của bản và adapter bạn dùng.
- **Sandbox chưa xong vẫn có thể ghi vào project.** Xem cảnh báo ở mục [Chọn cách chạy](#chon-cach-chay) và đọc `applied` trong bản ghi kết quả.
- **Bao phủ ngôn ngữ chưa đủ.** README này là bản tiếng Việt của [README tiếng Anh](OVERVIEW.en.md); hướng dẫn bắt đầu và nhiều tài liệu chi tiết chỉ có tiếng Anh. Trang theo dõi mở bằng tiếng Anh; công tắc “English · Tiếng Việt” ở đầu mỗi trang đổi ngôn ngữ và trình duyệt nhớ lựa chọn, còn `lang=en` hoặc `lang=vi` trên địa chỉ luôn thắng. Nội dung do người hay chương trình khác viết (tên việc, mục tiêu, câu hỏi của bạn, đầu ra bộ kiểm, lời reviewer) hiện nguyên văn, và dòng lệnh vẫn bằng tiếng Việt. Đặt `ONECREW_LANG=en` không dịch cả sản phẩm.

[Danh sách vấn đề đã biết](obs2/user-guide/KNOWN-ISSUES.en.md) có thêm chi tiết theo phiên bản.

<a id="bang-chung"></a>
<!-- muc: evidence -->
## Bằng chứng: đã kiểm gì trên dev39, chưa kiểm gì

Kết quả dưới đây đến từ lượt rà soát ngày 10/12/2026 trên Windows với wheel local của dev39; chưa tái hiện trên mọi nền tảng. Các phép kiểm gồm đọc mã và chạy bốn bộ test nêu dưới.

**Đọc ra từ mã:**

- **Lượt sandbox chưa xong vẫn có thể ghi vào project.** Khi luồng của lead kết thúc mà không có sự kiện kết quả, bước kết thúc lượt ghi `state: incomplete` nhưng vẫn chép các tệp trong phạm vi về project và đặt `applied: true` ([mã](../onecrew/v2/sandbox_run.py); trạng thái `incomplete` được test ở [tests/test_phancong.py](../tests/test_phancong.py)). Khi chạy thật, đọc `applied`, `changed`, `removed`, `apply_note` và diff, kể cả khi lệnh trả lỗi.
- **Trợ giúp cấp đầu thiếu `sandbox`.** Văn bản trợ giúp được dựng không có nhóm này; `onecrew sandbox --help` liệt kê `run`, `report`, `keep-template`.
- **Báo cáo phân công không có bảng chi phí.** Báo cáo hiện một tổng USD lấy từ kết quả cuối và, theo vai, chỉ có số lần gọi và tên model ([bộ dựng báo cáo](../onecrew/v2/report.py)). Đừng dùng nó để chia chi phí cho từng model hay vai.
- **Lỗi ở bước kiểm cuối của script nâng cấp trên Windows** (`scripts/upgrade-onecrew.ps1`), từng có thể làm bản cài mới của dev39 tự hoàn tác, đã được sửa từ 2.5.0.dev40.

**Kiểm thử phần mới.** Lượt rà soát ngày 10/12 trên Windows báo 109/110 ca đạt ở [nhập quan sát](../tests/test_sonap.py), [deny rules](../tests/test_chanmod.py), [phân công](../tests/test_phancong.py) và [Docker](../tests/test_sandbox_docker.py). Chạy lại ngày 11/12 trên Windows với Python 3.12 thì cả 110 ca đạt. Một ca trong đó, `test_plan_without_assignment_is_byte_identical`, phụ thuộc đường dẫn Python và là ca duy nhất lỗi ở lượt rà soát đầu.

```powershell
$env:PYTHONUTF8 = '1'
py -m unittest tests.test_sonap tests.test_chanmod tests.test_phancong tests.test_sandbox_docker
```

**Chưa kiểm:**

- Test tự động của backend Docker dùng SSH runner giả và khóa giả. Có một lượt chạy thật trên máy chủ Docker ngày 10/12/2026 để biên tập chính README này; một lượt chạy chưa phải là kiểm chứng backend.
- Workflow clone chỉ được đọc từ YAML, chưa chạy.
- Chưa đối chiếu wheel với bản phát hành từ xa bằng chữ ký hay checksum.
- Lượt rà soát báo một lần gọi Claude CLI thật trên diff hai dòng của fixture (kết quả đạt); chưa lặp lại khi viết trang này, và đường chạy với nhà cung cấp thật nhìn chung chưa được kiểm.
- Chưa chạy toàn bộ test của repository; không đưa ra khẳng định nào về nó.

<!-- muc: docs -->
## Tài liệu

- [Kiến trúc hiện tại](architecture/README.en.md) · [Lộ trình phát triển](roadmap/README.en.md) · [Chỉ mục tài liệu đầy đủ](README.md)
- [Bắt đầu](GETTING-STARTED.en.md) (tiếng Anh): cài đặt, việc đầu tiên, xử lý sự cố, nâng cấp và gỡ bỏ.
- [Changelog](CHANGELOG.md): lịch sử phát hành.
- [Mẫu việc đầu tiên](../examples/hello-onecrew.template.json): mẫu schema v2 có phép kiểm nội dung; điền nguồn gốc trước khi đề xuất.
- [Lõi và ranh giới gói](v2-core.en.md): tài liệu tham chiếu chi tiết.
- [Hướng dẫn theo dõi](obs2/user-guide/TASK-LIST.en.md): hướng dẫn giao diện chi tiết, viết cho dev28; bố cục trang đã đổi ở dev33.
- [Chỉ mục đánh giá và kiểm chứng](evaluation/README.en.md): các báo cáo đánh giá và rà soát.
- [Kiến trúc lịch sử](HISTORY.en.md): các workflow v1 trước đây. Lệnh `job`/`work`/`delivery` chỉ có ở checkout, không thuộc bản thử v2 đã cài.
- [English README](OVERVIEW.en.md): bản tiếng Anh của trang này.

<!-- muc: feedback -->
## Góp ý

Đóng góp hữu ích gồm lỗi tái hiện được, hướng dẫn làm quen rõ hơn, kiểm chứng trên nền tảng khác và bản sửa gọn kèm phản ví dụ.

Trước khi bắt đầu một thay đổi lớn, xem [các issue đang mở](https://github.com/tamnguyendev/one-crew/issues) để tìm việc liên quan. Với lỗi, nêu phiên bản đã cài, hệ điều hành, lệnh hoặc thao tác giao diện chính xác, hành vi mong đợi và thực tế, cùng cách tái hiện tối thiểu. Phân biệt test mô phỏng với phiên trợ lý thật.

Đừng đăng khóa, mã nguồn riêng, sổ thô hay toàn bộ bản ghi hội thoại của trợ lý. Xem lại gói chẩn đoán trước khi chia sẻ, kể cả khi đã che. Với thay đổi mã, mô tả hành vi bị ảnh hưởng và chạy các phép kiểm liên quan; chạy cả bộ test không liên quan không phải bằng chứng cho lỗi cụ thể.

**Giấy phép:** kho này chưa có tệp giấy phép. Chủ dự án cần làm rõ điều khoản; README này không tuyên bố giấy phép mã nguồn mở.
