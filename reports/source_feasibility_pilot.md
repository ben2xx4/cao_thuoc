# Source Feasibility

- Detailed source rows: 35
- Class summary rows: 5

## Per Source

| class_id | source_type | candidate_count | valid_license_count | noncommercial_license_count | unknown_license_count | priority_country_count | source_quota | could_fill_source_quota |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 049 | gbif | 371 | 31 | 340 | 0 | 133 | 1000 | false |
| 049 | inaturalist | 416 | 0 | 320 | 96 | 80 | 1200 | false |
| 049 | wikimedia | 834 | 834 | 0 | 0 | 0 | 200 | true |
| 049 | flickr | 0 | 0 | 0 | 0 | 0 | 500 | false |
| 049 | openverse | 108 | 22 | 59 | 27 | 0 | 400 | false |
| 049 | eol | 0 | 0 | 0 | 0 | 0 | 200 | false |
| 049 | other_metadata_only | 0 | 0 | 0 | 0 | 0 | 100 | false |
| 052 | gbif | 8 | 6 | 2 | 0 | 3 | 1000 | false |
| 052 | inaturalist | 23 | 16 | 5 | 2 | 8 | 1200 | false |
| 052 | wikimedia | 678 | 678 | 0 | 0 | 0 | 200 | true |
| 052 | flickr | 0 | 0 | 0 | 0 | 0 | 500 | false |
| 052 | openverse | 91 | 91 | 0 | 0 | 0 | 400 | false |
| 052 | eol | 0 | 0 | 0 | 0 | 0 | 200 | false |
| 052 | other_metadata_only | 0 | 0 | 0 | 0 | 0 | 100 | false |
| 058 | gbif | 88601 | 27846 | 60755 | 0 | 2986 | 1000 | true |
| 058 | inaturalist | 3 | 0 | 0 | 3 | 1 | 1200 | false |
| 058 | wikimedia | 708 | 708 | 0 | 0 | 0 | 200 | true |
| 058 | flickr | 0 | 0 | 0 | 0 | 0 | 500 | false |
| 058 | openverse | 240 | 24 | 156 | 60 | 0 | 400 | false |
| 058 | eol | 0 | 0 | 0 | 0 | 0 | 200 | false |
| 058 | other_metadata_only | 0 | 0 | 0 | 0 | 0 | 100 | false |
| 065 | gbif | 1178 | 36 | 1142 | 0 | 212 | 1000 | true |
| 065 | inaturalist | 1190 | 0 | 1155 | 35 | 175 | 1200 | false |
| 065 | wikimedia | 1528 | 1528 | 0 | 0 | 0 | 200 | true |
| 065 | flickr | 0 | 0 | 0 | 0 | 0 | 500 | false |
| 065 | openverse | 31 | 31 | 0 | 0 | 0 | 400 | false |
| 065 | eol | 0 | 0 | 0 | 0 | 0 | 200 | false |
| 065 | other_metadata_only | 0 | 0 | 0 | 0 | 0 | 100 | false |
| 069 | gbif | 1562 | 190 | 1372 | 0 | 495 | 1000 | true |
| 069 | inaturalist | 2412 | 433 | 1917 | 62 | 247 | 1200 | true |
| 069 | wikimedia | 14062 | 14062 | 0 | 0 | 0 | 200 | true |
| 069 | flickr | 0 | 0 | 0 | 0 | 0 | 500 | false |
| 069 | openverse | 8 | 6 | 0 | 2 | 0 | 400 | false |
| 069 | eol | 0 | 0 | 0 | 0 | 0 | 200 | false |
| 069 | other_metadata_only | 0 | 0 | 0 | 0 | 0 | 100 | false |

## Per Class Summary

- `could_reach_2000_safe`: chỉ tính license whitelist cho dataset chính.
- `could_reach_2000_with_noncommercial_quarantine`: tính cả ảnh NC/academic nhưng vẫn phải để riêng.

| class_id | candidate_count | valid_license_count | noncommercial_license_count | unknown_license_count | priority_country_count | could_reach_2000_raw | could_reach_2000_safe | could_reach_2000_with_noncommercial_quarantine |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 049 | 1729 | 887 | 719 | 123 | 213 | false | false | false |
| 052 | 800 | 791 | 7 | 2 | 11 | false | false | false |
| 058 | 89552 | 28578 | 60911 | 63 | 2987 | true | true | true |
| 065 | 3927 | 1595 | 2297 | 35 | 387 | true | false | true |
| 069 | 18044 | 14691 | 3289 | 64 | 742 | true | true | true |

## China Source Warnings

- Class `049`: PPBC: License/download terms are not clearly machine-readable; metadata-only preflight unless reviewed manually. | OPIA: Academic-use-only source. Keep metadata-only unless a separate noncommercial workflow is explicitly approved.
- Class `052`: PPBC: License/download terms are not clearly machine-readable; metadata-only preflight unless reviewed manually. | OPIA: Academic-use-only source. Keep metadata-only unless a separate noncommercial workflow is explicitly approved.
- Class `058`: PPBC: License/download terms are not clearly machine-readable; metadata-only preflight unless reviewed manually. | OPIA: Academic-use-only source. Keep metadata-only unless a separate noncommercial workflow is explicitly approved.
- Class `065`: PPBC: License/download terms are not clearly machine-readable; metadata-only preflight unless reviewed manually. | OPIA: Academic-use-only source. Keep metadata-only unless a separate noncommercial workflow is explicitly approved.
- Class `069`: PPBC: License/download terms are not clearly machine-readable; metadata-only preflight unless reviewed manually. | OPIA: Academic-use-only source. Keep metadata-only unless a separate noncommercial workflow is explicitly approved.
