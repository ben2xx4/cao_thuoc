# PROMPT 02 — Xây dựng crawler ảnh từ Wikimedia, GBIF, iNaturalist

Hãy triển khai các module crawler trong `src/dataset_builder/crawlers/`.

Không dùng Kaggle. Không viết bất kỳ code nào liên quan Kaggle.

Crawler cần có interface chung trong `base.py`:

```python
class ImageCandidate:
    class_id: str
    ten_viet: str
    ten_khoa_hoc: str
    query: str
    source_type: str
    source_name: str
    source_url: str
    image_url: str
    license: str | None
    author: str | None
    width: int | None
    height: int | None
    title: str | None
    description: str | None

class BaseCrawler:
    def search(self, label_row: dict, queries: list[str], limit: int) -> list[ImageCandidate]: ...
```

Cần triển khai:

1. `wikimedia.py`
   - Dùng Wikimedia Commons/MediaWiki API.
   - Tìm theo tên khoa học trước, sau đó tên tiếng Việt/tên khác nếu phù hợp.
   - Ưu tiên ảnh có license mở.

2. `gbif.py`
   - Dùng GBIF occurrence/media API.
   - Query theo `scientificName`.
   - Chỉ lấy record có media image URL.
   - Lưu license từ media/occurrence nếu API trả về.

3. `inaturalist.py`
   - Dùng iNaturalist observations API.
   - Query theo tên khoa học.
   - Lấy ảnh từ observation photos.
   - Lưu attribution/license nếu có.

4. `download.py`
   - Download ảnh với timeout, retry, rate limit.
   - Validate content-type image.
   - Convert về JPG nếu cần.
   - Tạo tên file ổn định: `{class_id}_{source_type}_{hash8}.jpg`.
   - Lưu ảnh vào `data/raw_crawled/{source_type}/{folder_name}/`.

5. `metadata.py`
   - Append metadata vào `data/metadata_raw.csv`.
   - Không ghi trùng `image_url` đã tồn tại.

Các crawler phải hỗ trợ:

```bash
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source wikimedia --dry-run
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source gbif --limit-per-class 30
python scripts/03_crawl_sources.py --config configs/config.example.yaml --source inaturalist --class-id 049
```

Yêu cầu an toàn:

- Có sleep/rate limit giữa requests.
- Có user-agent rõ ràng.
- Có log số candidate tìm được và số ảnh tải thành công cho từng class.
- Nếu lỗi một class thì ghi log và tiếp tục class khác.
