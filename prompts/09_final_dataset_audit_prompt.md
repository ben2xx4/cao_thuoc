# PROMPT 09 — Audit cuối dataset crawl-only 70 cây thuốc

Hãy triển khai hoặc chạy audit cuối trước khi dùng dataset để train chính thức.

Input:

- `data/label_map.csv`
- `data/metadata_final.csv`
- `data/curated/`

Checklist audit:

1. Có đủ 70 folder class trong train/val/test.
2. Mỗi class có ít nhất `min_images_per_class` ảnh final, nếu không thì báo thiếu.
3. Không có ảnh trùng exact hash giữa train/val/test.
4. Không có near-duplicate vượt ngưỡng giữa train/val/test.
5. Không có ảnh `rejected`, `uncertain`, `need_expert_review` trong final.
6. Không có ảnh thiếu `source_url` hoặc `license` nếu source là Wikimedia/GBIF/iNaturalist.
7. Không có class thiếu tên khoa học mà chưa được đánh dấu `needs_review`.
8. Kiểm tra folder_name khớp class_id.
9. Kiểm tra file ảnh có mở được bằng PIL.
10. Xuất danh sách class cần crawl thêm.

Output:

- `reports/final_audit_report.md`
- `reports/final_audit_report.csv`
- `reports/classes_need_more_data.csv`
- `reports/train_val_test_leakage_check.csv`

Nếu audit fail, không coi dataset là final. Hãy in rõ bước cần sửa tiếp theo.
