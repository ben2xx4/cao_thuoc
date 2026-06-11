from src.dataset_builder.label_map import build_label_map
from src.dataset_builder.utils import build_folder_name, scientific_binomial

import pandas as pd


def test_build_folder_name_and_scientific_binomial() -> None:
    assert build_folder_name("028", "Gừng") == "028_Gung"
    assert scientific_binomial("Zingiber officinale Roscoe") == "Zingiber officinale"


def test_build_label_map_marks_suspicious_rows() -> None:
    seed_df = pd.DataFrame(
        [
            {
                "class_id": "003",
                "ten_viet": "Bạch đồng nữ",
                "ten_khac": "",
                "ten_khoa_hoc": "NEEDS_REVIEW_FROM_SOURCE",
                "source_part": "P1",
                "notes": "cần kiểm tra",
            }
        ]
    )
    source_df = pd.DataFrame(
        [
            {
                "class_id": "003",
                "ten_viet_source": "Bạch đồng nữ",
                "ten_khac_source": "",
                "ten_khoa_hoc_source": "Clerodendrum chinense (Osbeck) Mabb.",
                "ho_thuc_vat_source": "Lamiaceae",
                "cong_dung_source": "",
                "source_part": "P1",
                "source_url": "https://example.org",
            }
        ]
    )
    label_map_df, validation_df = build_label_map(seed_df, source_df)
    assert label_map_df.iloc[0]["needs_review"] == "true"
    assert "Clerodendrum chinense" in label_map_df.iloc[0]["ten_khoa_hoc"]
    assert not validation_df.empty
