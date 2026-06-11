from copy import deepcopy
from pathlib import Path

import pandas as pd

from src.dataset_builder.config import AppConfig, DEFAULT_CONFIG
from src.dataset_builder.crawl_state import append_crawl_progress_row, load_crawl_progress, update_crawl_state, write_crawl_progress_markdown
from src.dataset_builder.metadata import save_metadata


def test_crawl_state_and_progress_reports(tmp_path: Path) -> None:
    values = deepcopy(DEFAULT_CONFIG)
    config = AppConfig(root_dir=tmp_path, values=values)
    config.ensure_directories()

    raw_df = pd.DataFrame(
        [
            {
                "image_id": "img1",
                "class_id": "028",
                "folder_name": "028_Gung",
                "ten_viet": "Gừng",
                "ten_khoa_hoc": "Zingiber officinale Roscoe",
                "source_type": "gbif",
                "source_name": "GBIF",
                "source_url": "https://example.org/source",
                "image_url": "https://example.org/image.jpg",
                "license": "CC-BY",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "author": "A",
                "attribution_required": "true",
                "commercial_allowed": "true",
                "source_terms_url": "https://example.org/terms",
                "reuse_status": "allowed",
                "crawl_query": "Zingiber officinale",
                "query_type": "scientific_full",
                "plant_part": "unknown",
                "width": "1000",
                "height": "1000",
                "country_code": "VN",
                "country_name": "Vietnam",
                "taxon_key": "1",
                "species_key": "2",
                "accepted_scientific_name": "Zingiber officinale Roscoe",
                "match_type": "EXACT",
                "taxon_id": "",
                "taxon_name": "",
                "iconic_taxon_name": "",
                "taxonomy_status": "exact_species",
                "needs_review_high_risk": "false",
                "local_path": "data/raw_crawled/gbif/028_Gung/img1.jpg",
                "sha256": "sha",
                "phash": "phash",
                "quality_status": "pending",
                "reject_reason": "",
                "duplicate_status": "",
                "duplicate_group": "",
                "review_status": "pending",
                "review_note": "",
                "split": "",
                "created_at": "",
                "updated_at": "",
            }
        ]
    )
    save_metadata(raw_df, config.path("metadata_raw"))

    append_crawl_progress_row(
        config,
        {
            "timestamp": "2026-05-25T00:00:00+00:00",
            "action": "downloaded",
            "class_id": "028",
            "folder_name": "028_Gung",
            "source_type": "gbif",
            "source_name": "GBIF",
            "image_url": "https://example.org/image.jpg",
            "source_url": "https://example.org/source",
            "reuse_status": "allowed",
            "country_code": "VN",
            "taxonomy_status": "exact_species",
            "needs_review_high_risk": "false",
            "query": "Zingiber officinale",
            "local_path": "data/raw_crawled/gbif/028_Gung/img1.jpg",
            "note": "allowed",
        },
    )

    progress_df = load_crawl_progress(config)
    assert len(progress_df) == 1

    state = update_crawl_state(config)
    assert state["raw_rows"] == 1
    assert state["downloaded_rows"] == 1

    markdown_path = write_crawl_progress_markdown(config)
    assert markdown_path.exists()
