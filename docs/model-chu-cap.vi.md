# Danh sách model chủ cấp

## Cách ghi

Hợp đồng có thể có khóa cấp cao `models`, dạng `{provider: [model, ...]}`:

```json
"models": {
  "codex": ["gpt-6-astra"],
  "claude": ["claude-sonnet-5-5", "claude-haiku-5-5"]
}
```

Provider là `claude`, `codex` hoặc `kiro`; mỗi provider ghi 1 đến 20 model, không trùng. Danh sách được niêm phong cùng hợp đồng khi chủ duyệt.

Không có khóa `models` thì mọi thứ chạy như trước, không giới hạn và không cảnh báo.

## Chỗ bị từ chối khi có danh sách

- `plan propose`, `plan amend`, `plan lint`: người soát của mốc hoặc cố vấn (`advisor`) dùng model ngoài danh sách.
- Sửa kế hoạch nội bộ (kể cả sửa lỗi, lập lại kế hoạch, chuẩn bị test): việc con ghim model ngoài danh sách, hoặc không ghim `executor`. Việc tích hợp cũng phải ghim.
- Lượt gọi model đo của gốc (người soát): từ chối trước khi tạo việc hay tính lượt. Chỉ lượt có nhãn riêng mà provider không phải `claude`, `codex` hay `kiro` (lời khuyên Jev) mới không bị kiểm; có nhãn mà gọi một trong ba provider đó thì vẫn bị kiểm.
- `plan advise`: từ chối trước khi gọi, không ghi gì.

Lời từ chối nêu provider, model và danh sách.

## So nguyên văn

Model được so nguyên văn, theo đúng provider: khác chữ hoa thường, thêm tiền tố hay hậu tố, hoặc ghi dưới provider khác đều là model ngoài danh sách.

## Đổi danh sách

Danh sách chỉ đổi bằng `amend` và chủ duyệt lại. Sau đó phải sửa lại kế hoạch nội bộ rồi mới chạy tiếp được.

## Tính khác hãng khi qua Kiro

Kiro chạy được model của nhiều hãng, nên hãng được tính theo model (`claude-*`, `gpt-*`, `gemini-*`...):

- Người viết đi qua Kiro: hãng là hãng của model người viết.
- Người soát là `kiro`: hãng là hãng của model người soát.
- Model không nói được hãng (ví dụ `auto`): mức là `unknown_author_vendor`, kể cả khi phía không rõ là người soát; ghi chú nói rõ phía nào.
- Cùng hãng, cùng model, hoặc cùng hãng mà không biết model người viết: từ chối.

Mức được ghi là mức yếu hơn giữa cách tính cũ và cách này, nên không bao giờ lỏng hơn trước. QC cũ (v1) không đổi.

## Điều không kiểm được

- Danh sách kiểm model được yêu cầu, không phải model Kiro thật sự chạy: Kiro không báo model đã dùng.
- Đường cũ ngoài engine v2 (gửi việc kiểu cũ, QC cũ) chưa kiểm danh sách.
