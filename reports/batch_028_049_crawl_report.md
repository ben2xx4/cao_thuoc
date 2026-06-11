# Batch Crawl Report: Classes 028 and 049

## Scope

- Batch test only
- Classes crawled:
  - `028` Gừng (`Zingiber officinale`)
  - `049` Nghệ (`Curcuma longa`)
- No Kaggle
- No train/val/test split
- No training
- No auto-accept before manual review

## Commands Run

```bash
python3 --version
pip install -r requirements.txt
python3 scripts/crawl_images.py --help
python3 scripts/validate_label_map.py --config configs/config.yaml
python3 scripts/build_queries.py --config configs/config.yaml
python3 scripts/crawl_images.py --config configs/config.yaml --class-id 028 --class-id 049 --limit-per-class 10 --dry-run
python3 scripts/crawl_images.py --config configs/config.yaml --class-id 028 --class-id 049 --limit-per-class 10
python3 scripts/filter_quality.py --config configs/config.yaml
python3 scripts/deduplicate.py --config configs/config.yaml
python3 scripts/build_review_manifest.py --config configs/config.yaml
python3 scripts/generate_report.py --config configs/config.yaml
python3 scripts/audit_dataset.py --config configs/config.yaml
```

## Candidate Summary

Dry-run candidate counts:

| class_id | source | candidates | filtered |
| --- | --- | ---: | ---: |
| 028 | Wikimedia | 10 | 10 |
| 028 | GBIF | 10 | 10 |
| 028 | iNaturalist | 10 | 10 |
| 049 | Wikimedia | 10 | 10 |
| 049 | GBIF | 10 | 10 |
| 049 | iNaturalist | 10 | 10 |

Real crawl results:

| class_id | source | candidates seen | downloaded |
| --- | --- | ---: | ---: |
| 028 | GBIF | 20 | 10 |
| 028 | iNaturalist | 0 | 0 |
| 028 | Wikimedia | 0 | 0 |
| 049 | GBIF | 20 | 10 |
| 049 | iNaturalist | 0 | 0 |
| 049 | Wikimedia | 0 | 0 |

Note:

- The successful final run filled the per-class quota from GBIF first, so later sources were skipped once each class reached 10 raw images.
- An earlier attempt with Wikimedia first exposed noisy results including PDF candidates and HTTP 429 responses. The crawler did not crash, but the run was stopped and retried with GBIF prioritized for this small batch.

## Raw / Quality / Dedup / Review

| class_id | raw images | quality rejected | duplicates removed | remaining for review |
| --- | ---: | ---: | ---: | ---: |
| 028 | 10 | 0 | 0 | 10 |
| 049 | 10 | 2 | 0 | 8 |

Quality reject reasons:

- `049`: 2 images rejected as `too_blurry`

Download errors recorded in the successful final run:

- None recorded as fatal download failures in the final GBIF-first run

## Metadata Completeness

Raw metadata completeness:

| class_id | rows | source_url present | license present | author present |
| --- | ---: | ---: | ---: | ---: |
| 028 | 10 | 10 | 10 | 10 |
| 049 | 10 | 10 | 10 | 10 |

Warnings:

- All 20 raw rows currently come from GBIF only.
- Manual review is still required before any image can be accepted into a curated split.

## Example Source URLs

### Class 028 - Gừng

1. https://www.gbif.org/occurrence/6133135394
2. https://www.gbif.org/occurrence/6185021867
3. https://www.gbif.org/occurrence/6185188876
4. https://www.gbif.org/occurrence/6185514681
5. https://www.gbif.org/occurrence/6159231335

### Class 049 - Nghệ

1. https://www.gbif.org/occurrence/6159329567
2. https://www.gbif.org/occurrence/6159347078
3. https://www.gbif.org/occurrence/6159522809
4. https://www.gbif.org/occurrence/6159562017
5. https://www.gbif.org/occurrence/6159578956

## Audit Status

- `reports/final_dataset_audit.md` correctly flags this as a batch test, not a final dataset
- No train/val/test split exists yet
- No accepted review labels exist yet
- No training should be run from this batch state

## Next Step

- Launch manual review and decide `accepted / rejected / uncertain / need_expert_review`
- If review quality looks good, increase to `30/class` in the next crawl batch, still with metadata and review gating enabled
