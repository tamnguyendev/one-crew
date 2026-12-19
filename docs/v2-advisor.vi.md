# v2: nguồn yêu cầu, quyết định và cố vấn (job 9)

Hợp đồng v2 có thêm các trường TÙY CHỌN (hợp đồng cũ vẫn đọc được): `origin` {by, at, quote ≤500}, `decisions` [{id D1.., choice, alternative, cost}] (0–10), `items[].source` (`origin` hoặc id quyết định), `presentation` (lời của hai tin gửi chủ sản phẩm). `plan show` in origin, decisions, nguồn của từng mục và lời cố vấn mới nhất.

## Khi nào approve từ chối (mã lý do có kiểu)
- `origin_missing`: không có `origin`. `item_without_source`: có mục không có `source`. `unknown_decision`: `source` trỏ id không có trong `decisions` (luôn kiểm).
- `advice_missing`: `decisions` khác rỗng, HOẶC size M/L, mà revision đang duyệt chưa có sự kiện `plan.advised` dùng được. Size S không có quyết định thì không cần cố vấn.
- Ba lý do đầu và luật size M/L áp cho hợp đồng dùng bất kỳ trường mới nào, và cho MỌI hợp đồng khi file quy tắc đã có trong state-root. Hợp đồng cũ trong state-root chưa `plan rules init` không bị đòi (giữ test cũ). Phản đối của cố vấn không bao giờ chặn; chỉ việc thiếu lời cố vấn dùng được mới chặn.

## Ba câu hỏi cố định (`plan advise <tên> [--model <mã model>]`)
Một lần gọi `claude -p` như reviewer (không công cụ, thư mục trống, JSON). Mỗi câu trả `{verdict: ok|objection, note ≤300}`; chỉ xét theo file quy tắc.
- Q1: hợp đồng có làm nhiều hơn `origin.quote` yêu cầu không?
- Q2: có quyết định (hoặc việc thiếu quyết định cho một mặc định hiển nhiên) nào mâu thuẫn một quy tắc trong file không?
- Q3: thứ tự mục/mốc có trái một quy tắc không (vd. release trước khi chạy thử)?

Độc lập: cùng `qc_gate.independence` như reviewer, đối với tác giả của revision; cùng model hoặc tác giả không rõ model → từ chối trước khi gọi (tên tác giả phải là mã model, vd. `claude-fable-5-1`). Kết quả ghi `plan.advised` {revision, sha, model, independence, answers, usable, receipt}; receipt là blob chứa prompt, đầu ra thô và câu trả lời đã phân tích. Trả lời hỏng → `inconclusive`, không dùng được.

## File quy tắc
`examples/owner-rules.vi.md` (R1..R6 và mẫu 5 mục) → `plan rules init` chép sang `<state-root>/plans/owner-rules.md` nếu chưa có (không bao giờ ghi đè); `plan rules show` in ra. Thiếu file: `plan advise` ghi lời khuyên `inconclusive` với ghi chú "no owner-rules file", không gọi model và không tính là đã có lời cố vấn. Hook UserPromptSubmit thêm một dòng nêu đường dẫn file khi nó tồn tại.

## Chỗ thiếu theo mục tiêu (người soát kế hoạch, dev44)
Cùng lần gọi `plan advise` còn hỏi tối đa 8 `gaps` phán đoán theo mục tiêu đã ghim, mỗi cái `{angle, what, why, suggestion}` (góc `missing_work`, `real_trial`, `test_environment`, `interaction`, `other`; bốn góc đầu là gợi ý, không phải luật; chữ cắt ở 300 ký tự; góc lạ thành `other`). Người soát còn nhận điều kiện trước, cách nghiệm thu, vai, loại kiểm của từng mốc và tối đa 20 hợp đồng đang mở của cùng repo (mọi worktree; repo khác không gửi; mỗi hợp đồng tối đa 20 tệp; `open_contracts_dropped` đếm phần bỏ). Chúng và hợp đồng là dữ liệu, không phải lệnh.
- `plan.advised` và biên lai luôn có `gaps` (`null` khi lời trả lời không có). Phần gaps không phải danh sách, hay một mục thiếu hoặc rỗng `angle`, `what`, `why`, `suggestion` thì cả lời cố vấn thành `invalid_response`. Chỗ thiếu không bao giờ chặn duyệt: cổng (`step0`) không đổi. Sự kiện ghi trước thay đổi này không có `gaps` và hiện y như cũ.
- Thẻ xin duyệt có một dòng `Người soát kế hoạch <hãng> <model>` với tối đa 3 chỗ thiếu (mỗi chỗ 100 ký tự) và "và N chỗ thiếu nữa", thêm "chưa soát khác hãng" khi lời soát không dùng được hoặc không khác hãng. `plan show` in đủ chỗ thiếu và mức độc lập; `plan present` hiện cùng khối.
- Giới hạn: người soát không có công cụ đọc mã nên có thể nói chung chung. Thử bằng `scripts/thu-soatkh.ps1`.

## Người soát mặc định và vòng soát
Người soát mặc định của `plan advise`: hợp đồng không ghim advisor, không cờ `--provider`/`--model`/`--auth`, và tác giả bản (`author` hoặc `content_author`) là Claude thì là Kiro gpt-5.6-sol (`kiro` / `gpt-5.6-sol`). Tác giả không phải Claude giữ mặc định claude như cũ. Ghim và cờ y như cũ. Kiro hỏng (không cài, hết lượt, quá giờ, lỗi) thì lời soát chưa kết luận (`inconclusive`), provider `kiro`, lý do nêu Kiro và cách ghim người soát khác hoặc chạy với `--provider`/`--model`; không bao giờ tự sang Claude.

Lượt soát đếm theo bản có lời soát dùng được; tối đa 2 vòng sửa = 3 lượt soát. Lượt thứ 4 không bị chặn, thẻ ghi "quá 2 vòng sửa". Thẻ xin duyệt ghi "lượt soát k/3", "lead: đã sửa", "lead không sửa: <lý do>", "lead chưa trả lời". `onecrew plan respond <tên> --file <json> --author <model>` với tệp `{"responses": [{"gap": n, "action": "fixed"|"declined", "reason": "..."}]}` (`gap` từ 1, `reason` 1-300 ký tự) ghi lời lead vào sổ (sự kiện `plan.gaps_answered`, chỉ báo).
