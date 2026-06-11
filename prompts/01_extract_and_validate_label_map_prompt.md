# PROMPT 01 — Trích xuất và validate label map 70 cây thuốc

Hãy triển khai module `src/dataset_builder/label_map.py` và script `scripts/01_validate_labels.py`.

Mục tiêu:

1. Đọc `seed/70_plants_seed.csv`.
2. Đọc 2 URL trong `seed/source_urls.txt`.
3. Crawl HTML của 2 trang Tra cứu dược liệu để trích xuất thông tin nhãn nếu có thể:
   - số thứ tự/class_id
   - tên tiếng Việt
   - tên khác
   - tên khoa học
   - họ thực vật nếu có
   - công dụng/mô tả ngắn nếu có
4. So sánh thông tin trích xuất với `70_plants_seed.csv`.
5. Xuất ra:
   - `data/label_map.csv`
   - `reports/label_validation_report.csv`
   - `reports/label_validation_report.md`

Ràng buộc:

- Không tải ảnh từ 2 trang này.
- Chỉ dùng 2 trang này để lấy/kiểm tra nhãn.
- Nếu HTML khó parse, vẫn phải fallback dùng `seed/70_plants_seed.csv`.
- Các dòng có `NEEDS_REVIEW_FROM_SOURCE`, thiếu tên khoa học hoặc nghi lỗi chính tả phải đánh dấu `needs_review=true`.

Schema `data/label_map.csv`:

```csv
class_id,folder_name,ten_viet,ten_khac,ten_khoa_hoc,ho_thuc_vat,source_part,source_url,needs_review,notes
```

Chuẩn hóa `folder_name`:

- Không dấu tiếng Việt.
- Thay khoảng trắng bằng `_`.
- Format: `001_Bac_ha`, `028_Gung`, `049_Nghe`.

Validation bắt buộc:

- Đủ đúng 70 class.
- `class_id` từ `001` đến `070` không trùng.
- Không có `ten_viet` trống.
- Cảnh báo nếu `ten_khoa_hoc` trống hoặc chứa `NEEDS_REVIEW`.
- Cảnh báo nếu một tên khoa học xuất hiện ở nhiều class.

Sau khi viết code, cập nhật README phần “Validate labels”.
