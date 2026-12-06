# Chạy lại kiểm tra nghiên cứu OneCrew

Cần Git và Python 3.10 trở lên. Phần kiểm demo cần Node.js 20 trở lên và Chromium hoặc Google Chrome. Các lệnh dưới đây dùng shell trên macOS hoặc Linux.

## Kiểm tra từ một bản clone mới

```sh
git clone --single-branch --branch codex/claude-cli-ui-research https://github.com/tamnguyendev/one-crew.git
cd one-crew
python3 research/tools/collect.py
python3 research/tools/verify-extra.py
```

`collect.py` đối chiếu SHA-256 của từng mục trong bảng kiểm kê với nội dung trong checkout. Thêm `--output ../onecrew-public-files` để gom các tệp đã kiểm vào một thư mục mới. Bản kiểm kê hiện có 4.616 mục, trỏ đến 2.987 đường dẫn riêng.

`verify-extra.py` đọc Git tree của `HEAD`, kiểm checksum, các trường được phép công bố và tính nhất quán của 56 biên nhận với báo cáo chi tiết. Có thể chọn một commit đã có hồ sơ này bằng `--ref COMMIT`. Chạy Python ở chế độ mặc định để bật các phép kiểm.

## Mở và thử 11 demo

```sh
npm install --prefix research/tools --no-save --package-lock=false playwright@1.62.1
research/tools/node_modules/.bin/playwright install chromium
node research/tools/demo-check.cjs
```

Nếu máy đã có Google Chrome, có thể bỏ bước tải Chromium và chạy `node research/tools/demo-check.cjs --channel chrome`. Script mở từng tệp HTML trong ngữ cảnh ngoại tuyến và bấm một điều khiển trên mỗi demo. Bất kỳ lỗi tải trang, lỗi JavaScript hoặc thao tác thất bại nào trong lần thử đều làm lệnh trả mã lỗi.

## Đối chiếu với đầu vào gốc tại lab

Đặt `ONECREW_BLOBS` trỏ tới thư mục snapshot gốc trên máy lab. Thư mục này chứa các tệp đặt tên theo SHA-256. Khi có đầu vào đó, chạy từ bản clone:

```sh
python3 research/tools/extract.py --blobs "$ONECREW_BLOBS"
python3 research/tools/verify-extra.py --blobs "$ONECREW_BLOBS"
```

`extract.py` dựng lại toàn bộ báo cáo chi tiết từ 56 snapshot, rồi so từng byte với `workflow-details.json`. Mặc định lệnh chỉ báo kết quả so khớp. Thêm `--output ../workflow-details.rebuilt.json` để lưu bản JSON công khai vào tệp mới. `verify-extra.py --blobs` kiểm độc lập SHA-256 bản gốc, mã thoát từng phép kiểm và thứ tự các sự kiện giao–nhận.

Để chạy lại bước thu thập với đầu vào Mac, đặt `ONECREW_STUDY` trỏ tới thư mục `multi-agent` và `ONECREW_DEMOS` trỏ tới thư mục demo gốc:

```sh
python3 research/tools/collect.py --study-root "$ONECREW_STUDY" --demo-source "$ONECREW_DEMOS"
```

Collector chỉ xét các mục đã ghi trong bảng kiểm kê công khai. Khi có thư mục lab, nó đọc SQLite tại chỗ ở chế độ chỉ đọc để dựng lại các bản xuất job và attempt. Những mục đã tách dữ liệu riêng được lấy từ bản công bố. Mỗi mục phải khớp SHA-256 đã lưu trước khi được ghi ra. Cả bốn script nhận `--repo` nếu muốn chỉ định một checkout khác.
