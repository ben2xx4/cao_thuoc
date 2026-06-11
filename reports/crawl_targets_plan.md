# Crawl Targets Plan

- Tổng số class: 70
- Tier A/B/C/D: 31/10/18/11
- Class cần enrich query: 70
- Class có thể crawl 100 ảnh ngay: 6

## Ready For Batch 100

| class_id | ten_viet | whitelist_safe_count | priority_country_count | risk_level | recommended_action |
| --- | --- | --- | --- | --- | --- |
| 058 | Rau sam | 32409 | 3222 | low | crawl_batch_100_then_review |
| 069 | Xuyên tâm liên | 14924 | 883 | low | crawl_batch_100_then_review |
| 065 | Trắc bách diệp | 1683 | 749 | low | crawl_batch_100_then_review |
| 052 | Nhót | 1215 | 132 | low | crawl_batch_100_then_review |
| 049 | Nghệ | 968 | 320 | medium | crawl_batch_100_with_source_diversity |
| 059 | Sả | 904 | 311 | medium | crawl_batch_100_with_source_diversity |

## Weakest Coverage

| class_id | ten_viet | total_candidates | whitelist_safe_count | risk_level | recommended_action |
| --- | --- | --- | --- | --- | --- |
| 044 | Mần tưới | 119 | 83 | high | enrich_queries_and_add_sources_before_large_crawl |
| 037 | Khổ sâm cho lá | 144 | 132 | high | enrich_queries_and_add_sources_before_large_crawl |
| 057 | Râu mèo | 209 | 209 | high | enrich_queries_and_add_sources_before_large_crawl |
| 005 | Bán hạ nam | 227 | 144 | high | enrich_queries_and_add_sources_before_large_crawl |
| 030 | Hoắc hương | 259 | 257 | high | enrich_queries_and_add_sources_before_large_crawl |
| 039 | Kim tiền thảo | 422 | 380 | high | enrich_queries_and_add_sources_before_large_crawl |
| 022 | Địa liền | 442 | 177 | high | enrich_queries_and_add_sources_before_large_crawl |
| 008 | Cà gai leo | 645 | 64 | high | enrich_queries_and_add_sources_before_large_crawl |
| 066 | Trinh nữ hoàng cung | 681 | 149 | high | enrich_queries_and_add_sources_before_large_crawl |
| 055 | Quýt | 698 | 516 | high | crawl_batch_100_with_source_diversity |

## Recommended First Batch

| class_id | ten_viet | whitelist_safe_count | priority_country_count | risk_level |
| --- | --- | --- | --- | --- |
| 058 | Rau sam | 32409 | 3222 | low |
| 069 | Xuyên tâm liên | 14924 | 883 | low |
| 065 | Trắc bách diệp | 1683 | 749 | low |
| 052 | Nhót | 1215 | 132 | low |
| 049 | Nghệ | 968 | 320 | medium |

```bash
python3 scripts/crawl_images.py --config configs/config.yaml --class-id 058 --class-id 069 --class-id 065 --class-id 052 --class-id 049 --limit-per-class 100 --max-total-downloads 500 --diverse-sources --resume --countries VN CN TW JP KR TH LA KH MM IN
```
