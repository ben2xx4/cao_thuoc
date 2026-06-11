# PROMPT 05 — Tạo tool duyệt ảnh thủ công

Hãy triển khai `src/dataset_builder/review_app.py` và script `scripts/06_launch_review.py`.

Mục tiêu:

Tạo app Streamlit để duyệt ảnh sau crawl/lọc chất lượng.

Input:

- `data/metadata_cleaned.csv`
- folder ảnh trong `data/raw_crawled/`

Tính năng bắt buộc:

1. Filter theo class_id, tên cây, source, quality_status, review_status.
2. Hiển thị ảnh lớn, metadata, source_url, license, author, query.
3. Nút quyết định:
   - Accept
   - Reject
   - Uncertain
   - Need expert review
4. Cho phép nhập `review_note`.
5. Cho phép sửa `plant_part`: leaf, flower, fruit, seed, root, rhizome, whole_plant, dried_medicine, unknown.
6. Lưu kết quả vào `data/metadata_reviewed.csv`.
7. Không mất trạng thái khi reload app.

Review status:

```text
review_status = pending | accepted | rejected | uncertain | need_expert_review
```

Lệnh:

```bash
python scripts/06_launch_review.py --config configs/config.example.yaml
```

Streamlit command nội bộ có thể là:

```bash
streamlit run src/dataset_builder/review_app.py -- --config configs/config.example.yaml
```

Quy tắc:

- Ảnh `uncertain` và `need_expert_review` không được đưa vào train/val/test.
- Ảnh dược liệu khô chỉ dùng nếu cấu hình `allow_dried_medicine: true`.
- Với bài toán phân loại cây tươi, ưu tiên `leaf`, `flower`, `whole_plant`, `fruit`, `rhizome/root` tùy loài.
