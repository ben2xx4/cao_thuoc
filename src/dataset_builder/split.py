from __future__ import annotations

import random
import shutil
from collections import defaultdict
from pathlib import Path

import pandas as pd

from .config import AppConfig
from .metadata import load_metadata, save_metadata, sync_master_metadata
from .utils import utc_now_iso


def _eligible_for_split(df: pd.DataFrame, allow_dried_medicine: bool) -> pd.DataFrame:
    allow_noncommercial = False
    allow_uncertain_freshness = False
    if "allow_noncommercial" in df.attrs:
        allow_noncommercial = bool(df.attrs["allow_noncommercial"])
    if "allow_uncertain_freshness" in df.attrs:
        allow_uncertain_freshness = bool(df.attrs["allow_uncertain_freshness"])

    allowed_reuse_statuses = ["allowed"]
    if allow_noncommercial:
        allowed_reuse_statuses.append("noncommercial")

    freshness_mask = df["freshness_status"].replace("", "uncertain") == "fresh_likely"
    if allow_uncertain_freshness:
        freshness_mask = df["freshness_status"].replace("", "uncertain").isin(["fresh_likely", "uncertain"])

    local_exists = df["local_path"].astype(str).str.strip() != ""
    eligible = df[
        (df["quality_status"] == "accepted")
        & (df["review_status"] == "accepted")
        & (df["duplicate_status"].replace("", "unique").isin(["unique", "duplicate_kept"]))
        & freshness_mask
        & local_exists
        & (
            (df["commercial_allowed"].replace("", "true") == "true")
            | (allow_noncommercial & (df["reuse_status"] == "noncommercial"))
        )
        & (df["reuse_status"].replace("", "allowed").isin(allowed_reuse_statuses))
    ].copy()
    if not allow_dried_medicine:
        eligible = eligible[eligible["plant_part"] != "dried_medicine"].copy()
    return eligible


def _group_rows(class_df: pd.DataFrame) -> list[tuple[str, pd.DataFrame]]:
    groups = []
    for group_id, group_df in class_df.groupby(class_df["duplicate_group"].replace("", pd.NA).fillna(class_df["image_id"])):
        groups.append((str(group_id), group_df.copy()))
    return groups


def _assign_groups(groups: list[tuple[str, pd.DataFrame]], split_config: dict[str, float], seed: int) -> dict[str, list[pd.DataFrame]]:
    rng = random.Random(seed)
    shuffled = groups[:]
    rng.shuffle(shuffled)
    total_images = sum(len(group_df) for _, group_df in shuffled)
    targets = {
        "train": total_images * float(split_config.get("train_ratio", 0.70)),
        "val": total_images * float(split_config.get("val_ratio", 0.15)),
        "test": total_images * float(split_config.get("test_ratio", 0.15)),
    }
    assignments: dict[str, list[pd.DataFrame]] = defaultdict(list)
    counts = {"train": 0, "val": 0, "test": 0}

    for _, group_df in shuffled:
        group_size = len(group_df)
        deficits = {
            split_name: targets[split_name] - counts[split_name]
            for split_name in ("train", "val", "test")
        }
        split_name = max(deficits, key=deficits.get)
        assignments[split_name].append(group_df)
        counts[split_name] += group_size
    return assignments


def run_split(config: AppConfig) -> pd.DataFrame:
    if config.path("metadata_reviewed").exists():
        input_path = config.path("metadata_reviewed")
    elif config.path("metadata_freshness").exists():
        input_path = config.path("metadata_freshness")
    else:
        input_path = config.path("metadata")
    df = load_metadata(input_path)
    allow_dried_medicine = bool(config.section("quality").get("allow_dried_medicine", False))
    df.attrs["allow_noncommercial"] = bool(config.section("split").get("allow_noncommercial", False))
    df.attrs["allow_uncertain_freshness"] = bool(config.section("split").get("allow_uncertain_freshness", False))
    eligible = _eligible_for_split(df, allow_dried_medicine=allow_dried_medicine)
    if eligible.empty:
        save_metadata(eligible, config.path("metadata_final"))
        sync_master_metadata(eligible, config.path("metadata"))
        return eligible

    final_rows: list[dict[str, str]] = []
    dataset_root = config.path("dataset_root")
    split_config = config.section("split")
    base_seed = int(config.values.get("random_seed", 42))
    for class_index, (class_id, class_df) in enumerate(eligible.groupby("class_id"), start=1):
        group_assignments = _assign_groups(_group_rows(class_df), split_config=split_config, seed=base_seed + class_index)
        for split_name, grouped_rows in group_assignments.items():
            split_dir = dataset_root / split_name
            for group_df in grouped_rows:
                for _, row in group_df.iterrows():
                    row_dict = row.to_dict()
                    source_path = (config.root_dir / row_dict["local_path"]).resolve()
                    if not source_path.exists():
                        continue
                    destination_dir = split_dir / row_dict["folder_name"]
                    destination_dir.mkdir(parents=True, exist_ok=True)
                    destination = destination_dir / source_path.name
                    if source_path.exists() and not destination.exists():
                        shutil.copy2(source_path, destination)
                    row_dict["split"] = split_name
                    row_dict["updated_at"] = utc_now_iso()
                    final_rows.append(row_dict)

    final_df = pd.DataFrame(final_rows)
    save_metadata(final_df, config.path("metadata_final"))
    sync_master_metadata(final_df, config.path("metadata"))
    return final_df
