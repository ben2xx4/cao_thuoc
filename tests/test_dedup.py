from copy import deepcopy
from pathlib import Path

import pandas as pd
from PIL import Image

from src.dataset_builder.config import AppConfig, DEFAULT_CONFIG
from src.dataset_builder.dedup import run_deduplication
from src.dataset_builder.metadata import save_metadata


def test_run_deduplication_marks_duplicate_removed(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    image_dir = config.path("raw_crawled") / "wikimedia" / "001_Bac_ha"
    image_dir.mkdir(parents=True, exist_ok=True)
    image_a = image_dir / "a.jpg"
    image_b = image_dir / "b.jpg"
    Image.new("RGB", (400, 400), color="green").save(image_a)
    Image.new("RGB", (400, 400), color="green").save(image_b)

    df = pd.DataFrame(
        [
            {
                "image_id": "img_a",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "wikimedia",
                "source_name": "Wikimedia Commons",
                "source_url": "https://example.org/a",
                "image_url": "https://img.example.org/a.jpg",
                "source_image_id": "shared-source-id",
                "license": "CC BY-SA",
                "author": "A",
                "crawl_query": "Mentha arvensis",
                "query_type": "scientific_binomial",
                "freshness_status": "fresh_likely",
                "plant_part": "leaf",
                "width": "400",
                "height": "400",
                "local_path": str(image_a.relative_to(tmp_path)),
                "sha256": "",
                "phash": "",
                "dhash": "",
                "whash": "",
                "quality_status": "accepted",
                "reject_reason": "",
                "duplicate_status": "",
                "duplicate_group": "",
                "review_status": "pending",
                "review_note": "",
                "split": "",
                "created_at": "",
                "updated_at": "",
            },
            {
                "image_id": "img_b",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "wikimedia",
                "source_name": "Wikimedia Commons",
                "source_url": "https://example.org/b",
                "image_url": "https://img.example.org/b.jpg",
                "source_image_id": "shared-source-id",
                "license": "",
                "author": "",
                "crawl_query": "Mentha arvensis",
                "query_type": "scientific_binomial",
                "freshness_status": "fresh_likely",
                "plant_part": "leaf",
                "width": "400",
                "height": "400",
                "local_path": str(image_b.relative_to(tmp_path)),
                "sha256": "",
                "phash": "",
                "dhash": "",
                "whash": "",
                "quality_status": "accepted",
                "reject_reason": "",
                "duplicate_status": "",
                "duplicate_group": "",
                "review_status": "pending",
                "review_note": "",
                "split": "",
                "created_at": "",
                "updated_at": "",
            },
        ]
    )
    save_metadata(df, config.path("metadata_cleaned"))
    output_df = run_deduplication(config)
    assert (output_df["duplicate_status"] == "duplicate_removed").sum() == 1
    assert (output_df["duplicate_method"] == "source_id").sum() >= 1


def test_run_deduplication_marks_near_duplicate_as_review(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    values["dedup"]["hash_remove_threshold"] = 0
    values["dedup"]["hash_review_threshold"] = 8
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    image_dir = config.path("raw_crawled") / "wikimedia" / "001_Bac_ha"
    image_dir.mkdir(parents=True, exist_ok=True)
    image_a = image_dir / "a.jpg"
    image_b = image_dir / "b.jpg"
    Image.new("RGB", (400, 400), color=(0, 150, 0)).save(image_a)
    Image.new("RGB", (400, 400), color=(0, 152, 0)).save(image_b)

    df = pd.DataFrame(
        [
            {
                "image_id": "img_a",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "wikimedia",
                "source_name": "Wikimedia Commons",
                "source_url": "https://example.org/a",
                "image_url": "https://img.example.org/a.jpg",
                "license": "CC BY-SA",
                "author": "A",
                "crawl_query": "Mentha arvensis",
                "query_type": "scientific_binomial",
                "freshness_status": "fresh_likely",
                "plant_part": "leaf",
                "width": "400",
                "height": "400",
                "local_path": str(image_a.relative_to(tmp_path)),
                "sha256": "sha-a",
                "phash": "aaaaaaaaaaaaaaaa",
                "dhash": "aaaaaaaaaaaaaaaa",
                "whash": "aaaaaaaaaaaaaaaa",
                "quality_status": "accepted",
                "duplicate_status": "",
                "duplicate_group": "",
            },
            {
                "image_id": "img_b",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "wikimedia",
                "source_name": "Wikimedia Commons",
                "source_url": "https://example.org/b",
                "image_url": "https://img.example.org/b.jpg",
                "license": "CC BY-SA",
                "author": "B",
                "crawl_query": "Mentha arvensis",
                "query_type": "scientific_binomial",
                "freshness_status": "fresh_likely",
                "plant_part": "leaf",
                "width": "400",
                "height": "400",
                "local_path": str(image_b.relative_to(tmp_path)),
                "sha256": "sha-b",
                "phash": "aaaaaaaaaaaaaaab",
                "dhash": "aaaaaaaaaaaaaaab",
                "whash": "aaaaaaaaaaaaaaab",
                "quality_status": "accepted",
                "duplicate_status": "",
                "duplicate_group": "",
            },
        ]
    )
    save_metadata(df, config.path("metadata_cleaned"))
    output_df = run_deduplication(config)
    assert "duplicate_review" in set(output_df["duplicate_status"])
