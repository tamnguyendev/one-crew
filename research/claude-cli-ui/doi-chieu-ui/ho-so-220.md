# Đề xuất từ 68 bàn giao

## Kết quả đề xuất

Giữ phương án B: `/onecrew` hiển thị kết quả trước, rồi căn cứ và chi tiết lời giao, lời trả, phần đã dùng. So với A, màn đầu thiên về mã và nút điều hướng, B bám thứ tự đọc người giao việc mong muốn; đổi lại, trang dài hơn và chỉ truy được những mắt xích có dữ liệu. Phạm vi được báo là đã nhận đủ 68/68 bàn giao và 198/220 trang đủ mọi khoảng; 22 trang chưa đủ. Vì vậy đây vẫn là đề xuất để thử, chưa xác nhận OneCrew có đủ dữ liệu hay hành vi tương ứng.

**DỮ LIỆU MINH HỌA — trước:** “Sắp giao việc”, mục tiêu, phân công, hướng dẫn dự án, nút “Duyệt và bắt đầu”. **Sau:** “Kết quả việc giao”, trạng thái, kết quả, quyết định còn cần; tiếp đến căn cứ nối kết luận với lời giao, lời trả và phần được dùng. Đây là ví dụ trình bày, không phải dữ liệu đã xác nhận có trong OneCrew.

**Luồng cần thử trong cùng phiên Claude CLI.** Sau prompt, Claude trình CLAUDE.md và phần việc của từng agent. Advisor phản biện, rồi chủ việc duyệt qua /onecrew. Chỉ lúc đó mới bắt đầu chạy trong sandbox. Sau khi agent trả kết quả, mở lại /onecrew, đọc kết quả rồi mở một kết luận để kiểm tra ai đóng góp và đoạn nào được dùng.

## Điều đã biết trên lab Mac

- **Ảnh được mô tả lại:** màn đầu có nhiều mã nội bộ; màn “Lời trả của lead” từng hiện JSON. Đây là mô tả ảnh do người giao việc gửi, không phải kiểm tra giao diện trực tiếp trong lượt này.
- **Trích đoạn mã của phiên bản đã chụp:** `plugins/onecrew/hooks/register.tsx` có nhãn cho báo cáo tổng hợp, căn cứ kiểm tra, phân công và lời trả; mục “Trưởng nhóm đã sửa gì?”; lời giao và lời trả gốc; nguyên văn kỹ thuật; và thông báo rằng chưa đối chiếu được phản hồi với bản tài liệu cuối (dòng 457–459, 513, 579, 601, 619; SHA-256 được nêu trong hồ sơ).

Các bằng chứng này không xác nhận hành vi lúc chạy, dữ liệu nào thực sự được lưu, trải nghiệm của người dùng khác hay mức dễ dùng của giao diện đề xuất.

<a id="ket-luan-1"></a>
## Kết quả và quyết định của chủ việc

Trong tài liệu về tác vụ định kỳ, trạng thái kết thúc mô tả cách phiên dừng. Để biết việc giao có xong hay chưa, cần xem nội dung phiên. Tài liệu plugin liệt kê các thành phần hiển thị dùng được trong terminal, Desktop và VS Code, đồng thời chỉ rõ nơi hỗ trợ các thành phần khác. Với OneCrew, chọn màn đầu trả lời “đã làm ra gì?” và “tôi cần quyết định gì?”. Thứ tự này xuất phát từ yêu cầu của chủ việc. Cần thử trên bản CLI của lab.

[Xem agent và căn cứ cho kết luận này](#can-cu-1)

<a id="ket-luan-2"></a>
## Duyệt kế hoạch trước khi chạy

**Nhận định từ nguồn:** tài liệu Claude Code về Plan mode mô tả việc đọc tệp, đề xuất kế hoạch và chờ người dùng chấp thuận trước khi sửa; tài liệu cũng nói CLAUDE.md là ngữ cảnh, không phải cấu hình được cưỡng chế. **Suy luận thiết kế:** giao diện xem trước nên cho đọc hướng dẫn và phân công, rồi trình bày cách duyệt trước khi chạy; đây là luồng đề xuất dựa trên tài liệu Claude Code, chưa chứng minh OneCrew có nó.

[Xem agent và căn cứ cho kết luận này](#can-cu-2)

<a id="ket-luan-3"></a>
## Khi cần người dùng trả lời

**Nhận định từ nguồn:** tài liệu changelog Claude Code ghi “Needs input” trong ngữ cảnh phiên chờ sandbox, MCP-input hoặc managed-settings prompt; tài liệu Claude Projects nói thread chờ approval thì đợi trả lời trong thread đó. Một tài liệu khác mô tả dialog hết hạn mặc định sau năm phút và tin nhắn bị bỏ. **Suy luận thiết kế:** phân biệt phiên đang chờ người dùng với dialog tin nhắn hết hạn; không dùng tin hết hạn làm bằng chứng về tiến độ hay trạng thái phiên OneCrew.

[Xem agent và căn cứ cho kết luận này](#can-cu-3)

<a id="ket-luan-4"></a>
## Khi một agent dừng vì lỗi

Theo hướng dẫn lỗi của Claude Code, một yêu cầu API có thể thất bại hẳn và khiến agent dừng giữa chừng. Từ phiên bản 2.1.199 có thông báo lỗi được mô tả trong tài liệu; ở bản cũ hơn, Claude nhận chuỗi lỗi như thể đó là kết quả của agent. Trong ví dụ Agent SDK về tìm công cụ, một lượt query đơn có thể trả kết quả lỗi rồi ném ngoại lệ. Đề xuất cho OneCrew là hiện agent nào dừng, việc gì đã trả về và việc gì còn thiếu. Chỉ hiện nguyên nhân khi bản ghi thực thi cho biết nguyên nhân.

[Xem agent và căn cứ cho kết luận này](#can-cu-4)

<a id="ket-luan-5"></a>
## Từ kết luận về lời giao và phần được dùng

**Nhận định từ nguồn:** tài liệu Agent SDK mô tả transcript phiên có prompt, lời gọi công cụ, kết quả và phản hồi; transcript được mirror qua `SessionStore` không bao gồm CLAUDE.md hay artifact trong thư mục làm việc. Tài liệu TypeScript SDK còn nêu cách ghép message với task event theo `agent_id` trong tình huống subagent được tiếp tục. **Suy luận thiết kế:** chỉ nối kết luận tới lời giao, lời trả và phần được dùng khi dữ liệu OneCrew lưu và liên kết được các phần đó; transcript đơn lẻ không chứng minh đầy đủ mắt xích. Trong SDK, một thông điệp con cũng có thể mang dấu tham chiếu tới lời gọi của agent cha. Đó là quan hệ gọi agent; để chứng minh một đoạn đã được dùng, OneCrew còn cần lưu vị trí của đoạn trong kết quả.

[Xem agent và căn cứ cho kết luận này](#can-cu-5)

<a id="ket-luan-6"></a>
## Khi nguyên nhân bị chặn chưa hiển thị

**Nhận định từ nguồn:** tài liệu quản trị Claude Code về managed MCP cảnh báo máy chủ bị chính sách chặn có thể biến mất mà không nêu lý do và khuyên báo cho người dùng khi triển khai hạn chế. **Suy luận thiết kế:** nếu OneCrew có trạng thái bị chặn, giao diện nên cho biết nguyên nhân khi dữ liệu cho phép; nguồn này nói về quản trị MCP của Claude Code, không xác nhận OneCrew có chính sách hay tín hiệu như vậy.

[Xem agent và căn cứ cho kết luận này](#can-cu-6)

## Năm nhóm đọc đã đóng góp gì?

- **Trải nghiệm người dùng** · 19 bàn giao. [Khi cần người dùng trả lời](#ket-luan-3), [Duyệt kế hoạch trước khi chạy](#ket-luan-2), [Kết quả và quyết định của chủ việc](#ket-luan-1).
- **Cấu hình và điều phối agent** · 21 bàn giao. [Khi cần người dùng trả lời](#ket-luan-3), [Khi một agent dừng vì lỗi](#ket-luan-4).
- **Plugin và giao diện** · 12 bàn giao. [Kết quả và quyết định của chủ việc](#ket-luan-1).
- **Quản trị và vận hành** · 9 bàn giao. [Khi nguyên nhân bị chặn chưa hiển thị](#ket-luan-6).
- **Agent SDK** · 7 bàn giao. [Từ kết luận về lời giao và phần được dùng](#ket-luan-5), [Khi một agent dừng vì lỗi](#ket-luan-4).

## Phụ lục đối chiếu

Mỗi mục nối đoạn trả lời đã lưu với dòng tài liệu mà agent chọn và kết luận sử dụng nó. Các đường dẫn tệp mở bản gốc trong lab.

<a id="can-cu-1"></a>
### Căn cứ cho “Kết quả và quyết định của chủ việc”

**Trải nghiệm người dùng · B14** · [Lời giao](<../evidence/blobs/ac12557f960dcddba19d6042dcc89f7b5a90d7ef38a9918a7fff998394368208>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/e3feeff8441bb4edf30f7eaa3257df053d4bdf7a9ae0576a25fc76b4ed2ec547>)

> - **Xem kết quả:** cloud có Changes/diff sau khi đẩy thay đổi; diff có thể chưa hiện sửa đổi chưa commit/push. Tác vụ định kỳ mở mỗi lượt chạy thành phiên để xem transcript, sửa đổi, tạo PR; nhãn thành công chỉ cho biết phiên không báo lỗi, không xác nhận mục tiêu prompt đã hoàn thành. (claude-code-on-the-web.md, “Review changes” và “Troubleshoot a missing file in the diff view”; routines.md, “View and interact with runs”.)

Nguồn · [routines.md, dòng 347](<../corpus/routines.md>) · [Trang tài liệu](https://code.claude.com/docs/en/routines.md)

> These outcomes say how the session ended, not whether Claude completed the work your prompt describes, so open the run and read its transcript to see what happened.

**Plugin và giao diện · B43** · [Lời giao](<../evidence/blobs/1e195e82b290ad76a082b28e2a260f110950216f44c9fa1ba4baeaf271e6c2db>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/efe5ab2e1e3cf4b7616a4305af656c4f59596bd2ea9dedd75721e0a6bb712a6b>)

> - **Giao diện**: mod có thể vẽ pane, band trên prompt, hàng transcript, toast/status/log và can thiệp một số render site. Cây giao diện dùng `Box`, `Text`, `Button`, `Input`, `Select`, `Markdown`, `Link`, `Code` và các phần tử khác; nơi vẽ và phần tử được hỗ trợ khác nhau theo terminal, Desktop, VS Code. `AskUserQuestion` không thể bị thay thế. (interface.md mục “Pick where to draw”, “Build a tree from elements”; gallery.md các mục phần tử).

Nguồn · [plugins/mods/interface.md, dòng 216](<../corpus/plugins/mods/interface.md>) · [Trang tài liệu](https://code.claude.com/docs/en/plugins/mods/interface.md)

> `Pane`, `AbovePrompt`, `AskUserQuestion`, `Spinner`, `UserMessage`, `AssistantMessage`, and the tool call sites work in the terminal, the Desktop app, and the VS Code extension. The [render sites table](https://code.claude.com/docs/en/plugins/mods/reference.md#render-sites) lists where each of the others is raised. To change the bubbles and font of messages in the Desktop app without a `ui.render` hook, [style the messages with a theme](#style-messages-in-the-desktop-app).


<a id="can-cu-2"></a>
### Căn cứ cho “Duyệt kế hoạch trước khi chạy”

**Trải nghiệm người dùng · B11** · [Lời giao](<../evidence/blobs/0d3ed2351c927667a9b9200a0d6cbf594e2e9a36863b011ba79a6b7baaa853f2>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/2f2ad0ea39b859c7360d1ec34149f8ac4e8289dc12cca663bd7fa6ee6ab4bb36>)
[Lời giao bổ sung](<../evidence/blobs/7bc05c352ac6d1a1da110785f37bceabf1db56e8fbeb49b9df566821e400f980>)

> - `corpus/common-workflows.md`, mục “Plan before editing” (dòng 471–479), nói plan mode đọc tệp và đề xuất kế hoạch, không sửa cho tới khi người dùng chấp thuận. `corpus/prompt-library.md`, dòng 68, nói plan mode cho thấy danh sách tệp trước khi chỉnh sửa ở các thay đổi lớn hoặc rủi ro cao. Đây là hai mô tả của Claude Code; phạm vi áp dụng và chi tiết luồng duyệt thuộc tài liệu được dẫn liên kết.

Nguồn · [common-workflows.md, dòng 473](<../corpus/common-workflows.md>) · [Trang tài liệu](https://code.claude.com/docs/en/common-workflows.md)

> Claude reads files and proposes a plan but makes no edits until you approve.

**Trải nghiệm người dùng · B11** · [Lời giao](<../evidence/blobs/0d3ed2351c927667a9b9200a0d6cbf594e2e9a36863b011ba79a6b7baaa853f2>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/2f2ad0ea39b859c7360d1ec34149f8ac4e8289dc12cca663bd7fa6ee6ab4bb36>)
[Lời giao bổ sung](<../evidence/blobs/7bc05c352ac6d1a1da110785f37bceabf1db56e8fbeb49b9df566821e400f980>)

> - `corpus/memory.md`, dòng 36, 82–96 và 586–598, nói CLAUDE.md là ngữ cảnh chứ không phải cấu hình cưỡng chế; hook hoặc quy tắc quyền phù hợp hơn khi cần thực thi bắt buộc. Đây là tài liệu về hướng dẫn và cấu hình phiên, không trực tiếp mô tả hành trình bắt đầu sản phẩm.

Nguồn · [memory.md, dòng 36](<../corpus/memory.md>) · [Trang tài liệu](https://code.claude.com/docs/en/memory.md)

> Claude treats CLAUDE.md files and auto memory as context. They aren't enforced configuration.


<a id="can-cu-3"></a>
### Căn cứ cho “Khi cần người dùng trả lời”

**Trải nghiệm người dùng · B07** · [Lời giao](<../evidence/blobs/e8731724cebefa333a4c7b82459cd0db4c799cd8cb93566184d0a27bd19a42a1>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/a01ecda828b50e3aad95228e775f18f53329b747a381ddd383aabeff80d6cbf1>)
[Lời giao bổ sung](<../evidence/blobs/496d64d4b6c084a1bd83bafd6459ed5d3e005ec1642248146e160e16e1a7f68a>)

> Tài liệu trực tiếp mô tả nhiều bề mặt: terminal và giao diện tác vụ `claude agents`/`/tasks`; VS Code; Remote Control qua web và mobile; cùng các lệnh cấu hình và quyền như `/config` và `/permissions`. Ví dụ, `/permissions` có thể mở khi Claude đang làm việc, và thay đổi áp dụng cho phần còn lại của lượt hiện tại (dòng 8177). Agent view hiển thị trạng thái “Needs input” khi phiên chờ một số loại prompt (8905), và có thể giữ yêu cầu “needs input” trong agent view khi không có client gắn vào (8769). Các ghi chú cũng nêu những sửa lỗi liên quan tới trạng thái chờ, phản hồi và tiến độ background task trên web/mobile (9223, 9232).

Nguồn · [changelog.md, dòng 8905](<../corpus/changelog.md>) · [Trang tài liệu](https://code.claude.com/docs/en/changelog.md)

> Changed agent view / `claude agents --json`: sessions waiting on a sandbox, MCP-input, or managed-settings prompt now show as "Needs input" instead of "Working"

**Trải nghiệm người dùng · B12** · [Lời giao](<../evidence/blobs/06aa80a3f4d50ff35b48fbcf0c82183754807958994c7f1386af64d27cea4f23>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/504927badb14de4168e66001e18fe718f7e8bf83ad29967bc37f982609d9d970>)

> - `corpus/claude-projects.md`, Work in a project/Review a thread/Overview/Unblock a thread waiting on approval: coordinator phân luồng công việc sang threads; Overview nhóm theo trạng thái, gồm chờ người dùng và sẵn sàng review. Cần mở đúng thread để xem kết quả, trả lời prompt quyền hoặc dừng thread. Nếu thread chờ duyệt, trả lời trong thread; nhắn coordinator không giải phóng nó. (dòng 1–638)

Nguồn · [claude-projects.md, dòng 277](<../corpus/claude-projects.md>) · [Trang tài liệu](https://code.claude.com/docs/en/claude-projects.md)

> When a thread needs your approval, the prompt is inside that thread and the thread waits until you answer it there.

**Cấu hình và điều phối agent · B21** · [Lời giao](<../evidence/blobs/c54e08e846cf96619efaf56f7cba86b6a99faabab619aeb94f7ecaee9476c3d3>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/b0383bf9348dae38f52f7e23edeb9e795a84300c25f4ef530d630173075b2d05>)

> - `cross-session-messaging.md`, mục “Control inbound messages”: `crossSessionInbound` có `accept`, `hold`, `refuse`. Mặc định việc giao/giữ tin còn phụ thuộc lớp permission mode của hai session; khi cần duyệt trong terminal có thể có dialog với hạn mặc định năm phút. Cấu hình `isolatePeerMachines=true` buộc duyệt trước khi gửi tin ra máy khác, kể cả bypass mode. (dòng 196–219, 275–283)

Nguồn · [cross-session-messaging.md, dòng 217](<../corpus/cross-session-messaging.md>) · [Trang tài liệu](https://code.claude.com/docs/en/cross-session-messaging.md)

> * When the dialog stays unanswered past the [`dialogExpiry`](https://code.claude.com/docs/en/settings-reference#dialogexpiry) deadline, Claude Code closes it and drops the message. The deadline defaults to five minutes.


<a id="can-cu-4"></a>
### Căn cứ cho “Khi một agent dừng vì lỗi”

**Cấu hình và điều phối agent · B27** · [Lời giao](<../evidence/blobs/be78b4959f43b3259aef5cc05b6fa5ea101dd85e96f4f93c98dad2acccf8e095>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/9bb909f3f8ba629b3a4977f6fc17095ef58b73c238bc26c252c282defb93504f>)

> - Lỗi API ở subagent có thể làm agent dừng trước khi hoàn tất; hướng dẫn là xử lý lỗi gốc rồi yêu cầu thử lại hoặc resume subagent. [corpus/errors.md:983] [corpus/errors.md:992]

Nguồn · [errors.md, dòng 983](<../corpus/errors.md>) · [Trang tài liệu](https://code.claude.com/docs/en/errors.md)

> A [subagent](https://code.claude.com/docs/en/sub-agents.md)'s API request failed terminally, for example because a usage limit was reached or retries for a server error ran out, so the subagent stopped before finishing its task. This message requires Claude Code v2.1.199 or later; before then the API error text was returned to Claude as if it were the subagent's result.

**Agent SDK · B64** · [Lời giao](<../evidence/blobs/0bc0d7e3f11829a41d8940a403680b571ec688465f5f00cd52fd146390bcc42b>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/71ca3ac72fe5bc434120102e325c55dbe7c2eb91d59512599aebf18c7d2b923f>)

> - **Tình trạng lỗi/bị chặn:** lỗi API có thể kết thúc agent con mà không được trả như kết quả agent. Giới hạn concurrency/budget có thể từ chối spawn, dừng agent nền hoặc kết thúc query với subtype lỗi; lỗi trong single-shot query có thể được ném sau khi đã phát result lỗi. (subagents.md, “What subagents inherit”, “Cap subagent depth, concurrency, and spend”; tool-search.md, dòng 128)

Nguồn · [agent-sdk/tool-search.md, dòng 128](<../corpus/agent-sdk/tool-search.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/tool-search.md)

> Because this is a single-shot `query()` call, the SDK raises after yielding an error result, so the example wraps the loop in a try block. To see why a run failed, check the result message's `subtype`, such as `error_during_execution`, inside the loop. For more on result messages, see [Handle the result](https://code.claude.com/docs/en/agent-sdk/agent-loop.md#handle-the-result).


<a id="can-cu-5"></a>
### Căn cứ cho “Từ kết luận về lời giao và phần được dùng”

**Agent SDK · B62** · [Lời giao](<../evidence/blobs/8ec375570d46511849c348fc4545bb77391aef26c145c81d89f4903264b2d21a>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/b8f59fb6bfc8f622b87d29b71c373b605eed85f71c2c5378f7007f1fbb013cd3>)

> - **Phiên:** transcript lưu prompt, lời gọi công cụ, kết quả công cụ và phản hồi; mặc định ghi JSONL trên máy. `continue` nối phiên gần nhất; `resume` chọn bằng session ID; `fork` tạo lịch sử mới dựa trên bản sao lịch sử cũ. Phiên giữ lịch sử hội thoại, không snapshot hay hoàn tác filesystem. Có thể lưu transcript qua `SessionStore` để resume trên host khác; SDK vẫn ghi cục bộ trước khi mirror, và lưu trữ ngoài cần đúng working directory. [sessions.md:9, :38, :41; session-storage.md:7, :87, :266]

Nguồn · [agent-sdk/sessions.md, dòng 9](<../corpus/agent-sdk/sessions.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/sessions.md)

> A session is the conversation history the SDK accumulates while your agent works. It contains your prompt, every tool call the agent made, every tool result, and every response. The SDK writes it to disk automatically so you can return to it later.

**Agent SDK · B64** · [Lời giao](<../evidence/blobs/0bc0d7e3f11829a41d8940a403680b571ec688465f5f00cd52fd146390bcc42b>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/71ca3ac72fe5bc434120102e325c55dbe7c2eb91d59512599aebf18c7d2b923f>)

> - **Lời giao và lời trả của agent:** SDK cho phép định nghĩa subagent qua `agents`; agent nhận lời giao qua prompt của công cụ Agent. Có thể nhận diện lời gọi qua block `tool_use` và nhận diện tin nhắn phát sinh trong agent qua `parent_tool_use_id`; TypeScript còn có `agent_id`. Mặc định agent chạy nền, báo trạng thái `async_launched`, và kết quả có thể về ở lượt sau. Agent con không kế thừa lịch sử hội thoại của cha, trừ trường hợp fork; cha nhận báo cáo cuối. (subagents.md, mục “What subagents inherit”, “Choose whether Claude waits…”, “Detect subagent invocation”)

Nguồn · [agent-sdk/subagents.md, dòng 324](<../corpus/agent-sdk/subagents.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/subagents.md)

> Messages from within a subagent's context include a `parent_tool_use_id` field. In TypeScript, each assistant and user message a subagent produces also carries [`agent_id`](https://code.claude.com/docs/en/agent-sdk/typescript#sdkassistantmessage): the `task_id` of that subagent's [task events](https://code.claude.com/docs/en/agent-sdk/typescript.md#sdktaskstartedmessage). `agent_id` stays the same when you [resume the subagent](#resume-subagents). `agent_id` requires TypeScript Agent SDK v0.3.292 or later.

**Agent SDK · B65** · [Lời giao](<../evidence/blobs/c4b9fba218a34caa11f036079efe6a06cf82c4dd09d2f8eb64b1e2f963900cfe>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/29057812e3e70fb8ed5d9175dec587201722223b79a0fff1a281374ee3b5fb26>)

> - SDK chạy Claude Code CLI thành subprocess; mỗi session có process và transcript riêng. Transcript và tệp làm việc mặc định ở đĩa cục bộ nên mất khi container khởi động lại/scale-down. `SessionStore` có thể mirror transcript để resume; không lưu `CLAUDE.md` hay artifact thư mục làm việc, và lỗi mirror phát thông điệp `mirror_error` nhưng query vẫn tiếp tục. [hosting.md, The subprocess model / State that lives on local disk / Session and state persistence](#)

Nguồn · [agent-sdk/hosting.md, dòng 220](<../corpus/agent-sdk/hosting.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/hosting.md)

> * **Transcripts only**: `SessionStore` mirrors transcripts, not `CLAUDE.md` memory files or other working-directory artifacts. Mount a shared volume or sync those separately.

**Agent SDK · B66** · [Lời giao](<../evidence/blobs/d42c038139cec2fea18a6c20b63fd3be4dc0829bbd9b61244d27306581ac198a>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/c9c654738f18bca88df89c7e0da25b58feb8d436db10314614d24fc0ceab99e0>)

> - Nội dung subagent có thể gắn với sự kiện tác vụ qua `agent_id`; `parent_tool_use_id` liên hệ thông điệp với lời gọi Agent/Skill đã khởi chạy nó. Khi subagent được tiếp tục, ghép theo `agent_id`, vì ID lời gọi tác vụ có thể đổi. Mặc định không chuyển tiếp văn bản và suy nghĩ của subagent foreground; `forwardSubagentText` bật bản ghi lồng nhau. (typescript.md, mục `getSessionMessages()`, `SDKAssistantMessage`; dòng 358, 1759, 566)

Nguồn · [agent-sdk/typescript.md, dòng 1759](<../corpus/agent-sdk/typescript.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/typescript.md)

> Match a subagent's messages to its task events on `agent_id` rather than pairing a message's `parent_tool_use_id` with a task event's `tool_use_id`. When a tool call resumes the subagent, the task events carry that call's `tool_use_id`, while the messages keep the `parent_tool_use_id` of the tool call that first started the subagent, so the two no longer match.


<a id="can-cu-6"></a>
### Căn cứ cho “Khi nguyên nhân bị chặn chưa hiển thị”

**Quản trị và vận hành · B54** · [Lời giao](<../evidence/blobs/f9b2dcf5652bfe17067bfcd158ddfb8e2f72091b9c8744d619c426c82beeded8>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/bda7d8233575d75b261d8b15e0987b19b02d7b72f72984fcd8427077a5437f83>)

> - `corpus/managed-mcp.md` dòng 1–564: đủ. MCP mặc định cho phép kết nối máy chủ tùy chọn; quản trị viên có thể cấm, triển khai danh sách cố định hoặc lọc bằng allowlist/denylist (dòng 9, 28–39). `managed-mcp.json` cần triển khai trên thiết bị, không phân phối qua cài đặt máy chủ; máy chủ được cung cấp qua `managedMcpServers` có thể đi cùng máy chủ người dùng cấu hình (dòng 58–68, 162). Máy chủ cung cấp có thể chứa header mà người đọc cài đặt nhìn thấy; không nên đặt thông tin xác thực cá nhân trong tệp dùng chung (dòng 97, 184). Một số máy chủ bị chính sách chặn có thể biến mất mà không báo rõ lý do (dòng 534–537). Giám sát tên máy chủ/công cụ MCP có thể cấu hình qua OpenTelemetry (dòng 539–541).

Nguồn · [managed-mcp.md, dòng 537](<../corpus/managed-mcp.md>) · [Trang tài liệu](https://code.claude.com/docs/en/managed-mcp.md)

> When a server silently disappears, the user gets no signal that policy is the reason, so tell affected users which servers are blocked when you roll out a new restriction.

## Những bàn giao còn lại

Các lô sau vẫn nằm trong sổ đọc. Trưởng nhóm ghi lý do không lấy chúng làm căn cứ cho sáu kết luận trên.

- **B01 · Trải nghiệm người dùng** · Chỉ nói nhóm Getting started và không có nội dung mẫu hỗ trợ quyết định `/onecrew`; nhận định về plan được hỗ trợ trực tiếp hơn bởi nội dung cụ thể trong bàn giao về common workflows. [Lời giao](<../evidence/blobs/064e603a9480ddb4032851e0110e4e878b2cf646fdecd968fe28d46491562298>) · [Lời trả](<../evidence/blobs/24bee65591ced7df001a46ca9c9e832df042b31cfe0d32cdd25451b908e67d9b>)
- **B02 · Trải nghiệm người dùng** · Chỉ ghi khoảng changelog đã nhận, nên không hỗ trợ lựa chọn bố cục hoặc cách biểu diễn trạng thái. [Lời giao](<../evidence/blobs/0e7dc8b1fe8114d4f8773ac4f9e577deb01d0eba5ccd57e3a87c0b97a8f02811>) · [Lời trả](<../evidence/blobs/4b18adee2dadab1eaa254f625d6584b25e05a554fc78b885676207e656bed1fc>)
- **B03 · Trải nghiệm người dùng** · Chỉ xác nhận tính liền mạch của một khoảng changelog, không có mệnh đề giao diện cần đưa vào đề xuất. [Lời giao](<../evidence/blobs/d1a0714c0296c4f19d426715b94104504074cb7fb4c43d5df9193b8979b5f423>) · [Lời trả](<../evidence/blobs/ffb08893ea84003e61ad56c900db4406315f2d4d28febeef698e6bba77dc34f8>)
- **B04 · Trải nghiệm người dùng** · Nêu giới hạn changelog là tài liệu kỹ thuật chứ không phải hướng dẫn; giới hạn tương tự được nói cụ thể hơn trong các bàn giao có nội dung trực tiếp về trạng thái. [Lời giao](<../evidence/blobs/4c90150177641f9029976515fb247191266796242663c05f012422dd0dd99330>) · [Lời trả](<../evidence/blobs/3596a2a025049ebbbb57f031df8e405684a08097a09e18bf340614faa075cd18>)
- **B05 · Trải nghiệm người dùng** · Chỉ phân loại changelog Claude Code và không có bằng chứng về giao diện OneCrew. [Lời giao](<../evidence/blobs/1699fec5971bacf38a816c5114a02d10a2aae7b2b7d6f523bd5053f54d190f68>) · [Lời trả](<../evidence/blobs/a91d7e123fdb2b230bbc223dcaf23a76e651d48e90f79cb2dcf256fb394ea9b4>)
- **B06 · Trải nghiệm người dùng** · Nêu giới hạn trải nghiệm hiện hành từ ghi chú phiên bản; các sections chỉ dùng các mệnh đề cụ thể có căn cứ runtime hơn. [Lời giao](<../evidence/blobs/afe801c675c901b90caf3ba56888fba2a68263c1e0180f938c8193695822432e>) · [Lời trả](<../evidence/blobs/f8e0c4183f6226bb8bc00e345c5cd1891f0a13a9938e8c08af67b0dd7f9f9de4>)
- **B08 · Trải nghiệm người dùng** · Không xác nhận được độ phủ khoảng dòng nên không dùng làm bằng chứng cho số coverage đã được giao trong dữ liệu tổng hợp. [Lời giao](<../evidence/blobs/7dd515620e3729d2c779a955a20345b76810630f466fcedfeef732d5b68cc1c1>) · [Lời trả](<../evidence/blobs/561dbce957098504293d42ae803d76c232183b12b6b7c7e64bdf035888b53441>)
- **B09 · Trải nghiệm người dùng** · Liệt kê nhiều bề mặt Claude Code nhưng không hỗ trợ trực tiếp lựa chọn trang kết quả OneCrew; khác biệt nền tảng đã được nêu từ nguồn plugin mod cụ thể hơn. [Lời giao](<../evidence/blobs/6d3211c56c7a4f71a0a2bba2b9dced1d5fffacbf4ee308fcbd48262955f3174b>) · [Lời trả](<../evidence/blobs/3fbe972e1d9b285153af1ea1fc579bb5a70220fd75c18aabe3a0e4424fcfe676>)
- **B10 · Trải nghiệm người dùng** · Chỉ xác nhận các khoảng được đưa vào context và không hỗ trợ đề xuất UI cụ thể. [Lời giao](<../evidence/blobs/043f51f920db03206ae8e684c3272883666b883ab9e00022c400a1e1b809514c>) · [Lời trả](<../evidence/blobs/fa16380e8accafcf439d9463e09721a4816467a58470f41d0bf3a0afb8818ee4>)
- **B13 · Trải nghiệm người dùng** · Chỉ cho phép rút gợi ý đối chiếu Claude Code/Tag, nên không thêm mệnh đề UI ngoài các nguồn trực tiếp đã chọn. [Lời giao](<../evidence/blobs/b648c49787102e36a28b92eaf5f505d54c1d6aad5ee606bff0e93adfd6e1338e>) · [Lời trả](<../evidence/blobs/1646239b8daf0d71725df269281e399310e4055750a2cd966a5b06877a0a5e14>)
- **B15 · Trải nghiệm người dùng** · Chỉ ghi đã đọc hết một khoảng Desktop, không có mệnh đề thiết kế cần dùng. [Lời giao](<../evidence/blobs/b91cde730940d93e58c2dd396238067a0763935f8bf16fab138e233858c687f4>) · [Lời trả](<../evidence/blobs/9c1975321826e8fbb19d48595776d9d148d80ba92ee7173691c753c757486f62>)
- **B16 · Trải nghiệm người dùng** · Liệt kê nhiều bề mặt Claude Code nhưng không trực tiếp quyết định bố cục `/onecrew`; sự khác biệt nền tảng cần thiết đã được giữ ở phần mod. [Lời giao](<../evidence/blobs/682ccc9136fcdae150aac9d940e053be5d8fd7190ae211b78a5496c0aea0512c>) · [Lời trả](<../evidence/blobs/182b0c1df6914283c7f97634c148c4a52183eb522c1a99fed6fb532cdf90c8f3>)
- **B17 · Trải nghiệm người dùng** · Mô tả check run của Code Review, nằm ngoài trạng thái và luồng UI được đề xuất. [Lời giao](<../evidence/blobs/ecfee61d06b8488b6ad2b683d028e1995d8a01fdb7e5d11c7e591390595a3546>) · [Lời trả](<../evidence/blobs/df1459287bce7d06ab08a808a6c5ce32a54c56103013231c5e403727593dbdd6>)
- **B18 · Trải nghiệm người dùng** · Nói về lệnh review và chi phí pull request, không liên quan kết quả việc giao OneCrew. [Lời giao](<../evidence/blobs/cd4b41aae93c20085297d0702ef8d5584a33be433374e92cec0b674dfe5a5194>) · [Lời trả](<../evidence/blobs/16cfa117fd27b01b4bda8f8fb7190a24d6fb7370343143d99b616bc5edb882db>)
- **B19 · Trải nghiệm người dùng** · Nói về tự động hóa CI, ngoài phạm vi quyết định trang cho người giao việc. [Lời giao](<../evidence/blobs/3d837ffacaf7c11daf8093c48bd760905a95d89f8b73d6365a4b87a3340c89a1>) · [Lời trả](<../evidence/blobs/1bcfa5c4b42372d6668cfb5186753f96dbedaaad3877380110eeddb18c7b91aa>)
- **B20 · Cấu hình và điều phối agent** · Bàn giao có cảnh báo khoảng agent-view chỉ là mục lục; dùng trích dẫn changelog có nội dung trạng thái trực tiếp để tránh suy diễn từ chỉ mục. [Lời giao](<../evidence/blobs/71a62e73e4faf4351ec8e8332067b475fe8fd6b8ee169e4a2b17253b7716b0e4>) · [Lời trả](<../evidence/blobs/12794ce83f09e696f76538eb1777c37302df38e8eeef533be15b7b0955e9a290>)
- **B22 · Cấu hình và điều phối agent** · Chỉ giới hạn kết quả vào phần được cung cấp, không có mệnh đề riêng hỗ trợ UI. [Lời giao](<../evidence/blobs/ab1931e47731a2a6dfbf2ef974c3c87581252a3fe8cae79dd77efd40060905bf>) · [Lời trả](<../evidence/blobs/28ee16837924670a6079b88b457821571e34be2d1873ae825675cc11a32276ae>)
- **B23 · Cấu hình và điều phối agent** · Không xác nhận hết phạm vi batch và không cung cấp căn cứ trực tiếp cho sáu chủ đề UI. [Lời giao](<../evidence/blobs/b578a4fd6bec7c089a43dc42e8297dc494819eb3766c3262b714edd58a275f82>) · [Lời trả](<../evidence/blobs/0bf01fe04349610caf829d718024cb3a26e9be71e46a2539af3674639c3ef6cf>)
- **B24 · Cấu hình và điều phối agent** · Mô tả khả năng Skills của Claude Code, không cho biết OneCrew lưu hoặc hiển thị dữ liệu nào. [Lời giao](<../evidence/blobs/a2130ff9d711651a6ad024c2c2fb7776bccd5a733e875d6f75ca917dd64e250e>) · [Lời trả](<../evidence/blobs/b470119d8ba711ff3c645495d21fd32205a93651c94431736907c0be0f6ac487>)
- **B25 · Cấu hình và điều phối agent** · Phạm vi mẫu chủ yếu là hooks và cấu hình, không trực tiếp hỗ trợ bố cục trang kết quả. [Lời giao](<../evidence/blobs/8d76c3b50bf3e9747a99c615d005ee3c10e7a06140576c295e2d234065039ed4>) · [Lời trả](<../evidence/blobs/beb6429eaf74def1b4bf05dad7060bdd6d34e3d1657aa1beedb381f0ee91518f>)
- **B26 · Cấu hình và điều phối agent** · Nêu thông tin cấu hình chung nhưng không đủ căn cứ cho cơ chế mở rộng hoặc phân vai OneCrew. [Lời giao](<../evidence/blobs/79cd2ef856ef65b0fdfb0a383f0cd07864ba0880d3460a0bb96688fc480ffb9a>) · [Lời trả](<../evidence/blobs/db6e8896e14dfab167ffe8a17f0dd340792b002aed6d7b81f69670f8a6ca367e>)
- **B28 · Cấu hình và điều phối agent** · Chỉ định khoảng errors đã bàn giao, không thêm nội dung ngoài ví dụ lỗi cụ thể được dùng. [Lời giao](<../evidence/blobs/4e1176cdd5142ac8a8db91b2827747919717ccf6907405d5a3eb3887a2cfe63e>) · [Lời trả](<../evidence/blobs/99461b143c9634cd12c88809008a70ad23402a92603e41b4bf9ed4192975d512>)
- **B29 · Cấu hình và điều phối agent** · Cảnh báo không khái quát hành vi lỗi thành cơ chế cấu hình; sections cũng giới hạn suy luận vào ví dụ lỗi runtime. [Lời giao](<../evidence/blobs/3787209bcf1e81f2904637e127bb07ecac6b580d1b10c1f99edd83edc0666f03>) · [Lời trả](<../evidence/blobs/b59b86ad91ef39e112ca19a8e4daa25b3aca4848b038222a50a38eb37079fd49>)
- **B30 · Cấu hình và điều phối agent** · Chỉ là nhãn phát hiện, mẫu không nêu mệnh đề cụ thể để dùng. [Lời giao](<../evidence/blobs/7b939838f16a9980573b054154c5ffdbeca93a5aa56f521329e5bec7641d0c2c>) · [Lời trả](<../evidence/blobs/ace1e7472a86755b0f09ec643d0458803faf097bc0bff79108bb999e45df5d72>)
- **B31 · Cấu hình và điều phối agent** · Ghi mục settings bị dừng ở tiêu đề, không hỗ trợ UI. [Lời giao](<../evidence/blobs/fabf52aee491b8a60a90f419226ef60591d1ed747bd6490e849635d51282f84e>) · [Lời trả](<../evidence/blobs/8e08545cbb23911bb9ebe14cb92f760bc5cfbd77b948edc36ac39d716b2a1370>)
- **B32 · Cấu hình và điều phối agent** · Chỉ là tiêu đề phát hiện, không có căn cứ nội dung cụ thể. [Lời giao](<../evidence/blobs/b0a201106c344b7ac264550d3a74accef0947f8a88f238bb5e1b8c3790fdfb38>) · [Lời trả](<../evidence/blobs/dca07f9e875408f1f7c684f8ba5bffa556df1c2f5b084937c98d708f25a0c341>)
- **B33 · Cấu hình và điều phối agent** · Xác nhận các khoảng đủ trong context nhưng không hỗ trợ mệnh đề UI nào. [Lời giao](<../evidence/blobs/1d146cbfdf8fbeb4ae84847f1bfe80ded63220bff1fa64ae51af3d87f64af0fe>) · [Lời trả](<../evidence/blobs/8f36244f12607f623cba3ccf4d35b49de2bf048cb0fe7ec833047fa63844bd3a>)
- **B34 · Cấu hình và điều phối agent** · Nội dung tập trung quyền và sandbox; trạng thái chờ cụ thể được lấy từ nguồn có ngữ cảnh prompt rõ hơn. [Lời giao](<../evidence/blobs/548afafb7c8134ba5dba070c85cfdb007a7f603b8594fdd7935614871e375ec1>) · [Lời trả](<../evidence/blobs/e50e538f1f6500ec29b6ad5e61ec92eca137c6fc1bfdd59922607896b5eb2ec4>)
- **B35 · Cấu hình và điều phối agent** · Nói về môi trường sandbox/cloud, không chứng minh OneCrew có màn duyệt hay trạng thái tương ứng. [Lời giao](<../evidence/blobs/a338562bb4376ef29fbbcff51f34ae198e94e3b3e655400d8c913e60144d4c90>) · [Lời trả](<../evidence/blobs/4f51474661c10d1a5c77fa4b6cbd2be30abf371a5b0b26f3930b0f459c32e9ea>)
- **B36 · Cấu hình và điều phối agent** · Chỉ là tiêu đề phát hiện về self-hosted environments, nằm ngoài quyết định UI. [Lời giao](<../evidence/blobs/9207951e61c492891daf51a50753f1f3c729b898d917f7e066560700df87ef48>) · [Lời trả](<../evidence/blobs/28a5805354f622dbcd4118b68b0b2bf9d6c795caba02612a1e9c49aee5c5343b>)
- **B37 · Cấu hình và điều phối agent** · Chỉ xác nhận độ đủ các khoảng, không có nội dung giao diện. [Lời giao](<../evidence/blobs/e1a0466905087b385fc3159cffc52ec09e13e1f85fe3d8816ea3597917c5d287>) · [Lời trả](<../evidence/blobs/9f4dd3704c137436af5b5aeddcdf6ab9be25d1eccaa11e62d12bf9e7431511f1>)
- **B38 · Cấu hình và điều phối agent** · Có ghi advisor nhưng mẫu không nêu cách advisor hoạt động; không thể dùng để khẳng định luồng advisor trên OneCrew. [Lời giao](<../evidence/blobs/4c8ee196bfe050e9737c1214a02a33e1594feda79a9eb12995c3d28a7484cf10>) · [Lời trả](<../evidence/blobs/1cacc9abd29d7c8e586ae4e13b93a38a1549b348476845fb014993e4cbdf47af>)
- **B39 · Cấu hình và điều phối agent** · Mô tả Code Mode thử nghiệm và cấu hình terminal, không hỗ trợ bố cục kết quả hoặc duyệt OneCrew. [Lời giao](<../evidence/blobs/4a294a35e8a9be41d6278086957041ae650d0ce7c26774bb1268adf2ae646a03>) · [Lời trả](<../evidence/blobs/a5f607462326b3b2562376af6e5a5e81ef6ea154b94b478b7a9acc645fc98e40>)
- **B40 · Cấu hình và điều phối agent** · Nói về status line và phím tắt Claude Code, không phải quyết định trang OneCrew. [Lời giao](<../evidence/blobs/1bad563504583ff9d7c0bbb386c26e8c92c652ea15294685f25ebb1f2c890e8d>) · [Lời trả](<../evidence/blobs/0cc4c2a992d7fdb451e943c6e29c69f5b71b2bf43207b9fd2988895025741661>)
- **B41 · Plugin và giao diện** · Chỉ nêu cách đánh mã dẫn chứng cho tài liệu plugin, không có mệnh đề sản phẩm. [Lời giao](<../evidence/blobs/1e519162f98cdcb95088b328e0682148df17c0cd336fcf87e2528609cac2eb73>) · [Lời trả](<../evidence/blobs/46f80592d948e7b80613e5cd1f0b61dbbd71cdefeccb94002cae946741ffc86f>)
- **B42 · Plugin và giao diện** · Cảnh báo phần interface bị thiếu; nội dung khả năng theo nền tảng được dùng từ đoạn interface có trích cụ thể hơn. [Lời giao](<../evidence/blobs/36b02ff3bd1602f4b7f864b228f06967e32c14df8b863b70814fa6319f286c3c>) · [Lời trả](<../evidence/blobs/8778ecd68306627b06e0de38bfe5f4ff74f082f7ecc198b71c52cb1d87c7ae4f>)
- **B44 · Plugin và giao diện** · Mô tả API mod và quyền truy cập rộng, nhưng không chứng minh UI OneCrew có thể truy vết các mắt xích đó. [Lời giao](<../evidence/blobs/c75d91d5f7a5f43972dce64fccbe6499f6c7357aa50d634a2938e5ac5210f317>) · [Lời trả](<../evidence/blobs/b12fabba2e951ed30d31e1cc4860753deb57813f93dbdddace6e7902e88d2cd1>)
- **B45 · Plugin và giao diện** · Nêu rõ tài liệu quản trị plugin là của Claude Code; không hỗ trợ khả năng plugin OneCrew. [Lời giao](<../evidence/blobs/e29a272b283252fbd33b43a597f910c34fdb5bc57ca2a262c9ff237145f77860>) · [Lời trả](<../evidence/blobs/882cbf943c64b2557d4e51604f4f9e5318a7d581b5e326f2a6f901a702daeff7>)
- **B46 · Plugin và giao diện** · Ghi thiếu batch còn lại, không có căn cứ UI cụ thể. [Lời giao](<../evidence/blobs/774775f855940d0a70af53e6650a875691ecf5e26c2e9c40bb25dcffd1a44dcb>) · [Lời trả](<../evidence/blobs/7b0239ca88bfaebd11a75f2186810a6f1e1c92d910473c9639602cab1963c01d>)
- **B47 · Plugin và giao diện** · Mẫu chỉ xác nhận phạm vi CLI và lệnh, không hỗ trợ luồng kết quả được chọn. [Lời giao](<../evidence/blobs/1f71298d3b148f044bba2801dbf21c9e6b48513650fe1f424a6c914fa78d09db>) · [Lời trả](<../evidence/blobs/14921cb353fe77cc5977a747f171aa0f7b7842b28b58fcc7cbacbf0385ddc5e6>)
- **B48 · Plugin và giao diện** · Chỉ ghi độ đầy đủ của hai khoảng, không có nội dung UI cần dùng. [Lời giao](<../evidence/blobs/090c8598fd30e2cbdf1845772aaff1c57732fb05c0b277cf9b7e4e94241d6f7d>) · [Lời trả](<../evidence/blobs/fce5d8b49006836fd4a33d86a2d631cf6a3614e9f282dfd25d468357a8e752c4>)
- **B49 · Plugin và giao diện** · Cảnh báo các khả năng là tham khảo Claude Code; các mệnh đề tham khảo trong đề xuất đã gắn rõ ngữ cảnh ở từng đoạn. [Lời giao](<../evidence/blobs/a02a9eb9095849f1ae66da3ea293edeffb2edb5d1788acd203b231902580dfed>) · [Lời trả](<../evidence/blobs/604d160833ba1af122ca269b96c4c09f82044cbce8b53e6be7760bd60891172b>)
- **B50 · Plugin và giao diện** · Nói về checkpoint và hooks, không xác nhận cấu trúc `/onecrew`. [Lời giao](<../evidence/blobs/b97e1c382ea32ea329045a6fa7321794176f36e35f083f0b13b863897eb2130d>) · [Lời trả](<../evidence/blobs/997bb3005111d99fb36d4b98b0040514067d5ca041d2731248058171d7fe0cb5>)
- **B51 · Plugin và giao diện** · Chỉ là nhãn phát hiện cho hooks/channels, không có nội dung phù hợp với UI. [Lời giao](<../evidence/blobs/3805710b78b82eca9ac94817f3421a98e1e44e6dd515aabc747f6da543e12dd9>) · [Lời trả](<../evidence/blobs/d40648330f4374133d59c5027b94442b7bdf4ebf8a9414dcc715fcf553b1f5a3>)
- **B52 · Plugin và giao diện** · Chỉ ghi số khoảng và mức đủ, không có mệnh đề UI. [Lời giao](<../evidence/blobs/df9e4762efd87d58e71df31e96fc0f1eb3db1ec4f055e36e2e81bee24cf912fc>) · [Lời trả](<../evidence/blobs/79cf6c59c25f421f9e649b1140737dd1309200202b62b7b49b815ab6ddc3e7cd>)
- **B53 · Quản trị và vận hành** · Mô tả chính sách quản trị rộng, nhưng không nêu trạng thái MCP bị chặn cụ thể như nguồn đã chọn. [Lời giao](<../evidence/blobs/b625877b529506a7f30b1930152fea08ce480e1849d4454417b02e5844318f1b>) · [Lời trả](<../evidence/blobs/f13f40e8181a95503a491ed40e7dde939bcccd4654212f507d52e644caff39a3>)
- **B55 · Quản trị và vận hành** · Chỉ tiêu đề bàn giao Administration và Resources; không hỗ trợ quyết định thiết kế. [Lời giao](<../evidence/blobs/1d232e426d4983d723dfac98843d5b1439937892c6c474a556d4774a7baa24d3>) · [Lời trả](<../evidence/blobs/4f5b10beda1944438e6d7895fb9d901a73451e39ee6c8be0f593318714fcba1b>)
- **B56 · Quản trị và vận hành** · Nói về nơi lưu token và lịch sử trong dev container, không chứng minh dữ liệu OneCrew được lưu hay liên kết. [Lời giao](<../evidence/blobs/4b7239e4135f79bb6b5ec9ac6613308e4fed8fb71bb3a3fd35951103cd721e59>) · [Lời trả](<../evidence/blobs/60fb588c05eb221535239b448685fb0f5660a8bd351f19e8f487bb37ffd15e74>)
- **B57 · Quản trị và vận hành** · Nêu thiếu nội dung cho phần lớn batch, không có căn cứ UI. [Lời giao](<../evidence/blobs/fea9c80bc1cbf4b439431665e649af795e0560a50f8bfd820bb1bf1a84a5d0eb>) · [Lời trả](<../evidence/blobs/249ff2f3ceb75f681f8a5f6bf8c72454b17ae9b938d01e8daf417c034529e5a0>)
- **B58 · Quản trị và vận hành** · Nêu thiếu các batch của tài liệu gateway, ngoài phạm vi UI. [Lời giao](<../evidence/blobs/7e400f0f006cf5df690897e54555cdc3f6aa3a2e8e7366a6ecf82decd34e327f>) · [Lời trả](<../evidence/blobs/01f1fe762b34fbd8317b3d96843bab3ca59e1bdc91982b5f7534025c2480c64a>)
- **B59 · Quản trị và vận hành** · Cảnh báo không suy ra cấu hình OneCrew từ tài liệu Claude; các sections đã giới hạn từng mệnh đề ở ngữ cảnh Claude Code. [Lời giao](<../evidence/blobs/55b4f2bd02c6345bfd631d473c2c72b40d888ed9d02eaa2b720968c6fb2dcda7>) · [Lời trả](<../evidence/blobs/924adb7a87cf1a6c7f7824a7f35847375e7769accd3e3cb675cdf053f3092da9>)
- **B60 · Quản trị và vận hành** · Mô tả OTel, quản trị và lưu giữ dữ liệu, không hỗ trợ cách trình bày việc giao. [Lời giao](<../evidence/blobs/c746ab418b2eba162338bf720a1db720d1dab71b6f7dd8e3506a1838d222c82a>) · [Lời trả](<../evidence/blobs/2b24e265761314820311f360dd2b4b73893397bf1a5f828d5ebc3e22857eeead>)
- **B61 · Quản trị và vận hành** · Chỉ là tiêu đề phát hiện communications/champion/legal, ngoài phạm vi. [Lời giao](<../evidence/blobs/d4315b1449fd6c5e60500aa6c572f3c69f9dd256862ff99ec1dd3ca272afb20e>) · [Lời trả](<../evidence/blobs/382d8db956f47e88ec691c963886d29582c35193d10b7fbd0aafa257b86a1883>)
- **B63 · Agent SDK** · Mẫu báo định dạng JSON lỗi và không kèm nội dung kiểm chứng được cho UI, nên loại khỏi căn cứ. [Lời giao](<../evidence/blobs/9958749f3441b82030146272b5a5dbed706183447ca4393d2acc5863a139febe>) · [Lời trả](<../evidence/blobs/fa186524cc47d709fe1086f401ebade37d05b26f8842a55a6191eaa285024004>)
- **B67 · Agent SDK** · Ghi preview V2 bị cắt, nên không dùng để suy rộng SDK hoặc trạng thái OneCrew. [Lời giao](<../evidence/blobs/e1b5ac27bd0b6236f892f058918a4e0f5978b5f450e5915925813c319081d170>) · [Lời trả](<../evidence/blobs/ef46085a97bb66ecf4da9cd825b3aad0295aa9624e9629c40a846307c49650a0>)
- **B68 · Agent SDK** · Chỉ xác nhận đủ theo phần văn bản batch, không có mệnh đề thiết kế liên quan. [Lời giao](<../evidence/blobs/435960f825d088624928f56247ec4b193f5f7e21b3bcb73c374345e2bb7e4e12>) · [Lời trả](<../evidence/blobs/2be2b4fd2069db8d2c03534585e40387c816bc639f0ba0803e1464542e6ff706>)

### Độ phủ theo sổ đọc

Đã nhận 68 bàn giao. Có 198/220 trang được xác nhận đủ mọi khoảng đã giao. Những trang còn thiếu xác nhận ở ít nhất một khoảng:

- agent-sdk/custom-tools.md
- agent-sdk/mcp.md
- agent-sdk/session-storage.md
- agent-sdk/streaming-output.md
- agent-sdk/streaming-vs-single-mode.md
- agent-sdk/structured-outputs.md
- agent-sdk/tool-search.md
- agent-sdk/typescript-v2-preview.md
- agent-sdk/typescript.md
- agent-sdk/user-input.md
- agent-view.md
- changelog.md
- checkpointing.md
- claude-apps-gateway-spend-limits.md
- communications-kit.md
- computer-use.md
- env-vars.md
- errors.md
- memory.md
- plugins/mods/interface.md
- self-hosted-environments-deploy.md
- tools-reference.md


# Đề xuất sau phần đọc bổ sung

## Kết quả đề xuất

Giữ phương án B và các giới hạn của báo cáo đã duyệt. Bổ sung hai cách ghi trạng thái trong CLI; đây là đề xuất UI OneCrew dựa trên dữ kiện Claude, không phải khẳng định lỗi hoặc năng lực hiện có của OneCrew.

Giữ thứ tự kết quả trước, rồi căn cứ và chi tiết lời giao, lời trả, phần đã dùng; chỉ nối nguồn khi có bản ghi liên kết.

Đã đối chiếu đủ 220/220 trang trong bộ tài liệu đã đóng gói. Giữ 68 bàn giao cũ. Trong 24 khoảng cần đọc bù trên 22 trang, các agent xác nhận đủ 22 khoảng. Hai khoảng còn lại được khép lại khi reviewer đọc toàn bộ hai trang tương ứng.

### Tách tiến độ gửi, nhận và duyệt

Khi có bản ghi tương ứng, phân biệt lời giao đã gửi, lời trả đã nhận và yêu cầu duyệt đang chờ; không suy ra đã nhận hoặc đã duyệt chỉ từ trạng thái gửi.

**DỮ LIỆU MINH HỌA** · “Đã gửi cho lead” · “Đã nhận lời trả” · “Chờ bạn duyệt kế hoạch”

Căn cứ. [errors.md, dòng 5139](<../corpus/errors.md#L5139>) · [Lời giao đọc bù](<../evidence/blobs/dc74761d054403bcb066282b391d3bc1889cae750f035372db9e41071e1a7a0e>) · [Lời trả của agent](<../evidence/blobs/f6aa00617ca2887a26f5f6b3fc72755a79596d47d13944897bba61378e3838e3>)
Căn cứ. [errors.md, dòng 5140](<../corpus/errors.md#L5140>) · [Lời giao đọc bù](<../evidence/blobs/dc74761d054403bcb066282b391d3bc1889cae750f035372db9e41071e1a7a0e>) · [Lời trả của agent](<../evidence/blobs/f6aa00617ca2887a26f5f6b3fc72755a79596d47d13944897bba61378e3838e3>)

### Phân biệt kết quả tạm và bản cuối

Nếu có stream từng phần, ghi rõ nội dung đang là tạm; chỉ gắn nhãn bản cuối sau khi nhận kết quả đã kiểm tra. Không hiện nội dung chưa xác thực như kết quả cuối.

**DỮ LIỆU MINH HỌA** · “Đang nhận kết quả · bản tạm” → “Kết quả cuối”

Căn cứ. [agent-sdk/streaming-output.md, dòng 82](<../corpus/agent-sdk/streaming-output.md#L82>) · [Lời giao đọc bù](<../evidence/blobs/83efc913e17f3c9b726828e74e166d4a85b13a076e8c5ac5661b6c6823ba1322>) · [Lời trả của agent](<../evidence/blobs/8dd5d3e3f34e317e73d418402acf8f57e5c3ea406f7e8a8b768bc0bc1c45d182>)
Căn cứ. [agent-sdk/streaming-output.md, dòng 327](<../corpus/agent-sdk/streaming-output.md#L327>) · [Lời giao đọc bù](<../evidence/blobs/83efc913e17f3c9b726828e74e166d4a85b13a076e8c5ac5661b6c6823ba1322>) · [Lời trả của agent](<../evidence/blobs/8dd5d3e3f34e317e73d418402acf8f57e5c3ea406f7e8a8b768bc0bc1c45d182>)

### Khi thiếu bằng chứng để duyệt

**DỮ LIỆU MINH HỌA** · “Chưa thể duyệt báo cáo. Lead đã ghi tổng 37 kiện, nhưng hồ sơ mới có phiếu A. Cần lời trả của agent phụ trách phiếu B và các dòng trên phiếu B dùng để tính tổng.”

### Cách kiểm đếm

Đã đối chiếu mã SHA-256 của danh mục nguồn, mọi đoạn từ dòng đầu đến dòng cuối và các biên giữa lô. Reviewer đã xác nhận đủ Communications kit từ dòng 1 đến 525 và TypeScript V2 preview từ dòng 1 đến 396. Hai kết quả này đã được đối chiếu với biên nhận đọc nguyên trang và hai lô nối tiếp. [Bảng đối chiếu 220 trang](<../ket-qua-ban-2/doc-bu/doi-chieu-hai-danh-muc.md>).

## Căn cứ của lần đọc bù

**Cấu hình và điều phối agent · DB2** · [Lời giao nguyên văn](<../evidence/blobs/dc74761d054403bcb066282b391d3bc1889cae750f035372db9e41071e1a7a0e>) · [Lời trả nguyên văn](<../evidence/blobs/f6aa00617ca2887a26f5f6b3fc72755a79596d47d13944897bba61378e3838e3>)

> Khoảng này tiếp tục danh mục lỗi và cảnh báo, bao gồm dữ liệu ví dụ, JSON/YAML, bảng, mã lệnh và phân biệt lỗi có thể Claude tự sửa với lỗi cần người vận hành can thiệp. Riêng các mục agent/team nêu rõ theo dõi gửi nhận thông điệp, trạng thái yêu cầu duyệt plan, quyền và lỗi hộp thư; các mục phiên nền mô tả khởi động lại, truy vết log và mất dữ liệu. Có thể tham khảo cách làm rõ trạng thái, nguyên nhân và hành động khôi phục cho OneCrew, nhưng không suy ra các cơ chế đó hiện có ở OneCrew.

Nguồn · [corpus/errors.md dòng 5139](<../corpus/errors.md#L5139>)

> * `Failed to write the plan approval request to the lead's inbox — plan not submitted; try again`: the teammate's plan never reached the lead, and the teammate stays in plan mode until a resubmission succeeds
**Cấu hình và điều phối agent · DB2** · [Lời giao nguyên văn](<../evidence/blobs/dc74761d054403bcb066282b391d3bc1889cae750f035372db9e41071e1a7a0e>) · [Lời trả nguyên văn](<../evidence/blobs/f6aa00617ca2887a26f5f6b3fc72755a79596d47d13944897bba61378e3838e3>)

> Khoảng này tiếp tục danh mục lỗi và cảnh báo, bao gồm dữ liệu ví dụ, JSON/YAML, bảng, mã lệnh và phân biệt lỗi có thể Claude tự sửa với lỗi cần người vận hành can thiệp. Riêng các mục agent/team nêu rõ theo dõi gửi nhận thông điệp, trạng thái yêu cầu duyệt plan, quyền và lỗi hộp thư; các mục phiên nền mô tả khởi động lại, truy vết log và mất dữ liệu. Có thể tham khảo cách làm rõ trạng thái, nguyên nhân và hành động khôi phục cho OneCrew, nhưng không suy ra các cơ chế đó hiện có ở OneCrew.

Nguồn · [corpus/errors.md dòng 5140](<../corpus/errors.md#L5140>)

> * `The permission request could not be delivered to the team lead (mailbox write failed)`: the teammate's permission request never reached the lead, so nobody approved the tool call
**Agent SDK · DB5** · [Lời giao nguyên văn](<../evidence/blobs/83efc913e17f3c9b726828e74e166d4a85b13a076e8c5ac5661b6c6823ba1322>) · [Lời trả nguyên văn](<../evidence/blobs/8dd5d3e3f34e317e73d418402acf8f57e5c3ea406f7e8a8b768bc0bc1c45d182>)

> Bật partial message streaming sẽ phát sự kiện thô, gồm delta văn bản và đầu vào tool; ứng dụng tự ghép nội dung, theo dõi trạng thái tool và xử lý stream bị ngắt. Đây là cơ sở SDK cho hiển thị tiến độ từng phần, không tự quy định cách OneCrew thiết kế giao diện.

Nguồn · [corpus/agent-sdk/streaming-output.md dòng 82](<../corpus/agent-sdk/streaming-output.md#L82>)

> Both contain raw Claude API events, not accumulated text. You need to extract and accumulate text deltas yourself.
**Agent SDK · DB5** · [Lời giao nguyên văn](<../evidence/blobs/83efc913e17f3c9b726828e74e166d4a85b13a076e8c5ac5661b6c6823ba1322>) · [Lời trả nguyên văn](<../evidence/blobs/8dd5d3e3f34e317e73d418402acf8f57e5c3ea406f7e8a8b768bc0bc1c45d182>)

> Bật partial message streaming sẽ phát sự kiện thô, gồm delta văn bản và đầu vào tool; ứng dụng tự ghép nội dung, theo dõi trạng thái tool và xử lý stream bị ngắt. Đây là cơ sở SDK cho hiển thị tiến độ từng phần, không tự quy định cách OneCrew thiết kế giao diện.

Nguồn · [corpus/agent-sdk/streaming-output.md dòng 327](<../corpus/agent-sdk/streaming-output.md#L327>)

> * **Structured output**: with partial messages enabled, the JSON streams as a tool call's unvalidated `input_json_delta` chunks, and only the validated result reaches the final `ResultMessage.structured_output`. [Recognize the StructuredOutput tool call](https://code.claude.com/docs/en/agent-sdk/structured-outputs.md#recognize-the-structuredoutput-tool-call) covers how that call appears in your stream.

## Các kết luận đã duyệt từ 68 bàn giao

**DỮ LIỆU MINH HỌA — trước:** “Sắp giao việc”, mục tiêu, phân công, hướng dẫn dự án, nút “Duyệt và bắt đầu”. **Sau:** “Kết quả việc giao”, trạng thái, kết quả, quyết định còn cần; tiếp đến căn cứ nối kết luận với lời giao, lời trả và phần được dùng. Đây là ví dụ trình bày, không phải dữ liệu đã xác nhận có trong OneCrew.

**Luồng cần thử trong cùng phiên Claude CLI.** Sau prompt, Claude trình CLAUDE.md và phần việc của từng agent. Advisor phản biện, rồi chủ việc duyệt qua /onecrew. Chỉ lúc đó mới bắt đầu chạy trong sandbox. Sau khi agent trả kết quả, mở lại /onecrew, đọc kết quả rồi mở một kết luận để kiểm tra ai đóng góp và đoạn nào được dùng.

## Điều đã biết trên lab Mac

- **Ảnh được mô tả lại:** màn đầu có nhiều mã nội bộ; màn “Lời trả của lead” từng hiện JSON. Đây là mô tả ảnh do người giao việc gửi, không phải kiểm tra giao diện trực tiếp trong lượt này.
- **Trích đoạn mã của phiên bản đã chụp:** `plugins/onecrew/hooks/register.tsx` có nhãn cho báo cáo tổng hợp, căn cứ kiểm tra, phân công và lời trả; mục “Trưởng nhóm đã sửa gì?”; lời giao và lời trả gốc; nguyên văn kỹ thuật; và thông báo rằng chưa đối chiếu được phản hồi với bản tài liệu cuối (dòng 457–459, 513, 579, 601, 619; SHA-256 được nêu trong hồ sơ).

Các bằng chứng này không xác nhận hành vi lúc chạy, dữ liệu nào thực sự được lưu, trải nghiệm của người dùng khác hay mức dễ dùng của giao diện đề xuất.

<a id="ket-luan-1"></a>
## Kết quả và quyết định của chủ việc

Trong tài liệu về tác vụ định kỳ, trạng thái kết thúc mô tả cách phiên dừng. Để biết việc giao có xong hay chưa, cần xem nội dung phiên. Tài liệu plugin liệt kê các thành phần hiển thị dùng được trong terminal, Desktop và VS Code, đồng thời chỉ rõ nơi hỗ trợ các thành phần khác. Với OneCrew, chọn màn đầu trả lời “đã làm ra gì?” và “tôi cần quyết định gì?”. Thứ tự này xuất phát từ yêu cầu của chủ việc. Cần thử trên bản CLI của lab.

[Xem agent và căn cứ cho kết luận này](#can-cu-1)

<a id="ket-luan-2"></a>
## Duyệt kế hoạch trước khi chạy

**Nhận định từ nguồn:** tài liệu Claude Code về Plan mode mô tả việc đọc tệp, đề xuất kế hoạch và chờ người dùng chấp thuận trước khi sửa; tài liệu cũng nói CLAUDE.md là ngữ cảnh, không phải cấu hình được cưỡng chế. **Suy luận thiết kế:** giao diện xem trước nên cho đọc hướng dẫn và phân công, rồi trình bày cách duyệt trước khi chạy; đây là luồng đề xuất dựa trên tài liệu Claude Code, chưa chứng minh OneCrew có nó.

[Xem agent và căn cứ cho kết luận này](#can-cu-2)

<a id="ket-luan-3"></a>
## Khi cần người dùng trả lời

**Nhận định từ nguồn:** tài liệu changelog Claude Code ghi “Needs input” trong ngữ cảnh phiên chờ sandbox, MCP-input hoặc managed-settings prompt; tài liệu Claude Projects nói thread chờ approval thì đợi trả lời trong thread đó. Một tài liệu khác mô tả dialog hết hạn mặc định sau năm phút và tin nhắn bị bỏ. **Suy luận thiết kế:** phân biệt phiên đang chờ người dùng với dialog tin nhắn hết hạn; không dùng tin hết hạn làm bằng chứng về tiến độ hay trạng thái phiên OneCrew.

[Xem agent và căn cứ cho kết luận này](#can-cu-3)

<a id="ket-luan-4"></a>
## Khi một agent dừng vì lỗi

Theo hướng dẫn lỗi của Claude Code, một yêu cầu API có thể thất bại hẳn và khiến agent dừng giữa chừng. Từ phiên bản 2.1.199 có thông báo lỗi được mô tả trong tài liệu; ở bản cũ hơn, Claude nhận chuỗi lỗi như thể đó là kết quả của agent. Trong ví dụ Agent SDK về tìm công cụ, một lượt query đơn có thể trả kết quả lỗi rồi ném ngoại lệ. Đề xuất cho OneCrew là hiện agent nào dừng, việc gì đã trả về và việc gì còn thiếu. Chỉ hiện nguyên nhân khi bản ghi thực thi cho biết nguyên nhân.

[Xem agent và căn cứ cho kết luận này](#can-cu-4)

<a id="ket-luan-5"></a>
## Từ kết luận về lời giao và phần được dùng

**Nhận định từ nguồn:** tài liệu Agent SDK mô tả transcript phiên có prompt, lời gọi công cụ, kết quả và phản hồi; transcript được mirror qua `SessionStore` không bao gồm CLAUDE.md hay artifact trong thư mục làm việc. Tài liệu TypeScript SDK còn nêu cách ghép message với task event theo `agent_id` trong tình huống subagent được tiếp tục. **Suy luận thiết kế:** chỉ nối kết luận tới lời giao, lời trả và phần được dùng khi dữ liệu OneCrew lưu và liên kết được các phần đó; transcript đơn lẻ không chứng minh đầy đủ mắt xích. Trong SDK, một thông điệp con cũng có thể mang dấu tham chiếu tới lời gọi của agent cha. Đó là quan hệ gọi agent; để chứng minh một đoạn đã được dùng, OneCrew còn cần lưu vị trí của đoạn trong kết quả.

[Xem agent và căn cứ cho kết luận này](#can-cu-5)

<a id="ket-luan-6"></a>
## Khi nguyên nhân bị chặn chưa hiển thị

**Nhận định từ nguồn:** tài liệu quản trị Claude Code về managed MCP cảnh báo máy chủ bị chính sách chặn có thể biến mất mà không nêu lý do và khuyên báo cho người dùng khi triển khai hạn chế. **Suy luận thiết kế:** nếu OneCrew có trạng thái bị chặn, giao diện nên cho biết nguyên nhân khi dữ liệu cho phép; nguồn này nói về quản trị MCP của Claude Code, không xác nhận OneCrew có chính sách hay tín hiệu như vậy.

[Xem agent và căn cứ cho kết luận này](#can-cu-6)

## Năm nhóm đọc đã đóng góp gì?

- **Trải nghiệm người dùng** · 19 bàn giao. [Khi cần người dùng trả lời](#ket-luan-3), [Duyệt kế hoạch trước khi chạy](#ket-luan-2), [Kết quả và quyết định của chủ việc](#ket-luan-1).
- **Cấu hình và điều phối agent** · 21 bàn giao. [Khi cần người dùng trả lời](#ket-luan-3), [Khi một agent dừng vì lỗi](#ket-luan-4).
- **Plugin và giao diện** · 12 bàn giao. [Kết quả và quyết định của chủ việc](#ket-luan-1).
- **Quản trị và vận hành** · 9 bàn giao. [Khi nguyên nhân bị chặn chưa hiển thị](#ket-luan-6).
- **Agent SDK** · 7 bàn giao. [Từ kết luận về lời giao và phần được dùng](#ket-luan-5), [Khi một agent dừng vì lỗi](#ket-luan-4).

## Phụ lục đối chiếu

Mỗi mục nối đoạn trả lời đã lưu với dòng tài liệu mà agent chọn và kết luận sử dụng nó. Các đường dẫn tệp mở bản gốc trong lab.

<a id="can-cu-1"></a>
### Căn cứ cho “Kết quả và quyết định của chủ việc”

**Trải nghiệm người dùng · B14** · [Lời giao](<../evidence/blobs/ac12557f960dcddba19d6042dcc89f7b5a90d7ef38a9918a7fff998394368208>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/e3feeff8441bb4edf30f7eaa3257df053d4bdf7a9ae0576a25fc76b4ed2ec547>)

> - **Xem kết quả:** cloud có Changes/diff sau khi đẩy thay đổi; diff có thể chưa hiện sửa đổi chưa commit/push. Tác vụ định kỳ mở mỗi lượt chạy thành phiên để xem transcript, sửa đổi, tạo PR; nhãn thành công chỉ cho biết phiên không báo lỗi, không xác nhận mục tiêu prompt đã hoàn thành. (claude-code-on-the-web.md, “Review changes” và “Troubleshoot a missing file in the diff view”; routines.md, “View and interact with runs”.)

Nguồn · [routines.md, dòng 347](<../corpus/routines.md>) · [Trang tài liệu](https://code.claude.com/docs/en/routines.md)

> These outcomes say how the session ended, not whether Claude completed the work your prompt describes, so open the run and read its transcript to see what happened.

**Plugin và giao diện · B43** · [Lời giao](<../evidence/blobs/1e195e82b290ad76a082b28e2a260f110950216f44c9fa1ba4baeaf271e6c2db>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/efe5ab2e1e3cf4b7616a4305af656c4f59596bd2ea9dedd75721e0a6bb712a6b>)

> - **Giao diện**: mod có thể vẽ pane, band trên prompt, hàng transcript, toast/status/log và can thiệp một số render site. Cây giao diện dùng `Box`, `Text`, `Button`, `Input`, `Select`, `Markdown`, `Link`, `Code` và các phần tử khác; nơi vẽ và phần tử được hỗ trợ khác nhau theo terminal, Desktop, VS Code. `AskUserQuestion` không thể bị thay thế. (interface.md mục “Pick where to draw”, “Build a tree from elements”; gallery.md các mục phần tử).

Nguồn · [plugins/mods/interface.md, dòng 216](<../corpus/plugins/mods/interface.md>) · [Trang tài liệu](https://code.claude.com/docs/en/plugins/mods/interface.md)

> `Pane`, `AbovePrompt`, `AskUserQuestion`, `Spinner`, `UserMessage`, `AssistantMessage`, and the tool call sites work in the terminal, the Desktop app, and the VS Code extension. The [render sites table](https://code.claude.com/docs/en/plugins/mods/reference.md#render-sites) lists where each of the others is raised. To change the bubbles and font of messages in the Desktop app without a `ui.render` hook, [style the messages with a theme](#style-messages-in-the-desktop-app).


<a id="can-cu-2"></a>
### Căn cứ cho “Duyệt kế hoạch trước khi chạy”

**Trải nghiệm người dùng · B11** · [Lời giao](<../evidence/blobs/0d3ed2351c927667a9b9200a0d6cbf594e2e9a36863b011ba79a6b7baaa853f2>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/2f2ad0ea39b859c7360d1ec34149f8ac4e8289dc12cca663bd7fa6ee6ab4bb36>)
[Lời giao bổ sung](<../evidence/blobs/7bc05c352ac6d1a1da110785f37bceabf1db56e8fbeb49b9df566821e400f980>)

> - `corpus/common-workflows.md`, mục “Plan before editing” (dòng 471–479), nói plan mode đọc tệp và đề xuất kế hoạch, không sửa cho tới khi người dùng chấp thuận. `corpus/prompt-library.md`, dòng 68, nói plan mode cho thấy danh sách tệp trước khi chỉnh sửa ở các thay đổi lớn hoặc rủi ro cao. Đây là hai mô tả của Claude Code; phạm vi áp dụng và chi tiết luồng duyệt thuộc tài liệu được dẫn liên kết.

Nguồn · [common-workflows.md, dòng 473](<../corpus/common-workflows.md>) · [Trang tài liệu](https://code.claude.com/docs/en/common-workflows.md)

> Claude reads files and proposes a plan but makes no edits until you approve.

**Trải nghiệm người dùng · B11** · [Lời giao](<../evidence/blobs/0d3ed2351c927667a9b9200a0d6cbf594e2e9a36863b011ba79a6b7baaa853f2>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/2f2ad0ea39b859c7360d1ec34149f8ac4e8289dc12cca663bd7fa6ee6ab4bb36>)
[Lời giao bổ sung](<../evidence/blobs/7bc05c352ac6d1a1da110785f37bceabf1db56e8fbeb49b9df566821e400f980>)

> - `corpus/memory.md`, dòng 36, 82–96 và 586–598, nói CLAUDE.md là ngữ cảnh chứ không phải cấu hình cưỡng chế; hook hoặc quy tắc quyền phù hợp hơn khi cần thực thi bắt buộc. Đây là tài liệu về hướng dẫn và cấu hình phiên, không trực tiếp mô tả hành trình bắt đầu sản phẩm.

Nguồn · [memory.md, dòng 36](<../corpus/memory.md>) · [Trang tài liệu](https://code.claude.com/docs/en/memory.md)

> Claude treats CLAUDE.md files and auto memory as context. They aren't enforced configuration.


<a id="can-cu-3"></a>
### Căn cứ cho “Khi cần người dùng trả lời”

**Trải nghiệm người dùng · B07** · [Lời giao](<../evidence/blobs/e8731724cebefa333a4c7b82459cd0db4c799cd8cb93566184d0a27bd19a42a1>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/a01ecda828b50e3aad95228e775f18f53329b747a381ddd383aabeff80d6cbf1>)
[Lời giao bổ sung](<../evidence/blobs/496d64d4b6c084a1bd83bafd6459ed5d3e005ec1642248146e160e16e1a7f68a>)

> Tài liệu trực tiếp mô tả nhiều bề mặt: terminal và giao diện tác vụ `claude agents`/`/tasks`; VS Code; Remote Control qua web và mobile; cùng các lệnh cấu hình và quyền như `/config` và `/permissions`. Ví dụ, `/permissions` có thể mở khi Claude đang làm việc, và thay đổi áp dụng cho phần còn lại của lượt hiện tại (dòng 8177). Agent view hiển thị trạng thái “Needs input” khi phiên chờ một số loại prompt (8905), và có thể giữ yêu cầu “needs input” trong agent view khi không có client gắn vào (8769). Các ghi chú cũng nêu những sửa lỗi liên quan tới trạng thái chờ, phản hồi và tiến độ background task trên web/mobile (9223, 9232).

Nguồn · [changelog.md, dòng 8905](<../corpus/changelog.md>) · [Trang tài liệu](https://code.claude.com/docs/en/changelog.md)

> Changed agent view / `claude agents --json`: sessions waiting on a sandbox, MCP-input, or managed-settings prompt now show as "Needs input" instead of "Working"

**Trải nghiệm người dùng · B12** · [Lời giao](<../evidence/blobs/06aa80a3f4d50ff35b48fbcf0c82183754807958994c7f1386af64d27cea4f23>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/504927badb14de4168e66001e18fe718f7e8bf83ad29967bc37f982609d9d970>)

> - `corpus/claude-projects.md`, Work in a project/Review a thread/Overview/Unblock a thread waiting on approval: coordinator phân luồng công việc sang threads; Overview nhóm theo trạng thái, gồm chờ người dùng và sẵn sàng review. Cần mở đúng thread để xem kết quả, trả lời prompt quyền hoặc dừng thread. Nếu thread chờ duyệt, trả lời trong thread; nhắn coordinator không giải phóng nó. (dòng 1–638)

Nguồn · [claude-projects.md, dòng 277](<../corpus/claude-projects.md>) · [Trang tài liệu](https://code.claude.com/docs/en/claude-projects.md)

> When a thread needs your approval, the prompt is inside that thread and the thread waits until you answer it there.

**Cấu hình và điều phối agent · B21** · [Lời giao](<../evidence/blobs/c54e08e846cf96619efaf56f7cba86b6a99faabab619aeb94f7ecaee9476c3d3>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/b0383bf9348dae38f52f7e23edeb9e795a84300c25f4ef530d630173075b2d05>)

> - `cross-session-messaging.md`, mục “Control inbound messages”: `crossSessionInbound` có `accept`, `hold`, `refuse`. Mặc định việc giao/giữ tin còn phụ thuộc lớp permission mode của hai session; khi cần duyệt trong terminal có thể có dialog với hạn mặc định năm phút. Cấu hình `isolatePeerMachines=true` buộc duyệt trước khi gửi tin ra máy khác, kể cả bypass mode. (dòng 196–219, 275–283)

Nguồn · [cross-session-messaging.md, dòng 217](<../corpus/cross-session-messaging.md>) · [Trang tài liệu](https://code.claude.com/docs/en/cross-session-messaging.md)

> * When the dialog stays unanswered past the [`dialogExpiry`](https://code.claude.com/docs/en/settings-reference#dialogexpiry) deadline, Claude Code closes it and drops the message. The deadline defaults to five minutes.


<a id="can-cu-4"></a>
### Căn cứ cho “Khi một agent dừng vì lỗi”

**Cấu hình và điều phối agent · B27** · [Lời giao](<../evidence/blobs/be78b4959f43b3259aef5cc05b6fa5ea101dd85e96f4f93c98dad2acccf8e095>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/9bb909f3f8ba629b3a4977f6fc17095ef58b73c238bc26c252c282defb93504f>)

> - Lỗi API ở subagent có thể làm agent dừng trước khi hoàn tất; hướng dẫn là xử lý lỗi gốc rồi yêu cầu thử lại hoặc resume subagent. [corpus/errors.md:983] [corpus/errors.md:992]

Nguồn · [errors.md, dòng 983](<../corpus/errors.md>) · [Trang tài liệu](https://code.claude.com/docs/en/errors.md)

> A [subagent](https://code.claude.com/docs/en/sub-agents.md)'s API request failed terminally, for example because a usage limit was reached or retries for a server error ran out, so the subagent stopped before finishing its task. This message requires Claude Code v2.1.199 or later; before then the API error text was returned to Claude as if it were the subagent's result.

**Agent SDK · B64** · [Lời giao](<../evidence/blobs/0bc0d7e3f11829a41d8940a403680b571ec688465f5f00cd52fd146390bcc42b>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/71ca3ac72fe5bc434120102e325c55dbe7c2eb91d59512599aebf18c7d2b923f>)

> - **Tình trạng lỗi/bị chặn:** lỗi API có thể kết thúc agent con mà không được trả như kết quả agent. Giới hạn concurrency/budget có thể từ chối spawn, dừng agent nền hoặc kết thúc query với subtype lỗi; lỗi trong single-shot query có thể được ném sau khi đã phát result lỗi. (subagents.md, “What subagents inherit”, “Cap subagent depth, concurrency, and spend”; tool-search.md, dòng 128)

Nguồn · [agent-sdk/tool-search.md, dòng 128](<../corpus/agent-sdk/tool-search.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/tool-search.md)

> Because this is a single-shot `query()` call, the SDK raises after yielding an error result, so the example wraps the loop in a try block. To see why a run failed, check the result message's `subtype`, such as `error_during_execution`, inside the loop. For more on result messages, see [Handle the result](https://code.claude.com/docs/en/agent-sdk/agent-loop.md#handle-the-result).


<a id="can-cu-5"></a>
### Căn cứ cho “Từ kết luận về lời giao và phần được dùng”

**Agent SDK · B62** · [Lời giao](<../evidence/blobs/8ec375570d46511849c348fc4545bb77391aef26c145c81d89f4903264b2d21a>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/b8f59fb6bfc8f622b87d29b71c373b605eed85f71c2c5378f7007f1fbb013cd3>)

> - **Phiên:** transcript lưu prompt, lời gọi công cụ, kết quả công cụ và phản hồi; mặc định ghi JSONL trên máy. `continue` nối phiên gần nhất; `resume` chọn bằng session ID; `fork` tạo lịch sử mới dựa trên bản sao lịch sử cũ. Phiên giữ lịch sử hội thoại, không snapshot hay hoàn tác filesystem. Có thể lưu transcript qua `SessionStore` để resume trên host khác; SDK vẫn ghi cục bộ trước khi mirror, và lưu trữ ngoài cần đúng working directory. [sessions.md:9, :38, :41; session-storage.md:7, :87, :266]

Nguồn · [agent-sdk/sessions.md, dòng 9](<../corpus/agent-sdk/sessions.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/sessions.md)

> A session is the conversation history the SDK accumulates while your agent works. It contains your prompt, every tool call the agent made, every tool result, and every response. The SDK writes it to disk automatically so you can return to it later.

**Agent SDK · B64** · [Lời giao](<../evidence/blobs/0bc0d7e3f11829a41d8940a403680b571ec688465f5f00cd52fd146390bcc42b>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/71ca3ac72fe5bc434120102e325c55dbe7c2eb91d59512599aebf18c7d2b923f>)

> - **Lời giao và lời trả của agent:** SDK cho phép định nghĩa subagent qua `agents`; agent nhận lời giao qua prompt của công cụ Agent. Có thể nhận diện lời gọi qua block `tool_use` và nhận diện tin nhắn phát sinh trong agent qua `parent_tool_use_id`; TypeScript còn có `agent_id`. Mặc định agent chạy nền, báo trạng thái `async_launched`, và kết quả có thể về ở lượt sau. Agent con không kế thừa lịch sử hội thoại của cha, trừ trường hợp fork; cha nhận báo cáo cuối. (subagents.md, mục “What subagents inherit”, “Choose whether Claude waits…”, “Detect subagent invocation”)

Nguồn · [agent-sdk/subagents.md, dòng 324](<../corpus/agent-sdk/subagents.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/subagents.md)

> Messages from within a subagent's context include a `parent_tool_use_id` field. In TypeScript, each assistant and user message a subagent produces also carries [`agent_id`](https://code.claude.com/docs/en/agent-sdk/typescript#sdkassistantmessage): the `task_id` of that subagent's [task events](https://code.claude.com/docs/en/agent-sdk/typescript.md#sdktaskstartedmessage). `agent_id` stays the same when you [resume the subagent](#resume-subagents). `agent_id` requires TypeScript Agent SDK v0.3.292 or later.

**Agent SDK · B65** · [Lời giao](<../evidence/blobs/c4b9fba218a34caa11f036079efe6a06cf82c4dd09d2f8eb64b1e2f963900cfe>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/29057812e3e70fb8ed5d9175dec587201722223b79a0fff1a281374ee3b5fb26>)

> - SDK chạy Claude Code CLI thành subprocess; mỗi session có process và transcript riêng. Transcript và tệp làm việc mặc định ở đĩa cục bộ nên mất khi container khởi động lại/scale-down. `SessionStore` có thể mirror transcript để resume; không lưu `CLAUDE.md` hay artifact thư mục làm việc, và lỗi mirror phát thông điệp `mirror_error` nhưng query vẫn tiếp tục. [hosting.md, The subprocess model / State that lives on local disk / Session and state persistence](#)

Nguồn · [agent-sdk/hosting.md, dòng 220](<../corpus/agent-sdk/hosting.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/hosting.md)

> * **Transcripts only**: `SessionStore` mirrors transcripts, not `CLAUDE.md` memory files or other working-directory artifacts. Mount a shared volume or sync those separately.

**Agent SDK · B66** · [Lời giao](<../evidence/blobs/d42c038139cec2fea18a6c20b63fd3be4dc0829bbd9b61244d27306581ac198a>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/c9c654738f18bca88df89c7e0da25b58feb8d436db10314614d24fc0ceab99e0>)

> - Nội dung subagent có thể gắn với sự kiện tác vụ qua `agent_id`; `parent_tool_use_id` liên hệ thông điệp với lời gọi Agent/Skill đã khởi chạy nó. Khi subagent được tiếp tục, ghép theo `agent_id`, vì ID lời gọi tác vụ có thể đổi. Mặc định không chuyển tiếp văn bản và suy nghĩ của subagent foreground; `forwardSubagentText` bật bản ghi lồng nhau. (typescript.md, mục `getSessionMessages()`, `SDKAssistantMessage`; dòng 358, 1759, 566)

Nguồn · [agent-sdk/typescript.md, dòng 1759](<../corpus/agent-sdk/typescript.md>) · [Trang tài liệu](https://code.claude.com/docs/en/agent-sdk/typescript.md)

> Match a subagent's messages to its task events on `agent_id` rather than pairing a message's `parent_tool_use_id` with a task event's `tool_use_id`. When a tool call resumes the subagent, the task events carry that call's `tool_use_id`, while the messages keep the `parent_tool_use_id` of the tool call that first started the subagent, so the two no longer match.


<a id="can-cu-6"></a>
### Căn cứ cho “Khi nguyên nhân bị chặn chưa hiển thị”

**Quản trị và vận hành · B54** · [Lời giao](<../evidence/blobs/f9b2dcf5652bfe17067bfcd158ddfb8e2f72091b9c8744d619c426c82beeded8>) · [Lời trả dùng để đối chiếu](<../evidence/blobs/bda7d8233575d75b261d8b15e0987b19b02d7b72f72984fcd8427077a5437f83>)

> - `corpus/managed-mcp.md` dòng 1–564: đủ. MCP mặc định cho phép kết nối máy chủ tùy chọn; quản trị viên có thể cấm, triển khai danh sách cố định hoặc lọc bằng allowlist/denylist (dòng 9, 28–39). `managed-mcp.json` cần triển khai trên thiết bị, không phân phối qua cài đặt máy chủ; máy chủ được cung cấp qua `managedMcpServers` có thể đi cùng máy chủ người dùng cấu hình (dòng 58–68, 162). Máy chủ cung cấp có thể chứa header mà người đọc cài đặt nhìn thấy; không nên đặt thông tin xác thực cá nhân trong tệp dùng chung (dòng 97, 184). Một số máy chủ bị chính sách chặn có thể biến mất mà không báo rõ lý do (dòng 534–537). Giám sát tên máy chủ/công cụ MCP có thể cấu hình qua OpenTelemetry (dòng 539–541).

Nguồn · [managed-mcp.md, dòng 537](<../corpus/managed-mcp.md>) · [Trang tài liệu](https://code.claude.com/docs/en/managed-mcp.md)

> When a server silently disappears, the user gets no signal that policy is the reason, so tell affected users which servers are blocked when you roll out a new restriction.

## Những bàn giao còn lại

Các lô sau vẫn nằm trong sổ đọc. Trưởng nhóm ghi lý do không lấy chúng làm căn cứ cho sáu kết luận trên.

- **B01 · Trải nghiệm người dùng** · Chỉ nói nhóm Getting started và không có nội dung mẫu hỗ trợ quyết định `/onecrew`; nhận định về plan được hỗ trợ trực tiếp hơn bởi nội dung cụ thể trong bàn giao về common workflows. [Lời giao](<../evidence/blobs/064e603a9480ddb4032851e0110e4e878b2cf646fdecd968fe28d46491562298>) · [Lời trả](<../evidence/blobs/24bee65591ced7df001a46ca9c9e832df042b31cfe0d32cdd25451b908e67d9b>)
- **B02 · Trải nghiệm người dùng** · Chỉ ghi khoảng changelog đã nhận, nên không hỗ trợ lựa chọn bố cục hoặc cách biểu diễn trạng thái. [Lời giao](<../evidence/blobs/0e7dc8b1fe8114d4f8773ac4f9e577deb01d0eba5ccd57e3a87c0b97a8f02811>) · [Lời trả](<../evidence/blobs/4b18adee2dadab1eaa254f625d6584b25e05a554fc78b885676207e656bed1fc>)
- **B03 · Trải nghiệm người dùng** · Chỉ xác nhận tính liền mạch của một khoảng changelog, không có mệnh đề giao diện cần đưa vào đề xuất. [Lời giao](<../evidence/blobs/d1a0714c0296c4f19d426715b94104504074cb7fb4c43d5df9193b8979b5f423>) · [Lời trả](<../evidence/blobs/ffb08893ea84003e61ad56c900db4406315f2d4d28febeef698e6bba77dc34f8>)
- **B04 · Trải nghiệm người dùng** · Nêu giới hạn changelog là tài liệu kỹ thuật chứ không phải hướng dẫn; giới hạn tương tự được nói cụ thể hơn trong các bàn giao có nội dung trực tiếp về trạng thái. [Lời giao](<../evidence/blobs/4c90150177641f9029976515fb247191266796242663c05f012422dd0dd99330>) · [Lời trả](<../evidence/blobs/3596a2a025049ebbbb57f031df8e405684a08097a09e18bf340614faa075cd18>)
- **B05 · Trải nghiệm người dùng** · Chỉ phân loại changelog Claude Code và không có bằng chứng về giao diện OneCrew. [Lời giao](<../evidence/blobs/1699fec5971bacf38a816c5114a02d10a2aae7b2b7d6f523bd5053f54d190f68>) · [Lời trả](<../evidence/blobs/a91d7e123fdb2b230bbc223dcaf23a76e651d48e90f79cb2dcf256fb394ea9b4>)
- **B06 · Trải nghiệm người dùng** · Nêu giới hạn trải nghiệm hiện hành từ ghi chú phiên bản; các sections chỉ dùng các mệnh đề cụ thể có căn cứ runtime hơn. [Lời giao](<../evidence/blobs/afe801c675c901b90caf3ba56888fba2a68263c1e0180f938c8193695822432e>) · [Lời trả](<../evidence/blobs/f8e0c4183f6226bb8bc00e345c5cd1891f0a13a9938e8c08af67b0dd7f9f9de4>)
- **B08 · Trải nghiệm người dùng** · Không xác nhận được độ phủ khoảng dòng nên không dùng làm bằng chứng cho số coverage đã được giao trong dữ liệu tổng hợp. [Lời giao](<../evidence/blobs/7dd515620e3729d2c779a955a20345b76810630f466fcedfeef732d5b68cc1c1>) · [Lời trả](<../evidence/blobs/561dbce957098504293d42ae803d76c232183b12b6b7c7e64bdf035888b53441>)
- **B09 · Trải nghiệm người dùng** · Liệt kê nhiều bề mặt Claude Code nhưng không hỗ trợ trực tiếp lựa chọn trang kết quả OneCrew; khác biệt nền tảng đã được nêu từ nguồn plugin mod cụ thể hơn. [Lời giao](<../evidence/blobs/6d3211c56c7a4f71a0a2bba2b9dced1d5fffacbf4ee308fcbd48262955f3174b>) · [Lời trả](<../evidence/blobs/3fbe972e1d9b285153af1ea1fc579bb5a70220fd75c18aabe3a0e4424fcfe676>)
- **B10 · Trải nghiệm người dùng** · Chỉ xác nhận các khoảng được đưa vào context và không hỗ trợ đề xuất UI cụ thể. [Lời giao](<../evidence/blobs/043f51f920db03206ae8e684c3272883666b883ab9e00022c400a1e1b809514c>) · [Lời trả](<../evidence/blobs/fa16380e8accafcf439d9463e09721a4816467a58470f41d0bf3a0afb8818ee4>)
- **B13 · Trải nghiệm người dùng** · Chỉ cho phép rút gợi ý đối chiếu Claude Code/Tag, nên không thêm mệnh đề UI ngoài các nguồn trực tiếp đã chọn. [Lời giao](<../evidence/blobs/b648c49787102e36a28b92eaf5f505d54c1d6aad5ee606bff0e93adfd6e1338e>) · [Lời trả](<../evidence/blobs/1646239b8daf0d71725df269281e399310e4055750a2cd966a5b06877a0a5e14>)
- **B15 · Trải nghiệm người dùng** · Chỉ ghi đã đọc hết một khoảng Desktop, không có mệnh đề thiết kế cần dùng. [Lời giao](<../evidence/blobs/b91cde730940d93e58c2dd396238067a0763935f8bf16fab138e233858c687f4>) · [Lời trả](<../evidence/blobs/9c1975321826e8fbb19d48595776d9d148d80ba92ee7173691c753c757486f62>)
- **B16 · Trải nghiệm người dùng** · Liệt kê nhiều bề mặt Claude Code nhưng không trực tiếp quyết định bố cục `/onecrew`; sự khác biệt nền tảng cần thiết đã được giữ ở phần mod. [Lời giao](<../evidence/blobs/682ccc9136fcdae150aac9d940e053be5d8fd7190ae211b78a5496c0aea0512c>) · [Lời trả](<../evidence/blobs/182b0c1df6914283c7f97634c148c4a52183eb522c1a99fed6fb532cdf90c8f3>)
- **B17 · Trải nghiệm người dùng** · Mô tả check run của Code Review, nằm ngoài trạng thái và luồng UI được đề xuất. [Lời giao](<../evidence/blobs/ecfee61d06b8488b6ad2b683d028e1995d8a01fdb7e5d11c7e591390595a3546>) · [Lời trả](<../evidence/blobs/df1459287bce7d06ab08a808a6c5ce32a54c56103013231c5e403727593dbdd6>)
- **B18 · Trải nghiệm người dùng** · Nói về lệnh review và chi phí pull request, không liên quan kết quả việc giao OneCrew. [Lời giao](<../evidence/blobs/cd4b41aae93c20085297d0702ef8d5584a33be433374e92cec0b674dfe5a5194>) · [Lời trả](<../evidence/blobs/16cfa117fd27b01b4bda8f8fb7190a24d6fb7370343143d99b616bc5edb882db>)
- **B19 · Trải nghiệm người dùng** · Nói về tự động hóa CI, ngoài phạm vi quyết định trang cho người giao việc. [Lời giao](<../evidence/blobs/3d837ffacaf7c11daf8093c48bd760905a95d89f8b73d6365a4b87a3340c89a1>) · [Lời trả](<../evidence/blobs/1bcfa5c4b42372d6668cfb5186753f96dbedaaad3877380110eeddb18c7b91aa>)
- **B20 · Cấu hình và điều phối agent** · Bàn giao có cảnh báo khoảng agent-view chỉ là mục lục; dùng trích dẫn changelog có nội dung trạng thái trực tiếp để tránh suy diễn từ chỉ mục. [Lời giao](<../evidence/blobs/71a62e73e4faf4351ec8e8332067b475fe8fd6b8ee169e4a2b17253b7716b0e4>) · [Lời trả](<../evidence/blobs/12794ce83f09e696f76538eb1777c37302df38e8eeef533be15b7b0955e9a290>)
- **B22 · Cấu hình và điều phối agent** · Chỉ giới hạn kết quả vào phần được cung cấp, không có mệnh đề riêng hỗ trợ UI. [Lời giao](<../evidence/blobs/ab1931e47731a2a6dfbf2ef974c3c87581252a3fe8cae79dd77efd40060905bf>) · [Lời trả](<../evidence/blobs/28ee16837924670a6079b88b457821571e34be2d1873ae825675cc11a32276ae>)
- **B23 · Cấu hình và điều phối agent** · Không xác nhận hết phạm vi batch và không cung cấp căn cứ trực tiếp cho sáu chủ đề UI. [Lời giao](<../evidence/blobs/b578a4fd6bec7c089a43dc42e8297dc494819eb3766c3262b714edd58a275f82>) · [Lời trả](<../evidence/blobs/0bf01fe04349610caf829d718024cb3a26e9be71e46a2539af3674639c3ef6cf>)
- **B24 · Cấu hình và điều phối agent** · Mô tả khả năng Skills của Claude Code, không cho biết OneCrew lưu hoặc hiển thị dữ liệu nào. [Lời giao](<../evidence/blobs/a2130ff9d711651a6ad024c2c2fb7776bccd5a733e875d6f75ca917dd64e250e>) · [Lời trả](<../evidence/blobs/b470119d8ba711ff3c645495d21fd32205a93651c94431736907c0be0f6ac487>)
- **B25 · Cấu hình và điều phối agent** · Phạm vi mẫu chủ yếu là hooks và cấu hình, không trực tiếp hỗ trợ bố cục trang kết quả. [Lời giao](<../evidence/blobs/8d76c3b50bf3e9747a99c615d005ee3c10e7a06140576c295e2d234065039ed4>) · [Lời trả](<../evidence/blobs/beb6429eaf74def1b4bf05dad7060bdd6d34e3d1657aa1beedb381f0ee91518f>)
- **B26 · Cấu hình và điều phối agent** · Nêu thông tin cấu hình chung nhưng không đủ căn cứ cho cơ chế mở rộng hoặc phân vai OneCrew. [Lời giao](<../evidence/blobs/79cd2ef856ef65b0fdfb0a383f0cd07864ba0880d3460a0bb96688fc480ffb9a>) · [Lời trả](<../evidence/blobs/db6e8896e14dfab167ffe8a17f0dd340792b002aed6d7b81f69670f8a6ca367e>)
- **B28 · Cấu hình và điều phối agent** · Chỉ định khoảng errors đã bàn giao, không thêm nội dung ngoài ví dụ lỗi cụ thể được dùng. [Lời giao](<../evidence/blobs/4e1176cdd5142ac8a8db91b2827747919717ccf6907405d5a3eb3887a2cfe63e>) · [Lời trả](<../evidence/blobs/99461b143c9634cd12c88809008a70ad23402a92603e41b4bf9ed4192975d512>)
- **B29 · Cấu hình và điều phối agent** · Cảnh báo không khái quát hành vi lỗi thành cơ chế cấu hình; sections cũng giới hạn suy luận vào ví dụ lỗi runtime. [Lời giao](<../evidence/blobs/3787209bcf1e81f2904637e127bb07ecac6b580d1b10c1f99edd83edc0666f03>) · [Lời trả](<../evidence/blobs/b59b86ad91ef39e112ca19a8e4daa25b3aca4848b038222a50a38eb37079fd49>)
- **B30 · Cấu hình và điều phối agent** · Chỉ là nhãn phát hiện, mẫu không nêu mệnh đề cụ thể để dùng. [Lời giao](<../evidence/blobs/7b939838f16a9980573b054154c5ffdbeca93a5aa56f521329e5bec7641d0c2c>) · [Lời trả](<../evidence/blobs/ace1e7472a86755b0f09ec643d0458803faf097bc0bff79108bb999e45df5d72>)
- **B31 · Cấu hình và điều phối agent** · Ghi mục settings bị dừng ở tiêu đề, không hỗ trợ UI. [Lời giao](<../evidence/blobs/fabf52aee491b8a60a90f419226ef60591d1ed747bd6490e849635d51282f84e>) · [Lời trả](<../evidence/blobs/8e08545cbb23911bb9ebe14cb92f760bc5cfbd77b948edc36ac39d716b2a1370>)
- **B32 · Cấu hình và điều phối agent** · Chỉ là tiêu đề phát hiện, không có căn cứ nội dung cụ thể. [Lời giao](<../evidence/blobs/b0a201106c344b7ac264550d3a74accef0947f8a88f238bb5e1b8c3790fdfb38>) · [Lời trả](<../evidence/blobs/dca07f9e875408f1f7c684f8ba5bffa556df1c2f5b084937c98d708f25a0c341>)
- **B33 · Cấu hình và điều phối agent** · Xác nhận các khoảng đủ trong context nhưng không hỗ trợ mệnh đề UI nào. [Lời giao](<../evidence/blobs/1d146cbfdf8fbeb4ae84847f1bfe80ded63220bff1fa64ae51af3d87f64af0fe>) · [Lời trả](<../evidence/blobs/8f36244f12607f623cba3ccf4d35b49de2bf048cb0fe7ec833047fa63844bd3a>)
- **B34 · Cấu hình và điều phối agent** · Nội dung tập trung quyền và sandbox; trạng thái chờ cụ thể được lấy từ nguồn có ngữ cảnh prompt rõ hơn. [Lời giao](<../evidence/blobs/548afafb7c8134ba5dba070c85cfdb007a7f603b8594fdd7935614871e375ec1>) · [Lời trả](<../evidence/blobs/e50e538f1f6500ec29b6ad5e61ec92eca137c6fc1bfdd59922607896b5eb2ec4>)
- **B35 · Cấu hình và điều phối agent** · Nói về môi trường sandbox/cloud, không chứng minh OneCrew có màn duyệt hay trạng thái tương ứng. [Lời giao](<../evidence/blobs/a338562bb4376ef29fbbcff51f34ae198e94e3b3e655400d8c913e60144d4c90>) · [Lời trả](<../evidence/blobs/4f51474661c10d1a5c77fa4b6cbd2be30abf371a5b0b26f3930b0f459c32e9ea>)
- **B36 · Cấu hình và điều phối agent** · Chỉ là tiêu đề phát hiện về self-hosted environments, nằm ngoài quyết định UI. [Lời giao](<../evidence/blobs/9207951e61c492891daf51a50753f1f3c729b898d917f7e066560700df87ef48>) · [Lời trả](<../evidence/blobs/28a5805354f622dbcd4118b68b0b2bf9d6c795caba02612a1e9c49aee5c5343b>)
- **B37 · Cấu hình và điều phối agent** · Chỉ xác nhận độ đủ các khoảng, không có nội dung giao diện. [Lời giao](<../evidence/blobs/e1a0466905087b385fc3159cffc52ec09e13e1f85fe3d8816ea3597917c5d287>) · [Lời trả](<../evidence/blobs/9f4dd3704c137436af5b5aeddcdf6ab9be25d1eccaa11e62d12bf9e7431511f1>)
- **B38 · Cấu hình và điều phối agent** · Có ghi advisor nhưng mẫu không nêu cách advisor hoạt động; không thể dùng để khẳng định luồng advisor trên OneCrew. [Lời giao](<../evidence/blobs/4c8ee196bfe050e9737c1214a02a33e1594feda79a9eb12995c3d28a7484cf10>) · [Lời trả](<../evidence/blobs/1cacc9abd29d7c8e586ae4e13b93a38a1549b348476845fb014993e4cbdf47af>)
- **B39 · Cấu hình và điều phối agent** · Mô tả Code Mode thử nghiệm và cấu hình terminal, không hỗ trợ bố cục kết quả hoặc duyệt OneCrew. [Lời giao](<../evidence/blobs/4a294a35e8a9be41d6278086957041ae650d0ce7c26774bb1268adf2ae646a03>) · [Lời trả](<../evidence/blobs/a5f607462326b3b2562376af6e5a5e81ef6ea154b94b478b7a9acc645fc98e40>)
- **B40 · Cấu hình và điều phối agent** · Nói về status line và phím tắt Claude Code, không phải quyết định trang OneCrew. [Lời giao](<../evidence/blobs/1bad563504583ff9d7c0bbb386c26e8c92c652ea15294685f25ebb1f2c890e8d>) · [Lời trả](<../evidence/blobs/0cc4c2a992d7fdb451e943c6e29c69f5b71b2bf43207b9fd2988895025741661>)
- **B41 · Plugin và giao diện** · Chỉ nêu cách đánh mã dẫn chứng cho tài liệu plugin, không có mệnh đề sản phẩm. [Lời giao](<../evidence/blobs/1e519162f98cdcb95088b328e0682148df17c0cd336fcf87e2528609cac2eb73>) · [Lời trả](<../evidence/blobs/46f80592d948e7b80613e5cd1f0b61dbbd71cdefeccb94002cae946741ffc86f>)
- **B42 · Plugin và giao diện** · Cảnh báo phần interface bị thiếu; nội dung khả năng theo nền tảng được dùng từ đoạn interface có trích cụ thể hơn. [Lời giao](<../evidence/blobs/36b02ff3bd1602f4b7f864b228f06967e32c14df8b863b70814fa6319f286c3c>) · [Lời trả](<../evidence/blobs/8778ecd68306627b06e0de38bfe5f4ff74f082f7ecc198b71c52cb1d87c7ae4f>)
- **B44 · Plugin và giao diện** · Mô tả API mod và quyền truy cập rộng, nhưng không chứng minh UI OneCrew có thể truy vết các mắt xích đó. [Lời giao](<../evidence/blobs/c75d91d5f7a5f43972dce64fccbe6499f6c7357aa50d634a2938e5ac5210f317>) · [Lời trả](<../evidence/blobs/b12fabba2e951ed30d31e1cc4860753deb57813f93dbdddace6e7902e88d2cd1>)
- **B45 · Plugin và giao diện** · Nêu rõ tài liệu quản trị plugin là của Claude Code; không hỗ trợ khả năng plugin OneCrew. [Lời giao](<../evidence/blobs/e29a272b283252fbd33b43a597f910c34fdb5bc57ca2a262c9ff237145f77860>) · [Lời trả](<../evidence/blobs/882cbf943c64b2557d4e51604f4f9e5318a7d581b5e326f2a6f901a702daeff7>)
- **B46 · Plugin và giao diện** · Ghi thiếu batch còn lại, không có căn cứ UI cụ thể. [Lời giao](<../evidence/blobs/774775f855940d0a70af53e6650a875691ecf5e26c2e9c40bb25dcffd1a44dcb>) · [Lời trả](<../evidence/blobs/7b0239ca88bfaebd11a75f2186810a6f1e1c92d910473c9639602cab1963c01d>)
- **B47 · Plugin và giao diện** · Mẫu chỉ xác nhận phạm vi CLI và lệnh, không hỗ trợ luồng kết quả được chọn. [Lời giao](<../evidence/blobs/1f71298d3b148f044bba2801dbf21c9e6b48513650fe1f424a6c914fa78d09db>) · [Lời trả](<../evidence/blobs/14921cb353fe77cc5977a747f171aa0f7b7842b28b58fcc7cbacbf0385ddc5e6>)
- **B48 · Plugin và giao diện** · Chỉ ghi độ đầy đủ của hai khoảng, không có nội dung UI cần dùng. [Lời giao](<../evidence/blobs/090c8598fd30e2cbdf1845772aaff1c57732fb05c0b277cf9b7e4e94241d6f7d>) · [Lời trả](<../evidence/blobs/fce5d8b49006836fd4a33d86a2d631cf6a3614e9f282dfd25d468357a8e752c4>)
- **B49 · Plugin và giao diện** · Cảnh báo các khả năng là tham khảo Claude Code; các mệnh đề tham khảo trong đề xuất đã gắn rõ ngữ cảnh ở từng đoạn. [Lời giao](<../evidence/blobs/a02a9eb9095849f1ae66da3ea293edeffb2edb5d1788acd203b231902580dfed>) · [Lời trả](<../evidence/blobs/604d160833ba1af122ca269b96c4c09f82044cbce8b53e6be7760bd60891172b>)
- **B50 · Plugin và giao diện** · Nói về checkpoint và hooks, không xác nhận cấu trúc `/onecrew`. [Lời giao](<../evidence/blobs/b97e1c382ea32ea329045a6fa7321794176f36e35f083f0b13b863897eb2130d>) · [Lời trả](<../evidence/blobs/997bb3005111d99fb36d4b98b0040514067d5ca041d2731248058171d7fe0cb5>)
- **B51 · Plugin và giao diện** · Chỉ là nhãn phát hiện cho hooks/channels, không có nội dung phù hợp với UI. [Lời giao](<../evidence/blobs/3805710b78b82eca9ac94817f3421a98e1e44e6dd515aabc747f6da543e12dd9>) · [Lời trả](<../evidence/blobs/d40648330f4374133d59c5027b94442b7bdf4ebf8a9414dcc715fcf553b1f5a3>)
- **B52 · Plugin và giao diện** · Chỉ ghi số khoảng và mức đủ, không có mệnh đề UI. [Lời giao](<../evidence/blobs/df9e4762efd87d58e71df31e96fc0f1eb3db1ec4f055e36e2e81bee24cf912fc>) · [Lời trả](<../evidence/blobs/79cf6c59c25f421f9e649b1140737dd1309200202b62b7b49b815ab6ddc3e7cd>)
- **B53 · Quản trị và vận hành** · Mô tả chính sách quản trị rộng, nhưng không nêu trạng thái MCP bị chặn cụ thể như nguồn đã chọn. [Lời giao](<../evidence/blobs/b625877b529506a7f30b1930152fea08ce480e1849d4454417b02e5844318f1b>) · [Lời trả](<../evidence/blobs/f13f40e8181a95503a491ed40e7dde939bcccd4654212f507d52e644caff39a3>)
- **B55 · Quản trị và vận hành** · Chỉ tiêu đề bàn giao Administration và Resources; không hỗ trợ quyết định thiết kế. [Lời giao](<../evidence/blobs/1d232e426d4983d723dfac98843d5b1439937892c6c474a556d4774a7baa24d3>) · [Lời trả](<../evidence/blobs/4f5b10beda1944438e6d7895fb9d901a73451e39ee6c8be0f593318714fcba1b>)
- **B56 · Quản trị và vận hành** · Nói về nơi lưu token và lịch sử trong dev container, không chứng minh dữ liệu OneCrew được lưu hay liên kết. [Lời giao](<../evidence/blobs/4b7239e4135f79bb6b5ec9ac6613308e4fed8fb71bb3a3fd35951103cd721e59>) · [Lời trả](<../evidence/blobs/60fb588c05eb221535239b448685fb0f5660a8bd351f19e8f487bb37ffd15e74>)
- **B57 · Quản trị và vận hành** · Nêu thiếu nội dung cho phần lớn batch, không có căn cứ UI. [Lời giao](<../evidence/blobs/fea9c80bc1cbf4b439431665e649af795e0560a50f8bfd820bb1bf1a84a5d0eb>) · [Lời trả](<../evidence/blobs/249ff2f3ceb75f681f8a5f6bf8c72454b17ae9b938d01e8daf417c034529e5a0>)
- **B58 · Quản trị và vận hành** · Nêu thiếu các batch của tài liệu gateway, ngoài phạm vi UI. [Lời giao](<../evidence/blobs/7e400f0f006cf5df690897e54555cdc3f6aa3a2e8e7366a6ecf82decd34e327f>) · [Lời trả](<../evidence/blobs/01f1fe762b34fbd8317b3d96843bab3ca59e1bdc91982b5f7534025c2480c64a>)
- **B59 · Quản trị và vận hành** · Cảnh báo không suy ra cấu hình OneCrew từ tài liệu Claude; các sections đã giới hạn từng mệnh đề ở ngữ cảnh Claude Code. [Lời giao](<../evidence/blobs/55b4f2bd02c6345bfd631d473c2c72b40d888ed9d02eaa2b720968c6fb2dcda7>) · [Lời trả](<../evidence/blobs/924adb7a87cf1a6c7f7824a7f35847375e7769accd3e3cb675cdf053f3092da9>)
- **B60 · Quản trị và vận hành** · Mô tả OTel, quản trị và lưu giữ dữ liệu, không hỗ trợ cách trình bày việc giao. [Lời giao](<../evidence/blobs/c746ab418b2eba162338bf720a1db720d1dab71b6f7dd8e3506a1838d222c82a>) · [Lời trả](<../evidence/blobs/2b24e265761314820311f360dd2b4b73893397bf1a5f828d5ebc3e22857eeead>)
- **B61 · Quản trị và vận hành** · Chỉ là tiêu đề phát hiện communications/champion/legal, ngoài phạm vi. [Lời giao](<../evidence/blobs/d4315b1449fd6c5e60500aa6c572f3c69f9dd256862ff99ec1dd3ca272afb20e>) · [Lời trả](<../evidence/blobs/382d8db956f47e88ec691c963886d29582c35193d10b7fbd0aafa257b86a1883>)
- **B63 · Agent SDK** · Mẫu báo định dạng JSON lỗi và không kèm nội dung kiểm chứng được cho UI, nên loại khỏi căn cứ. [Lời giao](<../evidence/blobs/9958749f3441b82030146272b5a5dbed706183447ca4393d2acc5863a139febe>) · [Lời trả](<../evidence/blobs/fa186524cc47d709fe1086f401ebade37d05b26f8842a55a6191eaa285024004>)
- **B67 · Agent SDK** · Ghi preview V2 bị cắt, nên không dùng để suy rộng SDK hoặc trạng thái OneCrew. [Lời giao](<../evidence/blobs/e1b5ac27bd0b6236f892f058918a4e0f5978b5f450e5915925813c319081d170>) · [Lời trả](<../evidence/blobs/ef46085a97bb66ecf4da9cd825b3aad0295aa9624e9629c40a846307c49650a0>)
- **B68 · Agent SDK** · Chỉ xác nhận đủ theo phần văn bản batch, không có mệnh đề thiết kế liên quan. [Lời giao](<../evidence/blobs/435960f825d088624928f56247ec4b193f5f7e21b3bcb73c374345e2bb7e4e12>) · [Lời trả](<../evidence/blobs/2be2b4fd2069db8d2c03534585e40387c816bc639f0ba0803e1464542e6ff706>)

### Sổ kiểm tra 22 trang

| Trang | Khoảng đã đọc bù | Dòng đối chiếu | Ai xác nhận đủ |
|---|---|---| --- |
| [changelog.md](<../corpus/changelog.md>) | B04 · 3924–5308 | 3925 | Agent đọc bù |
| [changelog.md](<../corpus/changelog.md>) | B08 · 10013–12107 | 10097 | Agent đọc bù |
| [memory.md](<../corpus/memory.md>) | B10 · 1–17 | 12 | Agent đọc bù |
| [computer-use.md](<../corpus/computer-use.md>) | B12 · 1–134 | 103 | Agent đọc bù |
| [agent-view.md](<../corpus/agent-view.md>) | B20 · 1–542 | 136 | Agent đọc bù |
| [errors.md](<../corpus/errors.md>) | B28 · 2246–4212 | 2405 | Agent đọc bù |
| [errors.md](<../corpus/errors.md>) | B29 · 4213–6274 | 5139 | Agent đọc bù |
| [self-hosted-environments-deploy.md](<../corpus/self-hosted-environments-deploy.md>) | B36 · 1–1104 | 7 | Agent đọc bù |
| [plugins/mods/interface.md](<../corpus/plugins/mods/interface.md>) | B42 · 1–12 | 9 | Agent đọc bù |
| [env-vars.md](<../corpus/env-vars.md>) | B48 · 183–636 | 297 | Agent đọc bù |
| [tools-reference.md](<../corpus/tools-reference.md>) | B49 · 33–865 | 108 | Agent đọc bù |
| [checkpointing.md](<../corpus/checkpointing.md>) | B49 · 1–8 | 7 | Agent đọc bù |
| [claude-apps-gateway-spend-limits.md](<../corpus/claude-apps-gateway-spend-limits.md>) | B57 · 1–184 | 9 | Agent đọc bù |
| [communications-kit.md](<../corpus/communications-kit.md>) | B60 · 1–1 | 1 | Agent ghi “một phần”. Reviewer đọc đủ cả trang, dòng 1–525. |
| [agent-sdk/session-storage.md](<../corpus/agent-sdk/session-storage.md>) | B63 · 310–353 | 326 | Agent đọc bù |
| [agent-sdk/streaming-vs-single-mode.md](<../corpus/agent-sdk/streaming-vs-single-mode.md>) | B63 · 1–325 | 220 | Agent đọc bù |
| [agent-sdk/user-input.md](<../corpus/agent-sdk/user-input.md>) | B63 · 1–826 | 11 | Agent đọc bù |
| [agent-sdk/streaming-output.md](<../corpus/agent-sdk/streaming-output.md>) | B63 · 1–335 | 82 | Agent đọc bù |
| [agent-sdk/structured-outputs.md](<../corpus/agent-sdk/structured-outputs.md>) | B63 · 1–507 | 55 | Agent đọc bù |
| [agent-sdk/custom-tools.md](<../corpus/agent-sdk/custom-tools.md>) | B63 · 1–924 | 41 | Agent đọc bù |
| [agent-sdk/mcp.md](<../corpus/agent-sdk/mcp.md>) | B63 · 1–905 | 161 | Agent đọc bù |
| [agent-sdk/tool-search.md](<../corpus/agent-sdk/tool-search.md>) | B63 · 1–42 | 18 | Agent đọc bù |
| [agent-sdk/typescript.md](<../corpus/agent-sdk/typescript.md>) | B67 · 2264–6328 | 2317 | Agent đọc bù |
| [agent-sdk/typescript-v2-preview.md](<../corpus/agent-sdk/typescript-v2-preview.md>) | B67 · 1–174 | 11 | Agent ghi “một phần”. Reviewer đọc đủ cả trang, dòng 1–396. |

[Bản đã duyệt trước khi đọc bù](<../ket-qua-ban-2/ban-sua/de-xuat-giao-dien.md>)


# Bảng đối chiếu 220 trang

# Đối chiếu hồ sơ sau lượt review bổ sung

Kết quả kiểm bằng máy: 220 trang, 68 bàn giao cũ và 24 khoảng đọc bù trên 22 trang. Phán quyết của reviewer cho bản báo cáo này vẫn là BLOCK.

Đã kiểm nội dung từng tệp theo SHA-256, kiểm thứ tự dòng và hai đầu của từng khoảng, rồi kiểm mã của lời giao và lời trả cho từng lô. Hai lượt đọc trực tiếp toàn trang của reviewer đã được đối chiếu với văn bản đánh số dòng trong yêu cầu gốc và lời trả đã lưu.

[Danh mục 220 trang](<../sources.json>) · [Phân công 68 lô](<../revisions/v2/batches.json>) · [Sổ đọc và biên nhận](<../ket-qua-ban-2/doc-bu/doi-chieu-220-trang.json>) · [Phán quyết lượt 101](<../ket-qua-ban-2/doc-bu/review-cuoi-101.json>)

| Trang | Lô ban đầu | Khoảng thiếu ban đầu | Reviewer kiểm nguyên trang |
|---|---|---|---|
| [overview.md](<../corpus/overview.md>) | B01 | — | — |
| [quickstart.md](<../corpus/quickstart.md>) | B01 | — | — |
| [changelog.md](<../corpus/changelog.md>) | B01, B02, B03, B04, B05, B06, B07, B08, B09, B10 | B04 · 3924–5308, B08 · 10013–12107 | — |
| [how-claude-code-works.md](<../corpus/how-claude-code-works.md>) | B10 | — | — |
| [features-overview.md](<../corpus/features-overview.md>) | B10 | — | — |
| [claude-directory.md](<../corpus/claude-directory.md>) | B10 | — | — |
| [context-window.md](<../corpus/context-window.md>) | B10 | — | — |
| [prompt-caching.md](<../corpus/prompt-caching.md>) | B10 | — | — |
| [memory.md](<../corpus/memory.md>) | B10, B11 | B10 · 1–17 | — |
| [sessions.md](<../corpus/sessions.md>) | B11 | — | — |
| [common-workflows.md](<../corpus/common-workflows.md>) | B11 | — | — |
| [prompt-library.md](<../corpus/prompt-library.md>) | B11 | — | — |
| [best-practices.md](<../corpus/best-practices.md>) | B11 | — | — |
| [platforms.md](<../corpus/platforms.md>) | B11 | — | — |
| [remote-control.md](<../corpus/remote-control.md>) | B11, B12 | — | — |
| [claude-projects.md](<../corpus/claude-projects.md>) | B12 | — | — |
| [mobile.md](<../corpus/mobile.md>) | B12 | — | — |
| [chrome.md](<../corpus/chrome.md>) | B12 | — | — |
| [computer-use.md](<../corpus/computer-use.md>) | B12, B13 | B12 · 1–134 | — |
| [vs-code.md](<../corpus/vs-code.md>) | B13 | — | — |
| [jetbrains.md](<../corpus/jetbrains.md>) | B13 | — | — |
| [claude-tag.md](<../corpus/claude-tag.md>) | B13 | — | — |
| [web-quickstart.md](<../corpus/web-quickstart.md>) | B13 | — | — |
| [claude-code-on-the-web.md](<../corpus/claude-code-on-the-web.md>) | B13, B14 | — | — |
| [share-sessions.md](<../corpus/share-sessions.md>) | B14 | — | — |
| [routines.md](<../corpus/routines.md>) | B14 | — | — |
| [desktop-quickstart.md](<../corpus/desktop-quickstart.md>) | B14 | — | — |
| [desktop.md](<../corpus/desktop.md>) | B14, B15, B16 | — | — |
| [desktop-linux.md](<../corpus/desktop-linux.md>) | B16 | — | — |
| [desktop-wsl.md](<../corpus/desktop-wsl.md>) | B16 | — | — |
| [desktop-scheduled-tasks.md](<../corpus/desktop-scheduled-tasks.md>) | B16 | — | — |
| [desktop-ios-simulator.md](<../corpus/desktop-ios-simulator.md>) | B16 | — | — |
| [claude-ship.md](<../corpus/claude-ship.md>) | B16 | — | — |
| [github-enterprise-server.md](<../corpus/github-enterprise-server.md>) | B16 | — | — |
| [code-review.md](<../corpus/code-review.md>) | B16 | — | — |
| [code-review-setup.md](<../corpus/code-review-setup.md>) | B16 | — | — |
| [code-review-customize.md](<../corpus/code-review-customize.md>) | B16 | — | — |
| [code-review-pull-requests.md](<../corpus/code-review-pull-requests.md>) | B16, B17 | — | — |
| [code-review-costs.md](<../corpus/code-review-costs.md>) | B17 | — | — |
| [code-review-troubleshooting.md](<../corpus/code-review-troubleshooting.md>) | B17 | — | — |
| [pr-steward.md](<../corpus/pr-steward.md>) | B17 | — | — |
| [pr-steward-setup.md](<../corpus/pr-steward-setup.md>) | B17 | — | — |
| [pr-steward-pull-requests.md](<../corpus/pr-steward-pull-requests.md>) | B17 | — | — |
| [pr-steward-security.md](<../corpus/pr-steward-security.md>) | B17 | — | — |
| [pr-steward-troubleshooting.md](<../corpus/pr-steward-troubleshooting.md>) | B17 | — | — |
| [approvals.md](<../corpus/approvals.md>) | B17 | — | — |
| [approvals-setup.md](<../corpus/approvals-setup.md>) | B17 | — | — |
| [approvals-pull-requests.md](<../corpus/approvals-pull-requests.md>) | B17 | — | — |
| [approvals-github-rules.md](<../corpus/approvals-github-rules.md>) | B17 | — | — |
| [approvals-policy.md](<../corpus/approvals-policy.md>) | B17 | — | — |
| [approvals-classifiers.md](<../corpus/approvals-classifiers.md>) | B17, B18 | — | — |
| [approvals-troubleshooting.md](<../corpus/approvals-troubleshooting.md>) | B18 | — | — |
| [ship-command.md](<../corpus/ship-command.md>) | B18 | — | — |
| [ship-command-troubleshooting.md](<../corpus/ship-command-troubleshooting.md>) | B18 | — | — |
| [code-review-local.md](<../corpus/code-review-local.md>) | B18 | — | — |
| [ultrareview.md](<../corpus/ultrareview.md>) | B18 | — | — |
| [security-guidance.md](<../corpus/security-guidance.md>) | B18 | — | — |
| [claude-security.md](<../corpus/claude-security.md>) | B18 | — | — |
| [github-actions.md](<../corpus/github-actions.md>) | B18, B19 | — | — |
| [github-actions-cloud-providers.md](<../corpus/github-actions-cloud-providers.md>) | B19 | — | — |
| [gitlab-ci-cd.md](<../corpus/gitlab-ci-cd.md>) | B19 | — | — |
| [agents.md](<../corpus/agents.md>) | B20 | — | — |
| [sub-agents.md](<../corpus/sub-agents.md>) | B20 | — | — |
| [agent-view.md](<../corpus/agent-view.md>) | B20, B21 | B20 · 1–542 | — |
| [agent-teams.md](<../corpus/agent-teams.md>) | B21 | — | — |
| [cross-session-messaging.md](<../corpus/cross-session-messaging.md>) | B21 | — | — |
| [workflows.md](<../corpus/workflows.md>) | B21, B22 | — | — |
| [worktrees.md](<../corpus/worktrees.md>) | B22 | — | — |
| [mcp-quickstart.md](<../corpus/mcp-quickstart.md>) | B22 | — | — |
| [mcp.md](<../corpus/mcp.md>) | B22, B23 | — | — |
| [skills.md](<../corpus/skills.md>) | B23, B24 | — | — |
| [artifacts.md](<../corpus/artifacts.md>) | B24 | — | — |
| [hooks-guide.md](<../corpus/hooks-guide.md>) | B24, B25 | — | — |
| [channels.md](<../corpus/channels.md>) | B25 | — | — |
| [scheduled-tasks.md](<../corpus/scheduled-tasks.md>) | B25 | — | — |
| [goal.md](<../corpus/goal.md>) | B25 | — | — |
| [headless.md](<../corpus/headless.md>) | B25 | — | — |
| [deep-links.md](<../corpus/deep-links.md>) | B25 | — | — |
| [large-codebases.md](<../corpus/large-codebases.md>) | B25 | — | — |
| [troubleshoot-install.md](<../corpus/troubleshoot-install.md>) | B25, B26 | — | — |
| [troubleshooting.md](<../corpus/troubleshooting.md>) | B26 | — | — |
| [debug-your-config.md](<../corpus/debug-your-config.md>) | B26 | — | — |
| [errors.md](<../corpus/errors.md>) | B26, B27, B28, B29, B30 | B28 · 2246–4212, B29 · 4213–6274 | — |
| [settings.md](<../corpus/settings.md>) | B30 | — | — |
| [settings-reference.md](<../corpus/settings-reference.md>) | B30, B31, B32, B33 | — | — |
| [settings-example.md](<../corpus/settings-example.md>) | B33 | — | — |
| [permissions.md](<../corpus/permissions.md>) | B33 | — | — |
| [permission-modes.md](<../corpus/permission-modes.md>) | B33, B34 | — | — |
| [auto-mode-classifier-billing.md](<../corpus/auto-mode-classifier-billing.md>) | B34 | — | — |
| [sandboxing.md](<../corpus/sandboxing.md>) | B34, B35 | — | — |
| [sandbox-environments.md](<../corpus/sandbox-environments.md>) | B35 | — | — |
| [cloud-environments.md](<../corpus/cloud-environments.md>) | B35 | — | — |
| [self-hosted-environments.md](<../corpus/self-hosted-environments.md>) | B35 | — | — |
| [self-hosted-environments-quickstart.md](<../corpus/self-hosted-environments-quickstart.md>) | B35, B36 | — | — |
| [self-hosted-environments-deploy.md](<../corpus/self-hosted-environments-deploy.md>) | B36 | B36 · 1–1104 | — |
| [self-hosted-environments-configuration.md](<../corpus/self-hosted-environments-configuration.md>) | B36, B37 | — | — |
| [self-hosted-environments-testing.md](<../corpus/self-hosted-environments-testing.md>) | B37 | — | — |
| [self-hosted-environments-reference.md](<../corpus/self-hosted-environments-reference.md>) | B37 | — | — |
| [self-hosted-environments-identity.md](<../corpus/self-hosted-environments-identity.md>) | B37 | — | — |
| [model-config.md](<../corpus/model-config.md>) | B37, B38 | — | — |
| [fast-mode.md](<../corpus/fast-mode.md>) | B38 | — | — |
| [advisor.md](<../corpus/advisor.md>) | B38 | — | — |
| [code-mode.md](<../corpus/code-mode.md>) | B38, B39 | — | — |
| [output-styles.md](<../corpus/output-styles.md>) | B39 | — | — |
| [terminal-config.md](<../corpus/terminal-config.md>) | B39 | — | — |
| [fullscreen.md](<../corpus/fullscreen.md>) | B39 | — | — |
| [accessibility.md](<../corpus/accessibility.md>) | B39 | — | — |
| [voice-dictation.md](<../corpus/voice-dictation.md>) | B39 | — | — |
| [statusline.md](<../corpus/statusline.md>) | B39, B40 | — | — |
| [keybindings.md](<../corpus/keybindings.md>) | B40 | — | — |
| [plugins/overview.md](<../corpus/plugins/overview.md>) | B41 | — | — |
| [plugins/install.md](<../corpus/plugins/install.md>) | B41 | — | — |
| [plugins/anthropic-marketplaces.md](<../corpus/plugins/anthropic-marketplaces.md>) | B41 | — | — |
| [plugins/code-intelligence.md](<../corpus/plugins/code-intelligence.md>) | B41 | — | — |
| [plugins/security.md](<../corpus/plugins/security.md>) | B41 | — | — |
| [plugins/create.md](<../corpus/plugins/create.md>) | B41 | — | — |
| [plugins/components.md](<../corpus/plugins/components.md>) | B41 | — | — |
| [plugins/dependencies.md](<../corpus/plugins/dependencies.md>) | B41 | — | — |
| [plugin-evals.md](<../corpus/plugin-evals.md>) | B41, B42 | — | — |
| [plugins/publish.md](<../corpus/plugins/publish.md>) | B42 | — | — |
| [plugins/measure.md](<../corpus/plugins/measure.md>) | B42 | — | — |
| [plugins/cli-hints.md](<../corpus/plugins/cli-hints.md>) | B42 | — | — |
| [plugins/mods/overview.md](<../corpus/plugins/mods/overview.md>) | B42 | — | — |
| [plugins/mods/create.md](<../corpus/plugins/mods/create.md>) | B42 | — | — |
| [plugins/mods/reference.md](<../corpus/plugins/mods/reference.md>) | B42 | — | — |
| [plugins/mods/interface.md](<../corpus/plugins/mods/interface.md>) | B42, B43 | B42 · 1–12 | — |
| [plugins/mods/gallery.md](<../corpus/plugins/mods/gallery.md>) | B43 | — | — |
| [plugins/mods/events.md](<../corpus/plugins/mods/events.md>) | B43 | — | — |
| [plugins/mods/api.md](<../corpus/plugins/mods/api.md>) | B43, B44 | — | — |
| [plugins/mods/test.md](<../corpus/plugins/mods/test.md>) | B44 | — | — |
| [plugins/mods/troubleshoot.md](<../corpus/plugins/mods/troubleshoot.md>) | B44 | — | — |
| [plugins/create-marketplace.md](<../corpus/plugins/create-marketplace.md>) | B44 | — | — |
| [plugins/host-marketplace.md](<../corpus/plugins/host-marketplace.md>) | B44 | — | — |
| [plugins/relevance.md](<../corpus/plugins/relevance.md>) | B44 | — | — |
| [plugins/org.md](<../corpus/plugins/org.md>) | B44, B45 | — | — |
| [plugins/mods/admin.md](<../corpus/plugins/mods/admin.md>) | B45 | — | — |
| [plugins/troubleshooting.md](<../corpus/plugins/troubleshooting.md>) | B45 | — | — |
| [plugins/loading.md](<../corpus/plugins/loading.md>) | B45, B46 | — | — |
| [plugins/manifest-reference.md](<../corpus/plugins/manifest-reference.md>) | B46 | — | — |
| [plugins/marketplace-reference.md](<../corpus/plugins/marketplace-reference.md>) | B46 | — | — |
| [plugins/cli-reference.md](<../corpus/plugins/cli-reference.md>) | B46, B47 | — | — |
| [cli-reference.md](<../corpus/cli-reference.md>) | B47 | — | — |
| [commands.md](<../corpus/commands.md>) | B47 | — | — |
| [env-vars.md](<../corpus/env-vars.md>) | B47, B48 | B48 · 183–636 | — |
| [tools-reference.md](<../corpus/tools-reference.md>) | B48, B49 | B49 · 33–865 | — |
| [interactive-mode.md](<../corpus/interactive-mode.md>) | B49 | — | — |
| [checkpointing.md](<../corpus/checkpointing.md>) | B49, B50 | B49 · 1–8 | — |
| [hooks.md](<../corpus/hooks.md>) | B50, B51 | — | — |
| [channels-reference.md](<../corpus/channels-reference.md>) | B51, B52 | — | — |
| [glossary.md](<../corpus/glossary.md>) | B52 | — | — |
| [admin-setup.md](<../corpus/admin-setup.md>) | B53 | — | — |
| [setup.md](<../corpus/setup.md>) | B53 | — | — |
| [authentication.md](<../corpus/authentication.md>) | B53 | — | — |
| [managed-settings.md](<../corpus/managed-settings.md>) | B53, B54 | — | — |
| [server-managed-settings.md](<../corpus/server-managed-settings.md>) | B54 | — | — |
| [managed-mcp.md](<../corpus/managed-mcp.md>) | B54 | — | — |
| [auto-mode-config.md](<../corpus/auto-mode-config.md>) | B54 | — | — |
| [third-party-integrations.md](<../corpus/third-party-integrations.md>) | B54 | — | — |
| [feature-availability.md](<../corpus/feature-availability.md>) | B54, B55 | — | — |
| [amazon-bedrock.md](<../corpus/amazon-bedrock.md>) | B55 | — | — |
| [claude-platform-on-aws.md](<../corpus/claude-platform-on-aws.md>) | B55 | — | — |
| [claude-models-on-google-cloud-anthropic-managed.md](<../corpus/claude-models-on-google-cloud-anthropic-managed.md>) | B55 | — | — |
| [google-vertex-ai.md](<../corpus/google-vertex-ai.md>) | B55 | — | — |
| [microsoft-foundry.md](<../corpus/microsoft-foundry.md>) | B55 | — | — |
| [network-config.md](<../corpus/network-config.md>) | B55 | — | — |
| [corporate-launcher.md](<../corpus/corporate-launcher.md>) | B55 | — | — |
| [devcontainer.md](<../corpus/devcontainer.md>) | B55, B56 | — | — |
| [gateways.md](<../corpus/gateways.md>) | B56 | — | — |
| [claude-apps-gateway.md](<../corpus/claude-apps-gateway.md>) | B56 | — | — |
| [claude-apps-gateway-config.md](<../corpus/claude-apps-gateway-config.md>) | B56, B57 | — | — |
| [claude-apps-gateway-spend-limits.md](<../corpus/claude-apps-gateway-spend-limits.md>) | B57 | B57 · 1–184 | — |
| [claude-apps-gateway-deploy.md](<../corpus/claude-apps-gateway-deploy.md>) | B57 | — | — |
| [claude-apps-gateway-on-aws.md](<../corpus/claude-apps-gateway-on-aws.md>) | B57, B58 | — | — |
| [claude-apps-gateway-on-gcp.md](<../corpus/claude-apps-gateway-on-gcp.md>) | B58 | — | — |
| [llm-gateway.md](<../corpus/llm-gateway.md>) | B58 | — | — |
| [llm-gateway-connect.md](<../corpus/llm-gateway-connect.md>) | B58 | — | — |
| [llm-gateway-rollout.md](<../corpus/llm-gateway-rollout.md>) | B58 | — | — |
| [llm-gateway-protocol.md](<../corpus/llm-gateway-protocol.md>) | B58, B59 | — | — |
| [monitoring-usage.md](<../corpus/monitoring-usage.md>) | B59, B60 | — | — |
| [costs.md](<../corpus/costs.md>) | B60 | — | — |
| [analytics.md](<../corpus/analytics.md>) | B60 | — | — |
| [security.md](<../corpus/security.md>) | B60 | — | — |
| [data-usage.md](<../corpus/data-usage.md>) | B60 | — | — |
| [zero-data-retention.md](<../corpus/zero-data-retention.md>) | B60 | — | — |
| [hipaa-setup.md](<../corpus/hipaa-setup.md>) | B60 | — | — |
| [communications-kit.md](<../corpus/communications-kit.md>) | B60, B61 | B60 · 1–1 | 1–525 |
| [champion-kit.md](<../corpus/champion-kit.md>) | B61 | — | — |
| [legal-and-compliance.md](<../corpus/legal-and-compliance.md>) | B61 | — | — |
| [agent-sdk/overview.md](<../corpus/agent-sdk/overview.md>) | B62 | — | — |
| [agent-sdk/quickstart.md](<../corpus/agent-sdk/quickstart.md>) | B62 | — | — |
| [agent-sdk/migration-guide.md](<../corpus/agent-sdk/migration-guide.md>) | B62 | — | — |
| [agent-sdk/troubleshooting.md](<../corpus/agent-sdk/troubleshooting.md>) | B62 | — | — |
| [agent-sdk/configuration.md](<../corpus/agent-sdk/configuration.md>) | B62 | — | — |
| [agent-sdk/examples.md](<../corpus/agent-sdk/examples.md>) | B62 | — | — |
| [agent-sdk/agent-loop.md](<../corpus/agent-sdk/agent-loop.md>) | B62 | — | — |
| [agent-sdk/claude-code-features.md](<../corpus/agent-sdk/claude-code-features.md>) | B62 | — | — |
| [agent-sdk/sessions.md](<../corpus/agent-sdk/sessions.md>) | B62 | — | — |
| [agent-sdk/session-storage.md](<../corpus/agent-sdk/session-storage.md>) | B62, B63 | B63 · 310–353 | — |
| [agent-sdk/streaming-vs-single-mode.md](<../corpus/agent-sdk/streaming-vs-single-mode.md>) | B63 | B63 · 1–325 | — |
| [agent-sdk/user-input.md](<../corpus/agent-sdk/user-input.md>) | B63 | B63 · 1–826 | — |
| [agent-sdk/streaming-output.md](<../corpus/agent-sdk/streaming-output.md>) | B63 | B63 · 1–335 | — |
| [agent-sdk/structured-outputs.md](<../corpus/agent-sdk/structured-outputs.md>) | B63 | B63 · 1–507 | — |
| [agent-sdk/custom-tools.md](<../corpus/agent-sdk/custom-tools.md>) | B63 | B63 · 1–924 | — |
| [agent-sdk/mcp.md](<../corpus/agent-sdk/mcp.md>) | B63 | B63 · 1–905 | — |
| [agent-sdk/tool-search.md](<../corpus/agent-sdk/tool-search.md>) | B63, B64 | B63 · 1–42 | — |
| [agent-sdk/subagents.md](<../corpus/agent-sdk/subagents.md>) | B64 | — | — |
| [agent-sdk/modifying-system-prompts.md](<../corpus/agent-sdk/modifying-system-prompts.md>) | B64 | — | — |
| [agent-sdk/skills.md](<../corpus/agent-sdk/skills.md>) | B64 | — | — |
| [agent-sdk/plugins.md](<../corpus/agent-sdk/plugins.md>) | B64 | — | — |
| [agent-sdk/permissions.md](<../corpus/agent-sdk/permissions.md>) | B64 | — | — |
| [agent-sdk/hooks.md](<../corpus/agent-sdk/hooks.md>) | B64, B65 | — | — |
| [agent-sdk/file-checkpointing.md](<../corpus/agent-sdk/file-checkpointing.md>) | B65 | — | — |
| [agent-sdk/cost-tracking.md](<../corpus/agent-sdk/cost-tracking.md>) | B65 | — | — |
| [agent-sdk/observability.md](<../corpus/agent-sdk/observability.md>) | B65 | — | — |
| [agent-sdk/todo-tracking.md](<../corpus/agent-sdk/todo-tracking.md>) | B65 | — | — |
| [agent-sdk/hosting.md](<../corpus/agent-sdk/hosting.md>) | B65 | — | — |
| [agent-sdk/secure-deployment.md](<../corpus/agent-sdk/secure-deployment.md>) | B65, B66 | — | — |
| [agent-sdk/typescript.md](<../corpus/agent-sdk/typescript.md>) | B66, B67 | B67 · 2264–6328 | — |
| [agent-sdk/typescript-v2-preview.md](<../corpus/agent-sdk/typescript-v2-preview.md>) | B67, B68 | B67 · 1–174 | 1–396 |
| [agent-sdk/python.md](<../corpus/agent-sdk/python.md>) | B68 | — | — |

Mã SHA-256 của báo cáo
17bea870ac6534855da587c8ecc2ab937550d04c7f17ebbfe1ee51f2b4010461

Mã SHA-256 của sources.json
b57851ad851ad77ad7b1854b208dc6f2a0a97c4805240a6fbe4b6a7cc2b3de46

Mã SHA-256 của batches.json
55efd01c206f7b8156108b2fc9e1e2f97257fede31c7a50002d475b72677cbcf
