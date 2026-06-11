from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

import cv2
import pandas as pd
from PIL import Image, UnidentifiedImageError

from .config import AppConfig
from .metadata import load_metadata, save_metadata, sync_master_metadata
from .utils import utc_now_iso


@dataclass(slots=True)
class QualityResult:
    status: str
    reason: str
    width: int
    height: int


def _move_to_quarantine(source: Path, quarantine_root: Path, folder_name: str) -> Path:
    target_dir = quarantine_root / folder_name
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    if source.exists() and source.resolve() != target.resolve():
        shutil.move(str(source), str(target))
    return target


def evaluate_image(image_path: Path, config: AppConfig) -> QualityResult:
    quality_config = config.section("quality")
    min_width = int(quality_config.get("min_width", 300))
    min_height = int(quality_config.get("min_height", 300))
    blur_threshold = float(quality_config.get("blur_laplacian_threshold", 60.0))
    max_aspect_ratio = float(quality_config.get("max_aspect_ratio", 4.0))
    min_brightness = float(quality_config.get("min_brightness", 18.0))
    max_brightness = float(quality_config.get("max_brightness", 240.0))
    monochrome_std = float(quality_config.get("monochrome_std_threshold", 5.0))

    try:
        with Image.open(image_path) as pil_image:
            pil_image = pil_image.convert("RGB")
            width, height = pil_image.size
        image = cv2.imread(str(image_path))
        if image is None:
            return QualityResult("rejected", "corrupt_file", 0, 0)
    except (UnidentifiedImageError, OSError):
        return QualityResult("rejected", "corrupt_file", 0, 0)

    if width < min_width or height < min_height:
        return QualityResult("rejected", "low_resolution", width, height)

    aspect_ratio = max(width / max(height, 1), height / max(width, 1))
    if aspect_ratio > max_aspect_ratio:
        return QualityResult("rejected", "invalid_aspect_ratio", width, height)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
    brightness = float(gray.mean())
    contrast = float(gray.std())

    if blur_score < blur_threshold:
        return QualityResult("rejected", "too_blurry", width, height)
    if brightness < min_brightness:
        return QualityResult("warning", "too_dark", width, height)
    if brightness > max_brightness:
        return QualityResult("warning", "too_bright", width, height)
    if contrast < monochrome_std:
        return QualityResult("warning", "too_flat", width, height)
    return QualityResult("accepted", "", width, height)


def run_quality_filter(config: AppConfig, copy_accepted: bool = False) -> pd.DataFrame:
    input_path = config.path("metadata_raw") if config.path("metadata_raw").exists() else config.path("metadata")
    df = load_metadata(input_path)
    if df.empty:
        save_metadata(df, config.path("metadata_cleaned"))
        sync_master_metadata(df, config.path("metadata"))
        return df

    results: list[dict[str, str]] = []
    quarantine_root = config.path("quarantine_quality")
    reviewed_pending_root = config.path("reviewed_pending")
    for _, row in df.iterrows():
        row_dict = row.to_dict()
        local_path = row_dict.get("local_path", "")
        if not local_path:
            row_dict["quality_status"] = "rejected"
            row_dict["reject_reason"] = "missing_local_path"
            results.append(row_dict)
            continue
        absolute_path = (config.root_dir / local_path).resolve()
        quality = evaluate_image(absolute_path, config) if absolute_path.exists() else QualityResult("rejected", "missing_local_file", 0, 0)
        row_dict["quality_status"] = quality.status
        row_dict["reject_reason"] = quality.reason
        row_dict["width"] = str(quality.width or row_dict.get("width", ""))
        row_dict["height"] = str(quality.height or row_dict.get("height", ""))
        row_dict["updated_at"] = utc_now_iso()
        if quality.status == "rejected" and absolute_path.exists():
            new_path = _move_to_quarantine(absolute_path, quarantine_root, row_dict["folder_name"])
            row_dict["local_path"] = str(new_path.relative_to(config.root_dir))
        elif copy_accepted and quality.status in {"accepted", "warning"} and absolute_path.exists():
            destination_dir = reviewed_pending_root / row_dict["folder_name"]
            destination_dir.mkdir(parents=True, exist_ok=True)
            destination = destination_dir / absolute_path.name
            if not destination.exists():
                shutil.copy2(absolute_path, destination)
        results.append(row_dict)

    output_df = pd.DataFrame(results)
    save_metadata(output_df, config.path("metadata_cleaned"))
    sync_master_metadata(output_df, config.path("metadata"))

    report_df = (
        output_df.groupby(["class_id", "folder_name", "quality_status", "reject_reason"], dropna=False)
        .size()
        .reset_index(name="count")
    )
    report_df.to_csv(config.path("reports") / "quality_report.csv", index=False, encoding="utf-8")
    output_df[output_df["quality_status"] == "rejected"].to_csv(
        config.path("reports") / "rejected_images.csv",
        index=False,
        encoding="utf-8",
    )
    return output_df
