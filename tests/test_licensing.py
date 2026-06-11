from src.dataset_builder.licensing import classify_license, normalize_allowed_licenses, normalize_license_name


def test_normalize_license_name_handles_urls_and_spacing() -> None:
    assert normalize_license_name("http://creativecommons.org/licenses/by-nc/4.0/") == "CC-BY-NC"
    assert normalize_license_name("CC BY-SA") == "CC-BY-SA"
    assert normalize_license_name("CC0") == "CC0"


def test_classify_license_respects_whitelist_and_noncommercial_rules() -> None:
    allowed = normalize_allowed_licenses(["CC0", "CC-BY", "CC-BY-SA", "CC BY", "CC BY-SA"])

    allowed_decision = classify_license(
        "CC BY-SA",
        allowed_licenses=allowed,
        source_type="wikimedia",
        image_url="https://upload.wikimedia.org/image.jpg",
    )
    assert allowed_decision.reuse_status == "allowed"
    assert allowed_decision.commercial_allowed is True

    noncommercial_decision = classify_license(
        "http://creativecommons.org/licenses/by-nc/4.0/",
        allowed_licenses=allowed,
        source_type="gbif",
        image_url="https://example.org/image.jpg",
    )
    assert noncommercial_decision.reuse_status == "noncommercial"
    assert noncommercial_decision.commercial_allowed is False

    restricted_inat_decision = classify_license(
        "CC-BY",
        allowed_licenses=allowed,
        source_type="inaturalist",
        image_url="https://static.inaturalist.org/photos/1/original.jpg",
    )
    assert restricted_inat_decision.reuse_status == "restricted"
    assert restricted_inat_decision.commercial_allowed is False
