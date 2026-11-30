# Trang theo dõi hai thứ tiếng (English / Tiếng Việt)

## Trang chọn ngôn ngữ thế nào
Mỗi lượt xem (`/`, `/overview`, `/sessions`, `/direction`, trang lỗi và `/api/...`) lấy ngôn ngữ từ nguồn đầu tiên có giá trị đúng `vi` hoặc `en`:

1. `lang=` của địa chỉ;
2. cookie `onecrew-lang` của trình duyệt;
3. `"lang"` trong `<state root>/tracking.json` của sổ (đọc lại mỗi yêu cầu);
4. không có gì thì tiếng Anh (kể cả sổ cũ chưa chọn).

Giá trị khác (kể cả `EN` hay rỗng) coi như không có và không bao giờ in lại vào trang. Mở trang không hỏi gì.

## Đổi ngôn ngữ trên trang
Đầu mọi trang có `English · Tiếng Việt`: hai liên kết tới đúng địa chỉ đang xem với `lang=en` hoặc `lang=vi`, giữ tham số khác và phần `#...`.

Khi địa chỉ có `lang=vi` hay `lang=en`, trang ghi cookie `onecrew-lang` (`Path=/; Max-Age=31536000; SameSite=Strict`); không có thì không ghi. Cookie do script trang ghi, server không ghi gì và vẫn chỉ nhận GET. Cookie dùng chung cho mọi trang theo dõi trên máy này (mọi sổ) trong trình duyệt đó.

## Liên kết giữ ngôn ngữ thế nào
- Địa chỉ có `lang=en`: mọi liên kết và lời gọi `/api/` của trang mang `lang=en`.
- Địa chỉ có `lang=vi`: ngôn ngữ được nhớ bằng cookie. Liên kết của trang do server dựng chỉ mang thêm `lang=vi` khi bỏ nó đi thì trang không còn ra tiếng Việt (cookie và `tracking.json` không cho tiếng Việt).
- Địa chỉ không có `lang`: liên kết không mang `lang`, để bấm theo liên kết không thành một lựa chọn.

## Chọn khi cài đặt
- `onecrew init --lang en|vi` lưu `"lang"` vào `<state root>/tracking.json`, giữ mọi khóa khác.
- Chạy tay không có `--lang` và không `--yes`: init hỏi (`1` hoặc `en`: tiếng Anh; `2` hoặc `vi`: tiếng Việt; Enter hay câu khác: giữ lựa chọn cũ, chưa có thì tiếng Anh).
- `--yes`, hay không có bàn phím: không hỏi, không ghi.
- `tracking.json` hỏng: giữ nguyên, init nói ra.

`tracking.json` chỉ có `"lang"` (hoặc thêm khóa của trang gộp) không đặt cổng: cổng như khi không có tệp.

## Không đổi
- Dòng lệnh (`onecrew track list`, `show`, `evidence`, `--json`) vẫn tiếng Việt như trước.
- Chữ của `init`, `doctor`, `owner` theo `ONECREW_LANG` (`messages.py`); `ONECREW_LANG` không ảnh hưởng trang, `"lang"` của sổ không ảnh hưởng chữ đó.
- Khóa JSON và giá trị mã (status, kind, tone, state...) giống nhau ở hai ngôn ngữ.

## Chữ nào không dịch
Chữ người viết không dịch: tiêu đề, mục tiêu, câu hỏi và lựa chọn của chủ, câu giao việc, tên kế hoạch, tên dự án. Câu tự do do chương trình khác ghi cũng không dịch: dòng cuối đầu ra của bộ kiểm, lời reviewer, lý do dừng, câu của hook. Nhãn cố định do mô-đun khác đưa vào trang (`owner_results`, `session_observe`, đầu câu biên nhận của `report`, `finding_blocker`) được dịch ở tầng trang theo dõi; các mô-đun đó không đổi.

## Bảng chữ `tracking_text`
`onecrew/v2/tracking_text.py` là bảng chữ riêng của trang theo dõi:

- Khóa là đúng chữ Việt viết trong mã; `t(khóa)` trả chính khóa, trừ khi ngôn ngữ của lượt xem là `en`.
- `PY`: chữ do Python dựng (có thể có chỗ giữ `{tên}`). `PAGE`: mảnh của markup, style và script; bản tiếng Anh thay mọi mảnh trong một lượt, mảnh dài trước.
- Server đặt ngôn ngữ cho từng yêu cầu (`use`); ngoài server mặc định tiếng Việt.

Thêm chữ mới trên trang: viết chữ Việt như thường, bọc `t(...)` nếu Python dựng (rồi thêm vào `PY`), hoặc thêm mảnh vào `PAGE` nếu là chữ trong trang/script. Đổi một chữ Việt thì đổi cả khóa. `tests/test_trangen.py` dò chữ Việt còn sót trên các trang tiếng Anh. Test dựng trang trên sổ tạm mà so chữ Việt gọi `keep_vietnamese(<sổ tạm>)` (`tests/ngonngu_vi.py`).

## Khối `lang-choice`
Chỗ đổi ngôn ngữ và script ghi cookie nằm trong khối `<!--lang-choice-->…<!--/lang-choice-->` (HTML) hay `/*lang-choice*/…/*/lang-choice*/` (JS).
