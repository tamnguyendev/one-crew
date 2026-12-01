# Trang theo dõi hai thứ tiếng (Tiếng Việt / English)

## Trang hỏi thế nào
Mở trang theo dõi (`/`, `/overview`, `/sessions`, `/direction`) mà địa chỉ không có `lang`, một lớp phủ kín trang hỏi **Tiếng Việt** hay **English**; không nút nào chọn sẵn.

- Chọn Tiếng Việt: lớp ẩn, ở lại trang.
- Chọn English: sang cùng địa chỉ có `lang=en` (giữ tham số khác và phần `#...`).
- Địa chỉ đã có `lang=vi` hay `lang=en`: không hỏi.

## Nhớ ở đâu
Câu trả lời nhớ bằng `sessionStorage` (khóa `onecrew-lang`): đi giữa các trang trong thẻ đang mở không hỏi lại; mở ở thẻ mới thì hỏi lại. Không dùng `localStorage`, không dùng cookie. Muốn đổi ngôn ngữ: mở trang ở thẻ mới (trang không có nút đổi).

## lang=en
- `lang` chỉ nhận đúng `vi` hoặc `en`. Giá trị khác (kể cả `EN` hay rỗng) coi như không có và không bao giờ in lại vào trang.
- `lang=en`: trang, trang lỗi và câu trả lời `/api/...` đọc bằng tiếng Anh; mọi liên kết và lời gọi `/api/` của trang tiếng Anh mang `lang=en`. Khóa JSON và giá trị mã (status, kind, tone, state...) giống bản không có `lang`.
- Không có `lang` hoặc `lang=vi`: trang như trước.
- Dòng lệnh (`onecrew track list`, `show`, `evidence`, `--json`) không đổi; `ONECREW_LANG` không ảnh hưởng trang.

## Chữ nào không dịch
Chữ người viết không dịch: tiêu đề, mục tiêu, câu hỏi và lựa chọn của chủ, câu giao việc, tên kế hoạch, tên dự án. Câu tự do do chương trình khác ghi cũng không dịch: dòng cuối đầu ra của bộ kiểm, lời reviewer, lý do dừng, câu của hook. Nhãn cố định do mô-đun khác đưa vào trang (`owner_results`, `session_observe`, đầu câu biên nhận của `report`, `finding_blocker`) được dịch ở tầng trang theo dõi; các mô-đun đó không đổi.

## Bảng chữ `tracking_text`
`onecrew/v2/tracking_text.py` là bảng chữ riêng của trang theo dõi (`messages.py` là của `init`, `doctor`, `owner`):

- Khóa là đúng chữ Việt viết trong mã; `t(khóa)` trả chính khóa, trừ khi ngôn ngữ của lượt xem là `en`. Nhờ vậy bản tiếng Việt giữ đúng từng byte.
- `PY`: chữ do Python dựng (có thể có chỗ giữ `{tên}`). `PAGE`: mảnh của markup, style và script; bản trang tiếng Anh được dựng một lần lúc nạp bằng cách thay mọi mảnh trong một lượt, mảnh dài trước.
- Ngôn ngữ đặt theo từng yêu cầu của server (`use`); mặc định tiếng Việt.

Thêm chữ mới trên trang: viết chữ Việt như thường, bọc `t(...)` nếu Python dựng (rồi thêm vào `PY`), hoặc thêm mảnh vào `PAGE` nếu là chữ trong trang/script. Đổi một chữ Việt thì đổi cả khóa. `tests/test_trangen.py` dò chữ Việt còn sót trên các trang tiếng Anh.

## Khối `lang-choice`
Mọi thứ mới trên trang tiếng Việt (lớp hỏi, style, đoạn script hỏi/lưu/chuyển) nằm trong khối `<!--lang-choice-->…<!--/lang-choice-->` (HTML) hay `/*lang-choice*/…/*/lang-choice*/` (CSS, JS). Bỏ các khối này đi thì trang tiếng Việt giống từng byte bản trước khi có tiếng Anh.
