from __future__ import annotations

import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, UnidentifiedImageError

from .config import AppConfig
from .metadata import load_metadata, save_metadata, sync_master_metadata
from .utils import normalize_text, utc_now_iso


REJECT_TERMS = {
    "dried",
    "dry",
    "herbarium",
    "specimen",
    "pressed",
    "voucher",
    "sheet",
    "exsiccate",
    "powder",
    "powders",
    "slice",
    "sliced",
    "decoction",
    "crude drug",
    "materia medica",
    "herbal medicine",
    "medicine material",
    "phoi kho",
    "say kho",
    "duoc lieu",
    "thuoc bac",
    "vi thuoc",
    "re kho",
    "lat kho",
    "bot",
    "sac thuoc",
}

FRESH_TERMS = {
    "live plant",
    "living plant",
    "in nature",
    "field",
    "leaf",
    "leaves",
    "flower",
    "fruit",
    "stem",
    "fresh plant",
    "cay tuoi",
    "cay song",
    "la",
    "hoa",
    "qua",
    "than",
}

REJECT_BASIS_OF_RECORD = {
    "PRESERVED_SPECIMEN",
    "FOSSIL_SPECIMEN",
    "MATERIAL_SAMPLE",
    "MATERIAL_CITATION",
}

FRESH_BASIS_OF_RECORD = {
    "HUMAN_OBSERVATION",
    "OBSERVATION",
    "MACHINE_OBSERVATION",
    "LIVING_SPECIMEN",
}


@dataclass(slots=True)
class FreshnessResult:
    freshness_status: str
    freshness_score: float
    freshness_reason: str
    visual_filter_status: str


def _combined_text(row: pd.Series) -> str:
    parts = [
        row.get("title", ""),
        row.get("description", ""),
        row.get("tags", ""),
        row.get("crawl_query", ""),
        row.get("query_intent", ""),
        row.get("source_url", ""),
        row.get("source_name", ""),
        row.get("source_type", ""),
        row.get("basis_of_record", ""),
    ]
    return normalize_text(" ".join(str(part or "") for part in parts)).lower()


def _strip_accents(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    stripped = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D")


def _contains_phrase(text: str, phrase: str) -> bool:
    normalized_phrase = normalize_text(phrase).lower()
    if not normalized_phrase:
        return False
    return normalized_phrase in text or _strip_accents(normalized_phrase) in _strip_accents(text)


def _text_freshness(row: pd.Series, config: AppConfig) -> tuple[str, float, list[str]]:
    del config
    reasons: list[str] = []
    basis_of_record = str(row.get("basis_of_record", "") or "").strip().upper()
    text = _combined_text(row)

    if basis_of_record in REJECT_BASIS_OF_RECORD:
        reasons.append(f"basis_of_record={basis_of_record}")
        return "dried_or_specimen", 0.0, reasons

    reject_hits = sorted(term for term in REJECT_TERMS if _contains_phrase(text, term))
    if reject_hits:
        reasons.append("reject_terms=" + ", ".join(reject_hits[:5]))
        return "dried_or_specimen", 0.05, reasons

    fresh_hits = sorted(term for term in FRESH_TERMS if _contains_phrase(text, term))
    if basis_of_record in FRESH_BASIS_OF_RECORD:
        reasons.append(f"basis_of_record={basis_of_record}")
        if fresh_hits:
            reasons.append("fresh_terms=" + ", ".join(fresh_hits[:5]))
            return "fresh_likely", 0.95, reasons
        return "fresh_likely", 0.85, reasons

    if fresh_hits:
        reasons.append("fresh_terms=" + ", ".join(fresh_hits[:5]))
        return "fresh_likely", 0.80, reasons

    return "uncertain", 0.50, ["metadata_unclear"]


def _visual_freshness(image_path: Path) -> tuple[str, float, str]:
    try:
        with Image.open(image_path) as image:
            rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    except (UnidentifiedImageError, OSError):
        return "uncertain", 0.5, "cannot_open_image"

    arr = rgb.astype(np.float32)
    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    white_ratio = float(((r > 225) & (g > 225) & (b > 225)).mean())
    green_ratio = float(((g > 70) & (g > r * 1.08) & (g > b * 1.08)).mean())
    brown_ratio = float(((r > 80) & (g > 45) & (b < 120) & (r > g) & (g > b * 0.8)).mean())
    colorful_ratio = float((((np.max(arr, axis=2) - np.min(arr, axis=2)) > 60) & ~((r > 225) & (g > 225) & (b > 225))).mean())

    if white_ratio >= 0.70 and green_ratio < 0.08 and brown_ratio >= 0.12:
        return "rejected", 0.10, "herbarium_like_white_background"
    if white_ratio >= 0.60 and green_ratio < 0.05 and brown_ratio >= 0.25:
        return "rejected", 0.08, "dried_brown_material"
    if white_ratio < 0.45 and (green_ratio >= 0.18 or colorful_ratio >= 0.28):
        return "passed", 0.82, "fresh_visual_features"
    if white_ratio < 0.60 and green_ratio >= 0.10 and brown_ratio < 0.35:
        return "passed", 0.72, "plant_like_visual_features"
    return "uncertain", 0.50, "visual_uncertain"


def evaluate_freshness(row: pd.Series, config: AppConfig) -> FreshnessResult:
    text_status, text_score, text_reasons = _text_freshness(row, config)
    local_path = str(row.get("local_path", "") or "").strip()
    visual_status = "uncertain"
    visual_score = 0.50
    visual_reason = "no_local_image"

    if local_path:
        absolute_path = (config.root_dir / local_path).resolve()
        if absolute_path.exists():
            visual_status, visual_score, visual_reason = _visual_freshness(absolute_path)
        else:
            visual_reason = "missing_local_file"

    reject_threshold = float(config.section("freshness_filter").get("strong_reject_score", 0.25))
    accept_threshold = float(config.section("freshness_filter").get("strong_accept_score", 0.75))

    reasons = [*text_reasons, f"visual={visual_reason}"]
    if text_status == "dried_or_specimen" and (visual_status in {"rejected", "uncertain"} or text_score <= reject_threshold):
        return FreshnessResult("dried_or_specimen", min(text_score, visual_score), "; ".join(reasons), visual_status)
    if visual_status == "rejected" and text_status != "fresh_likely":
        return FreshnessResult("dried_or_specimen", min(text_score, visual_score), "; ".join(reasons), visual_status)

    combined_score = round((text_score + visual_score) / 2, 3)
    if text_status == "fresh_likely" and (visual_status == "passed" or combined_score >= accept_threshold):
        return FreshnessResult("fresh_likely", combined_score, "; ".join(reasons), visual_status)
    if text_status == "fresh_likely" and visual_status == "uncertain":
        return FreshnessResult("fresh_likely", max(text_score, combined_score), "; ".join(reasons), visual_status)
    return FreshnessResult("uncertain", combined_score, "; ".join(reasons), visual_status)


def _move_to_quarantine(source: Path, quarantine_root: Path, folder_name: str) -> Path:
    target_dir = quarantine_root / folder_name
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    if source.exists() and source.resolve() != target.resolve():
        shutil.move(str(source), str(target))
    return target


def run_freshness_filter(config: AppConfig) -> pd.DataFrame:
    input_path = config.path("metadata_cleaned") if config.path("metadata_cleaned").exists() else config.path("metadata")
    df = load_metadata(input_path)
    if df.empty:
        save_metadata(df, config.path("metadata_freshness"))
        sync_master_metadata(df, config.path("metadata"))
        return df

    freshness_cfg = config.section("freshness_filter")
    quarantine_root = config.path("quarantine_freshness")
    rows: list[dict[str, str]] = []
    for _, row in df.iterrows():
        row_dict = row.to_dict()
        result = evaluate_freshness(row, config)
        row_dict["freshness_status"] = result.freshness_status
        row_dict["freshness_score"] = f"{result.freshness_score:.3f}"
        row_dict["freshness_reason"] = result.freshness_reason
        row_dict["visual_filter_status"] = result.visual_filter_status
        row_dict["updated_at"] = utc_now_iso()

        local_path = str(row_dict.get("local_path", "") or "").strip()
        if (
            freshness_cfg.get("copy_rejected_to_quarantine", True)
            and result.freshness_status == "dried_or_specimen"
            and local_path
        ):
            absolute_path = (config.root_dir / local_path).resolve()
            if absolute_path.exists():
                new_path = _move_to_quarantine(absolute_path, quarantine_root, row_dict["folder_name"])
                row_dict["local_path"] = str(new_path.relative_to(config.root_dir))
        rows.append(row_dict)

    output_df = pd.DataFrame(rows)
    save_metadata(output_df, config.path("metadata_freshness"))
    sync_master_metadata(output_df, config.path("metadata"))

    report_df = (
        output_df.groupby(["freshness_status", "visual_filter_status", "source_type"], dropna=False)
        .size()
        .reset_index(name="count")
        .sort_values(["freshness_status", "source_type", "visual_filter_status"])
    )
    report_df.to_csv(config.path("reports") / "freshness_report.csv", index=False, encoding="utf-8")

    summary_lines = [
        "# Freshness Summary",
        "",
        f"- Tổng số ảnh đánh giá freshness: {len(output_df)}",
        "",
        "## Counts by freshness status",
        "",
    ]
    if report_df.empty:
        summary_lines.append("Không có ảnh nào để đánh giá.")
    else:
        for _, report_row in report_df.iterrows():
            summary_lines.append(
                f"- {report_row['freshness_status']} | {report_row['source_type']} | {report_row['visual_filter_status']}: {report_row['count']}"
            )
    (config.path("reports") / "freshness_summary.md").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
    return output_df
