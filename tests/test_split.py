from copy import deepcopy
from pathlib import Path

import pandas as pd
from PIL import Image

from src.dataset_builder.config import AppConfig, DEFAULT_CONFIG
from src.dataset_builder.metadata import save_metadata
from src.dataset_builder.split import run_split


def test_split_excludes_dried_and_uncertain_freshness_by_default(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    image_dir = config.path("raw_crawled") / "gbif" / "001_Bac_ha"
    image_dir.mkdir(parents=True, exist_ok=True)
    accepted_image = image_dir / "accepted.jpg"
    dried_image = image_dir / "dried.jpg"
    uncertain_image = image_dir / "uncertain.jpg"
    Image.new("RGB", (800, 800), color="green").save(accepted_image)
    Image.new("RGB", (800, 800), color="brown").save(dried_image)
    Image.new("RGB", (800, 800), color="yellow").save(uncertain_image)

    reviewed_df = pd.DataFrame(
        [
            {
                "image_id": "accepted",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "gbif",
                "source_name": "GBIF",
                "source_url": "https://example.org/source1",
                "image_url": "https://example.org/accepted.jpg",
                "reuse_status": "allowed",
                "commercial_allowed": "true",
                "quality_status": "accepted",
                "duplicate_status": "unique",
                "review_status": "accepted",
                "freshness_status": "fresh_likely",
                "local_path": str(accepted_image.relative_to(tmp_path)),
            },
            {
                "image_id": "dried",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "gbif",
                "source_name": "GBIF",
                "source_url": "https://example.org/source2",
                "image_url": "https://example.org/dried.jpg",
                "reuse_status": "allowed",
                "commercial_allowed": "true",
                "quality_status": "accepted",
                "duplicate_status": "unique",
                "review_status": "accepted",
                "freshness_status": "dried_or_specimen",
                "local_path": str(dried_image.relative_to(tmp_path)),
            },
            {
                "image_id": "uncertain",
                "class_id": "001",
                "folder_name": "001_Bac_ha",
                "ten_viet": "Bạc hà",
                "ten_khoa_hoc": "Mentha arvensis L.",
                "source_type": "gbif",
                "source_name": "GBIF",
                "source_url": "https://example.org/source3",
                "image_url": "https://example.org/uncertain.jpg",
                "reuse_status": "allowed",
                "commercial_allowed": "true",
                "quality_status": "accepted",
                "duplicate_status": "unique",
                "review_status": "accepted",
                "freshness_status": "uncertain",
                "local_path": str(uncertain_image.relative_to(tmp_path)),
            },
        ]
    )
    save_metadata(reviewed_df, config.path("metadata_reviewed"))

    final_df = run_split(config)
    assert len(final_df) == 1
    assert final_df.iloc[0]["image_id"] == "accepted"
