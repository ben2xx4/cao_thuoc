# Batch 058_069_065_052_049 Crawl Report

- Phạm vi batch: 058, 069, 065, 052, 049
- Snapshot trước crawl: `/private/tmp/batch_058_069_065_052_049_snapshot.json`
- Ghi chú: `049` đã có sẵn 10 raw từ batch test cũ; báo cáo này chỉ tính phần mới crawl bằng cách loại 10 row cũ nhất của class đó.
- Tổng raw downloaded trong batch hiện tại: 392
- Tổng remaining review trong batch hiện tại: 316

## Per-class summary

| class_id | ten_viet | ten_khoa_hoc | raw_downloaded_count | whitelist_safe_count | noncommercial_count | unknown_restricted_count | after_quality_count | quality_rejected_count | duplicate_count | remaining_review_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 058 | Rau sam | Portulaca oleracea L. | 52 | 15 | 37 | 3 | 47 | 8 | 0 | 47 |
| 069 | Xuyên tâm liên | Andrographis paniculata (Burm.f.) Wall. ex Nees. | 85 | 5 | 80 | 20 | 46 | 59 | 0 | 46 |
| 065 | Trắc bách diệp | Platycladus orientalis (L.) Franco | 79 | 8 | 71 | 2 | 75 | 6 | 1 | 74 |
| 052 | Nhót | Elaeagnus latifolia L. | 66 | 64 | 2 | 0 | 57 | 9 | 0 | 57 |
| 049 | Nghệ | Curcuma longa L. | 110 | 27 | 83 | 24 | 92 | 42 | 0 | 92 |

## Metadata completeness

| class_id | ten_viet | missing_source_url_count | missing_license_count | missing_author_count |
| --- | --- | --- | --- | --- |
| 058 | Rau sam | 0 | 0 | 0 |
| 069 | Xuyên tâm liên | 0 | 0 | 0 |
| 065 | Trắc bách diệp | 0 | 0 | 0 |
| 052 | Nhót | 0 | 0 | 0 |
| 049 | Nghệ | 0 | 0 | 1 |

## Source distribution

| class_id | ten_viet | source_name | downloaded_count |
| --- | --- | --- | --- |
| 058 | Rau sam | GBIF | 48 |
| 058 | Rau sam | Wikimedia Commons | 4 |
| 069 | Xuyên tâm liên | GBIF | 48 |
| 069 | Xuyên tâm liên | iNaturalist | 37 |
| 065 | Trắc bách diệp | GBIF | 48 |
| 065 | Trắc bách diệp | iNaturalist | 31 |
| 052 | Nhót | GBIF | 55 |
| 052 | Nhót | iNaturalist | 11 |
| 049 | Nghệ | GBIF | 79 |
| 049 | Nghệ | Wikimedia Commons | 6 |
| 049 | Nghệ | iNaturalist | 25 |

## Country distribution

- `058` Rau sam: TW=25, IN=14, CN=5, TH=4
- `069` Xuyên tâm liên: CN=36, IN=27, TW=11, VN=7, TH=4
- `065` Trắc bách diệp: CN=74, IN=5
- `052` Nhót: IN=58, VN=3, CN=2, TH=2, JP=1
- `049` Nghệ: TW=51, IN=38, TH=11, CN=2, JP=1, KH=1

## Example source_url

- `058` Rau sam: https://www.gbif.org/occurrence/5938532733 | https://www.gbif.org/occurrence/6130581957 | https://www.gbif.org/occurrence/6130746762 | https://www.gbif.org/occurrence/6133149064 | https://www.gbif.org/occurrence/6133192288
- `069` Xuyên tâm liên: https://www.gbif.org/occurrence/6130120951 | https://www.gbif.org/occurrence/6130159437 | https://www.gbif.org/occurrence/6130303018 | https://www.gbif.org/occurrence/6130521540 | https://www.gbif.org/occurrence/6131500248
- `065` Trắc bách diệp: https://www.gbif.org/occurrence/5938160177 | https://www.gbif.org/occurrence/6131085210 | https://www.gbif.org/occurrence/6133349926 | https://www.gbif.org/occurrence/6147174607 | https://www.gbif.org/occurrence/6159166979
- `052` Nhót: https://www.gbif.org/occurrence/5839959560 | https://www.gbif.org/occurrence/3323283957 | https://www.gbif.org/occurrence/4994356122 | https://www.gbif.org/occurrence/4849440750 | https://www.gbif.org/occurrence/2516408047
- `049` Nghệ: https://www.gbif.org/occurrence/6251635662 | https://www.gbif.org/occurrence/5153145435 | https://www.gbif.org/occurrence/5167529700 | https://www.gbif.org/occurrence/5216862907 | https://www.gbif.org/occurrence/5199063718

## Warnings

- `058` Rau sam: chỉ tải thành công 52/100 ảnh trong batch này.
- `058` Rau sam: lệch source mạnh về GBIF (48/52).
- `058` Rau sam: noncommercial (37) nhiều hơn whitelist-safe (15).
- `058` Rau sam: có 3 ảnh unknown/restricted, đã bị giữ ngoài pool raw hợp lệ.
- `069` Xuyên tâm liên: chỉ tải thành công 85/100 ảnh trong batch này.
- `069` Xuyên tâm liên: noncommercial (80) nhiều hơn whitelist-safe (5).
- `069` Xuyên tâm liên: có 20 ảnh unknown/restricted, đã bị giữ ngoài pool raw hợp lệ.
- `065` Trắc bách diệp: chỉ tải thành công 79/100 ảnh trong batch này.
- `065` Trắc bách diệp: noncommercial (71) nhiều hơn whitelist-safe (8).
- `065` Trắc bách diệp: có 2 ảnh unknown/restricted, đã bị giữ ngoài pool raw hợp lệ.
- `052` Nhót: chỉ tải thành công 66/100 ảnh trong batch này.
- `052` Nhót: lệch source mạnh về GBIF (55/66).
- `049` Nghệ: thiếu metadata source_url=0, license=0, author=1.
- `049` Nghệ: noncommercial (83) nhiều hơn whitelist-safe (27).
- `049` Nghệ: có 24 ảnh unknown/restricted, đã bị giữ ngoài pool raw hợp lệ.
