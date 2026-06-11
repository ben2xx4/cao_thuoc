# Large-Scale Crawl Plan

- Target raw per class: 3000
- Batch size per class: 100
- Max downloads per run: 1000
- Resume enabled: true
- Rate limit sleep: 1.0s
- Max retries: 3
- Backoff factor: 0.5

## License Policy

- Allowed licenses: CC0, CC-BY, CC-BY-SA, CC BY, CC BY-SA
- Separate noncommercial: true
- Unknown or unclear licenses are metadata-only / skipped for downloads.

## Country Priority

- VN CN TW JP KR TH LA KH MM IN

## Source Quota Per Class

| source_type | quota |
| --- | --- |
| gbif | 1000 |
| inaturalist | 1200 |
| wikimedia | 200 |
| flickr | 500 |
| openverse | 400 |
| eol | 200 |
| other_metadata_only | 100 |

## China-Source Guardrails

- PPBC: metadata/preflight only until image license and bulk-download terms are manually cleared.
- OPIA: academic-use-only; keep metadata-only by default and never mix into the commercial-safe main dataset.
- No split/train before manual review and final audit.
