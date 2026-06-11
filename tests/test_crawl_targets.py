import pandas as pd

from src.dataset_builder.crawl_targets import (
    _assess_risk_level,
    _tier_from_safe_count,
    select_recommended_batch,
)


def test_tier_from_safe_count() -> None:
    assert _tier_from_safe_count(1200, 1500) == "A"
    assert _tier_from_safe_count(700, 900) == "B"
    assert _tier_from_safe_count(300, 1200) == "C"
    assert _tier_from_safe_count(300, 900) == "D"


def test_assess_risk_level() -> None:
    assert (
        _assess_risk_level(
            tier="A",
            whitelist_safe_count=1500,
            noncommercial_count=200,
            unknown_license_count=20,
            total_candidates=1800,
            high_risk_count=0,
            taxonomy_issue=False,
        )
        == "low"
    )
    assert (
        _assess_risk_level(
            tier="C",
            whitelist_safe_count=300,
            noncommercial_count=1200,
            unknown_license_count=50,
            total_candidates=1700,
            high_risk_count=0,
            taxonomy_issue=False,
        )
        == "medium"
    )
    assert (
        _assess_risk_level(
            tier="D",
            whitelist_safe_count=200,
            noncommercial_count=100,
            unknown_license_count=300,
            total_candidates=900,
            high_risk_count=0,
            taxonomy_issue=False,
        )
        == "high"
    )


def test_select_recommended_batch_prefers_low_risk_and_high_safe_count() -> None:
    targets_df = pd.DataFrame(
        [
            {
                "class_id": "001",
                "ten_viet": "A",
                "gbif_candidates": 200,
                "inaturalist_candidates": 100,
                "wikimedia_candidates": 80,
                "whitelist_safe_count": 1200,
                "priority_country_count": 150,
                "unknown_license_count": 20,
                "total_candidates": 1500,
                "risk_level": "low",
                "recommended_next_limit": 100,
            },
            {
                "class_id": "002",
                "ten_viet": "B",
                "gbif_candidates": 300,
                "inaturalist_candidates": 200,
                "wikimedia_candidates": 0,
                "whitelist_safe_count": 1100,
                "priority_country_count": 120,
                "unknown_license_count": 30,
                "total_candidates": 1600,
                "risk_level": "medium",
                "recommended_next_limit": 100,
            },
            {
                "class_id": "003",
                "ten_viet": "C",
                "gbif_candidates": 50,
                "inaturalist_candidates": 0,
                "wikimedia_candidates": 0,
                "whitelist_safe_count": 700,
                "priority_country_count": 20,
                "unknown_license_count": 200,
                "total_candidates": 900,
                "risk_level": "high",
                "recommended_next_limit": 0,
            },
        ]
    )

    batch_df = select_recommended_batch(targets_df, max_classes=2)
    assert batch_df["class_id"].tolist() == ["001", "002"]
