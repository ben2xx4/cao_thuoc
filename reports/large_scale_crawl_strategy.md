# Large-Scale Crawl Strategy

## Tổng quan

- Tổng số class đã preflight: 70
- Tier A: 31
- Tier B: 10
- Tier C: 18
- Tier D: 11
- Có thể đạt 2.000 whitelist-safe: 21 class
- Có thể đạt 2.000 raw nếu tính noncommercial riêng: 47 class
- Không đề xuất chạy 2.000/class ngay ở batch đầu.

## Có thể crawl 100 ảnh ngay

| class_id | ten_viet | whitelist_safe_count | priority_country_count | risk_level | recommended_action |
| --- | --- | --- | --- | --- | --- |
| 058 | Rau sam | 32409 | 3222 | low | crawl_batch_100_then_review |
| 069 | Xuyên tâm liên | 14924 | 883 | low | crawl_batch_100_then_review |
| 065 | Trắc bách diệp | 1683 | 749 | low | crawl_batch_100_then_review |
| 052 | Nhót | 1215 | 132 | low | crawl_batch_100_then_review |
| 049 | Nghệ | 968 | 320 | medium | crawl_batch_100_with_source_diversity |
| 059 | Sả | 904 | 311 | medium | crawl_batch_100_with_source_diversity |

## Chưa nên crawl lớn

| class_id | ten_viet | total_candidates | whitelist_safe_count | unknown_license_count | risk_level | recommended_action |
| --- | --- | --- | --- | --- | --- | --- |
| 044 | Mần tưới | 119 | 83 | 10 | high | enrich_queries_and_add_sources_before_large_crawl |
| 037 | Khổ sâm cho lá | 144 | 132 | 0 | high | enrich_queries_and_add_sources_before_large_crawl |
| 057 | Râu mèo | 209 | 209 | 0 | high | enrich_queries_and_add_sources_before_large_crawl |
| 005 | Bán hạ nam | 227 | 144 | 53 | high | enrich_queries_and_add_sources_before_large_crawl |
| 030 | Hoắc hương | 259 | 257 | 2 | high | enrich_queries_and_add_sources_before_large_crawl |
| 039 | Kim tiền thảo | 422 | 380 | 42 | high | enrich_queries_and_add_sources_before_large_crawl |
| 022 | Địa liền | 442 | 177 | 13 | high | enrich_queries_and_add_sources_before_large_crawl |
| 008 | Cà gai leo | 645 | 64 | 0 | high | enrich_queries_and_add_sources_before_large_crawl |
| 066 | Trinh nữ hoàng cung | 681 | 149 | 57 | high | enrich_queries_and_add_sources_before_large_crawl |
| 055 | Quýt | 698 | 516 | 31 | high | crawl_batch_100_with_source_diversity |

## Query Enrichment

- Số class cần enrich query: 70
- Thiếu query từ priority countries rõ rệt: 11 class
- Phụ thuộc noncommercial license: 60 class

| class_id | ten_viet | missing_chinese_name | missing_english_name | missing_synonym | recommended_manual_check |
| --- | --- | --- | --- | --- | --- |
| 001 | Bạc hà | true | true | false | true |
| 002 | Bách bộ | true | true | false | true |
| 003 | Bạch đồng nữ | true | true | false | true |
| 004 | Bạch hoa xà thiệt thảo | true | true | false | true |
| 005 | Bán hạ nam | true | true | false | true |
| 006 | Bố chính sâm | true | true | false | true |
| 007 | Bồ công anh | true | true | false | true |
| 008 | Cà gai leo | true | true | false | true |
| 009 | Cam thảo đất | true | true | false | true |
| 010 | Cỏ mần trầu | true | true | false | true |
| 011 | Cỏ nhọ nồi | true | true | false | true |
| 012 | Cỏ sữa lá nhỏ | true | true | false | true |
| 013 | Cỏ tranh | true | true | false | true |
| 014 | Cỏ xước | true | true | false | true |
| 015 | Cối xay | true | true | false | true |

## Batch Đầu Tiên Đề Xuất

| class_id | ten_viet | whitelist_safe_count | gbif_candidates | inaturalist_candidates | wikimedia_candidates | priority_country_count | risk_level |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 058 | Rau sam | 32409 | 100821 | 3 | 722 | 3222 | low |
| 069 | Xuyên tâm liên | 14924 | 2610 | 3337 | 14173 | 883 | low |
| 065 | Trắc bách diệp | 1683 | 4909 | 1289 | 1534 | 749 | low |
| 052 | Nhót | 1215 | 540 | 23 | 685 | 132 | low |
| 049 | Nghệ | 968 | 1297 | 417 | 860 | 320 | medium |

```bash
python3 scripts/crawl_images.py --config configs/config.yaml --class-id 058 --class-id 069 --class-id 065 --class-id 052 --class-id 049 --limit-per-class 100 --max-total-downloads 500 --diverse-sources --resume --countries VN CN TW JP KR TH LA KH MM IN
```

## Guardrails

- Không download tự động từ PPBC/OPIA hoặc nguồn Trung Quốc chưa rõ license.
- Ảnh noncommercial phải đi khu riêng, không trộn dataset chính.
- Chưa split dataset và chưa train model ở giai đoạn này.
