from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import pandas as pd

from .config import AppConfig
from .metadata import load_metadata
from .utils import markdown_table, utc_now_iso


CRAWL_PROGRESS_COLUMNS = [
    "timestamp",
    "action",
    "class_id",
    "folder_name",
    "source_type",
    "source_name",
    "image_url",
    "source_url",
    "reuse_status",
    "country_code",
    "taxonomy_status",
    "needs_review_high_risk",
    "query",
    "local_path",
    "note",
]


def append_crawl_progress_row(config: AppConfig, row: dict[str, Any]) -> None:
    target = config.path("crawl_progress")
    target.parent.mkdir(parents=True, exist_ok=True)
    output_row = {column: str(row.get(column, "")) for column in CRAWL_PROGRESS_COLUMNS}
    file_exists = target.exists()
    with target.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CRAWL_PROGRESS_COLUMNS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(output_row)


def load_crawl_progress(config: AppConfig) -> pd.DataFrame:
    path = config.path("crawl_progress")
    if not path.exists():
        return pd.DataFrame(columns=CRAWL_PROGRESS_COLUMNS)
    return pd.read_csv(path, dtype=str).fillna("")


def update_crawl_state(config: AppConfig) -> dict[str, Any]:
    raw_df = load_metadata(config.path("metadata_raw")) if config.path("metadata_raw").exists() else pd.DataFrame()
    progress_df = load_crawl_progress(config)
    state = {
        "updated_at": utc_now_iso(),
        "raw_rows": int(len(raw_df)),
        "downloaded_rows": int((raw_df["local_path"].astype(str).str.strip() != "").sum()) if not raw_df.empty else 0,
        "skipped_rows": int((raw_df["quality_status"] == "skipped").sum()) if not raw_df.empty else 0,
        "classes": [],
        "sources": [],
        "reuse_status": [],
        "progress_events": int(len(progress_df)),
    }
    if not raw_df.empty:
        class_rows = (
            raw_df.groupby(["class_id", "folder_name"], dropna=False)
            .size()
            .reset_index(name="count")
            .sort_values(["class_id", "folder_name"])
        )
        state["classes"] = class_rows.to_dict(orient="records")
        source_rows = (
            raw_df.groupby(["source_type", "reuse_status"], dropna=False)
            .size()
            .reset_index(name="count")
            .sort_values(["source_type", "reuse_status"])
        )
        state["sources"] = source_rows.to_dict(orient="records")
        reuse_rows = raw_df.groupby(["reuse_status"], dropna=False).size().reset_index(name="count")
        state["reuse_status"] = reuse_rows.to_dict(orient="records")
    target = config.path("crawl_state")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return state


def write_crawl_progress_markdown(config: AppConfig) -> Path:
    progress_df = load_crawl_progress(config)
    lines = [
        "# Crawl Progress",
        "",
        f"- Tổng số progress events: {len(progress_df)}",
        "",
    ]
    if progress_df.empty:
        lines.append("Chưa có progress event nào.")
    else:
        summary_df = (
            progress_df.groupby(["class_id", "source_type", "action", "reuse_status"], dropna=False)
            .size()
            .reset_index(name="count")
            .sort_values(["class_id", "source_type", "action", "reuse_status"])
        )
        lines.extend(
            [
                "## Summary",
                "",
                markdown_table(
                    summary_df.to_dict(orient="records"),
                    ["class_id", "source_type", "action", "reuse_status", "count"],
                ),
                "",
                "## Recent Events",
                "",
                markdown_table(
                    progress_df.tail(20).to_dict(orient="records"),
                    ["timestamp", "action", "class_id", "source_type", "reuse_status", "country_code", "note"],
                ),
            ]
        )
    output_path = config.path("reports") / "crawl_progress.md"
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_path
