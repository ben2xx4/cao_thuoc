from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from .utils import utc_now_iso


METADATA_COLUMNS = [
    "image_id",
    "class_id",
    "folder_name",
    "ten_viet",
    "ten_khoa_hoc",
    "source_type",
    "source_name",
    "provider",
    "source_url",
    "foreign_landing_url",
    "image_url",
    "source_record_id",
    "source_image_id",
    "license",
    "license_url",
    "author",
    "attribution_required",
    "commercial_allowed",
    "source_terms_url",
    "reuse_status",
    "crawl_query",
    "query_type",
    "query_intent",
    "plant_part",
    "title",
    "description",
    "tags",
    "width",
    "height",
    "country_code",
    "country_name",
    "basis_of_record",
    "event_date",
    "occurrence_id",
    "gbif_id",
    "taxon_key",
    "species_key",
    "accepted_scientific_name",
    "match_type",
    "taxon_id",
    "taxon_name",
    "iconic_taxon_name",
    "observation_id",
    "photo_id",
    "observed_on",
    "place_guess",
    "quality_grade",
    "photo_license",
    "taxonomy_status",
    "needs_review_high_risk",
    "local_path",
    "sha256",
    "phash",
    "dhash",
    "whash",
    "quality_status",
    "reject_reason",
    "freshness_status",
    "freshness_score",
    "freshness_reason",
    "visual_filter_status",
    "duplicate_status",
    "duplicate_method",
    "duplicate_group",
    "duplicate_group_id",
    "duplicate_distance",
    "duplicate_reference_id",
    "review_status",
    "review_note",
    "split",
    "created_at",
    "updated_at",
]


def empty_metadata_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=METADATA_COLUMNS)


def load_metadata(path: str | Path) -> pd.DataFrame:
    metadata_path = Path(path)
    if not metadata_path.exists():
        return empty_metadata_frame()
    df = pd.read_csv(metadata_path, dtype=str).fillna("")
    for column in METADATA_COLUMNS:
        if column not in df.columns:
            df[column] = ""
    if "duplicate_group_id" in df.columns and "duplicate_group" in df.columns:
        df["duplicate_group_id"] = df["duplicate_group_id"].where(df["duplicate_group_id"] != "", df["duplicate_group"])
        df["duplicate_group"] = df["duplicate_group"].where(df["duplicate_group"] != "", df["duplicate_group_id"])
    return df[METADATA_COLUMNS].copy()


def save_metadata(df: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    output = df.copy()
    for column in METADATA_COLUMNS:
        if column not in output.columns:
            output[column] = ""
    output["duplicate_group_id"] = output["duplicate_group_id"].where(output["duplicate_group_id"] != "", output["duplicate_group"])
    output["duplicate_group"] = output["duplicate_group"].where(output["duplicate_group"] != "", output["duplicate_group_id"])
    output = output[METADATA_COLUMNS].fillna("")
    output.to_csv(target, index=False, encoding="utf-8")


def append_metadata_rows(path: str | Path, rows: Iterable[dict[str, object]], unique_key: str = "image_url") -> pd.DataFrame:
    existing = load_metadata(path)
    new_df = pd.DataFrame(list(rows))
    if new_df.empty:
        return existing
    for column in METADATA_COLUMNS:
        if column not in new_df.columns:
            new_df[column] = ""
    if unique_key in new_df.columns:
        existing_keys = set(existing[unique_key].astype(str)) if unique_key in existing.columns else set()
        new_df = new_df[~new_df[unique_key].astype(str).isin(existing_keys)]
    if new_df.empty:
        return existing
    new_df["created_at"] = new_df["created_at"].replace("", utc_now_iso())
    new_df["updated_at"] = utc_now_iso()
    combined = pd.concat([existing, new_df[METADATA_COLUMNS]], ignore_index=True)
    save_metadata(combined, path)
    return combined


def sync_master_metadata(df: pd.DataFrame, master_path: str | Path) -> None:
    output = df.copy()
    output["updated_at"] = utc_now_iso()
    save_metadata(output, master_path)
