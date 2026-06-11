import pandas as pd

from src.dataset_builder.query_builder import build_queries


def test_build_queries_contains_core_variants() -> None:
    label_map_df = pd.DataFrame(
        [
            {
                "class_id": "028",
                "folder_name": "028_Gung",
                "ten_viet": "Gừng",
                "ten_khoa_hoc": "Zingiber officinale Roscoe",
                "ten_khac": "Khương",
                "ten_english": "Ginger",
                "query_english": "",
                "ten_trung_gian_the": "姜",
                "ten_trung_phon_the": "薑",
                "pinyin": "jiang",
                "ho_thuc_vat": "Zingiberaceae",
                "need_chinese_name_review": "false",
            }
        ]
    )
    query_df = build_queries(label_map_df)
    queries = set(query_df["query"].tolist())
    assert "Zingiber officinale Roscoe" in queries
    assert "Zingiber officinale" in queries
    assert "Zingiber officinale rhizome" in queries
    assert "Zingiber officinale live plant" in queries
    assert "Zingiber officinale leaves" in queries
    assert "cây gừng" in queries
    assert "cây thuốc nam gừng" in queries
    assert "Khương" in queries
    assert "cây thuốc nam khương" in queries
    assert "Ginger" in queries
    assert "Ginger live plant" in queries
    assert "姜" in queries
    assert "薑" in queries
    assert "jiang" in queries
    assert "Zingiberaceae" in queries
    intent_map = dict(zip(query_df["query"], query_df["query_intent"]))
    assert intent_map["cây thuốc nam gừng"] == "risky_medicine_term"
    assert intent_map["Zingiber officinale live plant"] == "fresh_whole_plant"
