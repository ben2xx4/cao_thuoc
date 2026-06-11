# Tổng Quan Dự Án `caothuocne`

Tài liệu này được viết sau khi đọc toàn bộ cấu trúc thư mục `caothuocne`, các module Python chính, các script chạy pipeline, dữ liệu hiện có, báo cáo, log và test.

Ngày tổng hợp: 2026-05-28

## 1. Dự án này đang làm gì?

Đây là một pipeline Python để xây dựng dataset ảnh cho bài toán phân loại **70 cây thuốc YHCT** theo hướng **crawl-only**.

Mục tiêu của dự án:

- Không dùng Kaggle hoặc public dataset đóng gói sẵn.
- Chỉ lấy ảnh từ các nguồn có metadata và license tương đối rõ.
- Tách riêng ảnh `allowed` và ảnh `noncommercial`.
- Không cho ảnh raw đi thẳng vào train.
- Bắt buộc đi qua các bước: chuẩn hóa nhãn, sinh query, crawl, lọc chất lượng, khử trùng lặp, review thủ công, split, audit cuối.

Nói ngắn gọn: đây không chỉ là folder chứa ảnh, mà là **một hệ thống tạo dataset có kiểm soát**.

## 2. Luồng pipeline end-to-end

Pipeline hiện tại được thiết kế theo thứ tự sau:

1. Đọc `seed/70_plants_seed.csv` và `seed/source_urls.txt`.
2. Crawl 2 trang nguồn nhãn để đối chiếu tên Việt, tên khoa học, họ thực vật, tên khác.
3. Tạo `label_map.csv` làm bản chuẩn 70 lớp.
4. Sinh bộ query đa ngôn ngữ và nhiều biến thể để dùng cho crawler.
5. Preflight nguồn và đánh giá class nào có tiềm năng crawl lớn, class nào rủi ro.
6. Crawl ảnh từ Wikimedia Commons, GBIF, iNaturalist.
7. Lưu toàn bộ metadata chi tiết cho từng ảnh vào `data/metadata*.csv`.
8. Lọc chất lượng ảnh bằng OpenCV/Pillow.
9. Khử exact duplicate và near-duplicate bằng `sha256` + `phash`.
10. Tạo review manifest và app Streamlit để duyệt thủ công.
11. Chỉ các ảnh được review `accepted` mới được split vào `dataset/train`, `dataset/val`, `dataset/test`.
12. Sinh report và audit cuối trước khi train.

## 3. Ý nghĩa từng khu vực trong folder

### `README.md`

File mô tả dự án ở mức người dùng:

- mục tiêu pipeline,
- cách cài môi trường,
- các lệnh chạy từ đầu tới cuối,
- chính sách dữ liệu và các guardrail.

README hiện phản ánh đúng tinh thần dự án: **pipeline đã đầy đủ bước**, nhưng **dataset cuối chưa hoàn tất**.

### `requirements.txt`

Danh sách thư viện chính:

- dữ liệu: `pandas`, `numpy`, `PyYAML`
- crawl/http: `requests`, `beautifulsoup4`
- ảnh: `Pillow`, `opencv-python`, `imagehash`
- review app: `streamlit`
- ML baseline: `torch`, `torchvision`, `timm`, `scikit-learn`
- test: `pytest`

Điều này cho thấy dự án đã chuẩn bị cả phần thu thập dữ liệu, xử lý ảnh, review, báo cáo và baseline training.

### `configs/`

Hiện có `config.example.yaml` và `config.yaml`.

Phần config quản lý:

- đường dẫn toàn bộ artifact,
- chỉ tiêu crawl mỗi class,
- quota theo source,
- ngưỡng chất lượng ảnh,
- ngưỡng dedup,
- tỉ lệ split train/val/test,
- danh sách license cho phép,
- tách riêng noncommercial,
- country priority: `VN`, `CN`, `TW`, `JP`, `KR`, `TH`, `LA`, `KH`, `MM`, `IN`.

Đây là trung tâm điều phối hành vi toàn pipeline.

### `seed/`

Đây là đầu vào gốc của bài toán:

- `70_plants_seed.csv`: danh sách 70 cây thuốc và metadata nền.
- `source_urls.txt`: 2 URL dùng để lấy nhãn chuẩn và đối chiếu thông tin.

Pipeline dùng seed này làm “nguồn chân lý ban đầu”, sau đó mới enrich thêm từ source HTML và query plan.

### `src/dataset_builder/`

Đây là lõi code chính của hệ thống.

Các file quan trọng:

- `config.py`: nạp config, merge config mặc định với config người dùng, hỗ trợ env var, tự tạo thư mục cần thiết.
- `label_map.py`: đọc seed, lấy HTML nguồn, parse nội dung, dựng `label_map.csv`, đánh dấu các class nghi ngờ cần review.
- `query_builder.py`: sinh query theo tên khoa học, tên Việt, alias, bộ phận cây, tên tiếng Anh, tên Trung nếu có.
- `licensing.py`: chuẩn hóa license và phân loại `allowed`, `noncommercial`, `restricted`, `unknown`, `metadata_only`.
- `download.py`: tải ảnh, chống lỗi host, lưu JPEG, tính `sha256` và `phash`, ghi metadata chuẩn.
- `quality.py`: đánh giá độ phân giải, độ mờ, độ sáng, tương phản, aspect ratio; chuyển ảnh lỗi vào quarantine.
- `dedup.py`: tìm exact duplicate theo hash và near-duplicate theo perceptual hash.
- `review.py`: tạo và đồng bộ `review_manifest.csv`, chuẩn bị ảnh review.
- `review_app.py`: app Streamlit để duyệt ảnh thủ công.
- `split.py`: chỉ split ảnh đã `accepted`, `allowed`, không phải duplicate removed, và có xét `dried_medicine`.
- `reports.py`: sinh dataset summary, review summary, crawl batch report, audit report.
- `crawl_pipeline.py`: điều phối crawler, dry-run, crawl thật, quota theo source, diverse sources, resume, progress logging.
- `crawl_state.py`: lưu trạng thái crawl và render `crawl_progress.md`.
- `crawl_targets.py`: phân tích tính khả thi của từng class, xếp tier A/B/C/D, chọn batch nên crawl tiếp.
- `large_scale.py`: preflight toàn bộ source và tạo chiến lược crawl lớn.
- `baseline.py`: huấn luyện baseline model khi dataset cuối sẵn sàng.
- `metadata.py`, `utils.py`: lớp tiện ích cho schema metadata, IO CSV, logging, thời gian, chuẩn hóa chuỗi.

Nhận xét: phần `src/` khá hoàn chỉnh, tức là **hệ thống phần mềm đã được xây tốt hơn nhiều so với trạng thái dữ liệu hiện tại**.

### `src/dataset_builder/crawlers/`

Đây là nơi chứa crawler thật.

- `base.py`: định nghĩa `ImageCandidate`, session HTTP, retry, timeout, policy license chung.
- `gbif.py`: crawl theo taxonomy từ GBIF, kiểm tra `taxon_key`, `species_key`, phát hiện `species_mismatch`.
- `inaturalist.py`: crawl observation có ảnh, resolve `taxon_id`, resolve `place_id`, có logic đánh giá country priority.
- `wikimedia.py`: search file trên Wikimedia Commons, lấy `extmetadata`, license, author, description.
- `china_sources.py`: chỉ preflight metadata-only, không cho download hàng loạt vì license chưa rõ.

Điểm mạnh ở đây là crawler không chỉ tải ảnh, mà còn giữ thông tin taxonomy, source, license và risk flag.

### `scripts/`

Thư mục này là CLI wrapper để chạy từng bước.

Có hai nhóm script:

- nhóm tên dễ nhớ: `validate_label_map.py`, `build_queries.py`, `crawl_images.py`, `filter_quality.py`, `deduplicate.py`, `build_review_manifest.py`, `launch_review.py`, `split_dataset.py`, `generate_report.py`, `audit_dataset.py`
- nhóm đánh số theo workflow: `01_validate_labels.py` tới `09_train_baseline.py`

Ý nghĩa thực tế:

- người dùng có thể chạy pipeline từng bước,
- hoặc bám đúng flow theo prompt/tài liệu.

### `review_app/`

App review là một wrapper Streamlit nhỏ, entrypoint thực tế gọi vào `src.dataset_builder.review_app.main`.

App cho phép:

- filter theo class, source, quality, review status,
- mở ảnh trực tiếp,
- xem metadata,
- gán `review_status`,
- gán `plant_part`,
- ghi `review_note`.

Đây là phần rất quan trọng vì dự án chủ động tránh chuyện đưa ảnh crawl vào train mà không có review người.

### `data/`

Đây là nơi lưu toàn bộ artifact dữ liệu theo từng stage.

Các file chính:

- `label_map.csv`: 70 dòng, 18 cột.
- `crawl_queries.csv`: 863 dòng, 11 cột.
- `multilingual_queries.csv`: 863 dòng, 8 cột.
- `crawl_targets.csv`: 70 dòng, 19 cột.
- `metadata.csv`: snapshot metadata hiện tại của toàn pipeline.
- `metadata_raw.csv`: dữ liệu sau crawl.
- `metadata_cleaned.csv`: dữ liệu sau quality filter và dedup.
- `metadata_reviewed.csv`: dữ liệu đồng bộ từ review manifest.
- `metadata_final.csv`: dữ liệu cuối sau split.
- `review_manifest.csv`: manifest để review thủ công.
- `crawl_state.json`: trạng thái crawl tóm tắt.

Các thư mục con:

- `raw_crawled/`: ảnh thương mại-safe hoặc được phép dùng chính.
- `raw_noncommercial/`: ảnh noncommercial/academic, tách riêng.
- `raw_manual/`: chỗ trống cho ảnh người dùng tự bổ sung, hiện chưa có dữ liệu.
- `reviewed/pending/`: ảnh đã qua lọc cơ bản và đang chờ review tay.
- `quarantine/quality/`: ảnh bị loại vì chất lượng.
- `quarantine/duplicates/`: ảnh bị loại vì trùng.

### `reports/`

Đây là nơi lưu báo cáo phân tích.

Các nhóm report đang có:

- kiểm tra nhãn: `label_validation_report.*`
- quy hoạch query/crawl: `query_plan.md`, `crawl_targets_plan.md`, `large_scale_crawl_strategy.md`
- khả thi theo nguồn: `source_feasibility*.md`, `source_feasibility*.csv`
- tiến độ crawl: `crawl_progress.md`, `crawl_progress.csv`, `crawl_log.csv`
- chất lượng/dedup/license: `quality_report.csv`, `duplicate_report.csv`, `license_summary.csv`
- tổng hợp dataset: `dataset_summary.md`, `dataset_summary.html`, `class_counts.csv`
- audit cuối: `final_dataset_audit.md`, `final_audit_report.*`
- review summary / batch report: `batch_*_review_summary.md`, `batch_*_crawl_report.md`

Các report này cho thấy dự án không chỉ thu thập dữ liệu mà còn có lớp kiểm soát và giải thích quyết định.

### `logs/`

Lưu log của từng bước:

- validate label map
- build queries
- crawl
- quality filter
- dedup
- build review manifest
- review summary
- report
- audit

Đây là dấu hiệu pipeline đã được chạy thật, không phải chỉ mới scaffold code.

### `tests/`

Hiện có test cho:

- label map
- query builder
- licensing
- quality filter
- dedup
- review manifest
- crawl state
- crawl targets
- iNaturalist helpers

Trạng thái test khi tôi chạy ngày 2026-05-28:

- `19 passed in 4.76s`

Điều này xác nhận code lõi đang ổn định ở mức unit test.

### `templates/`

Các file template/phụ trợ:

- `config.example.yaml`
- `metadata_schema.csv`
- `review_guidelines.md`

`review_guidelines.md` ghi rõ tiêu chí accept/reject/uncertain và các nhãn `plant_part`.

### `prompts/`

Đây là tập prompt định hướng cách xây repo theo từng phase:

- master prompt
- validate label map
- build crawlers
- crawl strategy
- quality + dedup
- review tool
- split + report
- baseline
- audit
- debug/fix

Nói cách khác, thư mục này lưu lại “bản thiết kế tư duy” của dự án.

### `crawlers/` ở repo root

Thư mục này chỉ có `README.md` để nói rõ rằng logic crawler thật nằm trong `src/dataset_builder/crawlers/`.

### `.pytest_cache/`, `__pycache__/`

Đây là thư mục cache sinh tự động khi chạy test và Python. Không phải phần nghiệp vụ chính.

## 4. Trạng thái thực tế hiện tại

### 4.1. Quy mô folder

- Dung lượng thư mục `caothuocne`: khoảng `1.1G`

Phần dung lượng chủ yếu đến từ ảnh đã crawl và artifact dữ liệu.

### 4.2. Dữ liệu hiện có

Theo các file CSV hiện tại trong `data/`:

- `label_map.csv`: 70 class đã được dựng.
- `crawl_queries.csv`: 863 query đã được sinh.
- `crawl_targets.csv`: 70 class đã được chấm điểm để quyết định chiến lược crawl.
- `metadata.csv`: 461 dòng metadata.
- `metadata_raw.csv`: 461 dòng.
- `metadata_cleaned.csv`: 461 dòng.
- `metadata_reviewed.csv`: 334 dòng.
- `review_manifest.csv`: 334 dòng.
- `metadata_final.csv`: đang tồn tại nhưng có 0 dòng.

### 4.3. Tình trạng ảnh theo thư mục

- `data/raw_crawled/`: 115 file ảnh.
- `data/raw_noncommercial/`: 219 file ảnh.
- `data/raw_manual/`: 0 file.
- `data/reviewed/pending/`: 334 file ảnh.
- `data/quarantine/quality/`: 77 file ảnh.
- `data/quarantine/duplicates/`: 1 file ảnh.
- `dataset/train/`: 0 file.
- `dataset/val/`: 0 file.
- `dataset/test/`: 0 file.

### 4.4. Phân bố metadata hiện tại

Theo `data/metadata.csv`:

- `source_type`: `gbif=298`, `inaturalist=153`, `wikimedia=10`
- `reuse_status`: `noncommercial=273`, `allowed=119`, `restricted=49`, `missing=20`
- `quality_status`: `accepted=335`, `rejected=126`
- `duplicate_status`: `unique=459`, `duplicate_kept=1`, `duplicate_removed=1`
- `review_status`: toàn bộ 461 dòng đang là `pending`

### 4.5. Lý do reject chính

Theo `data/metadata_cleaned.csv`:

- `too_blurry`: 75
- `missing_local_path`: 49
- `missing_local_file`: 2

Điều này cho thấy bước quality filter đã chạy thật và đang loại khá mạnh các ảnh mờ.

### 4.6. Các class đã bắt đầu crawl/review

Hiện mới có dữ liệu tập trung vào 6 class:

- `028`
- `049`
- `052`
- `058`
- `065`
- `069`

Theo `review_manifest.csv`, số ảnh pending theo class là:

- `028`: 10
- `049`: 100
- `052`: 57
- `058`: 47
- `065`: 74
- `069`: 46

## 5. Dự án đã đạt được gì?

### 5.1. Đã hoàn thành tốt ở mức phần mềm/pipeline

- Đã có kiến trúc pipeline đầy đủ từ nhãn đầu vào tới audit cuối.
- Đã có crawler riêng cho Wikimedia, GBIF, iNaturalist.
- Đã có chuẩn metadata rất đầy đủ: source, license, author, taxonomy, hash, query, review, split.
- Đã có cơ chế tách riêng ảnh `allowed` và `noncommercial`.
- Đã có quality filter, dedup, review app, split logic, report logic, audit logic.
- Đã có preflight và chiến lược crawl lớn theo tier/risk.
- Đã có unit test và test đều pass.

Kết luận ở lớp kỹ thuật: **pipeline đã được xây gần như hoàn chỉnh**.

### 5.2. Đã hoàn thành một batch crawl thử nghiệm có kiểm soát

Từ `reports/crawl_progress.md`:

- tổng cộng 461 progress events
- đã có crawl thật ở các class `049`, `052`, `058`, `065`, `069`
- đã có dry-run cho `028`

Batch thực tế này cho thấy hệ thống đã đi qua:

- tìm nguồn,
- tải ảnh,
- phân loại reuse status,
- lưu metadata,
- lọc chất lượng,
- dedup,
- chuẩn bị review.

### 5.3. Đã có chiến lược mở rộng crawl tương đối rõ

Theo `reports/crawl_targets_plan.md` và `reports/large_scale_crawl_strategy.md`:

- 70 class đã được preflight
- phân tier: `A=31`, `B=10`, `C=18`, `D=11`
- có 6 class có thể crawl ngay batch 100 ảnh
- batch đầu tiên được đề xuất là: `058`, `069`, `065`, `052`, `049`

Điều này nghĩa là dự án không crawl ngẫu nhiên, mà đã có logic ưu tiên theo:

- số candidate an toàn,
- country priority,
- rủi ro taxonomy,
- phụ thuộc noncommercial,
- độ đa dạng nguồn.

## 6. Dự án chưa đạt tới đâu?

### 6.1. Final dataset chưa hình thành

Hiện tại:

- `metadata_final.csv` có 0 dòng
- `dataset/train`, `dataset/val`, `dataset/test` đều chưa có ảnh

Nghĩa là pipeline đã sẵn sàng, nhưng **dataset cuối vẫn chưa được chốt**.

### 6.2. Review thủ công gần như chưa bắt đầu

Theo `review_manifest.csv`:

- 334/334 ảnh hiện vẫn là `pending`

Điều này rất quan trọng. Thư mục `metadata_reviewed.csv` hiện tồn tại, nhưng không có nghĩa là ảnh đã được duyệt xong; thực chất nó đang phản ánh manifest review hơn là một tập final-reviewed hoàn chỉnh.

### 6.3. Độ phủ class vẫn rất thấp

Theo các report hiện tại:

- mới có dữ liệu trên 6/70 class
- toàn bộ 70 class vẫn đang dưới ngưỡng `min_images_per_class=80`

Nói cách khác, dataset hiện vẫn ở giai đoạn batch thử nghiệm/chứng minh pipeline, chưa phải giai đoạn phủ đủ 70 class.

### 6.4. Một số nhãn khoa học vẫn cần xác minh

`reports/dataset_summary.md` ghi nhận 11 class có `needs_review=true`, ví dụ các ca có khả năng sai chính tả, đồng danh hoặc source mơ hồ.

Tức là lớp nhãn nền đã khá tốt, nhưng chưa thể xem là khóa hoàn toàn.

## 7. Lưu ý quan trọng về độ mới của report

Có sự chênh giữa một số file trong `reports/` và dữ liệu hiện tại trong `data/`.

Ví dụ:

- `reports/dataset_summary.md` đang ghi `Raw images: 20`, `Cleaned images: 20`, `Reviewed images: 18`
- nhưng `data/metadata.csv` hiện có 461 dòng và `review_manifest.csv` có 334 dòng

Ví dụ khác:

- `reports/final_dataset_audit.md` ghi `metadata_final tồn tại: no`
- nhưng file `data/metadata_final.csv` hiện có tồn tại, chỉ là đang rỗng 0 dòng

Diễn giải hợp lý:

- một số report markdown là snapshot cũ hơn,
- còn trạng thái thực tế mới nhất nên ưu tiên đọc từ `data/metadata*.csv` và `review_manifest.csv`.

## 8. Đánh giá ngắn gọn, dễ hiểu

Nếu phải mô tả thật ngắn dự án này bằng một câu:

> Đây là một **pipeline tạo dataset ảnh cây thuốc khá hoàn chỉnh về mặt hệ thống**, nhưng **mới ở giai đoạn crawl thử nghiệm + chuẩn bị review**, chưa ra final dataset để train chính thức.

Nếu tách rõ thành 2 lớp:

- **Lớp code/pipeline**: đã làm tốt, có cấu trúc, có test, có report, có guardrail pháp lý và dữ liệu.
- **Lớp dữ liệu cuối**: chưa hoàn thành, mới có batch ở 6 class, chưa review xong, chưa split, chưa sẵn sàng train model chính.

## 9. Nên làm gì tiếp theo nếu muốn đẩy dự án tới trạng thái “sẵn sàng train”?

Thứ tự hợp lý nên là:

1. Review thủ công hết 334 ảnh trong `data/reviewed/pending/`.
2. Chỉ giữ các ảnh `accepted`.
3. Chạy `split_dataset.py` để tạo `metadata_final.csv` và ảnh trong `dataset/`.
4. Chạy lại `generate_report.py` và `audit_dataset.py` để làm mới report.
5. Tiếp tục crawl thêm theo `reports/crawl_targets_plan.md`, ưu tiên các class được đề xuất batch đầu.
6. Chỉ nghĩ tới baseline train hoặc main training khi final dataset thực sự có dữ liệu.

## 10. Kết luận cuối

Folder `caothuocne` hiện không phải là một repo “đang dang dở ở mức code”.

Ngược lại, nó đã có:

- kiến trúc rõ ràng,
- module hoá tốt,
- đường đi dữ liệu đầy đủ,
- quy tắc license/chất lượng/review khá chặt,
- test pass,
- batch crawl thực tế đã chạy.

Thứ còn thiếu chủ yếu không nằm ở code nữa, mà nằm ở:

- review thủ công,
- mở rộng crawl có kiểm soát cho đủ 70 class,
- split final,
- audit cuối,
- và chỉ sau đó mới train chính thức.
