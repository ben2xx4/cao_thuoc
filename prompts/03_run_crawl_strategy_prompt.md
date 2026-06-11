# PROMPT 03 — Tạo chiến lược crawl theo 70 class

Hãy triển khai `src/dataset_builder/query_builder.py` và script `scripts/02_build_queries.py`, sau đó cập nhật `scripts/03_crawl_sources.py` để dùng query strategy.

Mục tiêu:

Với mỗi class trong `data/label_map.csv`, tạo danh sách query theo thứ tự ưu tiên:

1. Tên khoa học đầy đủ.
2. Tên khoa học bỏ tác giả, chỉ giữ genus + species.
3. Tên tiếng Việt dạng `cây <tên>`.
4. Tên tiếng Việt dạng `<tên> cây thuốc`.
5. Tên khác/synonym nếu có.
6. Query bộ phận cây tùy class: `leaf`, `flower`, `fruit`, `seed`, `root`, `rhizome`, `plant`.

Ví dụ:

```text
Gừng / Zingiber officinale Roscoe
- Zingiber officinale
- Zingiber officinale plant
- Zingiber officinale leaf
- Zingiber officinale rhizome
- cây gừng
- củ gừng tươi
- gừng cây thuốc
```

Output:

- `data/crawl_queries.csv`
- `reports/query_plan.md`

Schema `data/crawl_queries.csv`:

```csv
class_id,folder_name,ten_viet,ten_khoa_hoc,query,query_type,priority,plant_part,source_hint
```

Thêm cấu hình trong `configs/config.example.yaml`:

```yaml
target_images_per_class: 200
min_images_per_class: 80
sources:
  wikimedia:
    enabled: true
    limit_per_class: 60
  gbif:
    enabled: true
    limit_per_class: 80
  inaturalist:
    enabled: true
    limit_per_class: 80
```

Chiến lược crawl:

- Crawl theo round, không crawl một class quá nhiều trước.
- Ưu tiên class có số ảnh thấp.
- Nếu class đạt `target_images_per_class`, bỏ qua.
- Nếu ảnh thiếu sau 3 source, ghi vào `reports/low_coverage_classes.csv`.
- Lưu log crawl vào `reports/crawl_log.csv`.

Cần có lệnh:

```bash
python scripts/02_build_queries.py --config configs/config.example.yaml
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source all --round-robin
```
