from __future__ import annotations

from typing import Any

from .base import BaseCrawler, ImageCandidate


class ChinaMetadataOnlyCrawler(BaseCrawler):
    source_type = "other_metadata_only"
    source_name = "China Metadata-Only Sources"
    source_terms_url = "https://www.ppbc.cn/about"

    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        del label_row, queries, limit, countries
        return []

    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        del label_row, queries, countries
        notes = []
        source_entries = self.config.source_config("china_sources").get("sources", [])
        for source in source_entries:
            notes.append(f"{source.get('name', 'Unknown')}: {source.get('note', '')}")
        return {
            "source_type": self.source_type,
            "source_name": self.source_name,
            "metadata_only": "true",
            "candidate_count": 0,
            "candidates_with_images": 0,
            "valid_license_count": 0,
            "noncommercial_license_count": 0,
            "unknown_license_count": 0,
            "priority_country_count": 0,
            "sampled_candidate_count": 0,
            "taxonomy_status": "metadata_only",
            "high_risk_count": 0,
            "notes": " | ".join(notes),
        }
