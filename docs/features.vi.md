# OneCrew: tính năng và giới hạn

Về [README](../README.vi.md).

Tính năng của `2.5.0.dev52` và các giới hạn đã biết.

<a id="ban-duoc-gi"></a>
## Bạn được gì

Mới trong `2.5.0.dev52`:

- **Thấy trước các lệnh rồi mới duyệt.** Thẻ duyệt liệt kê các lệnh sẽ chạy khi bạn duyệt.
- **Trang theo dõi nhẹ hơn.** Đọc đĩa ít hơn khi sổ không đổi, tab ẩn thì không đọc.

Từ các bản trước:

- **Góp ý của cố vấn được trả lời từng việc.** Lead trả lời từng góp ý; còn bất đồng thì bạn chọn một bên.
- **Slack gọn hơn.** Khi bật luồng (tắt sẵn): ít tin hơn, lời rõ hơn, mỗi việc một luồng.
- **Trả lời ngay trên Slack (tắt sẵn).** Nếu bật, lời bạn trả lời được giữ thành lời nhắn cho lead của việc (chưa thử giao tới một phiên đang làm); không bao giờ là duyệt.

- **Chi phí từng việc.** `onecrew track service on` giữ trang theo dõi chạy nền, hiện token và tiền ước tính của từng việc khi đã bật ghi phiên; số này chỉ là ước tính của phiên chính. Sau khi bạn nghiệm thu một việc đã có số token riêng, một model rẻ xem lại chỗ tốn token và ghi vài bài học (tốn tiền, mặc định bật, tối đa 0,5 USD; Ctrl+C để bỏ qua). Một lệnh nghiệm thu nhiều việc thì không xem; dùng `onecrew track review <tên>`.
- **Thẻ tra cứu.** `onecrew wiki note` lưu điều đã tìm hiểu về kho này; `onecrew wiki find` hiện thẻ cũ kèm ngày và tình trạng. Thẻ chỉ nằm trên máy này.
- **OneCrew nêu model ngang bậc, lead đổi.** Kế hoạch có thể liệt kê các model ngang bậc. OneCrew không tự đổi model: lead gọi lại vai chạy bằng Codex hay Kiro trên một model dự phòng của vai. Lệnh hỏi bước kế nêu một model ngang bậc khi model đang dùng hết hạn mức, khi hãng từ chối chạy model, hoặc sau ba lần liền không ra câu trả lời dùng được (với câu trả lời hỏng thì chỉ model cùng hãng), và khi đó lead được dùng mà không phải ghi lý do. Model dự phòng cùng hãng với phía kia (viết hay soát) có thể bị từ chối. Vai Claude thì máy không đổi: lead chỉ được cho biết danh sách. Không còn model dùng được thì bước kế là báo điều phối. Vai giữ nguyên.

- **Bớt hộp hỏi quyền.** Ở dự án mới với OneCrew, `onecrew init` thêm luật cho phép vào tệp `.claude/settings.local.json` của riêng bạn: sửa tệp trong dự án, `git status`, `git add`, `git commit` và lệnh chạy test Python. Giới hạn: khi đó bài kiểm chạy mà không hỏi bạn, bằng quyền tài khoản của bạn, không có hộp cách ly; không muốn thế thì dùng `--allow-profile none`.
- **Luật máy ghi bản sửa của dev48 (`record-minor`) thành mặc định** cho hợp đồng mới không khai `owner_gate`, có một bước bạn tự xem kèm một câu hỏi. Bản thân luật không đổi. Muốn luôn hỏi thì ghi rõ luôn hỏi (`approve-all`).
- **Nghiệm thu cả bản phát hành bằng một lệnh.** `onecrew release status` cho xem danh sách; `onecrew owner release-accept` do chính bạn gõ thì nghiệm thu. Việc bạn xem được mà chưa được cho xem thì không nghiệm thu kèm.
- **Init an toàn hơn, nhắc khi máy đang bận, đo thử một phép kiểm** (`onecrew verdict trial`, không bao giờ tính là đạt) **và bớt chờ sổ** khi nghiệm thu.
- **Báo lỗi đúng hơn.** git bị Windows ngắt giữa chừng thì báo là bị ngắt, không báo nhánh bị dời; đổi bản chạy không còn bị từ chối vì một chương trình vừa tắt.

- **Bớt hỏi bạn duyệt lại, có đánh đổi.** Cần đặt `owner_gate.amendments` là `record-minor` hay `record-same-goal` trong kế hoạch. Khi bản sửa không đụng điều bạn đã yêu cầu, trợ lý điều phối và một AI của hãng khác với bên viết trao đổi tối đa 3 lượt (`onecrew plan exchange <tên kế hoạch>`). Đồng ý thì ghi lại và làm tiếp, không thì hỏi bạn. Từ dev49, `plan propose` và `plan amend` tự thêm `record-minor` cho hợp đồng không khai gì mà có một bước bạn tự xem với một câu hỏi; kế hoạch khác vẫn hỏi bạn mọi bản sửa. Giới hạn: tối đa 5 bản ghi kiểu này giữa hai lần bạn duyệt, và hai AI có thể cùng đồng ý một phép kiểm yếu hơn hay một câu soát lỏng hơn mà bạn chỉ thấy sau.
- **Vẫn hỏi bạn** khi bản sửa đổi chữ mục tiêu hay câu chính bạn nói, đổi chữ hay bỏ một kết quả hay việc phải làm, bỏ một lựa chọn hay câu soát, đổi hay bỏ một câu "không làm", đổi điều bạn thấy hay làm khi thử, viết lại câu "Việc này làm gì" bạn đọc, thêm quyền (như sửa bài kiểm cũ), nâng ngân sách hay trần `max_usd`, đổi AI điều phối sang mô hình đắt hơn hay không rõ bậc, giao cho một vai không phải vai soát mô hình đắt hơn (hay không rõ bậc) so với mô hình vai đó, AI điều phối và bên viết đang dùng, thêm vào danh sách được sửa một tệp hook, khóa hay cài đặt mà máy nhận ra được, thêm dịch vụ AI mới, đổi số bản phát hành, bỏ hay thu hẹp thấy được một phép kiểm, nâng trần quá mức cho phép (gấp đôi giờ, thêm 2 lượt thử mỗi mốc), thêm, bỏ hay viết lại một vai của đội làm việc (riêng đổi mô hình hay công cụ của vai thì tự nó không tính, và cách soát vai nói ở dưới là một ngoại lệ nữa), chuyển việc soát sang mô hình bạn chưa duyệt cho việc soát hoặc không được xếp là ngang bậc trở lên, hoặc khiến không còn thấy người viết và người soát khác hãng.
- **Cũng hỏi bạn** khi bản sửa đổi đích làm việc hay thư mục chạy phép kiểm, thêm một kết quả, viết lại phương án bạn đã bấm chọn khi duyệt, nêu trong phép kiểm hay điều kiện trước một tệp, tệp lệnh, thư mục hay địa chỉ web mới ngoài dự án mà máy nhận ra được (không phải cái nào cũng được nhận ra, nên bạn tự xem bộ kiểm; bản mới của tệp đã so có thể để AI thứ hai xét), hoặc khi AI thứ hai trả lời "không" hay bỏ trống một trong ba câu: nguồn và nơi nhận dữ liệu giữ nguyên, không nới chính sách hay quyền, điều bạn thấy giữ nguyên.
- **Vài thay đổi nhỏ không cần AI thứ hai:** bớt tiền hay bớt giờ, thêm tối đa 2 lượt sửa cho phép soát, một con số nằm trong khoảng bạn duyệt sẵn, trở về đúng chữ bạn đã duyệt, và đổi sang người soát đã duyệt, ngang bậc trở lên, khi người soát trước hết hạn mức.
- **Xem được và quay lại được.** `onecrew plan present <tên kế hoạch>` cho thấy đã đổi gì, vì sao. `onecrew owner revert-record <tên kế hoạch> --reference "<lý do>"`, gõ trong terminal của bạn, đưa kế hoạch chưa xong về đúng bản bạn đã duyệt. Trước khi nghiệm thu kết quả dựa trên bản máy ghi, bạn xác nhận trang liệt kê bản đó (`onecrew plan batch`).
- **Không phải lượt trượt nào cũng mất lượt sửa.** Người soát hết hạn mức mà chưa trả lời thì không tính. Phép kiểm hết giờ khi đã có nhóm đạt, chưa nhóm nào trượt cũng vậy, nếu phép kiểm được đặt để báo theo nhóm và bộ kiểm để ngoài dự án. Tối đa 2 lượt như thế cho mỗi mốc giữa hai lần bạn duyệt. Lượt đó vẫn không phải là đạt.
- **Bản này thêm luật chặn.** Giới hạn: lên bản mới thì luật chỉ được thêm khi bạn chạy lại `onecrew init` cho từng dự án. Chưa chạy thì vẫn duyệt được như cũ, `onecrew doctor` nêu luật còn thiếu.

- **Thư mục thử được dọn giúp bạn.** Một kế hoạch có thể có thư mục thử riêng (`onecrew plan scratch`). Sau khi bạn nghiệm thu hay đóng kế hoạch, OneCrew xóa tệp thử trong đó, báo đã dọn bao nhiêu GB, còn giữ gì và vì sao. Giới hạn: chỉ dọn thư mục đó và thư mục thêm bằng `--add` khi nó chưa tồn tại, không xóa thư mục có `.git` bên trong hay có dạng kho git trần, và xóa thật.
- **Còn sót thì thấy được.** Bảng tóm tắt kế hoạch và trang theo dõi trên máy báo phần rác thử còn lại cho tới khi hết. `onecrew plan cleanup <tên kế hoạch> --dry-run` cho xem trước sẽ xóa gì.
- **Cảnh báo sắp đầy ổ.** Trước khi chạy một lần kiểm mà ổ còn dưới 10 GB, một dòng nhắc bạn.

- **Hai lượt kiểm thử không còn phá nhau.** Chạy hai lượt bài kiểm của OneCrew cùng lúc không còn xóa tệp tạm của nhau, bớt đỏ oan.
- **Bớt bị chặn nhầm khi dùng PowerShell.** Lệnh rất đơn giản đặt đường dẫn tệp trong dấu nháy vào một biến rồi ghi vào tệp đó không còn bị coi nhầm là ghi vào bản ghi trò chuyện của Claude.
- **Biết khi một trợ lý im lặng.** Phiên hay trợ lý phụ im lặng quá 30 phút giữa lúc đang làm sẽ hiện trên trang theo dõi trên máy và Slack báo một lần nếu bạn đã cài Slack.
- **Viết bài kiểm trước.** Trước khi viết mã, trợ lý điều phối kiểm được danh sách tình huống cần thử và kiểm được bài kiểm `unittest` mới có hỏng trên mã cũ đúng lý do không (chưa có gì bắt buộc).
- **Mô hình hỏng thì lead cho vai đó thử mô hình khác.** Khi vai có nêu mô hình dự phòng, lead gọi lại chính vai đó trên mô hình ấy. Hết cả danh sách, trợ lý điều phối có thể thêm một vai không rộng hơn vai bạn đã duyệt, dùng mô hình bạn đã duyệt, và OneCrew hỏi một AI của hãng khác: đồng ý thì ghi lại và làm tiếp (mỗi kế hoạch thêm tối đa hai vai kiểu này), không đồng ý thì hỏi bạn. Trợ lý được dặn không tự làm thay.
- **Báo lỗi mô hình rõ hơn.** OneCrew giữ đúng câu công cụ mô hình báo. Hết hạn mức thì bước kế nêu cho lead là một mô hình khác trong cùng vai, nếu vai có nêu. Mô hình bị từ chối thì vai đó dừng và hiện lý do, trừ khi kế hoạch có nêu mô hình ngang bậc cho nó. `engine-role run` không cho một mô hình soát bản vá do chính nó viết.
- **Bộ test bị làm yếu được ghi lại.** Với plan kiểu workflow, test Python bị sửa cho dễ qua theo cách máy thấy được thì lần trượt được ghi vào sổ kèm phát hiện, không còn mất trong một thông báo lỗi.
- **Bớt bị chặn thừa khi kết thúc lượt.** Phiên không làm việc của kế hoạch thì không bị chặn; khi tới lượt bạn hành động, trợ lý được bảo dừng thay vì chạy kiểm.
- **Bớt lỗi "database is locked".** Lúc chấm và nhận kết quả, việc dài không còn giữ sổ; sổ bận thì được báo rõ đã ghi hay chưa, chưa ghi thì chạy lại được.
- **Việc đã giao mà không đổi tệp nào** nay được mời bạn nghiệm thu, không còn đòi thêm quyền.
- **Bớt bài kiểm lỗi thời trên Windows.** Bài kiểm cũ của chính OneCrew đã lỗi thời được sửa; vẫn còn một số ca đỏ.
- **Trang theo dõi.** Mở hay dừng một trang theo dõi vừa tắt không còn gặp một lỗi thô hiếm gặp.

- **Sửa nằm trong plan.** Trong phiên Claude Code có hook của OneCrew và plan đang enforce, lần sửa ngoài các tệp đã chốt bị chặn và ghi lại. Giới hạn: chỉ với phiên như vậy, và lệnh shell chỉ được đọc như chữ, nên đây không phải sandbox bảo mật.
- **"Xong" nghĩa là đã kiểm.** Bạn chỉ nghiệm thu được khi mọi lần kiểm đạt trên đúng bản đó của việc. Sửa thêm thì phải kiểm lại, trừ tệp Git bỏ qua và đường dẫn kế hoạch đã khai trước là không ảnh hưởng. Với test Python trong plan kiểu workflow, xóa hay làm yếu một test cũng bị tính là trượt. Giới hạn: chỉ test Python, chỉ loại plan đó, chỉ thay đổi nhìn thấy được.
- **Bạn duyệt, AI không duyệt.** Claude không tự duyệt hay nghiệm thu thay bạn. Muốn duyệt ngay trong chat thì cần chữ do chính bạn gõ và hộp Allow của ứng dụng, hoặc một lần bấm trên hộp duyệt thử nghiệm nếu bạn đã bật. Một số bản sửa của kế hoạch đã duyệt được ghi mà không hỏi bạn. Nghiệm thu chỉ làm trong terminal của bạn. Giới hạn: chỉ các bước của chính OneCrew; nó chặn sơ suất, không chặn người cố lách.
- **Đổi phạm vi thì thấy được.** Mỗi thay đổi của plan hoặc cần bạn duyệt lại, hoặc được máy ghi kèm ghi chú bạn đọc được, và các bản plan trước đều được giữ. Giới hạn: nó theo dõi plan, không theo dõi chat của bạn.
- **Một trang cho câu hỏi "việc nào cần tôi?".** Một trang chỉ đọc trên máy bạn liệt kê việc đang chờ bạn, việc đã kiểm và việc đã đổi. Giới hạn: chỉ có những gì OneCrew đã ghi, không phải mọi cuộc chat; thiếu số nghĩa là chưa biết, không phải bằng không.
- **Làm tiếp từ chỗ dừng.** Khi bạn yêu cầu bằng `continue`, một phiên mới nhận lại yêu cầu, các quyết định, câu hỏi còn mở và bằng chứng còn thiếu. Giới hạn: nó không tự nối lại một cuộc chat cũ.
- **Chia việc theo vai.** Plan có thể nêu các vai. Lead Claude Code có thể giao từng vai cho sub-agent; công tắc chặn được nghiệm thu khi bản ghi cho thấy có sửa mà không có lần giao việc nào. Giới hạn: cần bật ghi phiên; bản ghi giả được, không chứng minh ai làm; công tắc mặc định tắt.
- **Việc của vai nào vẫn thuộc vai đó.** Khi một mô hình lỗi hoặc hết lượt, lead chỉ đổi được vai đó sang mô hình khác mà chính vai đó đã nêu, không giao việc cho vai khác; hết mô hình thì báo điều phối hoặc thêm một vai. Giới hạn: thêm vai còn có thể được ghi mà không hỏi bạn, theo điều kiện nêu ở mục Giới hạn.
- **Lead điều phối, helper rẻ làm việc.** Trong dự án cài bằng `onecrew init --lead-agent`, lead không có công cụ sửa tệp: nó chỉ chạy lệnh `onecrew`, còn helper viết và chạy test. Ở đó, helper general-purpose và Explore của Claude Code chỉ đọc, dùng mô hình dành cho helper. Giới hạn: do `onecrew init --lead-agent` cài; các nhắc giao việc và nhắc cỡ ngữ cảnh chỉ là lời nhắc, trừ khi bạn bật chặn.
- **Tự chạy một vòng trong sandbox Docker.** `onecrew auto run <PLAN>` cho một lead làm plan bạn đã duyệt trong sandbox Docker: một vòng, tối đa 8 giờ và 50 USD. Nó mang về một commit cục bộ và kiểm các mốc theo thứ tự, tới mốc đầu tiên là của bạn. Giới hạn: cần máy chủ Docker qua ssh và khóa Claude của bạn; bạn chạy từ terminal của chính mình; không push; plan có khối `auto` không an toàn bị từ chối.
- **Bản vá sai dạng được sửa lại.** Bản vá của helper chỉ sai về dạng thì được chỉnh trước khi kiểm, và helper được hỏi thêm một lần nếu vẫn chưa dùng được. Giới hạn: dòng bị đổi không bao giờ bị viết lại, và bị từ chối vì phạm vi, đường dẫn, tệp nhị phân, liên kết hay chế độ tệp thì dứt khoát.
- **Các bước của bạn được diễn tập trước.** Plan có thể liệt kê từng bước bạn sẽ chạy; máy diễn tập bước đó bằng đúng công cụ ấy trước lượt của bạn. Giới hạn: `plan lint` chỉ cảnh báo khi thiếu hoặc yếu, và plan mới chỉ bị từ chối nếu bạn bật công tắc đó.
- **Cố vấn đồng ý hay bất đồng đều hiện rõ.** Thẻ duyệt hiện một dòng ngắn khi cố vấn đồng ý, và mở đầu bằng `BẤT ĐỒNG` khi cố vấn nêu lại một chỗ hở mà lead đã bác. Giới hạn: nó chỉ cho thấy bản nhận xét bằng chữ của cố vấn, không cho biết cố vấn có đúng không.

![Ảnh động: trang trên máy hiện hai việc cần bạn, một câu hỏi chờ bạn, sau đó là các phiên Claude và sub-agent](images/tracking-page.gif)

## Kèm theo

- **Ghi chú dự án cạnh mã.** Lệnh `init` tạo thư mục `docs/wiki` với vài trang khung ghi chú dự án. Giới hạn: không ghi đè tệp có sẵn; các trang chưa chứa kiến thức cho tới khi bạn thêm vào.
- **Nhiều việc cùng lúc.** Plan có thể chia việc và chạy song song các phiên không người trông, mỗi phiên một worktree. Dự án chỉ cập nhật khi mọi phần và lần kiểm chung đều đạt, dự án sạch và không đổi. Giới hạn: cần thiết lập trước, mỗi phiên tự quyết việc sửa, và chưa có lớp cách ly.

<a id="them-nua"></a>
## Thêm nữa

Những tính năng đã phát hành mà phần trên chưa nói tới, kèm giới hạn.

- **Chuông Slack.** Tin riêng và tin trong kênh khi có việc chờ bạn duyệt, trả lời, thử, nghiệm thu hay xem một chỗ đã dừng. Giới hạn: cần app Slack của bạn và máy đang bật, chậm khoảng một phút, tin bằng tiếng Việt, không duyệt được từ Slack; mỗi việc một luồng là tùy chọn, tắt sẵn; khi bật luồng, có thêm một công tắc (tắt sẵn) để lời bạn gõ trong luồng tới lead như lời nhắn (chưa thử giao tới một phiên đang làm việc). [Cách nối](SLACK.vi.md).
- **Người soát kế hoạch và soát độc lập.** `plan advise` hỏi một AI đọc kế hoạch; một mốc của kế hoạch có thể là một lượt AI soát. Giới hạn: người soát kế hoạch không có công cụ nên góp ý có thể mơ hồ. Duyệt phải chờ lead trả lời các góp ý của lượt soát trên đúng bản đó và bạn chọn một bên ở chỗ còn bất đồng; bản chưa được soát thì không bị giữ lại.
- **Vai chạy bằng Codex hay Kiro.** `onecrew engine-role run` chạy một vai đã duyệt; vai được sửa trả về bản vá để lead áp. Giới hạn: cần cài CLI của Codex hay Kiro; tốn hạn mức của bạn; công cụ vẫn đọc được những gì tài khoản của bạn đọc được.
- **Duyệt trong chat.** Phiên AI chạy đúng một lệnh duyệt với lời bạn gõ, bạn quyết ở hộp Allow. Giới hạn: không phải ranh giới bảo mật; dự án cần `onecrew init` lại để có hộp đó.
- **Hộp duyệt một chạm (thử nghiệm).** Bật bằng `onecrew init --box on`. Giới hạn: bấm nhận thì đổi cả chế độ quyền của phiên; một số nút của hộp chưa được đo.
- **Hook cho cả máy và chặn lệnh git làm mất việc.** `onecrew hook user install`. Trong phiên đã nối và kế hoạch đang chặn, các lệnh git thường gặp làm mất việc chưa commit ngoài tệp của kế hoạch bị chặn. Giới hạn: lệnh được đọc như chữ.
- **Bảo vệ bài kiểm có sẵn.** Trong phiên đã nối và kế hoạch đang chặn, sửa tệp bài kiểm đã có bị chặn trừ khi kế hoạch cho phép.
- **Chỉ dùng mô hình bạn cho phép** cho người soát, cố vấn và việc giao trợ lý, khi kế hoạch có danh sách `models` (không khóa phiên chính) và **xem chi phí** theo vai, mô hình (`onecrew track cost`, số ước tính).
- **Trang theo dõi nhiều dự án.** `onecrew track open --so <thư mục sổ>`, chỉ đọc, tiếng Việt hoặc tiếng Anh; có thể đặt địa chỉ cố định.
- **Kế hoạch thường trực** cho phiên điều phối chạy lâu, **sổ quyết định của bạn** (`onecrew decision`) và lời nhắc mở phiên mới.
- **Bộ nhớ của Claude** trong git worktree được ghi vết; git worktree của dự án đã `init` không cần `init` lại.
- **Cài, nâng cấp, quay lại** bằng `upgrade-onecrew.ps1`; mặc định chỉ xem trước.
- **Đóng việc cũ** bằng `onecrew owner close`, không xóa gì.

## Một việc đi qua thế nào

1. Bạn và Claude chốt một plan: được sửa tệp nào và kết quả được kiểm ra sao.
2. Bạn duyệt plan. Claude không thể duyệt thay bạn.
3. Claude làm việc. Có hook OneCrew và plan đang enforce thì lần sửa ngoài plan bị chặn.
4. OneCrew chạy các lần kiểm. Nếu một lần trượt, Claude có thể sửa rồi kiểm lại.
5. Bạn xem kết quả rồi nghiệm thu hoặc không.

## Khi nào nên dùng

- Dùng khi bạn muốn xem lại việc Claude Code làm trước khi dựa vào nó.
- Dùng khi bạn muốn các lần kiểm đạt rồi mới nghiệm thu.
- Bỏ qua với câu hỏi lẻ.
- Bỏ qua nếu bạn không dùng Claude Code.

<a id="gioi-han"></a>
## Giới hạn

- Beta: `2.5.0.dev52` vẫn có thể đổi.
- Chỉ dùng với Claude Code (Codex và Kiro chỉ có thể làm vai phụ hay vai soát do nó gọi) và chỉ trên Windows.
- Không phải ranh giới bảo mật: hook chỉ phủ thao tác nó hiểu trong phiên Claude Code đã kết nối; phiên cố tình lách vẫn thoát được.
- Một lần kiểm chỉ tốt bằng lần kiểm bạn đã chốt.
- Sổ của dự án không có chữ ký, nên không phải bằng chứng chống giả.
- Tự chạy (`onecrew auto run`) còn thử nghiệm: một vòng, chỉ bắt đầu từ terminal của bạn, không push; vòng dở hoặc bị dừng vẫn có thể để lại một commit cục bộ cần bạn kiểm. Hook OneCrew không chạy trong container, và Docker không phải sandbox bảo mật.
- Nhắc giao việc hay nhắc bàn giao chỉ là lời nhắc, trừ khi bạn bật chặn.
- Thư mục tạm của bài kiểm: chỉ liên quan khi bạn chạy bài kiểm của chính OneCrew.
- PowerShell: chỉ lệnh rất đơn giản được cho qua; lệnh có dấu `;`, khối nhiều dòng hay lệnh khác dùng chung biến vẫn bị chặn.
- Báo im lặng: đây là suy đoán theo thời gian, lệnh chạy lâu hay hộp chờ bạn bấm cũng có thể bị báo; tin Slack vẫn theo mẫu cũ.
- Viết bài kiểm trước: trợ lý tự chạy bước này, chưa bị bắt buộc, và chỉ đọc được kết quả của công cụ `unittest`.
- Thêm vai không hỏi bạn: tối đa hai lần mỗi kế hoạch, chỉ sau khi đã có lần hỏng được ghi, do một vai soát bạn đã duyệt, dùng AI của hãng khác, đồng ý; nếu không thì hỏi bạn. Chỉ đổi mô hình hay công cụ của vai thì theo luật cho bản sửa kế hoạch.
- Mô hình bị từ chối thì chưa tự đổi; người điều phối phải đổi tay.
- Việc đang kẹt vì bản cũ phải chấm hai lần, lần đầu tính một lượt sửa.
- Phiên đang làm kế hoạch vẫn có thể bị nhắc nhiều lần; mốc máy do bạn tự chạy vẫn hiện lệnh kiểm kèm lời dặn.
- Một số thao tác dài và phiên còn chạy bản cũ vẫn giữ sổ lâu, nên vẫn có lúc sổ bận.
- Một số bài kiểm của chính OneCrew vẫn đỏ trên Windows, có ca chưa rõ nguyên nhân.
- Nhắc khi kết thúc lượt: không phải phiên nào làm việc của kế hoạch cũng được nhận ra, nên có phiên không được nhắc.
- Dọn thư mục thử là xóa thật, không vào Thùng rác.
- Thư mục có `.git` bên trong hay có dạng kho git trần được giữ nguyên khi dọn, nên phần dung lượng đó bạn tự giải phóng.
- Chỉ dọn thư mục thử OneCrew đã tạo cho kế hoạch (và thư mục thêm bằng `--add` khi nó chưa tồn tại); trợ lý hay script ghi ở chỗ khác thì vẫn còn.
- Tệp đặt sâu trong một thư mục thường của thư mục thử, như thư mục kết quả, sẽ bị xóa. Có tệp `.onecrew-keep` ở bất cứ đâu trong thư mục thử thì giữ cả thư mục.
- Đừng nghiệm thu, đóng hay chạy lệnh dọn khi còn chương trình khác đang ghi vào thư mục thử: thứ xuất hiện vào phút chót có thể bị xóa; chương trình không giữ tệp nào mở, hoặc chạy bằng tài khoản khác, có thể mất thư mục của nó.
- Thư mục làm việc không có `.git` bên trong vì dữ liệu git đặt chỗ khác được coi là thư mục thường và bị xóa.
- Bản máy ghi: hai AI có thể cùng đồng ý một phép kiểm yếu hơn hay một câu soát lỏng hơn, và bạn chỉ thấy sau.
- Những thứ như tên kế hoạch, câu "không làm" thêm mới, tệp thường và tệp bài kiểm thêm vào danh sách được sửa, câu chữ của lựa chọn và câu soát, việc và phép kiểm thêm mới, tên và thứ tự của chúng, giờ tới gấp đôi mức bạn duyệt, thêm tối đa 2 lượt thử mỗi mốc, trần dừng của cả kế hoạch tới gấp đôi mức bạn duyệt, và đổi mô hình hay công cụ cho một vai, hoặc đổi sang người soát đã duyệt ngang bậc trở lên (có thể tốn hơn) là do AI thứ hai xét, không hỏi bạn. Danh sách `models` trong kế hoạch giới hạn người soát và mô hình Claude.
- Trợ lý điều phối viết một phần nội dung AI thứ hai đọc và có thể ảnh hưởng tới việc hỏi AI nào. Không khai danh sách `models` thì đó có thể là mô hình kế hoạch của bạn không nêu. Mỗi lần hỏi tốn hạn mức mô hình và gửi cho AI đó kế hoạch cùng phần thay đổi của bộ kiểm.
- Máy không đo người soát mạnh hay yếu: chỉ đọc từ tên mô hình, không xác định được thì hỏi bạn.
- Không phải tệp nhạy cảm nào cũng được nhận ra; tệp bị sót do AI thứ hai xét, không hỏi bạn.
- Máy không nhận ra hết dữ liệu ngoài dự án (phần sót do AI thứ hai xét, không hỏi bạn), cũng không phát hiện được mọi thay đổi của bộ kiểm. Bạn tự kiểm cả hai.
- Quay về bản đã duyệt không hoàn lại mã đã viết, cũng không khôi phục tệp ngoài dự án.
- Khi một vòng trao đổi đã kết thúc ở phía bạn, các bản sửa sau cũng hỏi bạn cho tới khi bạn duyệt một bản.
- Kế hoạch chạy bằng bộ máy workflow vẫn hỏi mọi bản sửa, còn kế hoạch tự chạy (`auto`) không dùng được tính năng này.
- Dòng ghi đã đổi gì viết bằng tiếng Việt.
- Luật cho phép không phải hộp cách ly: lệnh được cho phép chạy bằng quyền của tài khoản bạn mà không hỏi. Không muốn thế thì cài với `--allow-profile none`, hoặc dùng `--allow-profile remove` cho luật đã thêm.
- Dự án cài bằng bản cũ chưa có luật cho phép mới cho tới khi bạn tự chạy `onecrew init --allow-profile common` cho nó, và có thể chưa có luật chặn release-accept; `onecrew doctor` cho thấy.
- Claude Code có áp luật cho phép của dự án hay không còn tùy bạn đã tin cậy thư mục.
- Nhắc máy bận chỉ là lời nhắc, và chỉ trên Windows mới đo tiến trình của lần kiểm.
- Lệnh `release-accept` bị từ chối vì kế hoạch vừa có bản mới vẫn có thể để lại dấu mốc chính sách của kế hoạch đó trong sổ; không ghi lượt đạt hay nghiệm thu nào.
- Nếu một bước của `release-accept` lỗi sau khi đã ghi, danh sách những gì đã ghi trong lượt đó có thể thiếu một mục; `release status` cho thấy sổ đang ghi gì, chạy lại thì bỏ qua việc đã nghiệm thu.
- Chưa biết cái gì ngắt git giữa chừng; OneCrew chỉ báo, không tự chạy lại.
- Số tiền là ước tính; việc chưa có số token thì không hiện. Chất lượng bài học chưa đo.
- Trang chạy nền chưa được thử qua một lần đăng nhập Windows thật.
- Thẻ chỉ nằm trên máy này, không sao lưu; tìm theo từ khóa nên hỏi khác lời quá có thể sót.
- Thư mục OneCrew bị chuyển bằng liên kết vào nơi đang chứa sổ thì không lưu được thẻ.
- "Ngang bậc" là danh sách bạn duyệt, máy không đo. Cả tài khoản hết hạn mức thì vẫn dừng. Model trả lời bằng chữ là không làm thì máy không phân biệt được với câu trả lời hỏng; máy in đầu câu trả lời cuối để lead thấy. Trần 6 lần gọi không phải trần tổng: chỉ áp cho việc giao theo khuôn và đếm riêng cho từng việc. Lời giao không theo khuôn thì không sang hãng khác nếu thiếu lý do. Sau lỗi tạm của hãng, gọi lại đúng model dự phòng vẫn phải ghi lý do.
- Đường dẫn dự án rất dài (khoảng trên 200 ký tự) vẫn có thể lỗi ở chỗ khác của Git.
- Token và tiền chỉ tính phiên chính: chưa gồm trợ lý và Codex/Kiro, nên đừng coi là tổng thật. Phiên làm nhiều việc không chia được, chỉ ghi là dùng chung; việc như vậy cũng không được xem lại chi phí.
- Nhật ký phiên quá 50 MB, hoặc đọc không kịp trong 2 giây, thì số trước đó được đánh dấu là cũ.
- Sau khi nâng bản, chạy lại `onecrew track service on` để trang chạy nền dùng bản mới.
- Trước khi nối Slack, đọc cách cài và giới hạn ở docs/SLACK.vi.md.
- Đọc [danh sách giới hạn đầy đủ](OVERVIEW.vi.md#gioi-han).
- Bản này mới siết một phần của hộp duyệt; các phép kiểm khác có ở bản sau.
- App ghi tệp phiên chậm thì hộp duyệt không ghi gì, bạn gõ lời duyệt thay.
- Lệnh được liệt kê mà chạy hỏng thì chỉ biết sau khi bạn bấm; khi đó chưa duyệt gì.
- Số trang theo dõi lấy ngoài sổ có thể trễ một tới hai phút, và khi sổ đổi liên tục thì mục mới có thể hiện chậm hơn trước tới 15 giây.
