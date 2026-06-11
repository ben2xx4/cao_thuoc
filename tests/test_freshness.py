from copy import deepcopy
from pathlib import Path

import pandas as pd
from PIL import Image

from src.dataset_builder.config import AppConfig, DEFAULT_CONFIG
from src.dataset_builder.freshness import evaluate_freshness, run_freshness_filter
from src.dataset_builder.metadata import save_metadata


def _row(local_path: str = "") -> pd.Series:
    return pd.Series(
        {
            "image_id": "img1",
            "class_id": "001",
            "folder_name": "001_Bac_ha",
            "ten_viet": "Bạc hà",
            "ten_khoa_hoc": "Mentha arvensis L.",
            "source_type": "gbif",
            "source_name": "GBIF",
            "source_url": "https://example.org/source",
            "image_url": "https://example.org/image.jpg",
            "crawl_query": "Mentha arvensis live plant",
            "query_intent": "fresh_whole_plant",
            "title": "",
            "description": "",
            "tags": "",
            "basis_of_record": "",
            "local_path": local_path,
            "quality_status": "accepted",
        }
    )


def test_gbif_preserved_specimen_rejected_as_dried_or_specimen(tmp_path: Path) -> None:
    config = AppConfig(root_dir=tmp_path, values=deepcopy(DEFAULT_CONFIG))
    config.ensure_directories()
    row = _row()
    row["basis_of_record"] = "PRESERVED_SPECIMEN"
    result = evaluate_freshness(row, config)
    assert result.freshness_status == "dried_or_specimen"


def test_gbif_human_observation_marked_fresh_likely(tmp_path: Path) -> None:
    config = AppConfig(root_dir=tmp_path, values=deepcopy(DEFAULT_CONFIG))
    config.ensure_directories()
    row = _row()
    row["basis_of_record"] = "HUMAN_OBSERVATION"
    result = evaluate_freshness(row, config)
    assert result.freshness_status == "fresh_likely"


def test_reject_terms_mark_dried_or_specimen(tmp_path: Path) -> None:
    config = AppConfig(root_dir=tmp_path, values=deepcopy(DEFAULT_CONFIG))
    config.ensure_directories()
    row = _row()
    row["description"] = "Herbarium sheet with dried specimen and dược liệu phơi khô"
    result = evaluate_freshness(row, config)
    assert result.freshness_status == "dried_or_specimen"


def test_fresh_terms_mark_fresh_likely(tmp_path: Path) -> None:
    config = AppConfig(root_dir=tmp_path, values=deepcopy(DEFAULT_CONFIG))
    config.ensure_directories()
    row = _row()
    row["description"] = "Live plant in nature with leaves and flower, cây tươi"
    result = evaluate_freshness(row, config)
    assert result.freshness_status == "fresh_likely"


def test_unclear_metadata_returns_uncertain(tmp_path: Path) -> None:
    config = AppConfig(root_dir=tmp_path, values=deepcopy(DEFAULT_CONFIG))
    config.ensure_directories()
    row = _row()
    row["crawl_query"] = "Mentha arvensis"
    row["query_intent"] = ""
    result = evaluate_freshness(row, config)
    assert result.freshness_status == "uncertain"


def test_run_freshness_filter_writes_metadata_and_quarantine(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    image_dir = config.path("raw_crawled") / "gbif" / "001_Bac_ha"
    image_dir.mkdir(parents=True, exist_ok=True)
    herbarium_image = image_dir / "herbarium.jpg"
    fresh_image = image_dir / "fresh.jpg"
    Image.new("RGB", (500, 500), color="white").save(herbarium_image)
    Image.new("RGB", (500, 500), color="green").save(fresh_image)

    cleaned_df = pd.DataFrame(
        [
            {
                "image_id": "img_herbarium",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "gbif",
                "source_name": "GBIF",
                "source_url": "https://example.org/herbarium",
                "image_url": "https://example.org/herbarium.jpg",
                "crawl_query": "Mentha arvensis",
                "query_intent": "",
                "title": "herbarium specimen",
                "description": "dried specimen",
                "tags": "herbarium",
                "basis_of_record": "PRESERVED_SPECIMEN",
                "local_path": str(herbarium_image.relative_to(tmp_path)),
                "quality_status": "accepted",
            },
            {
                "image_id": "img_fresh",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "gbif",
                "source_name": "GBIF",
                "source_url": "https://example.org/fresh",
                "image_url": "https://example.org/fresh.jpg",
                "crawl_query": "Mentha arvensis live plant",
                "query_intent": "fresh_whole_plant",
                "title": "live plant",
                "description": "leaves in field",
                "tags": "leaf, live plant",
                "basis_of_record": "HUMAN_OBSERVATION",
                "local_path": str(fresh_image.relative_to(tmp_path)),
                "quality_status": "accepted",
            },
        ]
    )
    save_metadata(cleaned_df, config.path("metadata_cleaned"))
    output_df = run_freshness_filter(config)

    assert set(output_df["freshness_status"]) == {"dried_or_specimen", "fresh_likely"}
    assert config.path("metadata_freshness").exists()
    assert (config.path("reports") / "freshness_report.csv").exists()
