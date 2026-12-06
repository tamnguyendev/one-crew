# Lesson 1.1 nhìn từ OneCrew

Tài liệu học kèm cho ứng dụng sổ chi tiêu. Đối chiếu OneCrew v2 ở commit `a8ae4d1`. Ví dụ dưới đây mô tả cách áp dụng kiến trúc cho Task 1. Bài tập đang ở mốc chuẩn bị agent.

## Ai làm gì khi thêm danh mục?

| Trách nhiệm | Trong bài Claude Code | Trong OneCrew |
|---|---|---|
| Làm rõ yêu cầu | Bạn viết Task 1 trong `SPEC.md`. | Phiên trao đổi ghi lời chủ sở hữu. Phiên điều phối đưa yêu cầu vào hợp đồng, nêu phạm vi và điều kiện đạt. Chủ sở hữu duyệt. |
| Phân công | Lead gọi executor bằng tên. | Phiên điều phối giao việc có mục tiêu, phạm vi file và cách kiểm. Khi dùng engine, node có phụ thuộc, đầu ra và trạng thái trong sổ. |
| Thực hiện | Executor sửa ứng dụng và bổ sung test. | Worker nộp bản thay đổi. Việc đã giao, đã tạo đầu ra và đã kiểm đạt có dấu vết riêng. |
| Kiểm tra | Reviewer đọc diff, chạy test và phản hồi cho lead. | Phiên kiểm có thể kiểm lại độc lập. Với verifier v2 loại `reviewer`, model nhận diff và tiêu chí. Muốn vừa chạy test vừa chấm diff bằng reviewer, khai hai mốc. |
| Nghiệm thu | Lead commit khi các điều kiện của bài đạt. | Chủ sở hữu nghiệm thu bản đã kiểm. Một commit hoặc một lời `PASS` chưa đủ để đóng plan là đã nghiệm thu. |

## Ba khái niệm Managed Agents

- **Subagents** giúp hình dung lúc điều phối giao việc trực tiếp và hỏi lại người làm. Hai file agent trong Lesson 1.1 được Claude Code nạp. Việc chúng tồn tại không tự sinh node hoặc biên nhận OneCrew.
- **Workflows** gần với phần chạy công việc có phụ thuộc trong engine v2. Managed Agents có thể viết chương trình điều phối lúc chạy. Trong OneCrew, hợp đồng đã duyệt, quyền và bằng chứng của từng node quyết định kết quả nào được dùng tiếp.
- **Advisor** gần với `plan advise` ở mục đích lấy thêm ý kiến. Cố vấn OneCrew xem nguồn yêu cầu, quyết định và thứ tự mốc theo quy tắc của chủ. Cố vấn gắn với revision của plan. Phiên kiểm và verifier đánh giá bản mã ở một bước khác.

## Ví dụ nghiệm thu Task 1

1. Chủ duyệt hành vi: `" Food "` được lưu thành `"food"`, bỏ danh mục khi thêm thì lưu `"other"`, khoản cũ thiếu khóa được hiểu là `"other"`. Lọc theo danh mục thuộc Task 2.
2. Worker giao diff và test. Phép kiểm ghi mới chạy CLI với tệp dữ liệu thử; phép kiểm đọc cũ dùng một bản ghi thực sự thiếu khóa. Giữ phép kiểm tổng theo tháng đã có.
3. Phiên kiểm đối chiếu kết quả với bản mã cụ thể. Lời `PASS` trong chat chỉ là báo cáo cho đến khi có bằng chứng phù hợp với mốc.
4. Chủ xem diff và nghiệm thu. Plan v2 ghi outcome. Nếu phát hiện lỗi, sửa và kiểm lại có bằng chứng thì có thể ghi lesson cho việc sau. Ví dụ: “Khi thêm trường dữ liệu, thử với bản ghi được tạo trước khi trường đó tồn tại.”

## Đọc trong mã nguồn

- [Ba vai trò của OneCrew](../../one-crew/docs/vai3/dieu-phoi.vi.md) · [Phiên kiểm](../../one-crew/docs/vai3/kiem.vi.md) · [Phiên trao đổi](../../one-crew/docs/vai3/trao-doi.vi.md)
- [Engine v2](../../one-crew/onecrew/v2/engine.py) · [Cố vấn plan](../../one-crew/docs/v2-advisor.vi.md) · [Verifier reviewer](../../one-crew/docs/v2-reviewer.vi.md)
- [Nghiệm thu](../../one-crew/onecrew/v2/plan.py) · [Outcome](../../one-crew/onecrew/v2/outcome.py) · [Bài học từ sự cố](../../one-crew/onecrew/v2/incidents.py)
- [Task 1 của bạn](lesson-1.1/SPEC.md) · [Multiagent orchestration của Anthropic](https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration)
