from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

from .config import AppConfig
from .metadata import METADATA_COLUMNS, load_metadata, save_metadata
from .utils import utc_now_iso


REVIEW_MANIFEST_COLUMNS = [*METADATA_COLUMNS, "image_path"]
REVIEW_UPDATE_COLUMNS = ["review_status", "review_note", "plant_part", "updated_at"]


def _empty_review_manifest_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=REVIEW_MANIFEST_COLUMNS)


def _filter_review_candidates(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    freshness_mask = ~df["freshness_status"].replace("", "uncertain").isin(["dried_or_specimen"])
    return df[df["quality_status"].isin(["accepted", "warning"]) & (df["duplicate_status"] != "duplicate_removed") & freshness_mask].copy()


def _pending_copy_relative_path(config: AppConfig, row: pd.Series) -> str:
    local_path = str(row.get("local_path", "") or "").strip()
    folder_name = str(row.get("folder_name", "") or "").strip()
    if not local_path or not folder_name:
        return ""
    pending_path = config.path("reviewed_pending") / folder_name / Path(local_path).name
    return str(pending_path.relative_to(config.root_dir))


def _preferred_review_image_path(config: AppConfig, row: pd.Series) -> str:
    current_image_path = str(row.get("image_path", "") or "").strip()
    if current_image_path:
        return current_image_path

    pending_relative_path = _pending_copy_relative_path(config, row)
    if pending_relative_path and (config.root_dir / pending_relative_path).exists():
        return pending_relative_path

    return str(row.get("local_path", "") or "").strip()


def _ensure_review_manifest_columns(df: pd.DataFrame, config: AppConfig) -> pd.DataFrame:
    output = df.copy()
    for column in REVIEW_MANIFEST_COLUMNS:
        if column not in output.columns:
            output[column] = ""
    output = output.fillna("")

    output["image_path"] = [
        _preferred_review_image_path(config, row)
        for _, row in output.iterrows()
    ]
    output["local_path"] = output["local_path"].where(output["local_path"].astype(str).str.strip() != "", output["image_path"])
    return output[REVIEW_MANIFEST_COLUMNS].copy()


def _merge_review_updates(base_df: pd.DataFrame, review_df: pd.DataFrame) -> pd.DataFrame:
    if review_df.empty:
        return base_df.copy()
    if base_df.empty:
        return review_df[METADATA_COLUMNS].copy()

    merged_df = base_df.copy()
    review_lookup = review_df.set_index("image_id")
    for column in REVIEW_UPDATE_COLUMNS:
        mapped_values = merged_df["image_id"].map(review_lookup[column].to_dict())
        merged_df[column] = mapped_values.fillna(merged_df[column])
    return merged_df[METADATA_COLUMNS].copy()


def load_review_manifest(config: AppConfig) -> pd.DataFrame:
    review_manifest_path = config.path("review_manifest")
    if review_manifest_path.exists():
        df = pd.read_csv(review_manifest_path, dtype=str).fillna("")
        return _ensure_review_manifest_columns(df, config)

    reviewed_path = config.path("metadata_reviewed")
    if reviewed_path.exists():
        return _ensure_review_manifest_columns(load_metadata(reviewed_path), config)

    if config.path("metadata_freshness").exists():
        input_path = config.path("metadata_freshness")
    elif config.path("metadata_cleaned").exists():
        input_path = config.path("metadata_cleaned")
    else:
        input_path = config.path("metadata")
    return _ensure_review_manifest_columns(_filter_review_candidates(load_metadata(input_path)), config)


def save_review_manifest(config: AppConfig, df: pd.DataFrame) -> pd.DataFrame:
    manifest_df = _ensure_review_manifest_columns(df, config)
    review_manifest_path = config.path("review_manifest")
    review_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_df.to_csv(review_manifest_path, index=False, encoding="utf-8")

    reviewed_df = manifest_df[METADATA_COLUMNS].copy()
    save_metadata(reviewed_df, config.path("metadata_reviewed"))

    if config.path("metadata_freshness").exists():
        master_input_path = config.path("metadata_freshness")
    elif config.path("metadata_cleaned").exists():
        master_input_path = config.path("metadata_cleaned")
    else:
        master_input_path = config.path("metadata")
    master_df = load_metadata(master_input_path)
    merged_master_df = _merge_review_updates(master_df, reviewed_df)
    save_metadata(merged_master_df, config.path("metadata"))
    return manifest_df


def resolve_review_image_path(config: AppConfig, row: pd.Series) -> tuple[Path, str]:
    for column in ("image_path", "local_path"):
        relative_path = str(row.get(column, "") or "").strip()
        if not relative_path:
            continue
        absolute_path = (config.root_dir / relative_path).resolve()
        if absolute_path.exists():
            return absolute_path, relative_path

    fallback_relative_path = _preferred_review_image_path(config, row)
    if fallback_relative_path:
        return (config.root_dir / fallback_relative_path).resolve(), fallback_relative_path
    return config.root_dir, ""


def build_review_manifest(config: AppConfig, copy_files: bool = True) -> pd.DataFrame:
    if config.path("metadata_freshness").exists():
        input_path = config.path("metadata_freshness")
    elif config.path("metadata_cleaned").exists():
        input_path = config.path("metadata_cleaned")
    else:
        input_path = config.path("metadata")
    df = load_metadata(input_path)
    if df.empty:
        empty_df = _empty_review_manifest_frame()
        empty_df.to_csv(config.path("review_manifest"), index=False, encoding="utf-8")
        save_metadata(load_metadata(input_path), config.path("metadata_reviewed"))
        save_metadata(load_metadata(input_path), config.path("metadata"))
        return empty_df

    review_df = _filter_review_candidates(df)
    if config.path("review_manifest").exists():
        existing_manifest_df = load_review_manifest(config)
        if not existing_manifest_df.empty:
            review_lookup = existing_manifest_df.set_index("image_id")
            for column in ("review_status", "review_note", "plant_part"):
                mapped_values = review_df["image_id"].map(review_lookup[column].to_dict())
                review_df[column] = mapped_values.fillna(review_df[column])

    review_df["review_status"] = review_df["review_status"].replace("", "pending")
    review_df["plant_part"] = review_df["plant_part"].replace("", str(config.section("review").get("default_plant_part", "unknown")))
    review_df["updated_at"] = utc_now_iso()

    if copy_files:
        pending_root = config.path("reviewed_pending")
        for _, row in review_df.iterrows():
            local_path = row.get("local_path", "")
            if not local_path:
                continue
            source_path = (config.root_dir / local_path).resolve()
            if not source_path.exists():
                continue
            destination_dir = pending_root / row["folder_name"]
            destination_dir.mkdir(parents=True, exist_ok=True)
            destination = destination_dir / source_path.name
            if not destination.exists():
                shutil.copy2(source_path, destination)

    return save_review_manifest(config, review_df)
