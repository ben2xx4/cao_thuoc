from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..config import AppConfig
from ..licensing import LicenseDecision, classify_license, normalize_allowed_licenses
from ..utils import HardTimeoutError, hard_timeout


@dataclass(slots=True)
class ImageCandidate:
    class_id: str
    ten_viet: str
    ten_khoa_hoc: str
    query: str
    source_type: str
    source_name: str
    source_url: str
    image_url: str
    license: str | None
    license_url: str | None
    author: str | None
    attribution_required: bool | None
    commercial_allowed: bool | None
    source_terms_url: str | None
    reuse_status: str | None
    width: int | None
    height: int | None
    title: str | None
    description: str | None
    provider: str | None = None
    foreign_landing_url: str | None = None
    source_record_id: str | None = None
    source_image_id: str | None = None
    tags: str | None = None
    query_intent: str | None = None
    basis_of_record: str | None = None
    event_date: str | None = None
    occurrence_id: str | None = None
    gbif_id: str | None = None
    country_code: str | None = None
    country_name: str | None = None
    taxon_key: str | None = None
    species_key: str | None = None
    accepted_scientific_name: str | None = None
    match_type: str | None = None
    taxon_id: str | None = None
    taxon_name: str | None = None
    iconic_taxon_name: str | None = None
    observation_id: str | None = None
    photo_id: str | None = None
    observed_on: str | None = None
    place_guess: str | None = None
    quality_grade: str | None = None
    photo_license: str | None = None
    taxonomy_status: str | None = None
    needs_review_high_risk: str | None = None
    query_type: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BaseCrawler(ABC):
    source_type: str = ""
    source_name: str = ""
    source_terms_url: str = ""

    def __init__(self, config: AppConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        crawl_config = config.section("crawl")
        source_config = config.source_config(self.source_type)
        self.timeout_seconds = int(crawl_config.get("timeout_seconds", 20))
        self.sleep_seconds = float(
            source_config.get(
                "sleep_seconds",
                crawl_config.get("sleep_seconds_between_requests", crawl_config.get("sleep_seconds", 1.0)),
            )
        )
        self.max_candidates_per_query = int(crawl_config.get("max_candidates_per_query", 20))
        self.allowed_licenses = normalize_allowed_licenses(crawl_config.get("allowed_licenses", []))
        self.separate_noncommercial = bool(crawl_config.get("separate_noncommercial", True))
        self.session = requests.Session()
        max_retries = int(crawl_config.get("max_retries", crawl_config.get("retries", 3)))
        backoff_factor = float(crawl_config.get("backoff_factor", 0.5))
        retry = Retry(
            total=max_retries,
            connect=max_retries,
            read=max_retries,
            backoff_factor=backoff_factor,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset(["GET"]),
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update({"User-Agent": crawl_config.get("user_agent", "70MedicinalPlantDatasetBuilder/1.0")})

    def _get_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            with hard_timeout(self.timeout_seconds + 5, f"JSON request timed out: {url}"):
                response = self.session.get(url, params=params, timeout=self.timeout_seconds)
                response.raise_for_status()
        except HardTimeoutError as exc:
            raise requests.Timeout(str(exc)) from exc
        time.sleep(self.sleep_seconds)
        return response.json()

    def _apply_license_policy(
        self,
        *,
        raw_license: str | None,
        image_url: str,
        metadata_only: bool = False,
        force_noncommercial: bool = False,
    ) -> LicenseDecision:
        return classify_license(
            raw_license,
            allowed_licenses=self.allowed_licenses,
            source_type=self.source_type,
            image_url=image_url,
            metadata_only=metadata_only,
            force_noncommercial=force_noncommercial,
        )

    @abstractmethod
    def search(
        self,
        label_row: dict[str, str],
        queries: list[str],
        limit: int,
        countries: list[str] | None = None,
    ) -> list[ImageCandidate]:
        raise NotImplementedError

    @abstractmethod
    def preflight(
        self,
        label_row: dict[str, str],
        queries: list[str],
        countries: list[str] | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError
