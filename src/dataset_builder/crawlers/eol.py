from __future__ import annotations

from typing import Any

from .base import BaseCrawler, ImageCandidate


class EOLCrawler(BaseCrawler):
    source_type = "eol"
    source_name = "Encyclopedia of Life"
    source_terms_url = "https://eol.org/"
    search_url = "https://eol.org/api/search/1.0.json"
    page_url = "https://eol.org/api/pages/1.0/{page_id}.json"

    def _search_payload(self, query: str, page: int, page_size: int) -> dict[str, Any]:
        return self._get_json(self.search_url, {"q": query, "page": page, "exact": "false", "cache_ttl": "", "per_page": page_size})

    def _page_payload(self, page_id: str) -> dict[str, Any]:
        return self._get_json(
            self.page_url.format(page_id=page_id),
            {
                "details": "true",
                "images_per_page": 20,
                "videos": 0,
                "sounds": 0,
                "maps": 0,
                "text": 0,
                "licenses": "all",
                "cache_ttl": "",
            },
        )

    def _extract_media_objects(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        for key in ("dataObjects", "taxonConcept.dataObjects"):
            if key in payload and isinstance(payload[key], list):
                return payload[key]
        taxon_concept = payload.get("taxonConcept") or {}
        data_objects = taxon_concept.get("dataObjects") or payload.get("dataObjects") or []
        return data_objects if isinstance(data_objects, list) else []

    def _media_to_candidate(self, label_row: dict[str, str], query: str, page_id: str, media: dict[str, Any]) -> ImageCandidate | None:
        data_type = str(media.get("dataType") or "")
        if "Image" not in data_type and not media.get("mediaURL"):
            return None
        image_url = str(media.get("mediaURL") or media.get("eolMediaURL") or media.get("identifier") or "").strip()
        if not image_url:
            return None
        raw_license = str(media.get("license") or "")
        license_decision = self._apply_license_policy(raw_license=raw_license, image_url=image_url)
        source_url = str(media.get("source") or media.get("eolMediaURL") or f"https://eol.org/pages/{page_id}")
        trusted = str(media.get("vettedStatus") or "")
        rating = str(media.get("dataRating") or "")
        description = f"vetted={trusted}; rating={rating}; {str(media.get('rightsStatement') or '')}".strip("; ")
        return ImageCandidate(
            class_id=label_row["class_id"],
            ten_viet=label_row["ten_viet"],
            ten_khoa_hoc=label_row["ten_khoa_hoc"],
            query=query,
            source_type=self.source_type,
            source_name=self.source_name,
            source_url=source_url,
            image_url=image_url,
            license=license_decision.license_name or raw_license,
            license_url=license_decision.license_url,
            author=str(media.get("rightsHolder") or media.get("agents", [{}])[0].get("full_name") if media.get("agents") else ""),
            attribution_required=license_decision.attribution_required,
            commercial_allowed=license_decision.commercial_allowed,
            source_terms_url=self.source_terms_url,
            reuse_status=license_decision.reuse_status,
            width=None,
            height=None,
            title=str(media.get("title") or ""),
            description=description,
            provider="EOL",
            foreign_landing_url=source_url,
            source_record_id=str(page_id),
            source_image_id=str(media.get("identifier") or media.get("dataObjectVersionID") or media.get("eolMediaURL") or ""),
            tags="",
            query_type="eol_query",
        )

    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        del countries
        candidates: list[ImageCandidate] = []
        seen_ids: set[str] = set()
        for query in queries:
            if len(candidates) >= limit:
                break
            search_payload = self._search_payload(query, page=1, page_size=min(20, self.max_candidates_per_query))
            results = search_payload.get("results", [])
            for result in results:
                page_id = str(result.get("id") or "")
                if not page_id:
                    continue
                page_payload = self._page_payload(page_id)
                for media in self._extract_media_objects(page_payload):
                    candidate = self._media_to_candidate(label_row, query, page_id, media)
                    if candidate is None:
                        continue
                    if candidate.source_image_id and candidate.source_image_id in seen_ids:
                        continue
                    if candidate.source_image_id:
                        seen_ids.add(candidate.source_image_id)
                    candidates.append(candidate)
                    if len(candidates) >= limit:
                        break
                if len(candidates) >= limit:
                    break
        return candidates[:limit]

    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        del countries
        query = queries[0] if queries else label_row.get("ten_khoa_hoc", "")
        search_payload = self._search_payload(query, page=1, page_size=min(10, self.max_candidates_per_query))
        results = search_payload.get("results", [])
        sample_candidates: list[ImageCandidate] = []
        for result in results[:5]:
            page_id = str(result.get("id") or "")
            if not page_id:
                continue
            page_payload = self._page_payload(page_id)
            for media in self._extract_media_objects(page_payload):
                candidate = self._media_to_candidate(label_row, query, page_id, media)
                if candidate is not None:
                    sample_candidates.append(candidate)
        sample_count = len(sample_candidates)
        total_count = len(results) * max(1, int(sample_count / max(len(results[:5]), 1))) if results else 0
        allowed_count = sum(1 for candidate in sample_candidates if candidate.reuse_status == "allowed")
        noncommercial_count = sum(1 for candidate in sample_candidates if candidate.reuse_status in {"noncommercial", "academic_only"})
        estimated_allowed = int(round(total_count * (allowed_count / sample_count))) if sample_count else 0
        estimated_noncommercial = int(round(total_count * (noncommercial_count / sample_count))) if sample_count else 0
        estimated_unknown = max(total_count - estimated_allowed - estimated_noncommercial, 0)
        return {
            "source_type": self.source_type,
            "source_name": self.source_name,
            "metadata_only": "false",
            "candidate_count": total_count,
            "candidates_with_images": total_count,
            "valid_license_count": estimated_allowed,
            "noncommercial_license_count": estimated_noncommercial,
            "unknown_license_count": estimated_unknown,
            "priority_country_count": 0,
            "sampled_candidate_count": sample_count,
            "taxonomy_status": "query_search",
            "high_risk_count": 0,
            "notes": "EOL supplementary metadata-rich image source.",
        }
