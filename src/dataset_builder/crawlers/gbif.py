from __future__ import annotations

from typing import Any

from .base import BaseCrawler, ImageCandidate


class GBIFCrawler(BaseCrawler):
    source_type = "gbif"
    source_name = "GBIF"
    source_terms_url = "https://www.gbif.org/terms"
    api_url = "https://api.gbif.org/v1/occurrence/search"
    match_url = "https://api.gbif.org/v1/species/match"
    preferred_basis_of_record = [
        "HUMAN_OBSERVATION",
        "OBSERVATION",
        "MACHINE_OBSERVATION",
        "LIVING_SPECIMEN",
    ]

    def __init__(self, config, logger):
        super().__init__(config, logger)
        self._taxonomy_cache: dict[str, dict[str, Any]] = {}
        self.max_offset = int(config.section("crawl").get("gbif_max_offset", 10000))

    def _resolve_taxonomy(self, label_row: dict[str, str]) -> dict[str, Any]:
        scientific_name = (label_row.get("ten_khoa_hoc") or "").strip()
        if not scientific_name:
            return {}
        if scientific_name in self._taxonomy_cache:
            return self._taxonomy_cache[scientific_name]

        payload = self._get_json(self.match_url, {"name": scientific_name, "strict": "false", "verbose": "true"})
        resolved = {
            "query_name": scientific_name,
            "taxon_key": str(payload.get("usageKey") or payload.get("taxonKey") or ""),
            "species_key": str(payload.get("speciesKey") or ""),
            "accepted_scientific_name": payload.get("scientificName") or scientific_name,
            "match_type": payload.get("matchType") or "",
            "taxonomy_status": "exact_species" if str(payload.get("rank", "")).lower() == "species" else "resolved_non_species",
        }
        if not resolved["taxon_key"] and not resolved["species_key"]:
            resolved["taxonomy_status"] = "unresolved"
        self._taxonomy_cache[scientific_name] = resolved
        return resolved

    def _build_search_params(
        self,
        *,
        scientific_name: str,
        limit: int,
        offset: int = 0,
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "scientificName": scientific_name,
            "mediaType": "StillImage",
            "limit": limit,
            "offset": offset,
            "basisOfRecord": self.preferred_basis_of_record,
        }
        if countries:
            params["country"] = countries
        return params

    def _search_payload(
        self,
        *,
        scientific_name: str,
        limit: int,
        offset: int = 0,
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        return self._get_json(
            self.api_url,
            self._build_search_params(scientific_name=scientific_name, limit=limit, offset=offset, countries=countries),
        )

    def _iter_media_candidates(
        self,
        *,
        label_row: dict[str, str],
        query: str,
        query_type: str,
        record: dict[str, Any],
        taxonomy: dict[str, Any],
    ) -> list[ImageCandidate]:
        candidates: list[ImageCandidate] = []
        resolved_species_key = taxonomy.get("species_key", "")
        record_species_key = str(record.get("speciesKey") or "")
        taxonomy_status = taxonomy.get("taxonomy_status", "unresolved")
        needs_review_high_risk = "false"

        if resolved_species_key and record_species_key and resolved_species_key != record_species_key:
            taxonomy_status = "species_mismatch"
            needs_review_high_risk = "true"
        elif not taxonomy.get("taxon_key"):
            taxonomy_status = "unresolved"
            needs_review_high_risk = "true"

        source_url = f"https://www.gbif.org/occurrence/{record.get('key')}"
        basis_of_record = str(record.get("basisOfRecord") or "")
        for media in record.get("media", []):
            image_url = media.get("identifier")
            if not image_url:
                continue
            raw_license = media.get("license") or record.get("license")
            license_decision = self._apply_license_policy(raw_license=raw_license, image_url=image_url)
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
                    license=license_decision.license_name or normalize_to_string(raw_license),
                    license_url=license_decision.license_url,
                    author=media.get("rightsHolder") or record.get("recordedBy"),
                    attribution_required=license_decision.attribution_required,
                    commercial_allowed=license_decision.commercial_allowed,
                    source_terms_url=self.source_terms_url,
                    reuse_status=license_decision.reuse_status,
                    width=None,
                    height=None,
                    title=record.get("species") or record.get("scientificName"),
                    description=record.get("issues", [""])[0] if record.get("issues") else "",
                    source_record_id=str(record.get("key") or record.get("occurrenceID") or ""),
                    source_image_id=str(media.get("identifier") or ""),
                    tags="",
                    basis_of_record=basis_of_record,
                    event_date=str(record.get("eventDate") or ""),
                    occurrence_id=str(record.get("occurrenceID") or ""),
                    gbif_id=str(record.get("key") or ""),
                    country_code=record.get("countryCode"),
                    country_name=record.get("country"),
                    taxon_key=taxonomy.get("taxon_key") or str(record.get("taxonKey") or ""),
                    species_key=taxonomy.get("species_key") or record_species_key,
                    accepted_scientific_name=taxonomy.get("accepted_scientific_name") or record.get("scientificName") or "",
                    match_type=taxonomy.get("match_type", ""),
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
        countries: list[str] | None,
        limit: int,
        seen_urls: set[str],
    ) -> list[ImageCandidate]:
        results: list[ImageCandidate] = []
        offset = 0
        page_size = min(100, max(limit * 2, 25))
        scientific_name = taxonomy.get("accepted_scientific_name") or query
        while len(results) < limit:
            payload = self._search_payload(
                scientific_name=scientific_name,
                limit=min(page_size, max(limit - len(results), 1)),
                offset=offset,
                countries=countries,
            )
            records = payload.get("results", [])
            if not records:
                break
            for record in records:
                for candidate in self._iter_media_candidates(
                    label_row=label_row,
                    query=query,
                    query_type=query_type,
                    record=record,
                    taxonomy=taxonomy,
                ):
                    if candidate.image_url in seen_urls:
                        continue
                    seen_urls.add(candidate.image_url)
                    results.append(candidate)
                    if len(results) >= limit:
                        break
                if len(results) >= limit:
                    break
            offset += len(records)
            if offset >= self.max_offset:
                break
            if offset >= int(payload.get("count", 0)):
                break
        return results

    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        taxonomy = self._resolve_taxonomy(label_row)
        candidate_queries = [(taxonomy.get("accepted_scientific_name") or label_row.get("ten_khoa_hoc") or "", "scientific_full")]
        candidate_queries.extend((query, "scientific_query") for query in queries if query and " " in query)

        candidates: list[ImageCandidate] = []
        seen_urls: set[str] = set()
        for scoped_countries in [countries or [], []]:
            if len(candidates) >= limit:
                break
            for query, query_type in candidate_queries:
                if not query:
                    continue
                scoped_results = self._search_scope(
                    label_row=label_row,
                    query=query,
                    query_type=query_type,
                    taxonomy=taxonomy,
                    countries=scoped_countries or None,
                    limit=limit - len(candidates),
                    seen_urls=seen_urls,
                )
                candidates.extend(scoped_results)
                if len(candidates) >= limit:
                    break
            if candidates and scoped_countries:
                continue
        return candidates[:limit]

    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        taxonomy = self._resolve_taxonomy(label_row)
        scientific_name = taxonomy.get("accepted_scientific_name") or label_row.get("ten_khoa_hoc") or (queries[0] if queries else "")
        sample_payload = self._search_payload(scientific_name=scientific_name, limit=min(20, self.max_candidates_per_query), countries=countries)
        global_payload = self._search_payload(scientific_name=scientific_name, limit=1, countries=None)
        priority_payload = self._search_payload(scientific_name=scientific_name, limit=1, countries=countries) if countries else {"count": 0}

        sample_candidates: list[ImageCandidate] = []
        for record in sample_payload.get("results", []):
            sample_candidates.extend(
                self._iter_media_candidates(
                    label_row=label_row,
                    query=scientific_name,
                    query_type="scientific_full",
                    record=record,
                    taxonomy=taxonomy,
                )
            )

        sample_count = len(sample_candidates)
        allowed_count = sum(1 for candidate in sample_candidates if candidate.reuse_status == "allowed")
        noncommercial_count = sum(1 for candidate in sample_candidates if candidate.reuse_status in {"noncommercial", "academic_only"})
        high_risk_count = sum(1 for candidate in sample_candidates if candidate.needs_review_high_risk == "true")
        avg_media_per_record = sample_count / max(len(sample_payload.get("results", [])), 1)
        estimated_candidates = int(round(int(global_payload.get("count", 0)) * avg_media_per_record))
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
            "priority_country_count": int(priority_payload.get("count", 0)),
            "sampled_candidate_count": sample_count,
            "taxonomy_status": taxonomy.get("taxonomy_status", "unresolved"),
            "high_risk_count": high_risk_count,
            "notes": "basisOfRecord filtered to observation/living specimen; deep offset pagination capped." if int(global_payload.get("count", 0)) > self.max_offset else "basisOfRecord filtered to observation/living specimen.",
        }


def normalize_to_string(value: Any) -> str:
    return "" if value is None else str(value)
