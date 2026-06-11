# PROMPT 06 — Chia train/val/test và tạo báo cáo dataset

Hãy triển khai:

- `src/dataset_builder/split.py`
- `src/dataset_builder/reports.py`
- `scripts/07_split_dataset.py`
- `scripts/08_generate_report.py`

Input:

- `data/metadata_reviewed.csv`

Chỉ dùng ảnh thỏa:

```text
quality_status in [accepted, warning]
review_status == accepted
duplicate_status != duplicate_removed
```

Chia split:

- train 70%
- val 15%
- test 15%
- stratify theo class_id
- không để exact duplicate hoặc near-duplicate rơi vào nhiều split khác nhau
- nếu một class có quá ít ảnh, ghi cảnh báo vào report

Output folder:

```text
data/curated/
  train/001_Bac_ha/*.jpg
  val/001_Bac_ha/*.jpg
  test/001_Bac_ha/*.jpg
```

Output metadata:

- `data/metadata_final.csv`
- `reports/class_counts.csv`
- `reports/split_counts.csv`
- `reports/license_summary.csv`
- `reports/source_summary.csv`
- `reports/plant_part_summary.csv`
- `reports/dataset_summary.html`
- `reports/dataset_summary.md`

Báo cáo phải có:

1. Tổng số ảnh raw / cleaned / reviewed / final.
2. Số ảnh mỗi class.
3. Class thiếu ảnh, dưới `min_images_per_class`.
4. Phân bố source.
5. Phân bố license.
6. Phân bố plant_part.
7. Top nguyên nhân reject.
8. Cảnh báo class có `needs_review=true` ở label map.
9. Gợi ý query bổ sung cho class thiếu.

Lệnh:

```bash
python scripts/07_split_dataset.py --config configs/config.example.yaml
python scripts/08_generate_report.py --config configs/config.example.yaml
```
