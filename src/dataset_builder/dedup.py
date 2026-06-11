from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

import imagehash
import pandas as pd
from PIL import Image

from .config import AppConfig
from .metadata import load_metadata, save_metadata, sync_master_metadata
from .utils import utc_now_iso


@dataclass(slots=True)
class DuplicateDecision:
    keep_index: int
    target_indices: list[int]
    group_id: str
    method: str
    distance: int
    action: str


def _score_row(row: pd.Series) -> int:
    width = int(row.get("width") or 0)
    height = int(row.get("height") or 0)
    completeness = 0
    for field in ("license", "author", "source_url", "source_image_id", "basis_of_record"):
        if row.get(field):
            completeness += 5_000
    if row.get("freshness_status") == "fresh_likely":
        completeness += 15_000
    if row.get("reuse_status") == "allowed":
        completeness += 10_000
    return width * height + completeness


def _move_duplicate(source: Path, quarantine_root: Path, folder_name: str) -> Path:
    destination_dir = quarantine_root / folder_name
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / source.name
    if source.exists() and source.resolve() != destination.resolve():
        shutil.move(str(source), str(destination))
    return destination


def _ensure_hashes(df: pd.DataFrame, config: AppConfig) -> pd.DataFrame:
    rows = []
    for _, row in df.iterrows():
        row_dict = row.to_dict()
        if row_dict.get("local_path") and (config.root_dir / row_dict["local_path"]).exists():
            absolute_path = (config.root_dir / row_dict["local_path"]).resolve()
            if not row_dict.get("phash") or not row_dict.get("sha256") or not row_dict.get("dhash") or not row_dict.get("whash"):
                with Image.open(absolute_path) as image:
                    row_dict["phash"] = row_dict.get("phash") or str(imagehash.phash(image))
                    row_dict["dhash"] = row_dict.get("dhash") or str(imagehash.dhash(image))
                    row_dict["whash"] = row_dict.get("whash") or str(imagehash.whash(image))
                row_dict["sha256"] = row_dict.get("sha256") or hashlib.sha256(absolute_path.read_bytes()).hexdigest()
        rows.append(row_dict)
    return pd.DataFrame(rows)


def _source_identity(row: pd.Series) -> tuple[str, str] | None:
    source_type = str(row.get("source_type", "") or "").strip()
    for field in ("source_image_id", "photo_id", "occurrence_id", "gbif_id", "image_url"):
        value = str(row.get(field, "") or "").strip()
        if source_type and value:
            return source_type, value
    return None


def _find_exact_duplicates(df: pd.DataFrame) -> list[DuplicateDecision]:
    decisions: list[DuplicateDecision] = []
    for sha256, group_df in df[df["sha256"] != ""].groupby("sha256"):
        if len(group_df) < 2:
            continue
        keep_idx = max(group_df.index.tolist(), key=lambda idx: _score_row(group_df.loc[idx]))
        remove_indices = [idx for idx in group_df.index.tolist() if idx != keep_idx]
        decisions.append(
            DuplicateDecision(
                keep_index=keep_idx,
                target_indices=remove_indices,
                group_id=f"sha256:{sha256[:12]}",
                method="sha256",
                distance=0,
                action="remove",
            )
        )
    return decisions


def _find_source_id_duplicates(df: pd.DataFrame) -> list[DuplicateDecision]:
    keyed_rows: dict[tuple[str, str], list[int]] = {}
    for idx, row in df.iterrows():
        identity = _source_identity(row)
        if identity is None:
            continue
        keyed_rows.setdefault(identity, []).append(idx)

    decisions: list[DuplicateDecision] = []
    for (source_type, source_value), indices in keyed_rows.items():
        if len(indices) < 2:
            continue
        keep_idx = max(indices, key=lambda idx: _score_row(df.loc[idx]))
        remove_indices = [idx for idx in indices if idx != keep_idx]
        decisions.append(
            DuplicateDecision(
                keep_index=keep_idx,
                target_indices=remove_indices,
                group_id=f"source:{source_type}:{source_value[:24]}",
                method="source_id",
                distance=0,
                action="remove",
            )
        )
    return decisions


def _available_hashes(row: pd.Series) -> dict[str, imagehash.ImageHash]:
    hashes: dict[str, imagehash.ImageHash] = {}
    for method in ("phash", "dhash", "whash"):
        value = str(row.get(method, "") or "").strip()
        if value:
            hashes[method] = imagehash.hex_to_hash(value)
    return hashes


def _hash_distance_methods(row_a: pd.Series, row_b: pd.Series) -> list[tuple[str, int]]:
    hashes_a = _available_hashes(row_a)
    hashes_b = _available_hashes(row_b)
    methods: list[tuple[str, int]] = []
    for method in sorted(set(hashes_a) & set(hashes_b)):
        methods.append((method, hashes_a[method] - hashes_b[method]))
    return methods


def _find_hash_duplicates(df: pd.DataFrame, remove_threshold: int, review_threshold: int) -> list[DuplicateDecision]:
    decisions: list[DuplicateDecision] = []
    seen_pairs: set[tuple[int, int]] = set()
    candidate_df = df[(df["quality_status"].isin(["accepted", "warning"]))].copy()

    for _, class_group in candidate_df.groupby("class_id"):
        if len(class_group) < 2:
            continue

        bucket_members: dict[str, set[int]] = {}
        for idx, row in class_group.iterrows():
            for method in ("phash", "dhash", "whash"):
                value = str(row.get(method, "") or "").strip()
                if value:
                    bucket_members.setdefault(f"{method}:{value[:4]}", set()).add(idx)

        for indices in bucket_members.values():
            ordered = sorted(indices)
            if len(ordered) < 2:
                continue
            for pos, idx_a in enumerate(ordered):
                for idx_b in ordered[pos + 1 :]:
                    pair_key = (min(idx_a, idx_b), max(idx_a, idx_b))
                    if pair_key in seen_pairs:
                        continue
                    seen_pairs.add(pair_key)
                    distances = _hash_distance_methods(candidate_df.loc[idx_a], candidate_df.loc[idx_b])
                    if not distances:
                        continue
                    method, best_distance = min(distances, key=lambda item: item[1])
                    if best_distance > review_threshold:
                        continue
                    keep_idx = max([idx_a, idx_b], key=lambda idx: _score_row(candidate_df.loc[idx]))
                    target_idx = idx_b if keep_idx == idx_a else idx_a
                    action = "remove" if best_distance <= remove_threshold else "review"
                    decisions.append(
                        DuplicateDecision(
                            keep_index=keep_idx,
                            target_indices=[target_idx],
                            group_id=f"{method}:{candidate_df.loc[keep_idx, method][:8]}",
                            method=method,
                            distance=int(best_distance),
                            action=action,
                        )
                    )
    return decisions


def run_deduplication(config: AppConfig) -> pd.DataFrame:
    if config.path("metadata_freshness").exists():
        input_path = config.path("metadata_freshness")
    elif config.path("metadata_cleaned").exists():
        input_path = config.path("metadata_cleaned")
    else:
        input_path = config.path("metadata")

    df = load_metadata(input_path)
    if df.empty:
        save_metadata(df, config.path("metadata_cleaned"))
        sync_master_metadata(df, config.path("metadata"))
        return df

    df = _ensure_hashes(df, config)
    quarantine_root = config.path("quarantine_duplicates")
    dedup_config = config.section("dedup")
    remove_threshold = int(dedup_config.get("hash_remove_threshold", config.section("checks").get("phash_distance_threshold", 4)))
    review_threshold = int(dedup_config.get("hash_review_threshold", max(remove_threshold, 8)))

    decisions = []
    if dedup_config.get("source_id", True):
        decisions.extend(_find_source_id_duplicates(df))
    if dedup_config.get("exact_sha256", config.section("checks").get("exact_hash_duplicate", True)):
        decisions.extend(_find_exact_duplicates(df))
    decisions.extend(_find_hash_duplicates(df, remove_threshold=remove_threshold, review_threshold=review_threshold))

    removed_indices: set[int] = set()
    decision_rows: list[dict[str, str]] = []
    for decision in decisions:
        if decision.keep_index in removed_indices:
            continue
        keep_image_id = str(df.loc[decision.keep_index, "image_id"])
        if decision.action == "remove":
            df.loc[decision.keep_index, "duplicate_status"] = "duplicate_kept"
            df.loc[decision.keep_index, "duplicate_group"] = decision.group_id
            df.loc[decision.keep_index, "duplicate_group_id"] = decision.group_id
        for idx in decision.target_indices:
            if idx in removed_indices and decision.action == "remove":
                continue
            if decision.action == "remove":
                removed_indices.add(idx)
                df.loc[idx, "duplicate_status"] = "duplicate_removed"
            elif df.loc[idx, "duplicate_status"] != "duplicate_removed":
                df.loc[idx, "duplicate_status"] = "duplicate_review"
            df.loc[idx, "duplicate_method"] = decision.method
            df.loc[idx, "duplicate_group"] = decision.group_id
            df.loc[idx, "duplicate_group_id"] = decision.group_id
            df.loc[idx, "duplicate_distance"] = str(decision.distance)
            df.loc[idx, "duplicate_reference_id"] = keep_image_id
            df.loc[idx, "updated_at"] = utc_now_iso()
            local_path = df.loc[idx, "local_path"]
            if decision.action == "remove" and local_path:
                absolute_path = (config.root_dir / local_path).resolve()
                if absolute_path.exists():
                    new_path = _move_duplicate(absolute_path, quarantine_root, df.loc[idx, "folder_name"])
                    df.loc[idx, "local_path"] = str(new_path.relative_to(config.root_dir))
            decision_rows.append(
                {
                    "group_id": decision.group_id,
                    "method": decision.method,
                    "distance": str(decision.distance),
                    "action": decision.action,
                    "keep_image_id": keep_image_id,
                    "target_image_id": df.loc[idx, "image_id"],
                    "class_id": df.loc[idx, "class_id"],
                    "local_path": df.loc[idx, "local_path"],
                }
            )

    for idx in df.index:
        if str(df.loc[idx, "duplicate_status"]).strip() == "":
            df.loc[idx, "duplicate_status"] = "unique"
        if str(df.loc[idx, "duplicate_group_id"]).strip() == "" and str(df.loc[idx, "duplicate_group"]).strip():
            df.loc[idx, "duplicate_group_id"] = str(df.loc[idx, "duplicate_group"])

    save_metadata(df, config.path("metadata_cleaned"))
    sync_master_metadata(df, config.path("metadata"))
    pd.DataFrame(decision_rows).to_csv(config.path("reports") / "duplicate_report.csv", index=False, encoding="utf-8")
    return df
