# PROMPT 00 — Master prompt: tạo repo crawl-only dataset 70 cây thuốc

Bạn là Codex/AI coding agent. Hãy làm việc trong repo hiện tại và xây dựng một pipeline Python hoàn chỉnh để tạo dataset ảnh cho bài toán phân loại 70 cây thuốc YHCT.

Quan trọng: phiên bản này **không dùng Kaggle**. Không tạo `kaggle_importer.py`, không tạo script import Kaggle, không mapping Kaggle.

Nguồn nhãn chuẩn:

- `seed/70_plants_seed.csv`
- `seed/source_urls.txt`
- Hai trang Tra cứu dược liệu P1/P2 trong `source_urls.txt`

Nguồn ảnh cần hỗ trợ:

1. Wikimedia Commons API.
2. GBIF API.
3. iNaturalist API.
4. Manual/self-collected folder, chỉ để người dùng tự thêm ảnh sau này.

Ràng buộc pháp lý/đạo đức:

- Không bypass robots.txt, captcha, paywall hoặc điều khoản website.
- Không crawl ảnh hàng loạt từ Tra cứu dược liệu nếu chưa rõ license. Chỉ dùng trang đó để lấy label/tên khoa học/tên khác/họ thực vật/công dụng.
- Ưu tiên nguồn có metadata/license rõ.
- Mọi ảnh phải có metadata: `source_url`, `source_name`, `source_type`, `license`, `author`, `crawl_query`, `sha256`, `phash`.
- Có rate limit, timeout, retry hợp lý.
- Có dry-run mode cho crawler.
- Có resume mode: nếu ảnh đã tải rồi thì không tải lại.

Hãy tạo cấu trúc repo:

```text
70-medicinal-plant-crawl-only/
  README.md
  requirements.txt
  configs/
    config.example.yaml
  seed/
    70_plants_seed.csv
    source_urls.txt
  src/
    dataset_builder/
      __init__.py
      config.py
      label_map.py
      query_builder.py
      crawlers/
        __init__.py
        base.py
        wikimedia.py
        gbif.py
        inaturalist.py
      download.py
      quality.py
      dedup.py
      metadata.py
      split.py
      reports.py
      review_app.py
      cli.py
  scripts/
    01_validate_labels.py
    02_build_queries.py
    03_crawl_sources.py
    04_quality_filter.py
    05_dedup.py
    06_launch_review.py
    07_split_dataset.py
    08_generate_report.py
  data/
    raw_crawled/
    raw_manual/
    reviewed/
    curated/
  reports/
  tests/
```

Yêu cầu kỹ thuật:

- Python 3.10+.
- Dùng `pandas`, `requests`, `beautifulsoup4`, `Pillow`, `imagehash`, `opencv-python`, `tqdm`, `PyYAML`, `scikit-learn`, `streamlit`.
- Có CLI bằng `argparse` hoặc `typer`.
- Mọi script phải có logging rõ ràng.
- Có unit test cơ bản cho label loading, query building, hashing, duplicate filtering.

Pipeline cần chạy được theo flow:

```bash
python scripts/01_validate_labels.py --labels seed/70_plants_seed.csv --source-urls seed/source_urls.txt
python scripts/02_build_queries.py --config configs/config.example.yaml
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source wikimedia --dry-run
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source wikimedia
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source gbif
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source inaturalist
python scripts/04_quality_filter.py --config configs/config.example.yaml
python scripts/05_dedup.py --config configs/config.example.yaml
python scripts/06_launch_review.py --config configs/config.example.yaml
python scripts/07_split_dataset.py --config configs/config.example.yaml
python scripts/08_generate_report.py --config configs/config.example.yaml
```

Output cuối:

```text
data/curated/
  train/001_Bac_ha/*.jpg
  val/001_Bac_ha/*.jpg
  test/001_Bac_ha/*.jpg
  ...
data/metadata.csv
reports/dataset_summary.html
reports/class_counts.csv
reports/rejected_images.csv
reports/license_summary.csv
reports/crawl_coverage_by_class.csv
```

Hãy triển khai code sạch, có comment cần thiết, nhưng không viết dài dòng. Sau khi tạo xong, in hướng dẫn chạy từng bước trong README.
