from src.dataset_builder.crawlers.inaturalist import INaturalistCrawler


def test_scientific_name_variants_adds_binomial() -> None:
    assert INaturalistCrawler._scientific_name_variants("Zingiber officinale Roscoe") == [
        "Zingiber officinale Roscoe",
        "Zingiber officinale",
    ]


def test_extract_results_supports_dict_payload() -> None:
    payload = {"results": [{"id": 1}, {"id": 2}], "total_results": 25}
    assert INaturalistCrawler._extract_results(payload) == [{"id": 1}, {"id": 2}]
    assert INaturalistCrawler._extract_total_results(payload) == 25


def test_extract_results_supports_list_payload() -> None:
    payload = [{"id": 1}, {"id": 2}]
    assert INaturalistCrawler._extract_results(payload) == [{"id": 1}, {"id": 2}]
    assert INaturalistCrawler._extract_total_results(payload) == 2


def test_extract_results_ignores_non_dict_items() -> None:
    payload = [{"id": 1}, "bad-item", 3]
    assert INaturalistCrawler._extract_results(payload) == [{"id": 1}]
    assert INaturalistCrawler._extract_total_results(payload) == 3


def test_match_country_place_id_prefers_admin_level_zero_exact_match() -> None:
    payload = {
        "results": [
            {"id": 999, "display_name": "Vietnam Veterans Memorial", "admin_level": 100},
            {"id": 6847, "display_name": "Vietnam", "admin_level": 0},
        ]
    }
    assert INaturalistCrawler._match_country_place_id(payload, "Vietnam") == 6847


def test_estimate_priority_observation_ratio_from_place_ids() -> None:
    sample_observations = [
        {"place_ids": [6847, 97395]},
        {"place_ids": [6903, 97391]},
        {"place_ids": [6847]},
    ]
    ratio = INaturalistCrawler._estimate_priority_observation_ratio(sample_observations, {6847})
    assert ratio == 2 / 3
