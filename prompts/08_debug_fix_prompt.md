# PROMPT 08 — Debug/fix prompt

Bạn là Codex. Hãy đọc lỗi terminal hoặc log tôi cung cấp, sau đó sửa code trong repo.

Nguyên tắc sửa lỗi:

1. Không xóa chức năng đã hoạt động.
2. Không thêm Kaggle hoặc dependency không cần thiết.
3. Giữ pipeline crawl-only.
4. Nếu lỗi do API response thay đổi, thêm defensive parsing.
5. Nếu lỗi do network, thêm retry/timeout/log rõ ràng.
6. Nếu lỗi do file path, dùng `pathlib.Path` và tạo folder nếu chưa có.
7. Nếu lỗi metadata thiếu cột, thêm migration/fill default an toàn.
8. Sau khi sửa, cập nhật test hoặc thêm test tối thiểu.

Hãy trả lời:

- Nguyên nhân lỗi.
- File đã sửa.
- Cách chạy lại command.
- Kiểm tra nào đã pass.
