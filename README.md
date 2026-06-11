# 70 cây thuốc YHCT - Crawl-only image dataset pipeline

Pipeline này xây dựng dataset ảnh cho 70 cây thuốc YHCT bằng cách crawl ảnh từ các nguồn có metadata/license rõ ràng, sau đó lọc chất lượng, lọc freshness để ưu tiên cây tươi/cây sống, khử trùng lặp, review thủ công, chia train/val/test và audit cuối. Pipeline này không dùng Kaggle, không import public dataset có sẵn và không tự động đưa ảnh raw vào train.

## Phạm vi

- Nguồn nhãn: `seed/70_plants_seed.csv` và 2 URL trong `seed/source_urls.txt`
- Nguồn ảnh: Wikimedia Commons API, GBIF API, iNaturalist API, Flickr API, Openverse API, EOL API
- Manual/self-collected: chỉ là folder đích để người dùng tự bổ sung về sau
- Không crawl ảnh từ Tra cứu dược liệu nếu chưa có xác nhận license
- Loại trừ ảnh dược liệu khô, herbarium specimen, powder/slice/processed medicine khỏi final dataset

## Cấu trúc dự án

```text
configs/
  config.example.yaml
  config.yaml
crawlers/
data/
  label_map.csv
  crawl_queries.csv
  metadata.csv
  metadata_raw.csv
  metadata_cleaned.csv
  metadata_reviewed.csv
  metadata_final.csv
  raw_crawled/
  raw_manual/
  reviewed/
  quarantine/
dataset/
  train/
  val/
  test/
logs/
prompts/
reports/
review_app/
scripts/
seed/
src/dataset_builder/
templates/
tests/
```

## Yêu cầu môi trường

- Python 3.10+
- Cài dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Thiết lập

1. Kiểm tra `configs/config.yaml`
2. Chỉnh `crawl.user_agent` sang email/liên hệ thực tế
3. Nếu dùng Flickr, export `FLICKR_API_KEY`
4. Nếu cần, copy `.env.example` thành `.env` và điền thông tin liên hệ

Ví dụ:

```bash
export FLICKR_API_KEY=your_key_here
```

## Chạy pipeline từ đầu đến cuối

### 1. Validate label map

Script này sẽ đọc seed CSV, cố gắng đối chiếu 2 URL nguồn, sinh `data/label_map.csv` và report chênh lệch.

```bash
python scripts/validate_label_map.py
```

Alias theo prompt:

```bash
python scripts/01_validate_labels.py --labels seed/70_plants_seed.csv --source-urls seed/source_urls.txt
```

### 2. Build query plan

Sinh danh sách query theo tên khoa học, tên Việt, tên khác và plant-part hints.

```bash
python scripts/build_queries.py
```

Alias theo prompt:

```bash
python scripts/02_build_queries.py --config configs/config.yaml
```

### 3. Dry-run crawl

Kiểm tra query và candidate trước khi tải.

```bash
python scripts/crawl_images.py --config configs/config.yaml --limit-per-class 20 --dry-run --class-id 028
python scripts/crawl_images.py --config configs/config.yaml --limit-per-class 20 --dry-run --class-id 049
```

Alias theo prompt:

```bash
python scripts/03_crawl_images.py --config configs/config.yaml --source wikimedia --dry-run
python scripts/03_crawl_sources.py --config configs/config.yaml --source all --round-robin
```

### 4. Crawl thật

```bash
python scripts/crawl_images.py --config configs/config.yaml --limit-per-class 50
```

Có thể chọn source cụ thể:

```bash
python scripts/03_crawl_sources.py --config configs/config.yaml --source wikimedia --limit-per-class 30
python scripts/03_crawl_sources.py --config configs/config.yaml --source gbif --limit-per-class 30
python scripts/03_crawl_sources.py --config configs/config.yaml --source inaturalist --limit-per-class 30
python scripts/03_crawl_sources.py --config configs/config.yaml --source flickr --limit-per-class 30
python scripts/03_crawl_sources.py --config configs/config.yaml --source openverse --limit-per-class 30
python scripts/03_crawl_sources.py --config configs/config.yaml --source eol --limit-per-class 20
```

### 5. Lọc chất lượng

```bash
python scripts/filter_quality.py --config configs/config.yaml
```

Alias theo prompt:

```bash
python scripts/04_filter_quality.py --config configs/config.yaml --copy-accepted
```

### 6. Lọc freshness

```bash
python scripts/filter_freshness.py --config configs/config.yaml
```

Freshness filter sẽ:

- ưu tiên ảnh cây tươi/cây sống
- reject ảnh herbarium, pressed specimen, dried medicine, powder, slice, processed herbal product
- giữ ảnh `uncertain` để review thủ công

### 7. Khử trùng lặp

```bash
python scripts/deduplicate.py --config configs/config.yaml
```

Alias theo prompt:

```bash
python scripts/05_deduplicate.py --config configs/config.yaml
```

### 8. Chuẩn bị manifest review thủ công

```bash
python scripts/build_review_manifest.py --config configs/config.yaml
python scripts/06_build_review_manifest.py --config configs/config.yaml
```

### 9. Review thủ công

Không bỏ qua bước này. Chỉ ảnh `review_status == accepted` và `freshness_status == fresh_likely` mới được vào split final mặc định.

```bash
python scripts/launch_review.py --config configs/config.yaml
```

Alias theo prompt:

```bash
python scripts/06_launch_review.py --config configs/config.yaml
```

### 10. Chia train/val/test

```bash
python scripts/split_dataset.py --config configs/config.yaml
```

Alias theo prompt:

```bash
python scripts/07_split_dataset.py --config configs/config.yaml
```

### 11. Report và audit

```bash
python scripts/generate_report.py --config configs/config.yaml
python scripts/audit_dataset.py --config configs/config.yaml
```

Alias theo prompt:

```bash
python scripts/08_generate_report.py --config configs/config.yaml
```

## CLI tối thiểu

- `python scripts/validate_label_map.py`
- `python scripts/build_queries.py`
- `python scripts/crawl_images.py --config configs/config.yaml --limit-per-class 20 --dry-run`
- `python scripts/crawl_images.py --config configs/config.yaml --limit-per-class 50`
- `python scripts/filter_quality.py`
- `python scripts/filter_freshness.py`
- `python scripts/deduplicate.py`
- `python scripts/build_review_manifest.py`
- `python scripts/split_dataset.py`
- `python scripts/audit_dataset.py`

## Chính sách dữ liệu

- Không import Kaggle
- Không mapping Kaggle
- Không train model chính trước khi dataset được review và audit
- Không đưa ảnh dried/herbarium/processed medicine vào final split
- Không đưa ảnh `pending`, `rejected`, `uncertain`, `need_expert_review` vào split
- Không dùng ảnh thiếu `source_url` hoặc license mơ hồ từ nguồn API nếu metadata không đủ
- Không xóa ảnh lỗi/trùng vĩnh viễn ngay; ảnh bị loại được chuyển vào `data/quarantine/`

## Ghi chú vận hành

- `data/metadata.csv` luôn phản ánh snapshot mới nhất của pipeline
- `data/metadata_raw.csv`, `data/metadata_cleaned.csv`, `data/metadata_reviewed.csv`, `data/metadata_final.csv` giữ lại trạng thái theo từng bước
- `reports/final_dataset_audit.md` là audit cuối trước khi train chính thức
- Các class có nghi ngờ về tên khoa học/đồng danh được đánh dấu `needs_review=true` trong `data/label_map.csv`

## Freshness filter

Freshness filter kết hợp 2 lớp:

- Metadata/text rules:
  - reject nếu text/source/title/tags chứa từ khóa dried, herbarium, specimen, powder, slice, `dược liệu`, `thuốc bắc`, `phơi khô`
  - ưu tiên nếu metadata gợi ý `live plant`, `leaf`, `flower`, `fruit`, `cây tươi`, `lá`, `hoa`, `quả`
- Visual heuristic:
  - nghi herbarium nếu nền trắng nhiều, vật thể phẳng và nâu khô
  - nghi dried medicine nếu green ratio thấp và brown ratio cao
  - khi không chắc thì gắn `uncertain`, không reject mạnh tay

## Large-scale strategy

Nếu mục tiêu là khoảng `1000` ảnh final/lớp, nên chuẩn bị theo funnel:

- crawl raw khoảng `2000-3000+` ảnh/lớp
- qua quality + freshness + dedup
- review thủ công các ảnh `fresh_likely` và `uncertain`
- chỉ split final khi đạt đủ ảnh `accepted`

Các source mới được thêm để tăng độ phủ:

- `flickr`: best-effort, cần `FLICKR_API_KEY`
- `openverse`: nguồn discovery cho ảnh open-license
- `eol`: nguồn bổ sung metadata-rich, sản lượng thấp hơn nhưng có giá trị tham chiếu

## Optional baseline

Có thể tạo baseline smoke test sau khi split:

```bash
python scripts/09_train_baseline.py --data dataset --epochs 5 --model mobilenet_v3_small
```

Không chạy baseline trước khi audit dataset pass.
