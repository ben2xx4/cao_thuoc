from __future__ import annotations

import argparse
from math import floor

import pandas as pd
from tqdm import tqdm

from .config import AppConfig, load_config
from .crawlers import ChinaMetadataOnlyCrawler, EOLCrawler, FlickrCrawler, GBIFCrawler, INaturalistCrawler, OpenverseCrawler, WikimediaCrawler
from .crawl_state import append_crawl_progress_row, update_crawl_state, write_crawl_progress_markdown
from .download import ImageDownloader
from .metadata import append_metadata_rows, load_metadata, save_metadata
from .query_builder import build_and_save_queries, select_queries_for_source
from .utils import configure_logging, utc_now_iso


CRAWLER_REGISTRY = {
    "gbif": GBIFCrawler,
    "inaturalist": INaturalistCrawler,
    "wikimedia": WikimediaCrawler,
    "flickr": FlickrCrawler,
    "openverse": OpenverseCrawler,
    "eol": EOLCrawler,
    "china_sources": ChinaMetadataOnlyCrawler,
}


def _load_label_map(config: AppConfig) -> pd.DataFrame:
    label_map_path = config.path("label_map")
    if not label_map_path.exists():
        raise FileNotFoundError(f"Missing label map: {label_map_path}")
    return pd.read_csv(label_map_path, dtype=str).fillna("")


def _load_queries(config: AppConfig) -> pd.DataFrame:
    query_path = config.path("crawl_queries")
    if not query_path.exists():
        return build_and_save_queries(config)
    return pd.read_csv(query_path, dtype=str).fillna("")


def _existing_counts(metadata_df: pd.DataFrame) -> dict[str, int]:
    if metadata_df.empty:
        return {}
    active = metadata_df[metadata_df["local_path"].astype(str).str.strip() != ""]
    return active.groupby("class_id").size().to_dict()


def _existing_source_counts(metadata_df: pd.DataFrame) -> dict[tuple[str, str], int]:
    if metadata_df.empty:
        return {}
    active = metadata_df[metadata_df["local_path"].astype(str).str.strip() != ""]
    grouped = active.groupby(["class_id", "source_type"]).size()
    return {(class_id, source_type): int(count) for (class_id, source_type), count in grouped.items()}


def _build_enabled_crawlers(config: AppConfig, source: str, logger) -> list[tuple[str, object]]:
    enabled_sources: list[tuple[str, object]] = []
    for source_key, crawler_cls in CRAWLER_REGISTRY.items():
        if source != "all" and source_key != source:
            continue
        source_cfg = config.source_config(source_key)
        if source_cfg.get("enabled", True):
            enabled_sources.append((source_key, crawler_cls(config, logger)))
    if not enabled_sources:
        raise ValueError("No enabled sources selected for crawling.")
    return enabled_sources


def _compute_diverse_source_limits(
    source_quotas: dict[str, int],
    crawler_keys: list[str],
    per_class_budget: int,
    existing_source_counts: dict[tuple[str, str], int],
    class_id: str,
    crawlers: dict[str, object],
    diverse_sources: bool,
) -> dict[str, int]:
    remaining_quota_by_source: dict[str, int] = {}
    for crawler_key in crawler_keys:
        crawler = crawlers[crawler_key]
        source_type = crawler.source_type
        quota = int(source_quotas.get(source_type, per_class_budget))
        already_downloaded = existing_source_counts.get((class_id, source_type), 0)
        remaining_quota_by_source[crawler_key] = max(quota - already_downloaded, 0)

    if not diverse_sources:
        return {key: min(per_class_budget, remaining_quota_by_source[key]) for key in crawler_keys}

    active_keys = [key for key in crawler_keys if remaining_quota_by_source[key] > 0]
    if not active_keys:
        return {key: 0 for key in crawler_keys}

    total_quota = sum(remaining_quota_by_source[key] for key in active_keys)
    limits = {key: 0 for key in crawler_keys}
    assigned = 0
    for key in active_keys:
        raw_share = per_class_budget * remaining_quota_by_source[key] / max(total_quota, 1)
        share = min(remaining_quota_by_source[key], max(1, floor(raw_share)))
        limits[key] = share
        assigned += share

    while assigned > per_class_budget:
        for key in sorted(active_keys, key=lambda item: limits[item], reverse=True):
            if assigned <= per_class_budget:
                break
            if limits[key] > 0:
                limits[key] -= 1
                assigned -= 1

    while assigned < per_class_budget:
        bumped = False
        for key in sorted(active_keys, key=lambda item: remaining_quota_by_source[item] - limits[item], reverse=True):
            if assigned >= per_class_budget:
                break
            if limits[key] < remaining_quota_by_source[key]:
                limits[key] += 1
                assigned += 1
                bumped = True
        if not bumped:
            break
    return limits


def _log_progress(config: AppConfig, **kwargs: str) -> None:
    append_crawl_progress_row(
        config,
        {
            "timestamp": kwargs.get("timestamp", utc_now_iso()),
            "action": kwargs.get("action", ""),
            "class_id": kwargs.get("class_id", ""),
            "folder_name": kwargs.get("folder_name", ""),
            "source_type": kwargs.get("source_type", ""),
            "source_name": kwargs.get("source_name", ""),
            "image_url": kwargs.get("image_url", ""),
            "source_url": kwargs.get("source_url", ""),
            "reuse_status": kwargs.get("reuse_status", ""),
            "country_code": kwargs.get("country_code", ""),
            "taxonomy_status": kwargs.get("taxonomy_status", ""),
            "needs_review_high_risk": kwargs.get("needs_review_high_risk", ""),
            "query": kwargs.get("query", ""),
            "local_path": kwargs.get("local_path", ""),
            "note": kwargs.get("note", ""),
        },
    )


def run_crawl(
    config: AppConfig,
    source: str = "all",
    class_ids: list[str] | None = None,
    limit_per_class: int | None = None,
    dry_run: bool = False,
    round_robin: bool = False,
    max_total_downloads: int | None = None,
    countries: list[str] | None = None,
    resume: bool = False,
    diverse_sources: bool = False,
) -> pd.DataFrame:
    logger = configure_logging(config.path("logs"), "crawl_images")
    label_map_df = _load_label_map(config)
    query_df = _load_queries(config)
    raw_metadata_path = config.path("metadata_raw")
    metadata_df = load_metadata(raw_metadata_path)
    existing_urls = set(metadata_df["image_url"].tolist()) if not metadata_df.empty else set()
    counts = _existing_counts(metadata_df)
    source_counts = _existing_source_counts(metadata_df)

    crawl_config = config.section("crawl")
    target_raw_per_class = int(crawl_config.get("target_raw_per_class", crawl_config.get("target_images_per_class", 200)))
    per_class_run_budget = int(limit_per_class) if limit_per_class is not None else int(crawl_config.get("batch_size_per_class", 100))
    run_download_budget = int(max_total_downloads) if max_total_downloads is not None else int(crawl_config.get("max_per_run", 1000))
    source_quotas = {str(key): int(value) for key, value in crawl_config.get("source_quota_per_class", {}).items()}
    requested_countries = countries or crawl_config.get("country_priority", [])

    if class_ids:
        class_ids = [class_id.zfill(3) for class_id in class_ids]
        label_map_df = label_map_df[label_map_df["class_id"].isin(class_ids)].copy()

    if round_robin:
        label_map_df["existing_count"] = label_map_df["class_id"].map(counts).fillna(0).astype(int)
        label_map_df = label_map_df.sort_values(["existing_count", "class_id"], ascending=[True, True]).drop(columns=["existing_count"])

    enabled_sources = _build_enabled_crawlers(config, source=source, logger=logger)
    crawler_by_key = {source_key: crawler for source_key, crawler in enabled_sources}
    downloader = None if dry_run else ImageDownloader(config, logger)
    crawl_log_rows: list[dict[str, str]] = []
    total_downloaded = 0

    for _, label_row in tqdm(label_map_df.iterrows(), total=len(label_map_df), desc="Classes"):
        class_id = label_row["class_id"]
        folder_name = label_row["folder_name"]
        current_count = counts.get(class_id, 0)
        remaining_overall_budget = max(target_raw_per_class - current_count, 0)
        class_budget = min(per_class_run_budget, remaining_overall_budget)
        if class_budget <= 0 and resume:
            logger.info("Skip class %s because target_raw_per_class already reached (%s).", class_id, current_count)
            continue

        source_limits = _compute_diverse_source_limits(
            source_quotas=source_quotas,
            crawler_keys=[source_key for source_key, _ in enabled_sources],
            per_class_budget=class_budget,
            existing_source_counts=source_counts,
            class_id=class_id,
            crawlers=crawler_by_key,
            diverse_sources=diverse_sources,
        )
        class_downloaded = 0

        for source_key, crawler in enabled_sources:
            if total_downloaded >= run_download_budget:
                break

            source_limit = source_limits.get(source_key, class_budget if source != "all" else 0)
            if source != "all" and not diverse_sources:
                source_limit = min(class_budget - class_downloaded, source_limit or class_budget)
            else:
                source_limit = min(source_limit, class_budget - class_downloaded)
            source_limit = min(source_limit, run_download_budget - total_downloaded)
            if source_limit <= 0:
                continue

            selected_queries = select_queries_for_source(query_df, class_id=class_id, source_name=crawler.source_type)
            query_strings = [row["query"] for row in selected_queries]
            query_intent_lookup = {row["query"]: row.get("query_intent", "") for row in selected_queries}
            if not query_strings:
                continue

            try:
                candidates = crawler.search(
                    label_row.to_dict(),
                    queries=query_strings,
                    limit=source_limit if dry_run else max(source_limit * 2, source_limit),
                    countries=requested_countries,
                )
                for candidate in candidates:
                    if not getattr(candidate, "query_intent", None):
                        candidate.query_intent = query_intent_lookup.get(candidate.query, "")
                filtered_candidates = [candidate for candidate in candidates if candidate.image_url not in existing_urls]
                downloaded_count = 0
                skipped_count = 0

                if dry_run:
                    _log_progress(
                        config,
                        action="dry_run",
                        class_id=class_id,
                        folder_name=folder_name,
                        source_type=crawler.source_type,
                        source_name=crawler.source_name,
                        reuse_status="",
                        country_code="",
                        taxonomy_status="",
                        needs_review_high_risk="",
                        query="; ".join(query_strings[:3]),
                        local_path="",
                        note=f"candidates={len(candidates)} new_candidates={len(filtered_candidates)} source_limit={source_limit}",
                    )
                else:
                    for candidate in filtered_candidates:
                        if downloaded_count >= source_limit or total_downloaded >= run_download_budget or class_downloaded >= class_budget:
                            break
                        metadata_row = downloader.download(candidate, folder_name=folder_name, query_type=candidate.query_type or "")
                        if metadata_row is None:
                            continue
                        metadata_df = append_metadata_rows(raw_metadata_path, [metadata_row])
                        save_metadata(metadata_df, config.path("metadata"))
                        existing_urls.add(candidate.image_url)
                        note = ""
                        if metadata_row["local_path"]:
                            downloaded_count += 1
                            total_downloaded += 1
                            class_downloaded += 1
                            counts[class_id] = counts.get(class_id, 0) + 1
                            source_counts[(class_id, crawler.source_type)] = source_counts.get((class_id, crawler.source_type), 0) + 1
                            action = "downloaded"
                            note = metadata_row["reuse_status"]
                        else:
                            skipped_count += 1
                            action = "skipped"
                            note = metadata_row["reject_reason"]

                        _log_progress(
                            config,
                            action=action,
                            class_id=class_id,
                            folder_name=folder_name,
                            source_type=crawler.source_type,
                            source_name=crawler.source_name,
                            image_url=candidate.image_url,
                            source_url=candidate.source_url,
                            reuse_status=metadata_row.get("reuse_status", ""),
                            country_code=metadata_row.get("country_code", ""),
                            taxonomy_status=metadata_row.get("taxonomy_status", ""),
                            needs_review_high_risk=metadata_row.get("needs_review_high_risk", ""),
                            query=metadata_row.get("crawl_query", ""),
                            local_path=metadata_row.get("local_path", ""),
                            note=note,
                        )
                        update_crawl_state(config)

                crawl_log_rows.append(
                    {
                        "timestamp": utc_now_iso(),
                        "class_id": class_id,
                        "folder_name": folder_name,
                        "source_type": crawler.source_type,
                        "candidate_count": str(len(candidates)),
                        "new_candidate_count": str(len(filtered_candidates)),
                        "downloaded_count": str(downloaded_count),
                        "skipped_count": str(skipped_count),
                        "source_limit": str(source_limit),
                        "dry_run": str(dry_run).lower(),
                        "countries": " ".join(requested_countries),
                        "diverse_sources": str(diverse_sources).lower(),
                    }
                )
            except Exception as exc:
                logger.exception("Crawler failed for class %s source %s", class_id, crawler.source_type)
                crawl_log_rows.append(
                    {
                        "timestamp": utc_now_iso(),
                        "class_id": class_id,
                        "folder_name": folder_name,
                        "source_type": crawler.source_type,
                        "candidate_count": "0",
                        "new_candidate_count": "0",
                        "downloaded_count": "0",
                        "skipped_count": "0",
                        "source_limit": str(source_limit),
                        "dry_run": str(dry_run).lower(),
                        "countries": " ".join(requested_countries),
                        "diverse_sources": str(diverse_sources).lower(),
                        "error": str(exc),
                    }
                )

        if total_downloaded >= run_download_budget:
            break

    crawl_log_df = pd.DataFrame(crawl_log_rows)
    crawl_log_df.to_csv(config.path("reports") / "crawl_log.csv", index=False, encoding="utf-8")
    low_coverage_df = pd.DataFrame(
        [
            {
                "class_id": row["class_id"],
                "folder_name": row["folder_name"],
                "current_count": counts.get(row["class_id"], 0),
                "target_raw_per_class": target_raw_per_class,
            }
            for _, row in label_map_df.iterrows()
            if counts.get(row["class_id"], 0) < target_raw_per_class
        ]
    )
    low_coverage_df.to_csv(config.path("reports") / "low_coverage_classes.csv", index=False, encoding="utf-8")
    update_crawl_state(config)
    write_crawl_progress_markdown(config)
    return crawl_log_df


def build_crawl_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--source", default="all", choices=["all", "wikimedia", "gbif", "inaturalist", "flickr", "openverse", "eol", "china_sources"])
    parser.add_argument("--class-id", action="append", default=[])
    parser.add_argument("--limit-per-class", type=int, default=None)
    parser.add_argument("--max-total-downloads", type=int, default=None)
    parser.add_argument("--countries", nargs="*", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--round-robin", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--diverse-sources", action="store_true")
    return parser


def crawl_main(args: argparse.Namespace | None = None) -> pd.DataFrame:
    parser = build_crawl_arg_parser()
    parsed = args or parser.parse_args()
    config = load_config(parsed.config)
    return run_crawl(
        config=config,
        source=parsed.source,
        class_ids=parsed.class_id,
        limit_per_class=parsed.limit_per_class,
        dry_run=parsed.dry_run,
        round_robin=parsed.round_robin,
        max_total_downloads=parsed.max_total_downloads,
        countries=parsed.countries,
        resume=parsed.resume or bool(config.section("crawl").get("resume", True)),
        diverse_sources=parsed.diverse_sources,
    )
