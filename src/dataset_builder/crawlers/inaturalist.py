from __future__ import annotations

from typing import Any

from .base import BaseCrawler, ImageCandidate


COUNTRY_CODE_TO_NAME = {
    "VN": "Vietnam",
    "CN": "China",
    "TW": "Taiwan",
    "JP": "Japan",
    "KR": "South Korea",
    "TH": "Thailand",
    "LA": "Laos",
    "KH": "Cambodia",
    "MM": "Myanmar",
    "IN": "India",
}


class INaturalistCrawler(BaseCrawler):
    source_type = "inaturalist"
    source_name = "iNaturalist"
    source_terms_url = "https://www.inaturalist.org/terms"
    observations_url = "https://api.inaturalist.org/v1/observations"
    places_url = "https://api.inaturalist.org/v2/places"
    taxa_url = "https://api.inaturalist.org/v1/taxa/autocomplete"

    def __init__(self, config, logger):
        super().__init__(config, logger)
        self._place_cache: dict[str, int] = {}
        self._taxonomy_cache: dict[str, dict[str, Any]] = {}
        self.max_images_per_observation = int(config.section("crawl").get("max_images_per_observation", 3))

    def _normalize_photo_url(self, photo: dict[str, Any]) -> str:
        if photo.get("original_url"):
            return photo["original_url"]
        url = photo.get("url", "")
        return url.replace("square", "original")

    @staticmethod
    def _scientific_name_variants(scientific_name: str) -> list[str]:
        value = scientific_name.strip()
        if not value:
            return []
        parts = value.split()
        variants = [value]
        if len(parts) >= 2 and parts[0][:1].isupper():
            binomial = f"{parts[0]} {parts[1]}"
            if binomial not in variants:
                variants.append(binomial)
        return variants

    @staticmethod
    def _extract_results(payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, dict):
            results = payload.get("results", [])
            return results if isinstance(results, list) else []
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)]
        return []

    @staticmethod
    def _extract_total_results(payload: Any) -> int:
        if isinstance(payload, dict):
            value = payload.get("total_results", payload.get("totalResults", 0))
            try:
                return int(value or 0)
            except (TypeError, ValueError):
                return 0
        if isinstance(payload, list):
            return len(payload)
        return 0

    @staticmethod
    def _match_country_place_id(payload: Any, country_name: str) -> int | None:
        normalized_target = country_name.strip().lower()
        exact_match: int | None = None
        fallback_match: int | None = None
        for result in INaturalistCrawler._extract_results(payload):
            try:
                place_id = int(result.get("id"))
            except (TypeError, ValueError):
                continue
            name = str(result.get("display_name") or result.get("name") or "").strip().lower()
            admin_level = result.get("admin_level")
            if name == normalized_target and admin_level == 0:
                exact_match = place_id
                break
            if fallback_match is None and admin_level == 0 and name.startswith(normalized_target):
                fallback_match = place_id
        return exact_match or fallback_match

    @staticmethod
    def _estimate_priority_observation_ratio(
        sample_observations: list[dict[str, Any]],
        priority_place_ids: set[int],
    ) -> float:
        if not sample_observations or not priority_place_ids:
            return 0.0
        matched = 0
        for observation in sample_observations:
            place_ids = {
                int(place_id)
                for place_id in observation.get("place_ids", [])
                if isinstance(place_id, int) or str(place_id).isdigit()
            }
            if place_ids.intersection(priority_place_ids):
                matched += 1
        return matched / len(sample_observations)

    def _resolve_place_id(self, country_code: str) -> int | None:
        if country_code in self._place_cache:
            return self._place_cache[country_code]
        country_name = COUNTRY_CODE_TO_NAME.get(country_code)
        if not country_name:
            return None
        payload = self._get_json(self.places_url, {"q": country_name, "per_page": 10, "fields": "all"})
        place_id = self._match_country_place_id(payload, country_name)
        if place_id is not None:
            self._place_cache[country_code] = place_id
        return place_id

    def _resolve_taxonomy(self, label_row: dict[str, str]) -> dict[str, Any]:
        scientific_name = (label_row.get("ten_khoa_hoc") or "").strip()
        if not scientific_name:
            return {}
        if scientific_name in self._taxonomy_cache:
            return self._taxonomy_cache[scientific_name]

        target_names = {item.lower() for item in self._scientific_name_variants(scientific_name)}
        resolved = {}
        for query_name in self._scientific_name_variants(scientific_name):
            payload = self._get_json(self.taxa_url, {"q": query_name, "rank": "species", "per_page": 10})
            results = self._extract_results(payload)
            for result in results:
                if str(result.get("rank") or "").lower() != "species":
                    continue
                if str(result.get("name") or "").lower() not in target_names:
                    continue
                resolved = {
                    "taxon_id": str(result.get("id") or ""),
                    "taxon_name": result.get("name") or query_name,
                    "iconic_taxon_name": result.get("iconic_taxon_name") or "",
                    "taxonomy_status": "exact_species",
                }
                break
            if resolved:
                break
            if results:
                first = results[0]
                resolved = {
                    "taxon_id": str(first.get("id") or ""),
                    "taxon_name": first.get("name") or query_name,
                    "iconic_taxon_name": first.get("iconic_taxon_name") or "",
                    "taxonomy_status": "resolved_non_species" if str(first.get("rank") or "").lower() != "species" else "exact_species",
                }
                break
        if not resolved:
            resolved = {
                "taxon_id": "",
                "taxon_name": scientific_name,
                "iconic_taxon_name": "",
                "taxonomy_status": "unresolved",
            }
        self._taxonomy_cache[scientific_name] = resolved
        return resolved

    def _build_search_params(
        self,
        *,
        taxonomy: dict[str, Any],
        query: str,
        limit: int,
        page: int = 1,
        place_id: int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "per_page": limit,
            "page": page,
            "quality_grade": "research",
            "photo_license": "any",
            "has[]": "photos",
        }
        if taxonomy.get("taxon_id"):
            params["taxon_id"] = taxonomy["taxon_id"]
        else:
            params["taxon_name"] = query
        if place_id is not None:
            params["place_id"] = place_id
        return params

    def _search_payload(
        self,
        *,
        taxonomy: dict[str, Any],
        query: str,
        limit: int,
        page: int = 1,
        place_id: int | None = None,
    ) -> dict[str, Any]:
        return self._get_json(
            self.observations_url,
            self._build_search_params(taxonomy=taxonomy, query=query, limit=limit, page=page, place_id=place_id),
        )

    def _iter_photo_candidates(
        self,
        *,
        label_row: dict[str, str],
        query: str,
        query_type: str,
        result: dict[str, Any],
        taxonomy: dict[str, Any],
        country_code: str | None,
    ) -> list[ImageCandidate]:
        candidates: list[ImageCandidate] = []
        source_url = result.get("uri") or f"https://www.inaturalist.org/observations/{result.get('id')}"
        author = ((result.get("user") or {}).get("login")) or (result.get("user") or {}).get("name")
        observed_taxon = result.get("taxon") or {}
        taxon_rank = str(observed_taxon.get("rank") or "").lower()
        needs_review_high_risk = "false"
        taxonomy_status = taxonomy.get("taxonomy_status", "unresolved")
        if taxonomy.get("taxon_id") and str(observed_taxon.get("id") or "") != taxonomy.get("taxon_id"):
            taxonomy_status = "taxon_mismatch"
            needs_review_high_risk = "true"
        elif not taxonomy.get("taxon_id"):
            needs_review_high_risk = "true"
        if taxon_rank and taxon_rank != "species":
            taxonomy_status = "resolved_non_species"
            needs_review_high_risk = "true"

        for photo in result.get("photos", [])[: self.max_images_per_observation]:
            image_url = self._normalize_photo_url(photo)
            if not image_url:
                continue
            raw_license = photo.get("license_code") or result.get("license_code")
            license_decision = self._apply_license_policy(raw_license=raw_license, image_url=image_url)
            observation_id = str(result.get("id") or "")
            photo_id = str(photo.get("id") or "")
            candidates.append(
                ImageCandidate(
                    class_id=label_row["class_id"],
                    ten_viet=label_row["ten_viet"],
                    ten_khoa_hoc=label_row["ten_khoa_hoc"],
                    query=query,
                    source_type=self.source_type,
                    source_name=self.source_name,
                    source_url=source_url,
                    image_url=image_url,
                    license=license_decision.license_name,
                    license_url=license_decision.license_url,
                    author=photo.get("attribution") or author,
                    attribution_required=license_decision.attribution_required,
                    commercial_allowed=license_decision.commercial_allowed,
                    source_terms_url=self.source_terms_url,
                    reuse_status=license_decision.reuse_status,
                    width=photo.get("original_dimensions", {}).get("width"),
                    height=photo.get("original_dimensions", {}).get("height"),
                    title=observed_taxon.get("name"),
                    description=result.get("description"),
                    source_record_id=observation_id,
                    source_image_id=photo_id,
                    tags=", ".join(str(tag) for tag in result.get("tags", []) if isinstance(tag, str)),
                    country_code=country_code or "",
                    country_name=COUNTRY_CODE_TO_NAME.get(country_code or "", ""),
                    taxon_id=taxonomy.get("taxon_id") or str(observed_taxon.get("id") or ""),
                    taxon_name=taxonomy.get("taxon_name") or observed_taxon.get("name") or "",
                    iconic_taxon_name=taxonomy.get("iconic_taxon_name") or observed_taxon.get("iconic_taxon_name") or "",
                    observation_id=observation_id,
                    photo_id=photo_id,
                    observed_on=str(result.get("observed_on") or result.get("time_observed_at") or ""),
                    place_guess=str(result.get("place_guess") or ""),
                    quality_grade=str(result.get("quality_grade") or ""),
                    photo_license=str(raw_license or ""),
                    taxonomy_status=taxonomy_status,
                    needs_review_high_risk=needs_review_high_risk,
                    query_type=query_type,
                )
            )
        return candidates

    def _search_scope(
        self,
        *,
        label_row: dict[str, str],
        query: str,
        query_type: str,
        taxonomy: dict[str, Any],
        country_code: str | None,
        limit: int,
        seen_urls: set[str],
    ) -> list[ImageCandidate]:
        place_id = self._resolve_place_id(country_code) if country_code else None
        results: list[ImageCandidate] = []
        page = 1
        page_size = min(100, max(limit * 2, 25))
        while len(results) < limit:
            payload = self._search_payload(
                taxonomy=taxonomy,
                query=query,
                limit=min(page_size, max(limit - len(results), 1)),
                page=page,
                place_id=place_id,
            )
            observations = self._extract_results(payload)
            if not observations:
                break
            for observation in observations:
                for candidate in self._iter_photo_candidates(
                    label_row=label_row,
                    query=query,
                    query_type=query_type,
                    result=observation,
                    taxonomy=taxonomy,
                    country_code=country_code,
                ):
                    if candidate.image_url in seen_urls:
                        continue
                    seen_urls.add(candidate.image_url)
                    results.append(candidate)
                    if len(results) >= limit:
                        break
                if len(results) >= limit:
                    break
            if len(observations) < page_size:
                break
            page += 1
        return results

    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        taxonomy = self._resolve_taxonomy(label_row)
        query = taxonomy.get("taxon_name") or label_row.get("ten_khoa_hoc") or (queries[0] if queries else "")
        candidate_queries = [(query, "scientific_full")]
        candidate_queries.extend((item, "scientific_query") for item in queries if item and " " in item)

        candidates: list[ImageCandidate] = []
        seen_urls: set[str] = set()
        country_scopes = list(countries or [])
        country_scopes.append("")
        for country_code in country_scopes:
            if len(candidates) >= limit:
                break
            for scoped_query, query_type in candidate_queries:
                if not scoped_query:
                    continue
                candidates.extend(
                    self._search_scope(
                        label_row=label_row,
                        query=scoped_query,
                        query_type=query_type,
                        taxonomy=taxonomy,
                        country_code=country_code or None,
                        limit=limit - len(candidates),
                        seen_urls=seen_urls,
                    )
                )
                if len(candidates) >= limit:
                    break
        return candidates[:limit]

    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        taxonomy = self._resolve_taxonomy(label_row)
        query = taxonomy.get("taxon_name") or label_row.get("ten_khoa_hoc") or (queries[0] if queries else "")
        sample_payload = self._search_payload(taxonomy=taxonomy, query=query, limit=min(20, self.max_candidates_per_query), page=1)
        total_payload = self._search_payload(taxonomy=taxonomy, query=query, limit=1, page=1)

        sample_candidates: list[ImageCandidate] = []
        sample_observations = self._extract_results(sample_payload)
        for observation in sample_observations:
            sample_candidates.extend(
                self._iter_photo_candidates(
                    label_row=label_row,
                    query=query,
                    query_type="scientific_full",
                    result=observation,
                    taxonomy=taxonomy,
                    country_code=None,
                )
            )

        sample_count = len(sample_candidates)
        allowed_count = sum(1 for candidate in sample_candidates if candidate.reuse_status == "allowed")
        noncommercial_count = sum(1 for candidate in sample_candidates if candidate.reuse_status in {"noncommercial", "academic_only"})
        high_risk_count = sum(1 for candidate in sample_candidates if candidate.needs_review_high_risk == "true")
        avg_photos_per_observation = sample_count / max(len(sample_observations), 1)
        total_observations = self._extract_total_results(total_payload)
        priority_place_ids = {place_id for country_code in countries or [] if (place_id := self._resolve_place_id(country_code)) is not None}
        priority_ratio = self._estimate_priority_observation_ratio(sample_observations, priority_place_ids)
        estimated_priority_total = int(round(total_observations * priority_ratio))
        estimated_candidates = int(round(total_observations * avg_photos_per_observation))
        estimated_allowed = int(round(estimated_candidates * (allowed_count / sample_count))) if sample_count else 0
        estimated_noncommercial = int(round(estimated_candidates * (noncommercial_count / sample_count))) if sample_count else 0
        estimated_unknown = max(estimated_candidates - estimated_allowed - estimated_noncommercial, 0)

        return {
            "source_type": self.source_type,
            "source_name": self.source_name,
            "metadata_only": "false",
            "candidate_count": estimated_candidates,
            "candidates_with_images": estimated_candidates,
            "valid_license_count": estimated_allowed,
            "noncommercial_license_count": estimated_noncommercial,
            "unknown_license_count": estimated_unknown,
            "priority_country_count": estimated_priority_total,
            "sampled_candidate_count": sample_count,
            "taxonomy_status": taxonomy.get("taxonomy_status", "unresolved"),
            "high_risk_count": high_risk_count,
            "notes": "",
        }
