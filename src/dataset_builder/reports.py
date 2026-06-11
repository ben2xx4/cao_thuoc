from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image, UnidentifiedImageError

from .config import AppConfig
from .metadata import load_metadata
from .review import load_review_manifest
from .utils import markdown_table


def _load_stage(config: AppConfig, stage_name: str) -> pd.DataFrame:
    path = config.path(stage_name)
    return load_metadata(path) if path.exists() else load_metadata(config.path("metadata"))


def _summarize_counts(df: pd.DataFrame, columns: list[str], count_name: str = "count") -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[*columns, count_name])
    return df.groupby(columns, dropna=False).size().reset_index(name=count_name)


def _class_name_lookup(*frames: pd.DataFrame) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for frame in frames:
        if frame.empty or "class_id" not in frame.columns:
            continue
        for _, row in frame.iterrows():
            class_id = str(row.get("class_id", "") or "").strip()
            folder_name = str(row.get("folder_name", "") or "").strip()
            if class_id and folder_name and class_id not in lookup:
                lookup[class_id] = folder_name
    return lookup


def _status_count(review_df: pd.DataFrame, class_id: str, status: str) -> int:
    if review_df.empty:
        return 0
    return int(((review_df["class_id"] == class_id) & (review_df["review_status"] == status)).sum())


def _review_recommendation(summary_df: pd.DataFrame, review_df: pd.DataFrame) -> tuple[str, str]:
    if summary_df.empty:
        return (
            "Chưa có batch review nào để khuyến nghị crawl tiếp.",
            "",
        )

    pending_total = int(summary_df["pending_count"].astype(int).sum())
    source_diversity = sorted(value for value in review_df["source_type"].unique().tolist() if value) if not review_df.empty else []
    diversity_note = ""
    if len(source_diversity) <= 1:
        dominant_source = source_diversity[0] if source_diversity else "một nguồn duy nhất"
        diversity_note = f" Nguồn hiện tại đang lệch mạnh về {dominant_source}; nên bổ sung source diversity theo quota nhỏ: GBIF + iNaturalist + Wikimedia."

    if pending_total > 0:
        return (
            f"Chưa nên tăng lên 30/class vì còn {pending_total} ảnh pending, accepted_rate chưa phản ánh kết quả review thực tế.{diversity_note}",
            "",
        )

    accepted_rate_ok = (summary_df["accepted_rate"] >= 0.70).all()
    if accepted_rate_ok:
        command = "python3 scripts/crawl_images.py --config configs/config.yaml --class-id 028 --class-id 049 --limit-per-class 30"
        return (
            f"Accepted rate của cả hai class đều >= 70%, có thể tăng crawl lên 30/class cho 028 và 049.{diversity_note}",
            command,
        )

    return (
        f"Ít nhất một class có accepted_rate < 70%; nên sửa query hoặc điều chỉnh source trước khi crawl tiếp.{diversity_note}",
        "",
    )


def generate_review_summary(
    config: AppConfig,
    class_ids: list[str] | None = None,
    output_name: str = "batch_028_049_review_summary.md",
) -> tuple[pd.DataFrame, Path]:
    raw_df = load_metadata(config.path("metadata_raw")) if config.path("metadata_raw").exists() else pd.DataFrame()
    cleaned_df = load_metadata(config.path("metadata_cleaned")) if config.path("metadata_cleaned").exists() else pd.DataFrame()
    review_df = load_review_manifest(config)

    if class_ids:
        normalized_class_ids = [class_id.zfill(3) for class_id in class_ids]
    else:
        normalized_class_ids = sorted(class_id for class_id in review_df["class_id"].unique().tolist() if class_id) if not review_df.empty else []

    if normalized_class_ids:
        raw_df = raw_df[raw_df["class_id"].isin(normalized_class_ids)] if not raw_df.empty else raw_df
        cleaned_df = cleaned_df[cleaned_df["class_id"].isin(normalized_class_ids)] if not cleaned_df.empty else cleaned_df
        review_df = review_df[review_df["class_id"].isin(normalized_class_ids)] if not review_df.empty else review_df

    folder_lookup = _class_name_lookup(review_df, cleaned_df, raw_df)

    summary_rows: list[dict[str, object]] = []
    for class_id in normalized_class_ids:
        review_class_df = review_df[review_df["class_id"] == class_id] if not review_df.empty else pd.DataFrame()
        raw_count = int((raw_df["class_id"] == class_id).sum()) if not raw_df.empty else 0
        after_quality_count = int(
            ((cleaned_df["class_id"] == class_id) & (cleaned_df["quality_status"].isin(["accepted", "warning"]))).sum()
        ) if not cleaned_df.empty else 0
        after_dedup_count = len(review_class_df.index)
        accepted_count = _status_count(review_df, class_id, "accepted")
        rejected_count = _status_count(review_df, class_id, "rejected")
        uncertain_count = _status_count(review_df, class_id, "uncertain")
        need_expert_review_count = _status_count(review_df, class_id, "need_expert_review")
        pending_count = _status_count(review_df, class_id, "pending")
        accepted_rate = accepted_count / after_dedup_count if after_dedup_count else 0.0
        missing_source_url_count = int((review_class_df["source_url"].astype(str).str.strip() == "").sum()) if not review_class_df.empty else 0
        missing_license_count = int((review_class_df["license"].astype(str).str.strip() == "").sum()) if not review_class_df.empty else 0
        missing_author_count = int((review_class_df["author"].astype(str).str.strip() == "").sum()) if not review_class_df.empty else 0
        summary_rows.append(
            {
                "class_id": class_id,
                "folder_name": folder_lookup.get(class_id, ""),
                "raw_count": raw_count,
                "after_quality_count": after_quality_count,
                "after_dedup_count": after_dedup_count,
                "accepted_count": accepted_count,
                "rejected_count": rejected_count,
                "uncertain_count": uncertain_count,
                "need_expert_review_count": need_expert_review_count,
                "pending_count": pending_count,
                "accepted_rate": round(accepted_rate, 4),
                "missing_source_url_count": missing_source_url_count,
                "missing_license_count": missing_license_count,
                "missing_author_count": missing_author_count,
            }
        )

    summary_df = pd.DataFrame(summary_rows)
    recommendation_text, next_command = _review_recommendation(summary_df, review_df)

    overview_lines = [
        "# Batch 028_049 Review Summary",
        "",
        f"- Review manifest rows: {len(review_df)}",
        f"- Classes in review batch: {len(normalized_class_ids)}",
        f"- Pending review rows: {int(summary_df['pending_count'].astype(int).sum()) if not summary_df.empty else 0}",
        "",
        "## Per-class counts",
        "",
    ]
    if summary_df.empty:
        overview_lines.append("Chưa có dữ liệu review để tổng hợp.")
    else:
        table_rows = summary_df.copy()
        table_rows["accepted_rate"] = table_rows["accepted_rate"].map(lambda value: f"{value * 100:.1f}%")
        overview_lines.append(
            markdown_table(
                table_rows.to_dict(orient="records"),
                [
                    "class_id",
                    "folder_name",
                    "raw_count",
                    "after_quality_count",
                    "after_dedup_count",
                    "accepted_count",
                    "rejected_count",
                    "uncertain_count",
                    "need_expert_review_count",
                    "pending_count",
                    "accepted_rate",
                ],
            )
        )

    overview_lines.extend(
        [
            "",
            "## Metadata completeness",
            "",
        ]
    )
    if summary_df.empty:
        overview_lines.append("Chưa có dữ liệu metadata để kiểm tra.")
    else:
        overview_lines.append(
            markdown_table(
                summary_df.to_dict(orient="records"),
                [
                    "class_id",
                    "folder_name",
                    "missing_source_url_count",
                    "missing_license_count",
                    "missing_author_count",
                ],
            )
        )

    overview_lines.extend(
        [
            "",
            "## Recommendation",
            "",
            f"- {recommendation_text}",
        ]
    )
    if next_command:
        overview_lines.append(f"- Crawl command when approved: `{next_command}`")

    output_path = config.path("reports") / output_name
    output_path.write_text("\n".join(overview_lines) + "\n", encoding="utf-8")
    return summary_df, output_path


def _load_snapshot_class_counts(snapshot_path: Path, key: str) -> dict[str, int]:
    if not snapshot_path.exists():
        return {}
    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    if key in payload:
        return {str(class_id).zfill(3): int(count) for class_id, count in payload[key].items()}
    legacy_key = f"data/{key.replace('_by_class', '.csv')}"
    legacy_section = payload.get(legacy_key, {})
    return {str(class_id).zfill(3): int(count) for class_id, count in legacy_section.get("by_class", {}).items()}


def _batch_rows_from_snapshot(df: pd.DataFrame, preexisting_counts: dict[str, int]) -> pd.DataFrame:
    if df.empty or "class_id" not in df.columns:
        return df.copy()

    batch_frames: list[pd.DataFrame] = []
    normalized = df.copy()
    normalized["class_id"] = normalized["class_id"].astype(str).str.zfill(3)
    for class_id, class_df in normalized.groupby("class_id", sort=True):
        working = class_df.copy()
        working["__created_sort"] = working["created_at"].astype(str)
        working["__image_sort"] = working["image_id"].astype(str)
        working = working.sort_values(["__created_sort", "__image_sort"], kind="stable")
        skip_count = min(int(preexisting_counts.get(class_id, 0)), len(working.index))
        working = working.iloc[skip_count:].drop(columns=["__created_sort", "__image_sort"])
        batch_frames.append(working)
    if not batch_frames:
        return normalized.iloc[0:0].copy()
    return pd.concat(batch_frames, ignore_index=True)


def _source_display_name(row: pd.Series) -> str:
    source_name = str(row.get("source_name", "") or "").strip()
    source_type = str(row.get("source_type", "") or "").strip()
    if source_name:
        return source_name
    lookup = {
        "gbif": "GBIF",
        "inaturalist": "iNaturalist",
        "wikimedia": "Wikimedia Commons",
        "china_sources": "China Metadata Only",
    }
    return lookup.get(source_type, source_type or "unknown")


def _downloaded_rows(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    return df[df["local_path"].astype(str).str.strip() != ""].copy()


def _missing_count(df: pd.DataFrame, column: str) -> int:
    if df.empty or column not in df.columns:
        return 0
    return int((df[column].astype(str).str.strip() == "").sum())


def _summarize_distribution(df: pd.DataFrame, group_columns: list[str], count_name: str = "count") -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[*group_columns, count_name])
    return df.groupby(group_columns, dropna=False).size().reset_index(name=count_name).sort_values(group_columns)


def _summarize_country_distribution(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return []
    rows = []
    working = df.copy()
    working["country_label"] = working["country_code"].astype(str).str.strip()
    working.loc[working["country_label"] == "", "country_label"] = working["country_name"].astype(str).str.strip()
    grouped = (
        working[working["country_label"] != ""]
        .groupby("country_label", dropna=False)
        .size()
        .reset_index(name="count")
        .sort_values(["count", "country_label"], ascending=[False, True])
    )
    for _, row in grouped.iterrows():
        rows.append(f"{row['country_label']}={row['count']}")
    return rows


def _summarize_examples(df: pd.DataFrame, limit: int = 5) -> list[str]:
    if df.empty:
        return []
    values = []
    for value in df["source_url"].astype(str).tolist():
        stripped = value.strip()
        if not stripped or stripped in values:
            continue
        values.append(stripped)
        if len(values) >= limit:
            break
    return values


def _append_audit_batch_notes(config: AppConfig, class_ids: list[str]) -> None:
    audit_path = config.path("reports") / "final_dataset_audit.md"
    if not audit_path.exists():
        return
    label_map_df = pd.read_csv(config.path("label_map"), dtype=str).fillna("") if config.path("label_map").exists() else pd.DataFrame()
    total_class_count = len(label_map_df.index) if not label_map_df.empty else 70
    batch_text = ", ".join(class_ids)
    lines = [
        f"- [warning] current_batch_scope: Đây chỉ là batch crawl {len(class_ids)}/{total_class_count} class của đợt hiện tại ({batch_text}).",
        "- [warning] split_not_run: Chưa split train/val/test.",
        "- [warning] manual_review_required: Cần review thủ công trước khi dùng ảnh.",
    ]
    existing_text = audit_path.read_text(encoding="utf-8")
    if all(line in existing_text for line in lines):
        return
    audit_path.write_text(existing_text.rstrip() + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def generate_batch_crawl_report(
    config: AppConfig,
    class_ids: list[str],
    snapshot_path: Path,
    output_name: str = "batch_058_069_065_052_049_crawl_report.md",
) -> tuple[pd.DataFrame, Path]:
    normalized_class_ids = [class_id.zfill(3) for class_id in class_ids]
    label_map_df = pd.read_csv(config.path("label_map"), dtype=str).fillna("") if config.path("label_map").exists() else pd.DataFrame()
    raw_df = load_metadata(config.path("metadata_raw")) if config.path("metadata_raw").exists() else pd.DataFrame()
    cleaned_df = load_metadata(config.path("metadata_cleaned")) if config.path("metadata_cleaned").exists() else pd.DataFrame()
    review_df = load_review_manifest(config)

    if not raw_df.empty:
        raw_df = raw_df[raw_df["class_id"].astype(str).str.zfill(3).isin(normalized_class_ids)].copy()
        raw_df["class_id"] = raw_df["class_id"].astype(str).str.zfill(3)
    if not cleaned_df.empty:
        cleaned_df = cleaned_df[cleaned_df["class_id"].astype(str).str.zfill(3).isin(normalized_class_ids)].copy()
        cleaned_df["class_id"] = cleaned_df["class_id"].astype(str).str.zfill(3)
    if not review_df.empty:
        review_df = review_df[review_df["class_id"].astype(str).str.zfill(3).isin(normalized_class_ids)].copy()
        review_df["class_id"] = review_df["class_id"].astype(str).str.zfill(3)

    preexisting_raw_counts = _load_snapshot_class_counts(snapshot_path, "metadata_raw_by_class")
    raw_batch_df = _batch_rows_from_snapshot(raw_df, preexisting_raw_counts)
    batch_image_ids = set(raw_batch_df["image_id"].tolist()) if not raw_batch_df.empty else set()
    cleaned_batch_df = cleaned_df[cleaned_df["image_id"].isin(batch_image_ids)].copy() if not cleaned_df.empty else pd.DataFrame()
    review_batch_df = review_df[review_df["image_id"].isin(batch_image_ids)].copy() if not review_df.empty else pd.DataFrame()

    label_lookup = label_map_df.set_index("class_id").to_dict(orient="index") if not label_map_df.empty else {}
    summary_rows: list[dict[str, object]] = []
    source_rows: list[dict[str, object]] = []
    metadata_rows: list[dict[str, object]] = []
    warning_lines: list[str] = []
    country_lines: list[str] = []
    example_lines: list[str] = []

    for class_id in normalized_class_ids:
        label_row = label_lookup.get(class_id, {})
        raw_class_df = raw_batch_df[raw_batch_df["class_id"] == class_id].copy() if not raw_batch_df.empty else pd.DataFrame()
        cleaned_class_df = cleaned_batch_df[cleaned_batch_df["class_id"] == class_id].copy() if not cleaned_batch_df.empty else pd.DataFrame()
        review_class_df = review_batch_df[review_batch_df["class_id"] == class_id].copy() if not review_batch_df.empty else pd.DataFrame()
        downloaded_class_df = _downloaded_rows(raw_class_df)
        if not downloaded_class_df.empty:
            downloaded_class_df["source_label"] = downloaded_class_df.apply(_source_display_name, axis=1)

        ten_viet = str(label_row.get("ten_viet", "") or "")
        ten_khoa_hoc = str(label_row.get("ten_khoa_hoc", "") or "")
        raw_downloaded_count = int(len(downloaded_class_df.index))
        whitelist_safe_count = int((downloaded_class_df["reuse_status"] == "allowed").sum()) if not downloaded_class_df.empty else 0
        noncommercial_count = int((downloaded_class_df["reuse_status"] == "noncommercial").sum()) if not downloaded_class_df.empty else 0
        unknown_restricted_count = int((~raw_class_df["reuse_status"].isin(["allowed", "noncommercial"])).sum()) if not raw_class_df.empty else 0
        after_quality_count = int((cleaned_class_df["quality_status"].isin(["accepted", "warning"])).sum()) if not cleaned_class_df.empty else 0
        quality_rejected_count = int((cleaned_class_df["quality_status"] == "rejected").sum()) if not cleaned_class_df.empty else 0
        duplicate_count = int((cleaned_class_df["duplicate_status"] == "duplicate_removed").sum()) if not cleaned_class_df.empty else 0
        remaining_review_count = int((review_class_df["review_status"].astype(str).replace("", "pending") == "pending").sum()) if not review_class_df.empty else 0

        missing_source_url_count = _missing_count(downloaded_class_df, "source_url")
        missing_license_count = _missing_count(downloaded_class_df, "license")
        missing_author_count = _missing_count(downloaded_class_df, "author")
        metadata_rows.append(
            {
                "class_id": class_id,
                "ten_viet": ten_viet,
                "missing_source_url_count": missing_source_url_count,
                "missing_license_count": missing_license_count,
                "missing_author_count": missing_author_count,
            }
        )

        summary_rows.append(
            {
                "class_id": class_id,
                "ten_viet": ten_viet,
                "ten_khoa_hoc": ten_khoa_hoc,
                "raw_downloaded_count": raw_downloaded_count,
                "whitelist_safe_count": whitelist_safe_count,
                "noncommercial_count": noncommercial_count,
                "unknown_restricted_count": unknown_restricted_count,
                "after_quality_count": after_quality_count,
                "quality_rejected_count": quality_rejected_count,
                "duplicate_count": duplicate_count,
                "remaining_review_count": remaining_review_count,
            }
        )

        source_distribution_df = _summarize_distribution(downloaded_class_df, ["source_label"]) if not downloaded_class_df.empty else pd.DataFrame()
        for _, row in source_distribution_df.iterrows():
            source_rows.append(
                {
                    "class_id": class_id,
                    "ten_viet": ten_viet,
                    "source_name": row["source_label"],
                    "downloaded_count": int(row["count"]),
                }
            )

        country_summary = _summarize_country_distribution(downloaded_class_df)
        country_lines.append(f"- `{class_id}` {ten_viet}: {', '.join(country_summary) if country_summary else 'không có metadata country'}")

        examples = _summarize_examples(downloaded_class_df)
        example_lines.append(f"- `{class_id}` {ten_viet}: " + (" | ".join(examples) if examples else "không có source_url khả dụng"))

        if raw_downloaded_count < 100:
            warning_lines.append(f"- `{class_id}` {ten_viet}: chỉ tải thành công {raw_downloaded_count}/100 ảnh trong batch này.")
        if not source_distribution_df.empty:
            dominant_row = source_distribution_df.sort_values(["count", "source_label"], ascending=[False, True]).iloc[0]
            dominant_share = float(dominant_row["count"]) / max(raw_downloaded_count, 1)
            if dominant_share >= 0.8:
                warning_lines.append(
                    f"- `{class_id}` {ten_viet}: lệch source mạnh về {dominant_row['source_label']} ({dominant_row['count']}/{raw_downloaded_count})."
                )
        if missing_source_url_count or missing_license_count or missing_author_count:
            warning_lines.append(
                f"- `{class_id}` {ten_viet}: thiếu metadata source_url={missing_source_url_count}, license={missing_license_count}, author={missing_author_count}."
            )
        if noncommercial_count > whitelist_safe_count:
            warning_lines.append(
                f"- `{class_id}` {ten_viet}: noncommercial ({noncommercial_count}) nhiều hơn whitelist-safe ({whitelist_safe_count})."
            )
        if unknown_restricted_count > 0:
            warning_lines.append(
                f"- `{class_id}` {ten_viet}: có {unknown_restricted_count} ảnh unknown/restricted, đã bị giữ ngoài pool raw hợp lệ."
            )

    summary_df = pd.DataFrame(summary_rows)
    source_df = pd.DataFrame(source_rows)
    metadata_df = pd.DataFrame(metadata_rows)

    lines = [
        "# Batch 058_069_065_052_049 Crawl Report",
        "",
        "- Phạm vi batch: 058, 069, 065, 052, 049",
        f"- Snapshot trước crawl: `{snapshot_path}`",
        "- Ghi chú: `049` đã có sẵn 10 raw từ batch test cũ; báo cáo này chỉ tính phần mới crawl bằng cách loại 10 row cũ nhất của class đó.",
        f"- Tổng raw downloaded trong batch hiện tại: {int(summary_df['raw_downloaded_count'].sum()) if not summary_df.empty else 0}",
        f"- Tổng remaining review trong batch hiện tại: {int(summary_df['remaining_review_count'].sum()) if not summary_df.empty else 0}",
        "",
        "## Per-class summary",
        "",
        markdown_table(
            summary_df.to_dict(orient="records"),
            [
                "class_id",
                "ten_viet",
                "ten_khoa_hoc",
                "raw_downloaded_count",
                "whitelist_safe_count",
                "noncommercial_count",
                "unknown_restricted_count",
                "after_quality_count",
                "quality_rejected_count",
                "duplicate_count",
                "remaining_review_count",
            ],
        ) if not summary_df.empty else "Chưa có dữ liệu batch để tổng hợp.",
        "",
        "## Metadata completeness",
        "",
        markdown_table(
            metadata_df.to_dict(orient="records"),
            [
                "class_id",
                "ten_viet",
                "missing_source_url_count",
                "missing_license_count",
                "missing_author_count",
            ],
        ) if not metadata_df.empty else "Chưa có dữ liệu metadata.",
        "",
        "## Source distribution",
        "",
        markdown_table(
            source_df.to_dict(orient="records"),
            ["class_id", "ten_viet", "source_name", "downloaded_count"],
        ) if not source_df.empty else "Không có ảnh downloaded nào.",
        "",
        "## Country distribution",
        "",
        *country_lines,
        "",
        "## Example source_url",
        "",
        *example_lines,
        "",
        "## Warnings",
        "",
        *(warning_lines or ["- Không có cảnh báo bổ sung."]),
    ]

    output_path = config.path("reports") / output_name
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _append_audit_batch_notes(config, normalized_class_ids)
    return summary_df, output_path


def generate_reports(config: AppConfig) -> dict[str, pd.DataFrame]:
    label_map_df = pd.read_csv(config.path("label_map"), dtype=str).fillna("") if config.path("label_map").exists() else pd.DataFrame()
    raw_df = _load_stage(config, "metadata_raw")
    cleaned_df = _load_stage(config, "metadata_cleaned")
    freshness_df = _load_stage(config, "metadata_freshness")
    reviewed_df = _load_stage(config, "metadata_reviewed")
    final_df = _load_stage(config, "metadata_final")

    freshness_report = _summarize_counts(freshness_df, ["freshness_status", "visual_filter_status", "source_type"])
    duplicate_summary = _summarize_counts(cleaned_df, ["duplicate_status", "duplicate_method"])
    reports = {
        "class_counts": _summarize_counts(final_df, ["class_id", "folder_name", "split"]),
        "split_counts": _summarize_counts(final_df, ["split"]),
        "license_summary": _summarize_counts(final_df, ["license"]),
        "source_summary": _summarize_counts(final_df, ["source_type"]),
        "plant_part_summary": _summarize_counts(final_df, ["plant_part"]),
        "crawl_coverage_by_class": _summarize_counts(raw_df, ["class_id", "folder_name", "source_type"]),
        "rejected_images": cleaned_df[cleaned_df["quality_status"] == "rejected"].copy(),
        "freshness_report": freshness_report,
        "duplicate_summary": duplicate_summary,
    }
    for name, frame in reports.items():
        frame.to_csv(config.path("reports") / f"{name}.csv", index=False, encoding="utf-8")

    target_final_per_class = int(config.section("dataset_goal").get("target_final_per_class", config.section("crawl").get("min_images_per_class", 80)))
    if not final_df.empty:
        final_counts = final_df.groupby(["class_id", "folder_name"], as_index=False).size().rename(columns={"size": "final_count"})
    elif not label_map_df.empty:
        final_counts = label_map_df[["class_id", "folder_name"]].copy()
        final_counts["final_count"] = 0
    else:
        final_counts = pd.DataFrame(columns=["class_id", "folder_name", "final_count"])
    low_coverage = final_counts[final_counts["final_count"].astype(int) < target_final_per_class]
    low_coverage.to_csv(config.path("reports") / "low_coverage_classes.csv", index=False, encoding="utf-8")

    if not label_map_df.empty:
        base_classes = label_map_df[["class_id", "folder_name"]].drop_duplicates().copy()
    else:
        base_classes = pd.DataFrame(columns=["class_id", "folder_name"])
    funnel_df = base_classes.copy()
    for source_df, count_name, mask in [
        (raw_df, "raw_count", pd.Series([True] * len(raw_df))),
        (cleaned_df, "clean_count", cleaned_df["quality_status"].isin(["accepted", "warning"]) if not cleaned_df.empty else pd.Series(dtype=bool)),
        (freshness_df, "fresh_count", freshness_df["freshness_status"].replace("", "uncertain") == "fresh_likely" if not freshness_df.empty else pd.Series(dtype=bool)),
        (reviewed_df, "review_accepted_count", reviewed_df["review_status"] == "accepted" if not reviewed_df.empty else pd.Series(dtype=bool)),
        (final_df, "final_count", pd.Series([True] * len(final_df))),
    ]:
        if source_df.empty:
            counts = pd.DataFrame(columns=["class_id", "folder_name", count_name])
        else:
            counts = (
                source_df[mask]
                .groupby(["class_id", "folder_name"], as_index=False)
                .size()
                .rename(columns={"size": count_name})
            )
        funnel_df = funnel_df.merge(counts, on=["class_id", "folder_name"], how="left")
    funnel_df = funnel_df.fillna(0)
    for column in [column for column in funnel_df.columns if column.endswith("_count")]:
        funnel_df[column] = funnel_df[column].astype(int)
    funnel_df.to_csv(config.path("reports") / "class_funnel_report.csv", index=False, encoding="utf-8")

    needs_review_labels = label_map_df[label_map_df.get("needs_review", pd.Series(dtype=str)) == "true"] if not label_map_df.empty else pd.DataFrame()
    reject_reasons = _summarize_counts(cleaned_df[cleaned_df["quality_status"] == "rejected"], ["reject_reason"])
    freshness_counts = _summarize_counts(freshness_df, ["freshness_status"])
    dried_count = int((freshness_df["freshness_status"] == "dried_or_specimen").sum()) if not freshness_df.empty else 0
    summary_md = [
        "# Dataset Summary",
        "",
        f"- Raw images: {len(raw_df)}",
        f"- Cleaned images: {len(cleaned_df)}",
        f"- Freshness-evaluated images: {len(freshness_df)}",
        f"- Reviewed images: {len(reviewed_df)}",
        f"- Final split images: {len(final_df)}",
        "",
        f"- Classes under target_final_per_class ({target_final_per_class}): {len(low_coverage)}",
        f"- Label rows with needs_review=true: {len(needs_review_labels)}",
        f"- Rejected dried/specimen images: {dried_count}",
        "",
        "## Low coverage classes",
        "",
    ]
    if low_coverage.empty:
        summary_md.append("Không có class nào thiếu ảnh final dưới ngưỡng.")
    else:
        for _, row in low_coverage.iterrows():
            summary_md.append(f"- `{row['class_id']}` {row['folder_name']}: {row['final_count']} ảnh")
    summary_md.extend(["", "## Freshness counts", ""])
    if freshness_counts.empty:
        summary_md.append("Chưa có freshness count.")
    else:
        for _, row in freshness_counts.sort_values("count", ascending=False).iterrows():
            summary_md.append(f"- {row['freshness_status'] or 'unknown'}: {row['count']}")
    summary_md.extend(["", "## Top reject reasons", ""])
    if reject_reasons.empty:
        summary_md.append("Không có ảnh bị reject.")
    else:
        for _, row in reject_reasons.sort_values("count", ascending=False).head(10).iterrows():
            summary_md.append(f"- {row['reject_reason']}: {row['count']}")
    summary_md.extend(["", "## Duplicate summary", ""])
    if duplicate_summary.empty:
        summary_md.append("Không có ảnh trùng được phát hiện.")
    else:
        for _, row in duplicate_summary.sort_values("count", ascending=False).head(10).iterrows():
            summary_md.append(f"- {row['duplicate_status']} | {row['duplicate_method'] or 'n/a'}: {row['count']}")
    summary_md.extend(["", "## Label needs_review", ""])
    if needs_review_labels.empty:
        summary_md.append("Không có class bị gắn needs_review.")
    else:
        for _, row in needs_review_labels.iterrows():
            summary_md.append(f"- `{row['class_id']}` {row['ten_viet']} | {row['note']}")
    summary_text = "\n".join(summary_md) + "\n"
    (config.path("reports") / "dataset_summary.md").write_text(summary_text, encoding="utf-8")
    (config.path("reports") / "freshness_summary.md").write_text(
        "\n".join(
            [
                "# Freshness Summary",
                "",
                f"- Freshness-evaluated images: {len(freshness_df)}",
                f"- Fresh likely: {int((freshness_df['freshness_status'] == 'fresh_likely').sum()) if not freshness_df.empty else 0}",
                f"- Dried/specimen: {dried_count}",
                f"- Uncertain: {int((freshness_df['freshness_status'].replace('', 'uncertain') == 'uncertain').sum()) if not freshness_df.empty else 0}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    html_blocks = [
        "<html><head><meta charset='utf-8'><title>Dataset Summary</title></head><body>",
        "<h1>Dataset Summary</h1>",
        f"<p>Raw: {len(raw_df)} | Cleaned: {len(cleaned_df)} | Fresh: {len(freshness_df)} | Reviewed: {len(reviewed_df)} | Final: {len(final_df)}</p>",
    ]
    for title, frame in reports.items():
        html_blocks.append(f"<h2>{title}</h2>")
        html_blocks.append(frame.to_html(index=False))
    html_blocks.append("</body></html>")
    (config.path("reports") / "dataset_summary.html").write_text("\n".join(html_blocks), encoding="utf-8")
    return reports


def _check_dataset_image(row: pd.Series, root_dir: Path) -> str:
    local_path = row.get("local_path", "")
    if not local_path:
        return "missing_local_path"
    absolute_path = (root_dir / local_path).resolve()
    if not absolute_path.exists():
        return "missing_file"
    try:
        with Image.open(absolute_path) as image:
            image.verify()
    except (UnidentifiedImageError, OSError):
        return "cannot_open"
    return "ok"


def audit_dataset(config: AppConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    label_map_df = pd.read_csv(config.path("label_map"), dtype=str).fillna("") if config.path("label_map").exists() else pd.DataFrame()
    metadata_final_path = config.path("metadata_final")
    final_df = load_metadata(metadata_final_path) if metadata_final_path.exists() else pd.DataFrame()
    final_exists = metadata_final_path.exists() and not final_df.empty
    working_df = load_metadata(config.path("metadata")) if config.path("metadata").exists() else pd.DataFrame()
    target_final_per_class = int(config.section("dataset_goal").get("target_final_per_class", config.section("crawl").get("min_images_per_class", 80)))
    raw_df = load_metadata(config.path("metadata_raw")) if config.path("metadata_raw").exists() else pd.DataFrame()
    freshness_df = load_metadata(config.path("metadata_freshness")) if config.path("metadata_freshness").exists() else pd.DataFrame()
    review_df = load_review_manifest(config)
    total_class_count = len(label_map_df.index) if not label_map_df.empty else 70
    review_class_ids = sorted(class_id for class_id in review_df["class_id"].unique().tolist() if class_id) if not review_df.empty else []
    pending_review_count = int((review_df["review_status"] == "pending").sum()) if not review_df.empty else 0

    audit_rows: list[dict[str, str]] = []
    leakage_rows: list[dict[str, str]] = []

    folder_checks = []
    dataset_root = config.path("dataset_root")
    for split_name in ("train", "val", "test"):
        split_dir = dataset_root / split_name
        folder_count = len([path for path in split_dir.iterdir() if path.is_dir()]) if split_dir.exists() else 0
        folder_checks.append(folder_count)
        audit_rows.append(
            {
                "check": f"{split_name}_folder_count",
                "status": "pass" if folder_count == 70 else ("warning" if not final_exists else "fail"),
                "detail": f"{split_name} có {folder_count}/70 folder class.",
            }
        )

    if final_df.empty:
        audit_rows.append(
            {
                "check": "metadata_final_exists",
                "status": "warning",
                "detail": "Chưa có metadata_final.csv; audit đang chạy ở trạng thái ban đầu.",
            }
        )

    if review_class_ids:
        audit_rows.append(
            {
                "check": "review_class_coverage",
                "status": "warning" if len(review_class_ids) < total_class_count else "pass",
                "detail": f"Chỉ mới review {len(review_class_ids)}/{total_class_count} class: {', '.join(review_class_ids)}.",
            }
        )
    else:
        audit_rows.append(
            {
                "check": "review_class_coverage",
                "status": "warning",
                "detail": f"Chưa có class nào đi vào review thủ công; hiện là 0/{total_class_count} class.",
            }
        )

    if pending_review_count > 0:
        audit_rows.append(
            {
                "check": "review_manifest_pending",
                "status": "warning",
                "detail": f"Review manifest còn {pending_review_count} ảnh pending, chưa chốt đủ quyết định review.",
            }
        )

    if final_exists and not final_df.empty:
        class_counts = final_df.groupby(["class_id", "folder_name"], as_index=False).size().rename(columns={"size": "count"})
        for _, row in class_counts.iterrows():
            if int(row["count"]) < target_final_per_class:
                audit_rows.append(
                    {
                        "check": "target_final_per_class",
                        "status": "fail" if final_exists else "warning",
                        "detail": f"Class {row['class_id']} chỉ có {row['count']} ảnh final, thấp hơn target {target_final_per_class}.",
                    }
                )
        exact_duplicates = final_df.groupby("sha256")["split"].nunique()
        for sha256, split_count in exact_duplicates.items():
            if sha256 and split_count > 1:
                leakage_rows.append({"type": "exact_hash", "hash": sha256, "split_count": str(split_count)})
        try:
            import imagehash

            prefix_groups = final_df[final_df["phash"] != ""].groupby(final_df["phash"].str[:4])
            for prefix, group_df in prefix_groups:
                if len(group_df) < 2:
                    continue
                records = group_df.to_dict(orient="records")
                for index_a, record_a in enumerate(records):
                    if not record_a["split"]:
                        continue
                    hash_a = imagehash.hex_to_hash(record_a["phash"])
                    for record_b in records[index_a + 1 :]:
                        if record_a["split"] == record_b["split"] or not record_b["split"]:
                            continue
                        hash_b = imagehash.hex_to_hash(record_b["phash"])
                        distance = hash_a - hash_b
                        if distance <= int(config.section("checks").get("phash_distance_threshold", 6)):
                            leakage_rows.append(
                                {
                                    "type": "near_duplicate",
                                    "hash": f"{record_a['phash']} ~ {record_b['phash']}",
                                    "split_count": f"{record_a['split']} vs {record_b['split']}",
                                }
                            )
        except ModuleNotFoundError:
            audit_rows.append(
                {
                    "check": "near_duplicate_dependency",
                    "status": "warning",
                    "detail": "Không thể kiểm tra near-duplicate leakage vì thiếu dependency imagehash.",
                }
            )
        bad_review = final_df[final_df["review_status"].isin(["rejected", "uncertain", "need_expert_review", "pending"])]
        if not bad_review.empty:
            audit_rows.append(
                {
                    "check": "review_status_final",
                    "status": "fail",
                    "detail": f"Còn {len(bad_review)} ảnh không hợp lệ trong final metadata.",
                }
            )
        bad_freshness = final_df[final_df["freshness_status"].replace("", "uncertain") != "fresh_likely"]
        if not bad_freshness.empty:
            audit_rows.append(
                {
                    "check": "freshness_status_final",
                    "status": "fail",
                    "detail": f"Có {len(bad_freshness)} ảnh final không đạt freshness_status=fresh_likely.",
                }
            )
        missing_license = final_df[
            final_df["source_type"].isin(["wikimedia", "gbif", "inaturalist"])
            & ((final_df["license"] == "") | (final_df["source_url"] == ""))
        ]
        if not missing_license.empty:
            audit_rows.append(
                {
                    "check": "metadata_license_source",
                    "status": "fail" if final_exists else "warning",
                    "detail": f"Có {len(missing_license)} ảnh thiếu license hoặc source_url.",
                }
            )
        file_checks = final_df.apply(_check_dataset_image, axis=1, root_dir=config.root_dir)
        bad_files = file_checks[file_checks != "ok"]
        if len(bad_files) > 0:
            audit_rows.append(
                {
                    "check": "pil_open",
                    "status": "fail",
                    "detail": f"Có {len(bad_files)} file final không mở được.",
                }
            )
    elif not working_df.empty:
        audit_rows.append(
            {
                "check": "batch_test_status",
                "status": "warning",
                "detail": "Đây là batch crawl/review thủ công, chưa phải final dataset vì chưa chạy split final.",
            }
        )

    if not freshness_df.empty:
        dried_count = int((freshness_df["freshness_status"] == "dried_or_specimen").sum())
        audit_rows.append(
            {
                "check": "freshness_stage_status",
                "status": "pass",
                "detail": f"Freshness stage đã đánh giá {len(freshness_df)} ảnh; dried/specimen={dried_count}.",
            }
        )

    if not final_exists:
        audit_rows.append(
            {
                "check": "final_dataset_readiness",
                "status": "warning",
                "detail": f"Chưa đủ điều kiện tạo final dataset vì mới review {len(review_class_ids)}/{total_class_count} class, target={target_final_per_class}/class và chưa chạy split final.",
            }
        )
        audit_rows.append(
            {
                "check": "main_training_readiness",
                "status": "warning",
                "detail": "Chưa đủ điều kiện train chính vì final dataset chưa sẵn sàng.",
            }
        )

    if not label_map_df.empty:
        for _, row in label_map_df.iterrows():
            if row["folder_name"] != f"{row['class_id']}_{row['folder_name'].split('_', 1)[1]}":
                audit_rows.append(
                    {
                        "check": "folder_name_class_id",
                        "status": "fail",
                        "detail": f"Folder {row['folder_name']} không khớp class_id.",
                    }
                )
            if not row["ten_khoa_hoc"] and row["needs_review"] != "true":
                audit_rows.append(
                    {
                        "check": "missing_scientific_without_flag",
                        "status": "fail",
                        "detail": f"Class {row['class_id']} thiếu tên khoa học nhưng chưa gắn needs_review.",
                    }
                )

    if not leakage_rows:
        audit_rows.append({"check": "train_val_test_leakage", "status": "pass", "detail": "Không phát hiện leakage exact/near-duplicate giữa các split."})
    else:
        audit_rows.append({"check": "train_val_test_leakage", "status": "fail" if final_exists else "warning", "detail": f"Phát hiện {len(leakage_rows)} khả năng leakage giữa split."})

    audit_df = pd.DataFrame(audit_rows)
    leakage_df = pd.DataFrame(leakage_rows)
    if final_exists and not final_df.empty:
        need_more_data_df = final_df.groupby(["class_id", "folder_name"], as_index=False).size().rename(columns={"size": "count"})
        need_more_data_df = need_more_data_df[need_more_data_df["count"] < target_final_per_class]
    elif not working_df.empty:
        counts_df = working_df.groupby(["class_id", "folder_name"], as_index=False).size().rename(columns={"size": "count"})
        need_more_data_df = label_map_df[["class_id", "folder_name"]].merge(counts_df, on=["class_id", "folder_name"], how="left").fillna({"count": 0})
        need_more_data_df["count"] = need_more_data_df["count"].astype(int)
    elif not label_map_df.empty:
        need_more_data_df = label_map_df[["class_id", "folder_name"]].copy()
        need_more_data_df["count"] = 0
    else:
        need_more_data_df = pd.DataFrame(columns=["class_id", "folder_name", "count"])

    audit_md_lines = [
        "# Final Dataset Audit",
        "",
        f"- metadata_final tồn tại: {'yes' if final_exists else 'no'}",
        f"- Số findings audit: {len(audit_df)}",
        f"- Số leakage findings: {len(leakage_df)}",
        f"- Target final/class: {target_final_per_class}",
        "",
    ]
    for _, row in audit_df.iterrows():
        audit_md_lines.append(f"- [{row['status']}] {row['check']}: {row['detail']}")
    audit_text = "\n".join(audit_md_lines) + "\n"

    reports_dir = config.path("reports")
    audit_df.to_csv(reports_dir / "final_audit_report.csv", index=False, encoding="utf-8")
    leakage_df.to_csv(reports_dir / "train_val_test_leakage_check.csv", index=False, encoding="utf-8")
    need_more_data_df.to_csv(reports_dir / "classes_need_more_data.csv", index=False, encoding="utf-8")
    (reports_dir / "final_audit_report.md").write_text(audit_text, encoding="utf-8")
    (reports_dir / "final_dataset_audit.md").write_text(audit_text, encoding="utf-8")
    return audit_df, leakage_df
