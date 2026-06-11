from copy import deepcopy
from pathlib import Path

import pandas as pd
from PIL import Image

from src.dataset_builder.config import AppConfig, DEFAULT_CONFIG
from src.dataset_builder.metadata import save_metadata
from src.dataset_builder.reports import audit_dataset, generate_review_summary
from src.dataset_builder.review import build_review_manifest, save_review_manifest


def _make_row(
    image_id: str,
    class_id: str,
    folder_name: str,
    ten_viet: str,
    ten_khoa_hoc: str,
    local_path: str,
    *,
    quality_status: str = "accepted",
    reject_reason: str = "",
    duplicate_status: str = "unique",
    review_status: str = "pending",
    license_value: str = "CC BY",
    author: str = "Author",
    source_url: str = "https://example.org/source",
) -> dict[str, str]:
    return {
        "image_id": image_id,
        "class_id": class_id,
        "folder_name": folder_name,
        "ten_viet": ten_viet,
        "ten_khoa_hoc": ten_khoa_hoc,
        "source_type": "gbif",
        "source_name": "GBIF",
        "source_url": source_url,
        "image_url": f"https://img.example.org/{image_id}.jpg",
        "license": license_value,
        "author": author,
        "crawl_query": ten_khoa_hoc,
        "query_type": "scientific_full",
        "plant_part": "unknown",
        "width": "800",
        "height": "800",
        "local_path": local_path,
        "sha256": f"sha-{image_id}",
        "phash": f"phash-{image_id}",
        "quality_status": quality_status,
        "reject_reason": reject_reason,
        "duplicate_status": duplicate_status,
        "duplicate_group": "",
        "review_status": review_status,
        "review_note": "",
        "split": "",
        "created_at": "2026-05-25T00:00:00+00:00",
        "updated_at": "2026-05-25T00:00:00+00:00",
    }


def test_build_review_manifest_adds_image_path_and_preserves_master_metadata(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    image_dir = config.path("raw_crawled") / "gbif" / "001_Bac_ha"
    image_dir.mkdir(parents=True, exist_ok=True)
    accepted_image = image_dir / "accepted.jpg"
    rejected_image = image_dir / "rejected.jpg"
    Image.new("RGB", (800, 800), color="green").save(accepted_image)
    Image.new("RGB", (800, 800), color="red").save(rejected_image)

    cleaned_df = pd.DataFrame(
        [
            _make_row(
                "img_accepted",
                "001",
                "001_Bac_ha",
                "Bạc hà",
                "Mentha arvensis L.",
                str(accepted_image.relative_to(tmp_path)),
                quality_status="accepted",
            ),
            _make_row(
                "img_rejected",
                "001",
                "001_Bac_ha",
                "Bạc hà",
                "Mentha arvensis L.",
                str(rejected_image.relative_to(tmp_path)),
                quality_status="rejected",
                reject_reason="too_blurry",
            ),
        ]
    )
    save_metadata(cleaned_df, config.path("metadata_cleaned"))

    manifest_df = build_review_manifest(config, copy_files=True)

    assert "image_path" in manifest_df.columns
    assert len(manifest_df) == 1
    assert manifest_df.iloc[0]["image_path"] == "data/reviewed/pending/001_Bac_ha/accepted.jpg"
    assert (tmp_path / manifest_df.iloc[0]["image_path"]).exists()

    master_df = pd.read_csv(config.path("metadata"), dtype=str).fillna("")
    assert len(master_df) == 2
    assert set(master_df["quality_status"]) == {"accepted", "rejected"}


def test_generate_review_summary_and_audit_reflect_review_only_state(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    label_rows = []
    for index in range(1, 71):
        class_id = f"{index:03d}"
        label_rows.append(
            {
                "class_id": class_id,
                "folder_name": f"{class_id}_Plant_{index}",
                "ten_viet": f"Cay {index}",
                "ten_khoa_hoc": f"Species {index}",
                "needs_review": "false",
                "note": "",
            }
        )
    label_rows[27]["folder_name"] = "028_Gung"
    label_rows[27]["ten_viet"] = "Gừng"
    label_rows[27]["ten_khoa_hoc"] = "Zingiber officinale Roscoe"
    label_rows[48]["folder_name"] = "049_Nghe"
    label_rows[48]["ten_viet"] = "Nghệ"
    label_rows[48]["ten_khoa_hoc"] = "Curcuma longa L."
    pd.DataFrame(label_rows).to_csv(config.path("label_map"), index=False, encoding="utf-8")

    for folder_name, filename in [("028_Gung", "a.jpg"), ("028_Gung", "b.jpg"), ("049_Nghe", "c.jpg"), ("049_Nghe", "d.jpg")]:
        image_dir = config.path("raw_crawled") / "gbif" / folder_name
        image_dir.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (800, 800), color="blue").save(image_dir / filename)

    raw_df = pd.DataFrame(
        [
            _make_row("028_a", "028", "028_Gung", "Gừng", "Zingiber officinale Roscoe", "data/raw_crawled/gbif/028_Gung/a.jpg"),
            _make_row("028_b", "028", "028_Gung", "Gừng", "Zingiber officinale Roscoe", "data/raw_crawled/gbif/028_Gung/b.jpg"),
            _make_row("049_c", "049", "049_Nghe", "Nghệ", "Curcuma longa L.", "data/raw_crawled/gbif/049_Nghe/c.jpg"),
            _make_row("049_d", "049", "049_Nghe", "Nghệ", "Curcuma longa L.", "data/raw_crawled/gbif/049_Nghe/d.jpg"),
        ]
    )
    save_metadata(raw_df, config.path("metadata_raw"))

    cleaned_df = pd.DataFrame(
        [
            _make_row("028_a", "028", "028_Gung", "Gừng", "Zingiber officinale Roscoe", "data/raw_crawled/gbif/028_Gung/a.jpg", quality_status="accepted"),
            _make_row("028_b", "028", "028_Gung", "Gừng", "Zingiber officinale Roscoe", "data/raw_crawled/gbif/028_Gung/b.jpg", quality_status="accepted"),
            _make_row("049_c", "049", "049_Nghe", "Nghệ", "Curcuma longa L.", "data/raw_crawled/gbif/049_Nghe/c.jpg", quality_status="accepted"),
            _make_row("049_d", "049", "049_Nghe", "Nghệ", "Curcuma longa L.", "data/raw_crawled/gbif/049_Nghe/d.jpg", quality_status="rejected", reject_reason="too_blurry"),
        ]
    )
    save_metadata(cleaned_df, config.path("metadata_cleaned"))

    review_manifest_df = pd.DataFrame(
        [
            {
                **_make_row("028_a", "028", "028_Gung", "Gừng", "Zingiber officinale Roscoe", "data/raw_crawled/gbif/028_Gung/a.jpg", review_status="accepted"),
                "image_path": "data/reviewed/pending/028_Gung/a.jpg",
            },
            {
                **_make_row("028_b", "028", "028_Gung", "Gừng", "Zingiber officinale Roscoe", "data/raw_crawled/gbif/028_Gung/b.jpg", review_status="rejected"),
                "image_path": "data/reviewed/pending/028_Gung/b.jpg",
            },
            {
                **_make_row("049_c", "049", "049_Nghe", "Nghệ", "Curcuma longa L.", "data/raw_crawled/gbif/049_Nghe/c.jpg", review_status="uncertain"),
                "image_path": "data/reviewed/pending/049_Nghe/c.jpg",
            },
        ]
    )
    save_review_manifest(config, review_manifest_df)

    summary_df, report_path = generate_review_summary(config, class_ids=["028", "049"])

    assert report_path.exists()
    assert int(summary_df.loc[summary_df["class_id"] == "028", "accepted_count"].iloc[0]) == 1
    assert int(summary_df.loc[summary_df["class_id"] == "028", "rejected_count"].iloc[0]) == 1
    assert int(summary_df.loc[summary_df["class_id"] == "049", "uncertain_count"].iloc[0]) == 1

    audit_df, _ = audit_dataset(config)
    coverage_detail = audit_df.loc[audit_df["check"] == "review_class_coverage", "detail"].iloc[0]
    final_detail = audit_df.loc[audit_df["check"] == "final_dataset_readiness", "detail"].iloc[0]
    training_detail = audit_df.loc[audit_df["check"] == "main_training_readiness", "detail"].iloc[0]

    assert "2/70" in coverage_detail
    assert "Chưa đủ điều kiện tạo final dataset" in final_detail
    assert "Chưa đủ điều kiện train chính" in training_detail
