# v2 L2 — hook cho Claude Code (cưỡng bức khi làm)

Mục tiêu: AI làm trong Claude Code bị chặn ngay tại chỗ khi ra ngoài phạm vi của hợp đồng đã duyệt, và không tự nhận "xong" khi mốc chưa có verdict. Chỉ áp cho phiên có cài hook; phiên khác vẫn là "chưa kiểm soát".

## Chủ sở hữu bật (một lần cho mỗi project)

1. `onecrew --project P --state-root S plan enforce on --by owner --reference "..."` (cổng dispatch, đã có từ L1).
2. `onecrew ... hook install --print > hook-settings.json`, đọc rồi dán `hooks` và `permissions.deny` vào `.claude/settings.json` (OneCrew không tự sửa file settings nào).
3. Sau `plan approve`, file `<project>/.onecrew/active-plan.json` (và bản trong `<state-root>/plans/<tên>/`) được xuất. Mặc định `mode: log` (chỉ ghi, không chặn). Chuyển sang chặn: `onecrew ... hook mode enforce --by owner --reference "..." --plan <tên>`.

## Hook làm gì

| Lệnh | Sự kiện | Hành vi |
|---|---|---|
| `hook check` | PreToolUse (`Edit\|Write\|MultiEdit\|NotebookEdit\|Bash\|PowerShell`) | sửa file ngoài `owned` hoặc khớp `non_goals` (dạng đường dẫn), file của hook/sổ cái/`plans/`/sqlite, lệnh khớp `bash_deny` (push, tag, `rm -rf`, `pip install`, `plan approve/accept/enforce`, `verdict record --by owner`, `ONECREW_ACTOR`, `hook mode`), ghi file qua shell (`>`, `tee`, `Set-Content`, `Out-File`, `cp/mv`, `sed -i`) ra ngoài `owned` → exit 2 kèm luật và cách xin đổi (`plan amend`). Lỗi nội bộ: chặn ở `enforce`, cho qua ở `log`. File kế hoạch hỏng hoặc hết hạn: coi như `enforce`. |
| `hook prompt` | UserPromptSubmit | thấy từ khóa ("giờ", "skip", "bỏ test", ...) thì nhắc một dòng; không bao giờ chặn |
| `hook stop` | Stop | chỉ với phiên đã làm việc của kế hoạch: mốc hiện tại chưa có verdict pass → `decision: block`; tối đa 2 lần mỗi phiên rồi cho qua và ghi `stop_cap` |
| `hook session` | SessionStart | tóm tắt hợp đồng ≤ 25 dòng làm `additionalContext` |
| `hook sync` | (tay) | nhập `violations.jsonl` vào sổ cái: `hook.blocked|logged|reminded|stop_blocked` |
| `hook box` | PreToolUse và PostToolUse (`ExitPlanMode`), chỉ khi `onecrew init --box on` | kế hoạch thường (không mở đầu `OneCrew XIN DUYỆT`): im lặng. Thẻ OneCrew: trước hộp, chỉ cho hộp hiện khi phiên ở chế độ plan, có bản ghi sẵn sàng của `owner card` dưới 15 phút, thẻ dựng lại từ sổ khớp từng ký tự, plan còn là bản mới nhất, có lượt chủ gõ trong 15 phút (không tính tin phiên khác) và không tệp cài đặt nào trả lời hộp thay chủ; trượt thì deny kèm lý do. Sau hộp: chỉ PostToolUse cùng `tool_use_id` (chủ bấm "Accept and use auto mode" hay "Accept") mới ghi duyệt, một lần, rồi bật enforce; bấm "Reject" không có sự kiện nào nên sổ không ghi gì. Plan sửa bộ máy duyệt không bao giờ qua hộp: chủ gõ lời duyệt. Lệnh shell gọi `hook box` bị chặn |
| `hook export P` / `hook mode` | (tay; `hook mode` của owner) | `hook export P` chỉ làm mới plan đang canh dự án (ai cũng được, kể cả khi tệp hết hạn); đổi sang plan khác chỉ qua `hook mode enforce --plan P` hoặc `plan approve` của chủ; lượt kiểm, lượt sửa hay `hook export` của plan khác không đổi plan canh, dù ai chạy (2.5.0.dev25). Ngoại lệ: plan đang canh đã nghiệm thu thì một plan còn hiệu lực được lấy quyền canh. `hook mode` đổi `log`↔`enforce` |

Hook cấp người dùng (#25): `onecrew hook user install|status|uninstall` (chủ tự chạy, bị từ chối trong phiên AI khi sửa `~/.claude/settings.json`) thêm đúng một mục PreToolUse chạy `hook check --scope user` vào settings người dùng, để phiên Claude Code mở ngoài project và subagent của nó bị plan của project đích xét khi ghi vào đó (cùng bộ xét, cùng các nơi: plan của phiên, của cwd và của các repo mà lệnh ghi vào; `cd` trước lệnh cũng tính là nơi chạy lệnh). Bản ghi `violations.jsonl` có thêm `agent_id`, `agent_type`, `tool_use_id`, `scope`; hook người dùng chỉ ghi khi project của phiên chưa có hook OneCrew riêng. Thân heredoc không phải chữ của shell (trừ khi đưa cho `bash`/`sh`); code đưa cho python/node/perl/ruby qua heredoc, `-c`, `-e` hoặc here-string được đọc tìm lệnh ghi file, đường dẫn tính ra lúc chạy bị từ chối ở nơi có plan canh. Không bao phủ: công cụ AI khác, chương trình ghi mà không qua các công cụ trên, sandbox hệ điều hành.

Giới hạn thật: Bash không phải ranh giới bảo mật (hook đọc chữ của lệnh, không thấy script ghi gì); lớp cứng là `permissions.deny`. Xem `docs/v2-parking-lot.vi.md` (nhãn L2) cho phần chưa làm.

## Ngân sách theo mục và CREQ có hạn (cổng v2 bật)

- `Control.reserve` nhận `operation.item`: mục `wont` và `should` không được tick lúc duyệt không chạy; `should` không tiêu phần `repair_reserve` (20%); mỗi mục tối đa phần chia đều; mục `must` chạm trần → dừng mục, hỏi chủ sở hữu **một** câu (`v2.item_budget`, tính chung vào `attention.questions`); mục `should` chạm trần → dừng, chuyển mục kế.
- `solution_gate.question` loại `solution_change` cần `delta` (`add|drop|budget_delta`), `reason` ≤ 200 ký tự; yêu cầu thứ 3 bị từ chối và đặt plan vào `stopped_with_report`.

## Sau review Opus lần 1 (r2)

- Hook tìm kế hoạch ở hai nơi: `<project>/.onecrew/active-plan.json` và bản sao trong `<state-root>/plans/<tên>/` (cấu hình in ra có `--state-root`). Xóa `.onecrew/` không tắt cưỡng bức: hook khôi phục bản trong project từ state-root; bản trong project lệch bản state-root thì bị coi là bị sửa và chặn.
- `plan approve|accept|enforce`, `verdict record --by owner`, `hook mode` bị từ chối khi tiến trình có `CLAUDE_CODE_CHILD_SESSION` (Claude Code đặt cho shell của công cụ và hook; terminal IDE của chủ sở hữu chỉ có `CLAUDECODE`). Chủ sở hữu chạy các lệnh này ở terminal riêng.
- Verifier `command` chạy trên checkout bằng `git read-tree` + `checkout-index` (không `git archive`), với môi trường là danh sách cho phép (bỏ `PYTHON*`, `GIT_*` và mọi biến lạ).
- Trần Stop: 2 lần chặn mỗi lượt dừng; sau lần cho qua bộ đếm về 0.
- Phiên thuộc kế hoạch (ticket #62): phiên có một lệnh được hook cho qua mà sửa tệp trong `owned`, hoặc chạy `onecrew verdict run`, `plan amend|advise|respond`, `engine-role run|next`, `engine step|verify` nêu đúng tên kế hoạch (kể cả từ subagent). Ghi ở `.onecrew/plan-sessions/`. Phiên khác không bao giờ bị Stop chặn; chặn ghi tệp (`hook check`) không đổi.
- Lời nhắc: mốc `owner-manual`, mốc chưa kết luận hay hết lượt sửa, hoặc bản sửa đang chờ duyệt thì chỉ nói đang chờ chủ. Mốc máy thì nêu lệnh `verdict run` kèm câu dặn đừng chạy khi chủ là người chạy hay việc chưa xong. Sau khi `stop_cap` thả phiên, số lần nhắc đếm lại từ đầu.
- Giới hạn yêu cầu gửi chủ sở hữu (CREQ): mọi loại câu hỏi đều đếm vào trần 2 và đều cần `reason` ≤ 200 ký tự khi cổng bật.

## Sau review Opus lần 2 (gói v2-fix: C9, C10, C13, stop)

- **Git** (C9): quy tắc đẩy nhận `git`, `git.exe`, có hoặc không đường dẫn đầy đủ và dấu ngoặc (hook thử cả dạng đã bỏ ngoặc), cộng `push`, `send-pack`, `http-push`, `git -C d push`, `git config alias.*`. `permissions.deny` có thêm `*git.exe*push*`, `*send-pack*`, `*http-push*`.
- **Ghi file lồng trong chuỗi** (C10): đích ghi được tìm trên lệnh gốc, trên dạng bỏ ngoặc/backtick/dấu mũ, và (đệ quy ≤3 tầng) trong từng đoạn nằm trong ngoặc: `iex '…'`, `powershell -c "…"`, `cmd /c "…"`, `bash -c '…'`. Đường dẫn có dấu cách trong ngoặc có thể bị cắt ở dấu cách, và lỗi theo hướng chặn. Vẫn là đọc chữ của lệnh, không phải ranh giới an ninh.
- **Động từ của owner** (C11/C13): `plan.require_owner` tự từ chối khi có biến phiên AI (xem `docs/v2-step0.vi.md`); `ownership.refuse_argv` và `bash_deny` phủ thêm `plan unknown close --by owner`, `plan poc record --by owner` (kể cả viết tắt `--b`).
- **Trần dừng** (`stop`): hợp đồng có `stop {max_stuck, max_repairs_total}` (mặc định 3 và 8; `max_stuck` 2–10, `max_repairs_total` 1–50; bản revision cũ không có trường thì dùng mặc định). `max_stuck`: số lần thất bại **liên tiếp của một mốc trên cùng một artifact** (AI chạy lại mà không đổi gì); chạm trần thì dừng. `max_repairs_total`: tổng verdict không đạt trên mọi mốc của revision; vượt trần thì dừng. Thứ tự xét lý do: `max_repairs` của mốc, rồi `max_repairs_total`, rồi `max_stuck`. Dừng = sự kiện `milestone.stopped` (có `reason`), plan `stopped_with_report`, đúng một câu hỏi `v2.plan_stopped` (tính vào `attention.questions`). AI không nới được trần: đổi trần là amend + duyệt lại.

## Kế hoạch `stopped_with_report` (job 4, bản 4)

Khi kế hoạch dừng, hook chặn tất cả: Edit/Write/MultiEdit/NotebookEdit và MỌI lệnh Bash/PowerShell đều exit 2, kể cả `cat` và `git status`; không có allowlist. Một allowlist lệnh shell (đã thử trong job 4) luôn có lối lách qua dấu nháy, `cd`, đường dẫn trùng tên chương trình hay tham số chạy lệnh, nên chủ sở hữu chọn bỏ hẳn. Để đọc bằng chứng (receipt, diff, tệp) khi dừng, dùng công cụ Read, Grep và Glob: chúng không đi qua hook này. Thông báo chặn nói rõ điều đó. Trạng thái `accepted` không bị hook chặn từ trước.

## Hook `Stop` biết chờ (job 11a)

`Stop` vẫn chặn kế hoạch chưa xong (tối đa `STOP_BLOCK_CAP` lần mỗi phiên, rồi thả), nhưng thả ngay (exit 0, ghi `logged` với `rule: stop_waiting`, không phải `stop_blocked`) khi kế hoạch đang chờ một việc không phải của phiên: (1) có `verdict.receipt_issued` cho mốc của revision đang chạy mà chưa có `verdict.recorded` sau nó, hoặc (2) có câu hỏi chủ sở hữu còn mở (request `pending` trên task neo). `active_plan.build` tính hai điều này vào trường `waiting` của tệp kế hoạch hoạt động (`receipt_without_verdict`, `open_questions`); hook chỉ đọc trường đó sau khi làm mới từ ledger. Hạn chế đã biết: biên lai chỉ được ghi SAU khi lệnh chạy xong, nên trong lúc `verdict run` còn đang chạy nền thì ledger chưa có gì để hook thấy; hook chỉ nhận ra giai đoạn "đã có biên lai, chưa có verdict" (thường rất ngắn) và câu hỏi mở.
