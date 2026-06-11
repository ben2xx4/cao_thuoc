from __future__ import annotations

from typing import Any

from .base import BaseCrawler, ImageCandidate


class OpenverseCrawler(BaseCrawler):
    source_type = "openverse"
    source_name = "Openverse"
    source_terms_url = "https://wordpress.org/openverse/"
    api_url = "https://api.openverse.org/v1/images/"
    max_page_size = 20

    def _build_params(self, query: str, page: int, page_size: int) -> dict[str, Any]:
        return {
            "q": query,
            "page": page,
            "page_size": page_size,
            "mature": "false",
        }

    def _candidate_from_result(self, label_row: dict[str, str], query: str, result: dict[str, Any]) -> ImageCandidate | None:
        image_url = str(result.get("url") or "").strip()
        if not image_url:
            return None
        raw_license = str(result.get("license") or "")
        version = str(result.get("license_version") or "").strip()
        if version and raw_license and version not in raw_license:
            raw_license = f"{raw_license}-{version}"
        license_decision = self._apply_license_policy(raw_license=raw_license, image_url=image_url)
        tags = ", ".join(
            str(item.get("name") or "")
            for item in result.get("tags", [])
            if isinstance(item, dict) and str(item.get("name") or "").strip()
        )
        return ImageCandidate(
            class_id=label_row["class_id"],
            ten_viet=label_row["ten_viet"],
            ten_khoa_hoc=label_row["ten_khoa_hoc"],
            query=query,
            source_type=self.source_type,
            source_name=self.source_name,
            source_url=str(result.get("foreign_landing_url") or result.get("creator_url") or ""),
            image_url=image_url,
            license=license_decision.license_name or raw_license,
            license_url=license_decision.license_url,
            author=str(result.get("creator") or ""),
            attribution_required=license_decision.attribution_required,
            commercial_allowed=license_decision.commercial_allowed,
            source_terms_url=self.source_terms_url,
            reuse_status=license_decision.reuse_status,
            width=int(result["width"]) if result.get("width") else None,
            height=int(result["height"]) if result.get("height") else None,
            title=str(result.get("title") or ""),
            description=str(result.get("detail_url") or ""),
            provider=str(result.get("provider") or self.source_name),
            foreign_landing_url=str(result.get("foreign_landing_url") or ""),
            source_record_id=str(result.get("provider") or ""),
            source_image_id=str(result.get("id") or ""),
            tags=tags,
            query_type="openverse_query",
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
        # Anonymous Openverse access is rate-limited and currently rejects
        # larger page sizes with HTTP 401, so keep requests at the public cap.
        page_size = min(self.max_page_size, max(limit, 20))
        for query in queries:
            if len(candidates) >= limit:
                break
            page = 1
            while len(candidates) < limit:
                payload = self._get_json(self.api_url, self._build_params(query, page, page_size))
                results = payload.get("results", [])
                if not results:
                    break
                for result in results:
                    source_image_id = str(result.get("id") or "")
                    if not source_image_id or source_image_id in seen_ids:
                        continue
                    candidate = self._candidate_from_result(label_row, query, result)
                    if candidate is None:
                        continue
                    seen_ids.add(source_image_id)
                    candidates.append(candidate)
                    if len(candidates) >= limit:
                        break
                if not payload.get("next"):
                    break
                page += 1
        return candidates[:limit]

    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        del countries
        query = queries[0] if queries else label_row.get("ten_khoa_hoc", "")
        payload = self._get_json(self.api_url, self._build_params(query, 1, min(40, self.max_candidates_per_query)))
        results = payload.get("results", [])
        sample_candidates = [candidate for result in results if (candidate := self._candidate_from_result(label_row, query, result)) is not None]
        total_count = int(payload.get("result_count") or len(results))
        sample_count = len(sample_candidates)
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
            "notes": "Openverse open-license discovery source.",
        }
