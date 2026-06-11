from __future__ import annotations

import hashlib
import io
import logging
from pathlib import Path
from urllib.parse import urlparse
import warnings

import requests
from PIL import Image, UnidentifiedImageError
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import AppConfig
from .crawlers.base import ImageCandidate
from .utils import HardTimeoutError, hard_timeout, utc_now_iso


class ImageDownloader:
    def __init__(self, config: AppConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        crawl_config = config.section("crawl")
        self.timeout_seconds = int(crawl_config.get("image_download_timeout_seconds", min(int(crawl_config.get("timeout_seconds", 20)), 8)))
        self.max_host_failures = int(crawl_config.get("max_host_failures", 2))
        self.session = requests.Session()
        self._host_failure_counts: dict[str, int] = {}
        self._blocked_hosts: set[str] = set()
        max_retries = int(crawl_config.get("max_retries", crawl_config.get("retries", 3)))
        retry = Retry(
            total=max_retries,
            connect=max_retries,
            read=max_retries,
            backoff_factor=float(crawl_config.get("backoff_factor", 0.5)),
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset(["GET"]),
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.headers.update({"User-Agent": crawl_config.get("user_agent", "70MedicinalPlantDatasetBuilder/1.0")})

    def _host_name(self, url: str) -> str:
        return urlparse(url).netloc.lower().strip()

    def _note_host_failure(self, host_name: str, reason: str) -> None:
        if not host_name:
            return
        failure_count = self._host_failure_counts.get(host_name, 0) + 1
        self._host_failure_counts[host_name] = failure_count
        if failure_count >= self.max_host_failures and host_name not in self._blocked_hosts:
            self._blocked_hosts.add(host_name)
            self.logger.warning("Block host %s after %s failures (%s).", host_name, failure_count, reason)

    def _target_path(self, candidate: ImageCandidate, folder_name: str) -> Path:
        suffix = hashlib.sha1(candidate.image_url.encode("utf-8")).hexdigest()[:8]
        filename = f"{candidate.class_id}_{candidate.source_type}_{suffix}.jpg"
        base_root_key = "raw_noncommercial" if candidate.reuse_status in {"noncommercial", "academic_only"} else "raw_crawled"
        return self.config.path(base_root_key) / candidate.source_type / folder_name / filename

    def _hash_file(self, path: Path) -> tuple[str, str, str, str]:
        import imagehash

        raw = path.read_bytes()
        sha256 = hashlib.sha256(raw).hexdigest()
        with Image.open(path) as image:
            phash = str(imagehash.phash(image))
            dhash = str(imagehash.dhash(image))
            whash = str(imagehash.whash(image))
        return sha256, phash, dhash, whash

    def download(self, candidate: ImageCandidate, folder_name: str, query_type: str) -> dict[str, str] | None:
        if candidate.reuse_status in {"metadata_only", "unknown", "restricted"}:
            return self._build_metadata_row(
                candidate,
                folder_name,
                local_path=None,
                query_type=query_type,
                width=0,
                height=0,
                sha256="",
                phash="",
                dhash="",
                whash="",
                quality_status="skipped",
                reject_reason=f"license_{candidate.reuse_status}",
            )

        target_path = self._target_path(candidate, folder_name)
        if target_path.exists():
            sha256, phash, dhash, whash = self._hash_file(target_path)
            with Image.open(target_path) as image:
                width, height = image.size
            return self._build_metadata_row(candidate, folder_name, target_path, query_type, width, height, sha256, phash, dhash, whash)

        target_path.parent.mkdir(parents=True, exist_ok=True)
        host_name = self._host_name(candidate.image_url)
        if host_name in self._blocked_hosts:
            self.logger.warning("Skip blocked host %s for %s", host_name, candidate.image_url)
            return None
        try:
            with hard_timeout(self.timeout_seconds + 5, f"Image download timed out: {candidate.image_url}"):
                response = self.session.get(candidate.image_url, timeout=self.timeout_seconds)
                response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            if "image" not in content_type:
                self.logger.warning("Skip non-image content %s (%s)", candidate.image_url, content_type)
                self._note_host_failure(host_name, f"non_image:{content_type}")
                return None
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(response.content)) as image:
                    image = image.convert("RGB")
                    width, height = image.size
                    image.save(target_path, format="JPEG", quality=95)
            sha256, phash, dhash, whash = self._hash_file(target_path)
            return self._build_metadata_row(candidate, folder_name, target_path, query_type, width, height, sha256, phash, dhash, whash)
        except (HardTimeoutError, requests.RequestException, UnidentifiedImageError, OSError, Image.DecompressionBombWarning) as exc:
            self._note_host_failure(host_name, str(exc))
            self.logger.warning("Download failed for %s: %s", candidate.image_url, exc)
            return None

    def _build_metadata_row(
        self,
        candidate: ImageCandidate,
        folder_name: str,
        local_path: Path | None,
        query_type: str,
        width: int,
        height: int,
        sha256: str,
        phash: str,
        dhash: str,
        whash: str,
        quality_status: str = "pending",
        reject_reason: str = "",
    ) -> dict[str, str]:
        image_id = hashlib.sha1(f"{candidate.class_id}|{candidate.source_type}|{candidate.image_url}".encode("utf-8")).hexdigest()[:16]
        now = utc_now_iso()
        return {
            "image_id": image_id,
            "class_id": candidate.class_id,
            "folder_name": folder_name,
            "ten_viet": candidate.ten_viet,
            "ten_khoa_hoc": candidate.ten_khoa_hoc,
            "source_type": candidate.source_type,
            "source_name": candidate.source_name,
            "provider": candidate.provider or candidate.source_name or candidate.source_type,
            "source_url": candidate.source_url,
            "foreign_landing_url": candidate.foreign_landing_url or candidate.source_url,
            "image_url": candidate.image_url,
            "source_record_id": candidate.source_record_id or "",
            "source_image_id": candidate.source_image_id or "",
            "license": candidate.license or "",
            "license_url": candidate.license_url or "",
            "author": candidate.author or "",
            "attribution_required": _bool_to_str(candidate.attribution_required),
            "commercial_allowed": _bool_to_str(candidate.commercial_allowed),
            "source_terms_url": candidate.source_terms_url or "",
            "reuse_status": candidate.reuse_status or "",
            "crawl_query": candidate.query,
            "query_type": query_type or candidate.query_type or "",
            "query_intent": candidate.query_intent or "",
            "plant_part": "unknown",
            "title": candidate.title or "",
            "description": candidate.description or "",
            "tags": candidate.tags or "",
            "width": str(width),
            "height": str(height),
            "country_code": candidate.country_code or "",
            "country_name": candidate.country_name or "",
            "basis_of_record": candidate.basis_of_record or "",
            "event_date": candidate.event_date or "",
            "occurrence_id": candidate.occurrence_id or "",
            "gbif_id": candidate.gbif_id or "",
            "taxon_key": candidate.taxon_key or "",
            "species_key": candidate.species_key or "",
            "accepted_scientific_name": candidate.accepted_scientific_name or "",
            "match_type": candidate.match_type or "",
            "taxon_id": candidate.taxon_id or "",
            "taxon_name": candidate.taxon_name or "",
            "iconic_taxon_name": candidate.iconic_taxon_name or "",
            "observation_id": candidate.observation_id or "",
            "photo_id": candidate.photo_id or "",
            "observed_on": candidate.observed_on or "",
            "place_guess": candidate.place_guess or "",
            "quality_grade": candidate.quality_grade or "",
            "photo_license": candidate.photo_license or "",
            "taxonomy_status": candidate.taxonomy_status or "",
            "needs_review_high_risk": candidate.needs_review_high_risk or "",
            "local_path": str(local_path.relative_to(self.config.root_dir)) if local_path is not None else "",
            "sha256": sha256,
            "phash": phash,
            "dhash": dhash,
            "whash": whash,
            "quality_status": quality_status,
            "reject_reason": reject_reason,
            "freshness_status": "uncertain",
            "freshness_score": "",
            "freshness_reason": "",
            "visual_filter_status": "",
            "duplicate_status": "",
            "duplicate_method": "",
            "duplicate_group": "",
            "duplicate_group_id": "",
            "duplicate_distance": "",
            "duplicate_reference_id": "",
            "review_status": "pending",
            "review_note": "",
            "split": "",
            "created_at": now,
            "updated_at": now,
        }


def _bool_to_str(value: bool | None) -> str:
    if value is None:
        return ""
    return "true" if value else "false"
