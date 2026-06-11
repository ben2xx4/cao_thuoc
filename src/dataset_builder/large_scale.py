from __future__ import annotations

from pathlib import Path

import pandas as pd
from tqdm import tqdm

from .config import AppConfig
from .crawlers import ChinaMetadataOnlyCrawler, EOLCrawler, FlickrCrawler, GBIFCrawler, INaturalistCrawler, OpenverseCrawler, WikimediaCrawler
from .query_builder import build_and_save_queries, select_queries_for_source
from .utils import markdown_table


def write_large_scale_plan(config: AppConfig) -> Path:
    crawl_cfg = config.section("crawl")
    quotas = crawl_cfg.get("source_quota_per_class", {})
    lines = [
        "# Large-Scale Crawl Plan",
        "",
        f"- Target raw per class: {crawl_cfg.get('target_raw_per_class', 2000)}",
        f"- Batch size per class: {crawl_cfg.get('batch_size_per_class', 100)}",
        f"- Max downloads per run: {crawl_cfg.get('max_per_run', 1000)}",
        f"- Resume enabled: {str(crawl_cfg.get('resume', True)).lower()}",
        f"- Rate limit sleep: {crawl_cfg.get('sleep_seconds_between_requests', crawl_cfg.get('sleep_seconds', 1.0))}s",
        f"- Max retries: {crawl_cfg.get('max_retries', crawl_cfg.get('retries', 3))}",
        f"- Backoff factor: {crawl_cfg.get('backoff_factor', 0.5)}",
        "",
        "## License Policy",
        "",
        f"- Allowed licenses: {', '.join(crawl_cfg.get('allowed_licenses', []))}",
        f"- Separate noncommercial: {str(crawl_cfg.get('separate_noncommercial', True)).lower()}",
        "- Unknown or unclear licenses are metadata-only / skipped for downloads.",
        "",
        "## Country Priority",
        "",
        f"- {' '.join(crawl_cfg.get('country_priority', []))}",
        "",
        "## Source Quota Per Class",
        "",
    ]
    quota_rows = [{"source_type": key, "quota": value} for key, value in quotas.items()]
    lines.append(markdown_table(quota_rows, ["source_type", "quota"]))
    lines.extend(
        [
            "",
            "## China-Source Guardrails",
            "",
            "- PPBC: metadata/preflight only until image license and bulk-download terms are manually cleared.",
            "- OPIA: academic-use-only; keep metadata-only by default and never mix into the commercial-safe main dataset.",
            "- No split/train before manual review and final audit.",
        ]
    )
    output_path = config.path("reports") / "large_scale_plan.md"
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def run_source_preflight(
    config: AppConfig,
    class_ids: list[str] | None = None,
    output_suffix: str = "",
) -> tuple[pd.DataFrame, Path, Path]:
    label_map_df = pd.read_csv(config.path("label_map"), dtype=str).fillna("")
    if class_ids:
        class_filter = [class_id.zfill(3) for class_id in class_ids]
        label_map_df = label_map_df[label_map_df["class_id"].isin(class_filter)].copy()

    query_path = config.path("crawl_queries")
    query_df = pd.read_csv(query_path, dtype=str).fillna("") if query_path.exists() else build_and_save_queries(config)

    logger = None
    crawlers = [
        GBIFCrawler(config, logger),
        INaturalistCrawler(config, logger),
        WikimediaCrawler(config, logger),
        FlickrCrawler(config, logger),
        OpenverseCrawler(config, logger),
        EOLCrawler(config, logger),
        ChinaMetadataOnlyCrawler(config, logger),
    ]
    preflight_sleep_seconds = float(config.section("crawl").get("preflight_sleep_seconds", 0.2))
    for crawler in crawlers:
        crawler.sleep_seconds = min(crawler.sleep_seconds, preflight_sleep_seconds)

    target_raw_per_class = int(config.section("crawl").get("target_raw_per_class", 2000))
    source_quotas = config.section("crawl").get("source_quota_per_class", {})
    countries = config.section("crawl").get("country_priority", [])

    rows: list[dict[str, object]] = []
    summary_rows: list[dict[str, object]] = []

    for _, label_row in tqdm(label_map_df.iterrows(), total=len(label_map_df), desc="Preflight classes"):
        class_rows: list[dict[str, object]] = []
        for crawler in crawlers:
            selected_queries = select_queries_for_source(query_df, label_row["class_id"], crawler.source_type)
            query_strings = [row["query"] for row in selected_queries]
            try:
                summary = crawler.preflight(label_row.to_dict(), query_strings, countries=countries)
            except Exception as exc:
                summary = {
                    "source_type": crawler.source_type,
                    "source_name": crawler.source_name,
                    "metadata_only": "false",
                    "candidate_count": 0,
                    "candidates_with_images": 0,
                    "valid_license_count": 0,
                    "noncommercial_license_count": 0,
                    "unknown_license_count": 0,
                    "priority_country_count": 0,
                    "sampled_candidate_count": 0,
                    "taxonomy_status": "preflight_error",
                    "high_risk_count": 0,
                    "notes": f"preflight_error: {exc}",
                }
            quota = int(source_quotas.get(crawler.source_type, 0))
            row = {
                "class_id": label_row["class_id"],
                "folder_name": label_row["folder_name"],
                "ten_viet": label_row["ten_viet"],
                "ten_khoa_hoc": label_row["ten_khoa_hoc"],
                "source_type": summary["source_type"],
                "source_name": summary["source_name"],
                "enabled": str(config.source_config("china_sources" if crawler.source_type == "other_metadata_only" else crawler.source_type).get("enabled", True)).lower(),
                "metadata_only": summary["metadata_only"],
                "candidate_count": int(summary["candidate_count"]),
                "candidates_with_images": int(summary["candidates_with_images"]),
                "valid_license_count": int(summary["valid_license_count"]),
                "noncommercial_license_count": int(summary["noncommercial_license_count"]),
                "unknown_license_count": int(summary["unknown_license_count"]),
                "priority_country_count": int(summary["priority_country_count"]),
                "sampled_candidate_count": int(summary["sampled_candidate_count"]),
                "taxonomy_status": summary["taxonomy_status"],
                "high_risk_count": int(summary["high_risk_count"]),
                "source_quota": quota,
                "target_raw_per_class": target_raw_per_class,
                "could_fill_source_quota": "true" if int(summary["candidate_count"]) >= quota and quota > 0 else "false",
                "notes": summary["notes"],
            }
            class_rows.append(row)
            rows.append(row)

        class_df = pd.DataFrame(class_rows)
        total_candidates = int(class_df["candidate_count"].sum()) if not class_df.empty else 0
        total_allowed_candidates = int(class_df["valid_license_count"].sum()) if not class_df.empty else 0
        total_allowed_plus_noncommercial = (
            int((class_df["valid_license_count"] + class_df["noncommercial_license_count"]).sum()) if not class_df.empty else 0
        )
        total_priority_country = int(class_df["priority_country_count"].sum()) if not class_df.empty else 0
        total_high_risk = int(class_df["high_risk_count"].sum()) if not class_df.empty else 0
        summary_rows.append(
            {
                "class_id": label_row["class_id"],
                "folder_name": label_row["folder_name"],
                "ten_viet": label_row["ten_viet"],
                "ten_khoa_hoc": label_row["ten_khoa_hoc"],
                "source_type": "__total__",
                "source_name": "TOTAL",
                "enabled": "true",
                "metadata_only": "false",
                "candidate_count": total_candidates,
                "candidates_with_images": total_candidates,
                "valid_license_count": int(class_df["valid_license_count"].sum()) if not class_df.empty else 0,
                "noncommercial_license_count": int(class_df["noncommercial_license_count"].sum()) if not class_df.empty else 0,
                "unknown_license_count": int(class_df["unknown_license_count"].sum()) if not class_df.empty else 0,
                "priority_country_count": total_priority_country,
                "sampled_candidate_count": int(class_df["sampled_candidate_count"].sum()) if not class_df.empty else 0,
                "taxonomy_status": "",
                "high_risk_count": total_high_risk,
                "source_quota": int(sum(int(value) for value in source_quotas.values())),
                "target_raw_per_class": target_raw_per_class,
                "could_fill_source_quota": "true" if total_candidates >= target_raw_per_class else "false",
                "could_reach_2000_raw": "true" if total_candidates >= target_raw_per_class else "false",
                "could_reach_2000_safe": "true" if total_allowed_candidates >= target_raw_per_class else "false",
                "could_reach_2000_with_noncommercial_quarantine": (
                    "true" if total_allowed_plus_noncommercial >= target_raw_per_class else "false"
                ),
                "notes": "",
            }
        )

    feasibility_df = pd.DataFrame([*rows, *summary_rows])
    csv_path = config.path("reports") / f"source_feasibility{output_suffix}.csv"
    feasibility_df.to_csv(csv_path, index=False, encoding="utf-8")

    md_path = write_source_feasibility_markdown(config, feasibility_df, output_suffix=output_suffix)
    plan_path = write_large_scale_plan(config)
    return feasibility_df, csv_path, plan_path


def write_source_feasibility_markdown(config: AppConfig, feasibility_df: pd.DataFrame, output_suffix: str = "") -> Path:
    detail_df = feasibility_df[feasibility_df["source_type"] != "__total__"].copy()
    total_df = feasibility_df[feasibility_df["source_type"] == "__total__"].copy()

    lines = [
        "# Source Feasibility",
        "",
        f"- Detailed source rows: {len(detail_df)}",
        f"- Class summary rows: {len(total_df)}",
        "",
        "## Per Source",
        "",
    ]
    if detail_df.empty:
        lines.append("Chưa có dữ liệu preflight.")
    else:
        lines.append(
            markdown_table(
                detail_df.to_dict(orient="records"),
                [
                    "class_id",
                    "source_type",
                    "candidate_count",
                    "valid_license_count",
                    "noncommercial_license_count",
                    "unknown_license_count",
                    "priority_country_count",
                    "source_quota",
                    "could_fill_source_quota",
                ],
            )
        )

    lines.extend(["", "## Per Class Summary", ""])
    if total_df.empty:
        lines.append("Không có summary class.")
    else:
        lines.append("- `could_reach_2000_safe`: chỉ tính license whitelist cho dataset chính.")
        lines.append("- `could_reach_2000_with_noncommercial_quarantine`: tính cả ảnh NC/academic nhưng vẫn phải để riêng.")
        lines.append("")
        lines.append(
            markdown_table(
                total_df.to_dict(orient="records"),
                [
                    "class_id",
                    "candidate_count",
                    "valid_license_count",
                    "noncommercial_license_count",
                    "unknown_license_count",
                    "priority_country_count",
                    "could_reach_2000_raw",
                    "could_reach_2000_safe",
                    "could_reach_2000_with_noncommercial_quarantine",
                ],
            )
        )

    china_rows = detail_df[detail_df["source_type"] == "other_metadata_only"].copy()
    if not china_rows.empty:
        lines.extend(["", "## China Source Warnings", ""])
        for _, row in china_rows.iterrows():
            lines.append(f"- Class `{row['class_id']}`: {row['notes']}")

    output_path = config.path("reports") / f"source_feasibility{output_suffix}.md"
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path
