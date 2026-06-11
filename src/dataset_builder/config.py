from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import os
import re
from typing import Any

import yaml
from dotenv import load_dotenv


DEFAULT_CONFIG: dict[str, Any] = {
    "project_name": "70_medicinal_plants_crawl_only",
    "random_seed": 42,
    "paths": {
        "label_seed": "seed/70_plants_seed.csv",
        "source_urls": "seed/source_urls.txt",
        "label_map": "data/label_map.csv",
        "crawl_queries": "data/crawl_queries.csv",
        "multilingual_queries": "data/multilingual_queries.csv",
        "crawl_targets": "data/crawl_targets.csv",
        "query_enrichment_needed": "data/query_enrichment_needed.csv",
        "metadata": "data/metadata.csv",
        "metadata_raw": "data/metadata_raw.csv",
        "metadata_cleaned": "data/metadata_cleaned.csv",
        "metadata_freshness": "data/metadata_freshness.csv",
        "metadata_reviewed": "data/metadata_reviewed.csv",
        "metadata_final": "data/metadata_final.csv",
        "review_manifest": "data/review_manifest.csv",
        "raw_crawled": "data/raw_crawled",
        "raw_noncommercial": "data/raw_noncommercial",
        "raw_manual": "data/raw_manual",
        "reviewed_pending": "data/reviewed/pending",
        "quarantine_quality": "data/quarantine/quality",
        "quarantine_freshness": "data/quarantine/freshness",
        "quarantine_duplicates": "data/quarantine/duplicates",
        "quarantine_license_unknown": "data/quarantine/license_unknown",
        "dataset_root": "dataset",
        "reports": "reports",
        "logs": "logs",
        "source_cache": "reports/source_cache",
        "crawl_state": "data/crawl_state.json",
        "crawl_progress": "reports/crawl_progress.csv",
        "crawl_targets_plan": "reports/crawl_targets_plan.md",
        "large_scale_crawl_strategy": "reports/large_scale_crawl_strategy.md",
    },
    "dataset_goal": {
        "target_final_per_class": 1000,
        "raw_multiplier": 3.0,
        "min_review_accept_rate": 0.40,
        "stop_when_final_reaches_target": True,
    },
    "crawl": {
        "target_images_per_class": 200,
        "target_raw_per_class": 3000,
        "batch_size_per_class": 100,
        "max_per_run": 1000,
        "min_images_per_class": 80,
        "user_agent": "70MedicinalPlantDatasetBuilder/1.0 (research use; contact: your-email@example.com)",
        "timeout_seconds": 20,
        "image_download_timeout_seconds": 8,
        "retries": 3,
        "max_retries": 3,
        "backoff_factor": 0.5,
        "sleep_seconds": 1.0,
        "sleep_seconds_between_requests": 1.0,
        "preflight_sleep_seconds": 0.2,
        "round_robin": True,
        "resume": True,
        "save_original_metadata": True,
        "max_candidates_per_query": 20,
        "max_images_per_observation": 3,
        "allowed_licenses": [
            "CC0",
            "CC-BY",
            "CC-BY-SA",
            "CC BY",
            "CC BY-SA",
        ],
        "separate_noncommercial": True,
        "country_priority": ["VN", "CN", "TW", "JP", "KR", "TH", "LA", "KH", "MM", "IN"],
        "source_quota_per_class": {
            "gbif": 1000,
            "inaturalist": 1200,
            "wikimedia": 200,
            "flickr": 500,
            "openverse": 400,
            "eol": 200,
            "other_metadata_only": 100,
        },
    },
    "sources": {
        "wikimedia": {"enabled": True, "limit_per_class": 60, "sleep_seconds": 1.0},
        "gbif": {"enabled": True, "limit_per_class": 80, "sleep_seconds": 1.0},
        "inaturalist": {"enabled": True, "limit_per_class": 80, "sleep_seconds": 1.0},
        "flickr": {"enabled": True, "limit_per_class": 80, "sleep_seconds": 1.0, "requires_api_key": True},
        "openverse": {"enabled": True, "limit_per_class": 60, "sleep_seconds": 0.5},
        "eol": {"enabled": True, "limit_per_class": 40, "sleep_seconds": 0.5},
        "china_sources": {
            "enabled": False,
            "metadata_only": True,
            "no_download_without_license": True,
            "source_type": "other_metadata_only",
            "sources": [
                {
                    "name": "PPBC",
                    "source_url": "https://www.ppbc.cn/about",
                    "note": "License/download terms are not clearly machine-readable; metadata-only preflight unless reviewed manually.",
                },
                {
                    "name": "OPIA",
                    "source_url": "https://ngdc.cncb.ac.cn/opia/",
                    "note": "Academic-use-only source. Keep metadata-only unless a separate noncommercial workflow is explicitly approved.",
                },
            ],
        },
        "manual": {"enabled": True},
    },
    "quality": {
        "min_width": 300,
        "min_height": 300,
        "blur_laplacian_threshold": 60.0,
        "max_aspect_ratio": 4.0,
        "min_brightness": 18.0,
        "max_brightness": 240.0,
        "monochrome_std_threshold": 5.0,
        "allow_dried_medicine": False,
    },
    "freshness_filter": {
        "enabled": True,
        "reject_dried_keywords": True,
        "reject_gbif_preserved_specimen": True,
        "reject_herbarium_like_images": True,
        "send_uncertain_to_review": True,
        "copy_rejected_to_quarantine": True,
        "strong_reject_score": 0.25,
        "strong_accept_score": 0.75,
    },
    "checks": {"phash_distance_threshold": 6, "exact_hash_duplicate": True},
    "dedup": {
        "exact_sha256": True,
        "source_id": True,
        "phash": True,
        "dhash": True,
        "whash": True,
        "embedding_dedup": False,
        "hash_remove_threshold": 4,
        "hash_review_threshold": 8,
        "embedding_review_threshold": 0.985,
        "embedding_remove_threshold": 0.995,
    },
    "diversity": {
        "max_ratio_per_source": 0.60,
        "max_images_per_author_per_class": 80,
        "max_images_per_observation": 3,
    },
    "api_keys": {"flickr_env": "FLICKR_API_KEY"},
    "split": {
        "train_ratio": 0.70,
        "val_ratio": 0.15,
        "test_ratio": 0.15,
        "allow_noncommercial": False,
        "allow_uncertain_freshness": False,
    },
    "review": {
        "allowed_statuses": [
            "pending",
            "accepted",
            "rejected",
            "uncertain",
            "need_expert_review",
        ],
        "default_plant_part": "unknown",
    },
}

_ENV_PATTERN = re.compile(r"\$\{(?P<name>[A-Z0-9_]+)(?::-?(?P<default>[^}]*))?\}")


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _expand_env_string(value: str) -> str:
    def replace(match: re.Match[str]) -> str:
        env_name = match.group("name")
        default = match.group("default")
        return os.getenv(env_name, default if default is not None else match.group(0))

    return _ENV_PATTERN.sub(replace, value)


def _expand_env_values(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _expand_env_values(inner_value) for key, inner_value in value.items()}
    if isinstance(value, list):
        return [_expand_env_values(inner_value) for inner_value in value]
    if isinstance(value, str):
        return _expand_env_string(value)
    return value


@dataclass(slots=True)
class AppConfig:
    root_dir: Path
    values: dict[str, Any]

    def path(self, key: str) -> Path:
        rel_path = self.values["paths"][key]
        return (self.root_dir / rel_path).resolve()

    def section(self, key: str) -> dict[str, Any]:
        return self.values.get(key, {})

    def source_config(self, source_name: str) -> dict[str, Any]:
        return self.values.get("sources", {}).get(source_name, {})

    def ensure_directories(self) -> None:
        dir_keys = [
            "raw_crawled",
            "raw_noncommercial",
            "raw_manual",
            "reviewed_pending",
            "quarantine_quality",
            "quarantine_freshness",
            "quarantine_duplicates",
            "quarantine_license_unknown",
            "dataset_root",
            "reports",
            "logs",
            "source_cache",
        ]
        for key in dir_keys:
            self.path(key).mkdir(parents=True, exist_ok=True)
        for split_name in ("train", "val", "test"):
            (self.path("dataset_root") / split_name).mkdir(parents=True, exist_ok=True)


def discover_project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "seed" / "70_plants_seed.csv").exists():
            return candidate
    return current


def load_config(config_path: str | Path | None = None) -> AppConfig:
    root_dir = discover_project_root(Path(config_path).resolve().parent if config_path else None)
    load_dotenv(root_dir / ".env")
    user_values: dict[str, Any] = {}
    if config_path:
        with Path(config_path).open("r", encoding="utf-8") as handle:
            user_values = yaml.safe_load(handle) or {}
    values = _deep_merge(DEFAULT_CONFIG, user_values)
    values = _expand_env_values(values)
    config = AppConfig(root_dir=root_dir, values=values)
    config.ensure_directories()
    return config
