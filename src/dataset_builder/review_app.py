from __future__ import annotations

import argparse

import pandas as pd
import streamlit as st

from .config import AppConfig, load_config
from .review import load_review_manifest, resolve_review_image_path, save_review_manifest
from .utils import utc_now_iso


PLANT_PART_OPTIONS = [
    "leaf",
    "flower",
    "fruit",
    "seed",
    "root",
    "rhizome",
    "whole_plant",
    "dried_medicine",
    "unknown",
]

REVIEW_OPTIONS = [
    "pending",
    "accepted",
    "rejected",
    "uncertain",
    "need_expert_review",
]

QUICK_REJECT_REASONS = [
    "",
    "dried_or_processed_medicine",
    "herbarium_or_pressed_specimen",
    "wrong_species",
    "duplicate",
    "poor_quality",
    "not_plant",
]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    return parser.parse_args()


def _load_review_frame(config_path: str) -> tuple[pd.DataFrame, AppConfig]:
    config = load_config(config_path)
    return load_review_manifest(config), config


def main() -> None:
    args = _parse_args()
    st.set_page_config(page_title="YHCT Review", layout="wide")
    st.title("Manual Review - 70 cây thuốc YHCT")
    df, config = _load_review_frame(args.config)

    if df.empty:
        st.warning("Chưa có dữ liệu để review.")
        return

    class_options = ["All"] + sorted(df["class_id"].unique().tolist())
    source_options = ["All"] + sorted(df["source_type"].unique().tolist())
    quality_options = ["All"] + sorted(df["quality_status"].unique().tolist())
    review_options = ["All"] + sorted(df["review_status"].unique().tolist())
    freshness_options = ["All"] + sorted(df["freshness_status"].replace("", "uncertain").unique().tolist())
    duplicate_options = ["All"] + sorted(df["duplicate_status"].replace("", "unique").unique().tolist())
    reuse_options = ["All"] + sorted(df["reuse_status"].replace("", "unknown").unique().tolist())
    query_intent_options = ["All"] + sorted(df["query_intent"].replace("", "unknown").unique().tolist())

    selected_class = st.sidebar.selectbox("Class", class_options)
    selected_source = st.sidebar.selectbox("Source", source_options)
    selected_quality = st.sidebar.selectbox("Quality status", quality_options)
    selected_review = st.sidebar.selectbox("Review status", review_options)
    selected_freshness = st.sidebar.selectbox("Freshness", freshness_options)
    selected_duplicate = st.sidebar.selectbox("Duplicate status", duplicate_options)
    selected_reuse = st.sidebar.selectbox("Reuse status", reuse_options)
    selected_query_intent = st.sidebar.selectbox("Query intent", query_intent_options)

    filtered = df.copy()
    if selected_class != "All":
        filtered = filtered[filtered["class_id"] == selected_class]
    if selected_source != "All":
        filtered = filtered[filtered["source_type"] == selected_source]
    if selected_quality != "All":
        filtered = filtered[filtered["quality_status"] == selected_quality]
    if selected_review != "All":
        filtered = filtered[filtered["review_status"] == selected_review]
    if selected_freshness != "All":
        filtered = filtered[filtered["freshness_status"].replace("", "uncertain") == selected_freshness]
    if selected_duplicate != "All":
        filtered = filtered[filtered["duplicate_status"].replace("", "unique") == selected_duplicate]
    if selected_reuse != "All":
        filtered = filtered[filtered["reuse_status"].replace("", "unknown") == selected_reuse]
    if selected_query_intent != "All":
        filtered = filtered[filtered["query_intent"].replace("", "unknown") == selected_query_intent]

    if filtered.empty:
        st.info("Không có ảnh phù hợp với filter hiện tại.")
        return

    filtered = filtered.reset_index(drop=False)
    current = st.sidebar.number_input("Index", min_value=0, max_value=len(filtered) - 1, value=0, step=1)
    row = filtered.iloc[int(current)]
    original_index = int(row["index"])
    image_path, image_relative_path = resolve_review_image_path(config, row)

    col_image, col_meta = st.columns([2, 1])
    with col_image:
        if image_path.exists():
            st.image(str(image_path), caption=f"{row['class_id']} - {row['ten_viet']}", use_container_width=True)
        else:
            st.error(f"Không tìm thấy ảnh: {image_path}")

    with col_meta:
        st.markdown(f"**Tên Việt:** {row['ten_viet']}")
        st.markdown(f"**Tên khoa học:** {row['ten_khoa_hoc']}")
        st.markdown(f"**Source:** {row['source_name']} ({row['source_type']})")
        st.markdown(f"**License:** {row['license'] or 'N/A'}")
        st.markdown(f"**Author:** {row['author'] or 'N/A'}")
        st.markdown(f"**Image path:** `{image_relative_path or 'N/A'}`")
        st.markdown(f"**Query:** {row['crawl_query']}")
        st.markdown(f"**Query intent:** {row.get('query_intent', '') or 'N/A'}")
        st.markdown(f"**Quality:** {row['quality_status']} / {row['reject_reason']}")
        st.markdown(f"**Freshness:** {row.get('freshness_status', '') or 'uncertain'}")
        st.markdown(f"**Freshness score:** {row.get('freshness_score', '') or 'N/A'}")
        st.markdown(f"**Freshness reason:** {row.get('freshness_reason', '') or 'N/A'}")
        st.markdown(f"**Visual filter:** {row.get('visual_filter_status', '') or 'N/A'}")
        st.markdown(f"**Basis of record:** {row.get('basis_of_record', '') or 'N/A'}")
        st.markdown(f"**Duplicate:** {row.get('duplicate_status', '') or 'unique'} / {row.get('duplicate_method', '') or 'N/A'}")
        st.markdown(f"**Reuse status:** {row.get('reuse_status', '') or 'N/A'}")
        st.markdown(f"**Source URL:** {row['source_url'] or 'N/A'}")
        st.markdown(f"**Image URL:** {row['image_url'] or 'N/A'}")

    with st.form("review_form"):
        review_status = st.selectbox("Review status", REVIEW_OPTIONS, index=REVIEW_OPTIONS.index(row["review_status"] if row["review_status"] in REVIEW_OPTIONS else "pending"))
        plant_part = st.selectbox("Plant part", PLANT_PART_OPTIONS, index=PLANT_PART_OPTIONS.index(row["plant_part"] if row["plant_part"] in PLANT_PART_OPTIONS else "unknown"))
        quick_reject_reason = st.selectbox("Quick reject reason", QUICK_REJECT_REASONS, index=0)
        review_note = st.text_area("Review note", value=row["review_note"])
        submitted = st.form_submit_button("Save review")

    if submitted:
        df.loc[original_index, "review_status"] = review_status
        df.loc[original_index, "plant_part"] = plant_part
        final_note = review_note
        if review_status == "rejected" and quick_reject_reason:
            final_note = f"{quick_reject_reason}: {review_note}".strip(": ").strip()
        df.loc[original_index, "review_note"] = final_note
        df.loc[original_index, "updated_at"] = utc_now_iso()
        save_review_manifest(config, df)
        st.success("Đã lưu review.")
        st.rerun()


if __name__ == "__main__":
    main()
