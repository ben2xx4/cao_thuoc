from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import AppConfig
from .utils import normalize_text, scientific_binomial, split_aliases


PLANT_PART_HINTS: dict[str, list[str]] = {
    "002": ["root"],
    "013": ["rhizome"],
    "016": ["flower"],
    "017": ["rhizome"],
    "018": ["fruit"],
    "021": ["root"],
    "022": ["rhizome"],
    "028": ["rhizome", "leaf"],
    "035": ["whole_plant"],
    "038": ["flower"],
    "043": ["root"],
    "047": ["leaf", "whole_plant"],
    "049": ["rhizome", "leaf"],
    "055": ["fruit"],
    "061": ["root"],
    "063": ["root"],
    "065": ["leaf"],
    "070": ["seed"],
}


PLANT_PART_QUERY_WORDS = {
    "leaf": "leaf",
    "flower": "flower",
    "fruit": "fruit",
    "seed": "seed",
    "root": "root",
    "rhizome": "rhizome",
    "whole_plant": "plant",
}


def load_label_map(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str).fillna("")


def _add_query(
    rows: list[dict[str, str]],
    seen: set[tuple[str, str]],
    *,
    class_row: pd.Series,
    query: str,
    query_language: str,
    query_type: str,
    query_intent: str,
    priority: int,
    plant_part: str,
    source_hint: str,
) -> None:
    query = normalize_text(query)
    if not query:
        return
    key = (class_row["class_id"], query.lower())
    if key in seen:
        return
    seen.add(key)
    rows.append(
        {
            "class_id": class_row["class_id"],
            "folder_name": class_row["folder_name"],
            "ten_viet": class_row["ten_viet"],
            "ten_khoa_hoc": class_row["ten_khoa_hoc"],
            "query": query,
            "query_language": query_language,
            "query_type": query_type,
            "query_intent": query_intent,
            "priority": str(priority),
            "plant_part": plant_part,
            "source_hint": source_hint,
            "need_chinese_name_review": class_row.get("need_chinese_name_review", "false"),
        }
    )


def _extract_family_name(raw_family: str) -> str:
    family_text = normalize_text(raw_family)
    if not family_text:
        return ""
    return normalize_text(family_text.split("(", 1)[0].strip().rstrip("."))


def _fresh_scientific_variants(scientific_name: str) -> list[tuple[str, str, str]]:
    if not scientific_name:
        return []
    return [
        (scientific_name, "scientific_full", "fresh_whole_plant"),
        (f"{scientific_name} live plant", "scientific_live_plant", "fresh_whole_plant"),
        (f"{scientific_name} leaves", "scientific_leaves", "fresh_leaf"),
        (f"{scientific_name} flower", "scientific_flower", "fresh_flower"),
        (f"{scientific_name} fruit", "scientific_fruit", "fresh_fruit"),
        (f"{scientific_name} plant in nature", "scientific_in_nature", "fresh_in_nature"),
    ]


def _fresh_vietnamese_variants(ten_viet: str) -> list[tuple[str, str, str, str]]:
    if not ten_viet:
        return []
    lowered = ten_viet.lower()
    return [
        (f"cây {lowered}", "vietnamese_name", "fresh_whole_plant", "whole_plant"),
        (f"cây {lowered} tươi", "vietnamese_live_plant", "fresh_whole_plant", "whole_plant"),
        (f"{lowered} cây tươi", "vietnamese_live_plant", "fresh_whole_plant", "whole_plant"),
        (f"{lowered} cây sống", "vietnamese_live_plant", "fresh_whole_plant", "whole_plant"),
        (f"cây thuốc nam {lowered}", "vietnamese_medicinal_nam", "risky_medicine_term", "whole_plant"),
        (f"{lowered} lá", "vietnamese_part", "fresh_leaf", "leaf"),
        (f"lá {lowered}", "vietnamese_part", "fresh_leaf", "leaf"),
        (f"{lowered} hoa", "vietnamese_part", "fresh_flower", "flower"),
        (f"hoa {lowered}", "vietnamese_part", "fresh_flower", "flower"),
        (f"{lowered} quả", "vietnamese_part", "fresh_fruit", "fruit"),
        (f"quả {lowered}", "vietnamese_part", "fresh_fruit", "fruit"),
        (f"{lowered} cây thuốc", "vietnamese_medicinal", "risky_medicine_term", "whole_plant"),
    ]


def build_queries(label_map_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for _, class_row in label_map_df.iterrows():
        priority = 1
        scientific_full = normalize_text(class_row.get("ten_khoa_hoc", ""))
        scientific_short = scientific_binomial(scientific_full)
        ten_viet = normalize_text(class_row.get("ten_viet", ""))
        aliases = split_aliases(class_row.get("ten_khac", ""))
        english_queries = split_aliases(class_row.get("ten_english", "")) + [
            item for item in split_aliases(class_row.get("query_english", "")) if item not in split_aliases(class_row.get("ten_english", ""))
        ]
        chinese_simplified_queries = split_aliases(class_row.get("ten_trung_gian_the", ""))
        chinese_traditional_queries = split_aliases(class_row.get("ten_trung_phon_the", ""))
        pinyin_queries = split_aliases(class_row.get("pinyin", ""))
        family_query = _extract_family_name(class_row.get("ho_thuc_vat", ""))
        plant_parts = PLANT_PART_HINTS.get(class_row["class_id"], ["whole_plant", "leaf", "flower"])

        _add_query(
            rows,
            seen,
            class_row=class_row,
            query=scientific_full,
            query_language="la",
            query_type="scientific_full",
            query_intent="fresh_whole_plant",
            priority=priority,
            plant_part="whole_plant",
            source_hint="all",
        )
        priority += 1
        if scientific_short and scientific_short != scientific_full:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=scientific_short,
                query_language="la",
                query_type="scientific_binomial",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1

        for query_text, query_type, query_intent in _fresh_scientific_variants(scientific_short or scientific_full):
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=query_text,
                query_language="la",
                query_type=query_type,
                query_intent=query_intent,
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1

        for plant_part in plant_parts:
            query_word = PLANT_PART_QUERY_WORDS[plant_part]
            if scientific_short:
                _add_query(
                    rows,
                    seen,
                    class_row=class_row,
                    query=f"{scientific_short} {query_word}",
                    query_language="la",
                    query_type="scientific_part",
                    query_intent=f"fresh_{plant_part}",
                    priority=priority,
                    plant_part=plant_part,
                    source_hint="all",
                )
                priority += 1

        for query_text, query_type, query_intent, plant_part in _fresh_vietnamese_variants(ten_viet):
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=query_text,
                query_language="vi",
                query_type=query_type,
                query_intent=query_intent,
                priority=priority,
                plant_part=plant_part,
                source_hint="all",
            )
            priority += 1

        if any(part == "rhizome" for part in plant_parts):
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=f"củ {ten_viet.lower()} tươi",
                query_language="vi",
                query_type="vietnamese_part",
                query_intent="fresh_rhizome",
                priority=priority,
                plant_part="rhizome",
                source_hint="all",
            )
            priority += 1
        if any(part == "root" for part in plant_parts):
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=f"rễ {ten_viet.lower()}",
                query_language="vi",
                query_type="vietnamese_part",
                query_intent="fresh_root",
                priority=priority,
                plant_part="root",
                source_hint="all",
            )
            priority += 1
        if any(part == "flower" for part in plant_parts):
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=f"hoa {ten_viet.lower()}",
                query_language="vi",
                query_type="vietnamese_part",
                query_intent="fresh_flower",
                priority=priority,
                plant_part="flower",
                source_hint="all",
            )
            priority += 1
        if any(part == "fruit" for part in plant_parts):
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=f"quả {ten_viet.lower()}",
                query_language="vi",
                query_type="vietnamese_part",
                query_intent="fresh_fruit",
                priority=priority,
                plant_part="fruit",
                source_hint="all",
            )
            priority += 1

        for alias in aliases:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=alias,
                query_language="vi",
                query_type="synonym_vi",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=f"cây thuốc nam {alias.lower()}",
                query_language="vi",
                query_type="synonym_vi_medicinal_nam",
                query_intent="risky_medicine_term",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
        for alias in english_queries:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=alias,
                query_language="en",
                query_type="english_name",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=f"{alias} live plant",
                query_language="en",
                query_type="english_live_plant",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
        for alias in chinese_simplified_queries:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=alias,
                query_language="zh-Hans",
                query_type="chinese_simplified",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
        for alias in chinese_traditional_queries:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=alias,
                query_language="zh-Hant",
                query_type="chinese_traditional",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
        for alias in pinyin_queries:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=alias,
                query_language="pinyin",
                query_type="pinyin",
                query_intent="fresh_whole_plant",
                priority=priority,
                plant_part="whole_plant",
                source_hint="all",
            )
            priority += 1
        if family_query:
            _add_query(
                rows,
                seen,
                class_row=class_row,
                query=family_query,
                query_language="family",
                query_type="family_name_context",
                query_intent="taxonomy_context",
                priority=priority,
                plant_part="whole_plant",
                source_hint="metadata_only",
            )
            priority += 1
    return pd.DataFrame(rows)


def select_queries_for_source(query_df: pd.DataFrame, class_id: str, source_name: str) -> list[dict[str, str]]:
    subset = query_df[query_df["class_id"] == class_id].copy()
    if subset.empty:
        return []

    if source_name in {"gbif", "inaturalist"}:
        subset = subset[subset["query_type"].str.startswith("scientific")].copy()
    elif source_name == "wikimedia":
        subset = subset[subset["query_type"] != "family_name_context"].copy()
    elif source_name == "eol":
        subset = subset[subset["query_type"].isin(["scientific_full", "scientific_binomial", "scientific_live_plant", "scientific_leaves", "scientific_flower", "scientific_fruit", "english_name", "english_live_plant"])].copy()
    elif source_name == "other_metadata_only":
        subset = subset[subset["query_type"].isin(["scientific_full", "scientific_binomial", "english_name", "chinese_simplified", "chinese_traditional", "pinyin", "family_name_context"])].copy()

    source_hints = {"all", source_name}
    if source_name == "other_metadata_only":
        source_hints.add("metadata_only")
    subset = subset[subset["source_hint"].isin(source_hints)].copy()
    if "query_intent" in subset.columns:
        subset["__intent_rank"] = subset["query_intent"].map(
            {
                "fresh_whole_plant": 0,
                "fresh_in_nature": 1,
                "fresh_leaf": 2,
                "fresh_flower": 3,
                "fresh_fruit": 4,
                "fresh_root": 5,
                "fresh_rhizome": 6,
                "risky_medicine_term": 50,
                "taxonomy_context": 99,
            }
        ).fillna(10)
        subset = subset.sort_values(["__intent_rank", "priority"], ascending=[True, True]).drop(columns=["__intent_rank"])
    else:
        subset = subset.sort_values("priority", ascending=True)
    return subset.to_dict(orient="records")


def render_query_plan_markdown(query_df: pd.DataFrame) -> str:
    chinese_review_count = query_df[query_df["need_chinese_name_review"] == "true"]["class_id"].nunique() if not query_df.empty else 0
    lines = [
        "# Query Plan",
        "",
        f"- Tổng số query: {len(query_df)}",
        f"- Tổng số class: {query_df['class_id'].nunique() if not query_df.empty else 0}",
        f"- Số class cần bổ sung tên Trung: {chinese_review_count}",
        "",
        "## Query count by class",
        "",
    ]
    if query_df.empty:
        lines.append("Không có query nào được sinh ra.")
        return "\n".join(lines) + "\n"
    grouped = query_df.groupby(["class_id", "ten_viet"], as_index=False)["query"].count()
    for _, row in grouped.iterrows():
        lines.append(f"- `{row['class_id']}` {row['ten_viet']}: {row['query']} query")
    return "\n".join(lines) + "\n"


def save_queries(config: AppConfig, query_df: pd.DataFrame) -> None:
    query_df.to_csv(config.path("crawl_queries"), index=False, encoding="utf-8")
    multilingual_columns = [
        "class_id",
        "ten_viet",
        "ten_khoa_hoc",
        "query",
        "query_language",
        "query_type",
        "query_intent",
        "priority",
        "source_hint",
    ]
    query_df[multilingual_columns].to_csv(config.path("multilingual_queries"), index=False, encoding="utf-8")
    (config.path("reports") / "query_plan.md").write_text(render_query_plan_markdown(query_df), encoding="utf-8")


def build_and_save_queries(config: AppConfig) -> pd.DataFrame:
    label_map_df = load_label_map(config.path("label_map"))
    query_df = build_queries(label_map_df)
    save_queries(config, query_df)
    return query_df
