from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import AppConfig
from .query_builder import build_and_save_queries
from .utils import markdown_table


PRIMARY_SOURCES = ("gbif", "inaturalist", "wikimedia", "flickr", "openverse", "eol")
RECOMMENDED_ACTIONS = {
    "A": "crawl_batch_100_then_review",
    "B": "crawl_batch_100_with_source_diversity",
    "C": "improve_license_source_or_use_noncommercial_separate",
    "D": "enrich_queries_and_add_sources_before_large_crawl",
}
RISK_ORDER = {"low": 0, "medium": 1, "high": 2}


def _load_label_map(config: AppConfig) -> pd.DataFrame:
    df = pd.read_csv(config.path("label_map"), dtype=str).fillna("")
    df["class_id"] = df["class_id"].astype(str).str.zfill(3)
    return df


def _load_multilingual_queries(config: AppConfig) -> pd.DataFrame:
    query_path = config.path("multilingual_queries")
    if query_path.exists():
        df = pd.read_csv(query_path, dtype=str).fillna("")
    else:
        df = build_and_save_queries(config)
    df["class_id"] = df["class_id"].astype(str).str.zfill(3)
    return df


def _load_source_feasibility(config: AppConfig) -> pd.DataFrame:
    path = config.path("reports") / "source_feasibility.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing source feasibility report: {path}")
    df = pd.read_csv(path, dtype=str).fillna("")
    df["class_id"] = df["class_id"].astype(str).str.zfill(3)
    return df


def _to_int(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0).astype(int)


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def _tier_from_safe_count(whitelist_safe_count: int, total_candidates: int) -> str:
    if whitelist_safe_count >= 1000:
        return "A"
    if whitelist_safe_count >= 500:
        return "B"
    if total_candidates >= 1000:
        return "C"
    return "D"


def _assess_risk_level(
    *,
    tier: str,
    whitelist_safe_count: int,
    noncommercial_count: int,
    unknown_license_count: int,
    total_candidates: int,
    high_risk_count: int,
    taxonomy_issue: bool,
) -> str:
    unknown_ratio = unknown_license_count / total_candidates if total_candidates else 1.0
    depends_on_noncommercial = noncommercial_count > whitelist_safe_count

    if tier == "D" or total_candidates < 1000:
        return "high"
    if high_risk_count > 0 or taxonomy_issue:
        return "high"
    if unknown_ratio >= 0.20 or unknown_license_count >= 200:
        return "high"
    if whitelist_safe_count >= 1000 and unknown_ratio <= 0.05:
        return "low"
    if tier == "C" or depends_on_noncommercial:
        return "medium"
    return "medium"


def _recommended_next_limit(tier: str, risk_level: str) -> int:
    if tier in {"A", "B"} and risk_level in {"low", "medium"}:
        return 100
    return 0


def build_query_enrichment_needed(config: AppConfig) -> tuple[pd.DataFrame, Path]:
    label_map_df = _load_label_map(config)
    query_df = _load_multilingual_queries(config)

    query_types_by_class = query_df.groupby("class_id")["query_type"].agg(lambda values: set(values)).to_dict()

    rows: list[dict[str, str]] = []
    for _, row in label_map_df.iterrows():
        class_id = row["class_id"]
        query_types = query_types_by_class.get(class_id, set())
        missing_chinese_name = not {"chinese_simplified", "chinese_traditional", "pinyin"}.issubset(query_types)
        missing_english_name = "english_name" not in query_types
        missing_synonym = "synonym_vi" not in query_types
        recommended_manual_check = (
            missing_chinese_name
            or missing_english_name
            or missing_synonym
            or row.get("need_chinese_name_review", "").strip().lower() == "true"
            or row.get("needs_review", "").strip().lower() == "true"
        )
        if not recommended_manual_check:
            continue
        rows.append(
            {
                "class_id": class_id,
                "ten_viet": row["ten_viet"],
                "ten_khoa_hoc": row["ten_khoa_hoc"],
                "missing_chinese_name": _bool_text(missing_chinese_name),
                "missing_english_name": _bool_text(missing_english_name),
                "missing_synonym": _bool_text(missing_synonym),
                "recommended_manual_check": _bool_text(recommended_manual_check),
            }
        )

    enrichment_df = pd.DataFrame(rows)
    output_path = config.path("query_enrichment_needed")
    enrichment_df.to_csv(output_path, index=False, encoding="utf-8")
    return enrichment_df, output_path


def build_crawl_targets(config: AppConfig) -> tuple[pd.DataFrame, Path, Path, Path, Path]:
    label_map_df = _load_label_map(config)
    feasibility_df = _load_source_feasibility(config)
    enrichment_df, enrichment_path = build_query_enrichment_needed(config)

    detail_df = feasibility_df[feasibility_df["source_type"] != "__total__"].copy()
    total_df = feasibility_df[feasibility_df["source_type"] == "__total__"].copy()

    for column in [
        "candidate_count",
        "valid_license_count",
        "noncommercial_license_count",
        "unknown_license_count",
        "priority_country_count",
        "high_risk_count",
    ]:
        detail_df[column] = _to_int(detail_df[column])
        total_df[column] = _to_int(total_df[column])

    candidate_pivot = (
        detail_df.pivot_table(index="class_id", columns="source_type", values="candidate_count", aggfunc="sum", fill_value=0)
        .reindex(columns=PRIMARY_SOURCES, fill_value=0)
        .astype(int)
    )
    safe_pivot = (
        detail_df.pivot_table(index="class_id", columns="source_type", values="valid_license_count", aggfunc="sum", fill_value=0)
        .reindex(columns=PRIMARY_SOURCES, fill_value=0)
        .astype(int)
    )

    detail_grouped = detail_df.groupby("class_id")
    total_by_class = total_df.set_index("class_id")
    enrichment_classes = set(enrichment_df["class_id"].tolist()) if not enrichment_df.empty else set()

    rows: list[dict[str, object]] = []
    for _, label_row in label_map_df.iterrows():
        class_id = label_row["class_id"]
        total_row = total_by_class.loc[class_id] if class_id in total_by_class.index else None
        total_candidates = int(total_row["candidate_count"]) if total_row is not None else 0
        whitelist_safe_count = int(total_row["valid_license_count"]) if total_row is not None else 0
        noncommercial_count = int(total_row["noncommercial_license_count"]) if total_row is not None else 0
        unknown_license_count = int(total_row["unknown_license_count"]) if total_row is not None else 0
        priority_country_count = int(total_row["priority_country_count"]) if total_row is not None else 0
        high_risk_count = int(total_row["high_risk_count"]) if total_row is not None else 0

        class_detail = detail_grouped.get_group(class_id) if class_id in detail_grouped.groups else pd.DataFrame()
        taxonomy_issue = False
        if not class_detail.empty:
            filtered_taxonomy = class_detail[class_detail["source_type"].isin(["gbif", "inaturalist"])]
            taxonomy_issue = any(status not in {"", "exact_species"} for status in filtered_taxonomy["taxonomy_status"].tolist())

        tier = _tier_from_safe_count(whitelist_safe_count, total_candidates)
        risk_level = _assess_risk_level(
            tier=tier,
            whitelist_safe_count=whitelist_safe_count,
            noncommercial_count=noncommercial_count,
            unknown_license_count=unknown_license_count,
            total_candidates=total_candidates,
            high_risk_count=high_risk_count,
            taxonomy_issue=taxonomy_issue,
        )
        recommended_action = RECOMMENDED_ACTIONS[tier]
        recommended_next_limit = _recommended_next_limit(tier, risk_level)

        gbif_candidates = int(candidate_pivot.at[class_id, "gbif"]) if class_id in candidate_pivot.index else 0
        inaturalist_candidates = int(candidate_pivot.at[class_id, "inaturalist"]) if class_id in candidate_pivot.index else 0
        wikimedia_candidates = int(candidate_pivot.at[class_id, "wikimedia"]) if class_id in candidate_pivot.index else 0
        flickr_candidates = int(candidate_pivot.at[class_id, "flickr"]) if class_id in candidate_pivot.index else 0
        openverse_candidates = int(candidate_pivot.at[class_id, "openverse"]) if class_id in candidate_pivot.index else 0
        eol_candidates = int(candidate_pivot.at[class_id, "eol"]) if class_id in candidate_pivot.index else 0
        safe_sources = 0
        if class_id in safe_pivot.index:
            safe_sources = sum(1 for source in PRIMARY_SOURCES if int(safe_pivot.at[class_id, source]) > 0)

        notes: list[str] = [f"tier={tier}", f"safe_sources={safe_sources}"]
        if class_id in enrichment_classes:
            notes.append("query_enrichment_needed")
        if noncommercial_count > whitelist_safe_count:
            notes.append("noncommercial_dominant")
        if unknown_license_count > max(100, int(total_candidates * 0.10)):
            notes.append("unknown_license_notable")
        if priority_country_count < 100:
            notes.append("priority_country_sparse")
        if safe_sources < 2:
            notes.append("weak_source_diversity")
        if taxonomy_issue or high_risk_count > 0:
            notes.append("taxonomy_review_needed")

        rows.append(
            {
                "class_id": class_id,
                "ten_viet": label_row["ten_viet"],
                "ten_khoa_hoc": label_row["ten_khoa_hoc"],
                "gbif_candidates": gbif_candidates,
                "inaturalist_candidates": inaturalist_candidates,
                "wikimedia_candidates": wikimedia_candidates,
                "flickr_candidates": flickr_candidates,
                "openverse_candidates": openverse_candidates,
                "eol_candidates": eol_candidates,
                "total_candidates": total_candidates,
                "whitelist_safe_count": whitelist_safe_count,
                "noncommercial_count": noncommercial_count,
                "unknown_license_count": unknown_license_count,
                "priority_country_count": priority_country_count,
                "could_reach_500_safe": _bool_text(whitelist_safe_count >= 500),
                "could_reach_1000_safe": _bool_text(whitelist_safe_count >= 1000),
                "could_reach_2000_safe": _bool_text(whitelist_safe_count >= 2000),
                "could_reach_2000_raw_with_nc": _bool_text(whitelist_safe_count + noncommercial_count >= 2000),
                "risk_level": risk_level,
                "recommended_next_limit": recommended_next_limit,
                "recommended_action": recommended_action,
                "notes": "; ".join(notes),
            }
        )

    targets_df = pd.DataFrame(rows)
    targets_df = targets_df.sort_values(["whitelist_safe_count", "priority_country_count", "class_id"], ascending=[False, False, True])

    csv_path = config.path("crawl_targets")
    targets_df.to_csv(csv_path, index=False, encoding="utf-8")

    batch_df = select_recommended_batch(targets_df, max_classes=5)
    command = render_recommended_crawl_command(config, batch_df["class_id"].tolist())
    plan_path = write_crawl_targets_plan(config, targets_df, enrichment_df, batch_df, command)
    strategy_path = write_large_scale_crawl_strategy(config, targets_df, enrichment_df, batch_df, command)
    return targets_df, csv_path, enrichment_path, plan_path, strategy_path


def select_recommended_batch(targets_df: pd.DataFrame, max_classes: int = 5) -> pd.DataFrame:
    actionable_df = targets_df[
        (targets_df["recommended_next_limit"].astype(int) >= 100)
        & (targets_df["risk_level"].isin(["low", "medium"]))
    ].copy()
    if actionable_df.empty:
        return actionable_df

    actionable_df["risk_rank"] = actionable_df["risk_level"].map(RISK_ORDER).fillna(99).astype(int)
    actionable_df["source_diversity_score"] = actionable_df[["gbif_candidates", "inaturalist_candidates", "wikimedia_candidates"]].gt(0).sum(axis=1)
    actionable_df = actionable_df.sort_values(
        [
            "risk_rank",
            "whitelist_safe_count",
            "source_diversity_score",
            "priority_country_count",
            "unknown_license_count",
            "total_candidates",
            "class_id",
        ],
        ascending=[True, False, False, False, True, False, True],
    )
    return actionable_df.head(max_classes).drop(columns=["risk_rank", "source_diversity_score"])


def render_recommended_crawl_command(config: AppConfig, class_ids: list[str]) -> str:
    if not class_ids:
        return ""
    country_args = " ".join(config.section("crawl").get("country_priority", []))
    class_args = " ".join(f"--class-id {class_id}" for class_id in class_ids)
    return (
        f"python3 scripts/crawl_images.py --config configs/config.yaml {class_args} "
        "--limit-per-class 100 --max-total-downloads 500 --diverse-sources --resume "
        f"--countries {country_args}"
    ).strip()


def write_crawl_targets_plan(
    config: AppConfig,
    targets_df: pd.DataFrame,
    enrichment_df: pd.DataFrame,
    batch_df: pd.DataFrame,
    command: str,
) -> Path:
    tier_counts = summarize_tiers(targets_df)
    immediate_df = targets_df[targets_df["recommended_next_limit"].astype(int) >= 100].copy().head(10)
    weak_df = targets_df.sort_values(["total_candidates", "whitelist_safe_count", "class_id"], ascending=[True, True, True]).head(10)

    lines = [
        "# Crawl Targets Plan",
        "",
        f"- Tổng số class: {len(targets_df)}",
        f"- Tier A/B/C/D: {tier_counts['A']}/{tier_counts['B']}/{tier_counts['C']}/{tier_counts['D']}",
        f"- Class cần enrich query: {len(enrichment_df)}",
        f"- Class có thể crawl 100 ảnh ngay: {len(targets_df[targets_df['recommended_next_limit'].astype(int) >= 100])}",
        "",
        "## Ready For Batch 100",
        "",
    ]
    if immediate_df.empty:
        lines.append("Chưa có class nào đủ điều kiện cho batch 100.")
    else:
        lines.append(
            markdown_table(
                immediate_df.to_dict(orient="records"),
                [
                    "class_id",
                    "ten_viet",
                    "whitelist_safe_count",
                    "priority_country_count",
                    "risk_level",
                    "recommended_action",
                ],
            )
        )

    lines.extend(["", "## Weakest Coverage", ""])
    lines.append(
        markdown_table(
            weak_df.to_dict(orient="records"),
            [
                "class_id",
                "ten_viet",
                "total_candidates",
                "whitelist_safe_count",
                "risk_level",
                "recommended_action",
            ],
        )
    )

    lines.extend(["", "## Recommended First Batch", ""])
    if batch_df.empty:
        lines.append("Chưa có batch an toàn nào được đề xuất.")
    else:
        lines.append(
            markdown_table(
                batch_df.to_dict(orient="records"),
                [
                    "class_id",
                    "ten_viet",
                    "whitelist_safe_count",
                    "priority_country_count",
                    "risk_level",
                ],
            )
        )
        lines.extend(["", "```bash", command, "```"])

    output_path = config.path("crawl_targets_plan")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def write_large_scale_crawl_strategy(
    config: AppConfig,
    targets_df: pd.DataFrame,
    enrichment_df: pd.DataFrame,
    batch_df: pd.DataFrame,
    command: str,
) -> Path:
    tier_counts = summarize_tiers(targets_df)
    immediate_df = targets_df[targets_df["recommended_next_limit"].astype(int) >= 100].copy()
    noncommercial_dependent_df = targets_df[targets_df["noncommercial_count"] > targets_df["whitelist_safe_count"]].copy()
    weak_priority_df = targets_df[targets_df["priority_country_count"] < 100].copy()
    safe_2000_df = targets_df[targets_df["could_reach_2000_safe"] == "true"].copy()
    raw_with_nc_2000_df = targets_df[targets_df["could_reach_2000_raw_with_nc"] == "true"].copy()
    weak_df = targets_df.sort_values(["total_candidates", "whitelist_safe_count", "class_id"], ascending=[True, True, True]).head(10)
    enrichment_preview_df = enrichment_df.head(15).copy()

    lines = [
        "# Large-Scale Crawl Strategy",
        "",
        "## Tổng quan",
        "",
        f"- Tổng số class đã preflight: {len(targets_df)}",
        f"- Tier A: {tier_counts['A']}",
        f"- Tier B: {tier_counts['B']}",
        f"- Tier C: {tier_counts['C']}",
        f"- Tier D: {tier_counts['D']}",
        f"- Có thể đạt 2.000 whitelist-safe: {len(safe_2000_df)} class",
        f"- Có thể đạt 2.000 raw nếu tính noncommercial riêng: {len(raw_with_nc_2000_df)} class",
        "- Không đề xuất chạy 2.000/class ngay ở batch đầu.",
        "",
        "## Có thể crawl 100 ảnh ngay",
        "",
    ]
    if immediate_df.empty:
        lines.append("Chưa có class nào phù hợp cho batch 100.")
    else:
        ready_preview = immediate_df.sort_values(
            ["whitelist_safe_count", "priority_country_count", "class_id"],
            ascending=[False, False, True],
        ).head(10)
        lines.append(
            markdown_table(
                ready_preview.to_dict(orient="records"),
                [
                    "class_id",
                    "ten_viet",
                    "whitelist_safe_count",
                    "priority_country_count",
                    "risk_level",
                    "recommended_action",
                ],
            )
        )

    lines.extend(["", "## Chưa nên crawl lớn", ""])
    lines.append(
        markdown_table(
            weak_df.to_dict(orient="records"),
            [
                "class_id",
                "ten_viet",
                "total_candidates",
                "whitelist_safe_count",
                "unknown_license_count",
                "risk_level",
                "recommended_action",
            ],
        )
    )

    lines.extend(["", "## Query Enrichment", ""])
    lines.append(f"- Số class cần enrich query: {len(enrichment_df)}")
    lines.append(f"- Thiếu query từ priority countries rõ rệt: {len(weak_priority_df)} class")
    lines.append(f"- Phụ thuộc noncommercial license: {len(noncommercial_dependent_df)} class")
    lines.append("")
    if enrichment_preview_df.empty:
        lines.append("Không có class nào cần enrich query.")
    else:
        lines.append(
            markdown_table(
                enrichment_preview_df.to_dict(orient="records"),
                [
                    "class_id",
                    "ten_viet",
                    "missing_chinese_name",
                    "missing_english_name",
                    "missing_synonym",
                    "recommended_manual_check",
                ],
            )
        )

    lines.extend(["", "## Batch Đầu Tiên Đề Xuất", ""])
    if batch_df.empty:
        lines.append("Chưa có batch an toàn nào để đề xuất.")
    else:
        lines.append(
            markdown_table(
                batch_df.to_dict(orient="records"),
                [
                    "class_id",
                    "ten_viet",
                    "whitelist_safe_count",
                    "gbif_candidates",
                    "inaturalist_candidates",
                    "wikimedia_candidates",
                    "priority_country_count",
                    "risk_level",
                ],
            )
        )
        lines.extend(
            [
                "",
                "```bash",
                command,
                "```",
            ]
        )

    lines.extend(
        [
            "",
            "## Guardrails",
            "",
            "- Không download tự động từ PPBC/OPIA hoặc nguồn Trung Quốc chưa rõ license.",
            "- Ảnh noncommercial phải đi khu riêng, không trộn dataset chính.",
            "- Chưa split dataset và chưa train model ở giai đoạn này.",
        ]
    )

    output_path = config.path("large_scale_crawl_strategy")
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path


def summarize_tiers(targets_df: pd.DataFrame) -> dict[str, int]:
    counts = {"A": 0, "B": 0, "C": 0, "D": 0}
    for _, row in targets_df.iterrows():
        tier = _tier_from_safe_count(int(row["whitelist_safe_count"]), int(row["total_candidates"]))
        counts[tier] += 1
    return counts
