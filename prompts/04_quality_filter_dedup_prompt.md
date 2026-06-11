# PROMPT 04 — Lọc chất lượng ảnh và khử trùng lặp

Hãy triển khai:

- `src/dataset_builder/quality.py`
- `src/dataset_builder/dedup.py`
- `scripts/04_quality_filter.py`
- `scripts/05_dedup.py`

Mục tiêu quality filter:

Loại hoặc đánh dấu ảnh có vấn đề:

- File hỏng, không mở được.
- Width/height nhỏ hơn cấu hình, mặc định `< 300px`.
- Ảnh quá mờ bằng variance of Laplacian.
- Ảnh gần như đơn sắc/quá tối/quá sáng.
- Ảnh có aspect ratio quá dị thường.
- Ảnh không phải RGB sau convert.

Không xóa ngay. Hãy chuyển trạng thái trong metadata:

```text
quality_status = accepted | rejected | warning
reject_reason = low_resolution | corrupt_file | too_blurry | too_dark | too_bright | invalid_aspect_ratio | ...
```

Mục tiêu dedup:

- Tính `sha256` để bắt exact duplicate.
- Tính perceptual hash bằng `imagehash.phash` để bắt near-duplicate.
- Dedup trong cùng class và toàn dataset.
- Nếu ảnh gần trùng, giữ ảnh có resolution cao hơn hoặc metadata/license rõ hơn.

Output:

- Cập nhật `data/metadata_cleaned.csv`.
- `reports/quality_report.csv`.
- `reports/duplicate_report.csv`.
- `reports/rejected_images.csv`.

Lệnh chạy:

```bash
python scripts/04_quality_filter.py --config configs/config.example.yaml
python scripts/05_dedup.py --config configs/config.example.yaml
```

Yêu cầu:

- Không đưa ảnh `rejected` vào split dataset.
- Ảnh `warning` phải đưa vào review thủ công.
- Có option `--copy-accepted` để copy ảnh đạt chất lượng sang `data/reviewed/pending/`.
