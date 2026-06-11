from __future__ import annotations

from typing import Any

from bs4 import BeautifulSoup

from .base import BaseCrawler, ImageCandidate


class WikimediaCrawler(BaseCrawler):
    source_type = "wikimedia"
    source_name = "Wikimedia Commons"
    source_terms_url = "https://commons.wikimedia.org/wiki/Commons:Licensing"
    api_url = "https://commons.wikimedia.org/w/api.php"
    allowed_suffixes = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff")

    def _strip_html(self, value: str | None) -> str:
        if not value:
            return ""
        if "http://" in value or "https://" in value:
            return value.strip()
        return BeautifulSoup(value, "html.parser").get_text(" ", strip=True)

    def _search_titles(self, query: str, limit: int, offset: int = 0) -> dict[str, Any]:
        return self._get_json(
            self.api_url,
            {
                "action": "query",
                "format": "json",
                "list": "search",
                "srsearch": query,
                "srnamespace": 6,
                "srlimit": limit,
                "sroffset": offset,
            },
        )

    def _fetch_pages(self, titles: list[str]) -> dict[str, Any]:
        return self._get_json(
            self.api_url,
            {
                "action": "query",
                "format": "json",
                "prop": "imageinfo|info",
                "titles": "|".join(titles),
                "iiprop": "url|size|extmetadata",
                "inprop": "url",
            },
        )

    def _page_to_candidate(self, label_row: dict[str, str], query: str, query_type: str, page: dict[str, Any]) -> ImageCandidate | None:
        imageinfo = (page.get("imageinfo") or [{}])[0]
        image_url = imageinfo.get("url")
        if not image_url:
            return None
        normalized_url = image_url.split("?", 1)[0].lower()
        if not normalized_url.endswith(self.allowed_suffixes):
            return None
        ext = imageinfo.get("extmetadata", {})
        license_name = self._strip_html(ext.get("LicenseShortName", {}).get("value"))
        license_url = self._strip_html(ext.get("LicenseUrl", {}).get("value"))
        license_decision = self._apply_license_policy(raw_license=license_name or license_url, image_url=image_url)
        return ImageCandidate(
            class_id=label_row["class_id"],
            ten_viet=label_row["ten_viet"],
            ten_khoa_hoc=label_row["ten_khoa_hoc"],
            query=query,
            source_type=self.source_type,
            source_name=self.source_name,
            source_url=page.get("fullurl") or f"https://commons.wikimedia.org/wiki/{page.get('title', '')}",
            image_url=image_url,
            license=license_decision.license_name or license_name,
            license_url=license_decision.license_url or license_url,
            author=self._strip_html(ext.get("Artist", {}).get("value")),
            attribution_required=license_decision.attribution_required,
            commercial_allowed=license_decision.commercial_allowed,
            source_terms_url=self.source_terms_url,
            reuse_status=license_decision.reuse_status,
            width=imageinfo.get("width"),
            height=imageinfo.get("height"),
            title=page.get("title"),
            description=self._strip_html(ext.get("ImageDescription", {}).get("value")),
            country_code="",
            country_name="",
            taxonomy_status="query_search",
            needs_review_high_risk="false",
            query_type=query_type,
        )

    def _search_query(self, label_row: dict[str, str], query: str, query_type: str, limit: int, seen_urls: set[str]) -> list[ImageCandidate]:
        candidates: list[ImageCandidate] = []
        offset = 0
        page_size = min(50, max(limit * 2, 10))
        while len(candidates) < limit:
            search_payload = self._search_titles(query, limit=min(page_size, max(limit - len(candidates), 1)), offset=offset)
            titles = [item.get("title", "") for item in search_payload.get("query", {}).get("search", []) if item.get("title")]
            if not titles:
                break
            pages_payload = self._fetch_pages(titles)
            pages = pages_payload.get("query", {}).get("pages", {})
            for page in pages.values():
                candidate = self._page_to_candidate(label_row, query, query_type, page)
                if candidate is None or candidate.image_url in seen_urls:
                    continue
                seen_urls.add(candidate.image_url)
                candidates.append(candidate)
                if len(candidates) >= limit:
                    break
            offset += len(titles)
            total_hits = int(search_payload.get("query", {}).get("searchinfo", {}).get("totalhits", 0))
            if offset >= total_hits:
                break
        return candidates

    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        del countries
        candidates: list[ImageCandidate] = []
        seen_urls: set[str] = set()
        for query in queries:
            if len(candidates) >= limit:
                break
            if not query:
                continue
            candidates.extend(
                self._search_query(
                    label_row=label_row,
                    query=query,
                    query_type="wikimedia_query",
                    limit=limit - len(candidates),
                    seen_urls=seen_urls,
                )
            )
        return candidates[:limit]

    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        del countries
        primary_query = queries[0] if queries else label_row.get("ten_khoa_hoc", "")
        search_payload = self._search_titles(primary_query, limit=min(20, self.max_candidates_per_query), offset=0)
        total_hits = int(search_payload.get("query", {}).get("searchinfo", {}).get("totalhits", 0))
        titles = [item.get("title", "") for item in search_payload.get("query", {}).get("search", []) if item.get("title")]
        sample_candidates: list[ImageCandidate] = []
        if titles:
            pages_payload = self._fetch_pages(titles)
            for page in pages_payload.get("query", {}).get("pages", {}).values():
                candidate = self._page_to_candidate(label_row, primary_query, "wikimedia_query", page)
                if candidate is not None:
                    sample_candidates.append(candidate)
        sample_count = len(sample_candidates)
        allowed_count = sum(1 for candidate in sample_candidates if candidate.reuse_status == "allowed")
        noncommercial_count = sum(1 for candidate in sample_candidates if candidate.reuse_status in {"noncommercial", "academic_only"})
        estimated_allowed = int(round(total_hits * (allowed_count / sample_count))) if sample_count else 0
        estimated_noncommercial = int(round(total_hits * (noncommercial_count / sample_count))) if sample_count else 0
        estimated_unknown = max(total_hits - estimated_allowed - estimated_noncommercial, 0)
        return {
            "source_type": self.source_type,
            "source_name": self.source_name,
            "metadata_only": "false",
            "candidate_count": total_hits,
            "candidates_with_images": total_hits,
            "valid_license_count": estimated_allowed,
            "noncommercial_license_count": estimated_noncommercial,
            "unknown_license_count": estimated_unknown,
            "priority_country_count": 0,
            "sampled_candidate_count": sample_count,
            "taxonomy_status": "query_search",
            "high_risk_count": 0,
            "notes": "Wikimedia Commons does not expose a direct country filter in this crawler; scientific-name search is prioritized.",
        }
