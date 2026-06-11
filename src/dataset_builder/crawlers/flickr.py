from __future__ import annotations

import os
from typing import Any

from .base import BaseCrawler, ImageCandidate


FLICKR_LICENSE_MAP = {
    "0": "",
    "1": "CC-BY-NC-SA",
    "2": "CC-BY-NC",
    "3": "CC-BY-NC-ND",
    "4": "CC-BY",
    "5": "CC-BY-SA",
    "6": "CC-BY-ND",
    "7": "",
    "8": "",
    "9": "CC0",
    "10": "",
}


class FlickrCrawler(BaseCrawler):
    source_type = "flickr"
    source_name = "Flickr"
    source_terms_url = "https://www.flickr.com/help/terms"
    api_url = "https://www.flickr.com/services/rest"

    def __init__(self, config, logger):
        super().__init__(config, logger)
        env_name = config.section("api_keys").get("flickr_env", "FLICKR_API_KEY")
        self.api_key = os.getenv(str(env_name), "").strip()

    def _warn(self, message: str) -> None:
        if self.logger is not None:
            self.logger.warning(message)

    def _negative_terms(self) -> str:
        return "-dried -dry -herbarium -specimen -pressed -powder -slice -sliced -duoc lieu -thuoc bac"

    def _build_params(self, query: str, page: int, per_page: int) -> dict[str, Any]:
        return {
            "method": "flickr.photos.search",
            "api_key": self.api_key,
            "format": "json",
            "nojsoncallback": 1,
            "text": f"{query} {self._negative_terms()}",
            "content_type": 1,
            "media": "photos",
            "sort": "relevance",
            "safe_search": 1,
            "page": page,
            "per_page": per_page,
            "extras": ",".join(
                [
                    "description",
                    "license",
                    "owner_name",
                    "tags",
                    "url_o",
                    "url_l",
                    "url_c",
                    "url_z",
                    "original_format",
                    "date_taken",
                ]
            ),
        }

    def _choose_image_url(self, photo: dict[str, Any]) -> str:
        for key in ("url_o", "url_l", "url_c", "url_z"):
            value = str(photo.get(key) or "").strip()
            if value:
                return value
        return ""

    def _photo_to_candidate(self, label_row: dict[str, str], query: str, photo: dict[str, Any]) -> ImageCandidate | None:
        image_url = self._choose_image_url(photo)
        if not image_url:
            return None
        raw_license = FLICKR_LICENSE_MAP.get(str(photo.get("license") or ""), str(photo.get("license") or ""))
        license_decision = self._apply_license_policy(raw_license=raw_license, image_url=image_url)
        photo_id = str(photo.get("id") or "")
        owner = str(photo.get("owner") or "")
        return ImageCandidate(
            class_id=label_row["class_id"],
            ten_viet=label_row["ten_viet"],
            ten_khoa_hoc=label_row["ten_khoa_hoc"],
            query=query,
            source_type=self.source_type,
            source_name=self.source_name,
            source_url=f"https://www.flickr.com/photos/{owner}/{photo_id}",
            image_url=image_url,
            license=license_decision.license_name or raw_license,
            license_url=license_decision.license_url,
            author=str(photo.get("ownername") or owner),
            attribution_required=license_decision.attribution_required,
            commercial_allowed=license_decision.commercial_allowed,
            source_terms_url=self.source_terms_url,
            reuse_status=license_decision.reuse_status,
            width=None,
            height=None,
            title=str(photo.get("title") or ""),
            description=str((photo.get("description") or {}).get("_content") or ""),
            provider="Flickr",
            foreign_landing_url=f"https://www.flickr.com/photos/{owner}/{photo_id}",
            source_record_id=owner,
            source_image_id=photo_id,
            tags=str(photo.get("tags") or ""),
            query_intent="",
            observed_on=str(photo.get("datetaken") or ""),
            photo_license=raw_license,
            query_type="flickr_query",
        )

    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        del countries
        if not self.api_key:
            self._warn("Flickr crawler skipped because FLICKR_API_KEY is missing.")
            return []
        candidates: list[ImageCandidate] = []
        seen_ids: set[str] = set()
        per_page = min(250, max(limit, 50))
        for query in queries:
            if len(candidates) >= limit:
                break
            page = 1
            while len(candidates) < limit:
                payload = self._get_json(self.api_url, self._build_params(query, page=page, per_page=per_page))
                photos = ((payload.get("photos") or {}).get("photo") or [])
                if not photos:
                    break
                for photo in photos:
                    photo_id = str(photo.get("id") or "")
                    if not photo_id or photo_id in seen_ids:
                        continue
                    candidate = self._photo_to_candidate(label_row, query, photo)
                    if candidate is None:
                        continue
                    seen_ids.add(photo_id)
                    candidates.append(candidate)
                    if len(candidates) >= limit:
                        break
                total_pages = int(((payload.get("photos") or {}).get("pages") or 0))
                if page >= total_pages:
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
        if not self.api_key:
            return {
                "source_type": self.source_type,
                "source_name": self.source_name,
                "metadata_only": "false",
                "candidate_count": 0,
                "candidates_with_images": 0,
                "valid_license_count": 0,
                "noncommercial_license_count": 0,
                "unknown_license_count": 0,
                "priority_country_count": 0,
                "sampled_candidate_count": 0,
                "taxonomy_status": "api_key_missing",
                "high_risk_count": 0,
                "notes": "Missing FLICKR_API_KEY.",
            }
        query = queries[0] if queries else label_row.get("ten_khoa_hoc", "")
        payload = self._get_json(self.api_url, self._build_params(query, page=1, per_page=min(50, self.max_candidates_per_query)))
        photos = ((payload.get("photos") or {}).get("photo") or [])
        sample_candidates = [candidate for photo in photos if (candidate := self._photo_to_candidate(label_row, query, photo)) is not None]
        allowed_count = sum(1 for candidate in sample_candidates if candidate.reuse_status == "allowed")
        noncommercial_count = sum(1 for candidate in sample_candidates if candidate.reuse_status in {"noncommercial", "academic_only"})
        total_count = int(((payload.get("photos") or {}).get("total") or 0))
        sample_count = len(sample_candidates)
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
            "notes": "Flickr query search with negative dried/specimen terms.",
        }
